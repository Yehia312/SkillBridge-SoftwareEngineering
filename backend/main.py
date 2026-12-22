from pathlib import Path
from typing import Literal
import json
import os
import secrets
import sys
import tempfile
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Depends, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, field_validator

from backend import database
from backend.auth import hash_password, verify_password, create_access_token, decode_access_token
from backend.services.recommendation_engine import recommend_jobs
from backend.services.job_matching import calculate_match
from backend.services.learning_roadmap import generate_roadmap
from backend.services.progress_tracker import calculate_progress, complete_task
from backend.services.design_patterns import (
    CoverageStrategy, FewestGapsStrategy,
    RecommendationContext, TaskSubject,
    ProgressObserver, ActivityObserver
)

# cv_analyzer uses sibling-module imports, so expose its package directory when
# the backend is launched from the repository root (or imported by tests).
AI_ENGINE_PATH = Path(__file__).resolve().parent.parent / "ai_engine"
if str(AI_ENGINE_PATH) not in sys.path:
    sys.path.insert(0, str(AI_ENGINE_PATH))
from ai_engine.cv_analyzer import analyze_cv
from ai_engine.pdf_extractor import extract_text as extract_cv_text

app = FastAPI(title="SkillBridge API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "SKILLBRIDGE_FRONTEND_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000",
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
security = HTTPBearer(auto_error=False)

# Initialize the database and import the provided sample jobs dataset.
database.create_table()
JOBS_PATH = Path(__file__).resolve().parent / "data" / "jobs.json"
with JOBS_PATH.open(encoding="utf-8-sig") as jobs_file:
    SAMPLE_JOBS = json.load(jobs_file)
database.seed_jobs(SAMPLE_JOBS)


class SkillRequest(BaseModel):
    skills: list[str]
    min_score: float = 0.0
    top_n: int = 5
    strategy: Literal["coverage", "fewest_gaps"] = "coverage"


class RoadmapRequest(BaseModel):
    missing_skills: list[str]


class ProgressRequest(BaseModel):
    tasks: list[dict]
    completed_skills: list[str] | None = None


class CompleteTaskRequest(BaseModel):
    tasks: list[dict]
    task_id: int | str


class Candidate(BaseModel):
    name: str
    email: EmailStr
    skills: list[str]

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be empty")
        return value

    @field_validator("email")
    @classmethod
    def clean_email(cls, value):
        return str(value).strip().lower()

    @field_validator("skills")
    @classmethod
    def clean_skills(cls, value):
        cleaned, seen = [], set()
        for skill in value:
            skill = skill.strip()
            if skill and skill.lower() not in seen:
                cleaned.append(skill)
                seen.add(skill.lower())
        return cleaned


class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if not value.strip():
            raise ValueError("Name cannot be empty")
        return value.strip()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Bearer token required")
    try:
        user_id = decode_access_token(credentials.credentials)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = database.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return user


def get_optional_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Resolve an authenticated user when supplied; allow anonymous CV upload."""
    if credentials is None:
        return None
    try:
        user_id = decode_access_token(credentials.credentials)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = database.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return user


@app.get("/health")
def health():
    return {"status": "ok"}


# Authentication -----------------------------------------------------------
@app.post("/auth/register", status_code=201)
def register(request: RegisterRequest):
    try:
        user_id = database.create_user(request.name, str(request.email).lower(), hash_password(request.password))
    except Exception as exc:
        if "UNIQUE" in str(exc).upper():
            raise HTTPException(status_code=409, detail="An account with this email already exists")
        raise
    user = database.get_user_by_id(user_id)
    return {"access_token": create_access_token(user_id), "token_type": "bearer", "user": user}


@app.post("/auth/login")
def login(request: LoginRequest):
    user = database.get_user_by_email(str(request.email))
    if not user or not verify_password(request.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": create_access_token(user["id"]), "token_type": "bearer",
            "user": database.get_user_by_id(user["id"])}


@app.get("/auth/me")
def me(user=Depends(get_current_user)):
    return user


# CV / Resume ---------------------------------------------------------------
@app.post("/resumes/upload", status_code=201)
async def upload_resume(file: UploadFile = File(...), user=Depends(get_optional_user)):
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Please upload a PDF CV")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF must be 10 MB or smaller")
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temporary_file:
            temporary_file.write(content)
            temporary_path = Path(temporary_file.name)
        analysis = analyze_cv(temporary_path)
        extracted_text = extract_cv_text(temporary_path)
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=422, detail=f"Could not analyze CV: {exc}") from exc
    finally:
        if temporary_path:
            temporary_path.unlink(missing_ok=True)
    if not extracted_text:
        raise HTTPException(status_code=422, detail="No selectable text found. Scanned PDFs need OCR support.")
    skills = [skill["name"] for skill in analysis["skills"]]
    session_token = None
    if user is None:
        guest_email = f"guest-{uuid4().hex}@guest.skillbridge.local"
        guest_id = database.create_user("Guest", guest_email, hash_password(secrets.token_urlsafe(32)))
        user = database.get_user_by_id(guest_id)
        session_token = create_access_token(guest_id)
    resume_id = database.save_resume(user["id"], Path(file.filename).name, extracted_text, skills)

    # Feed the analyzer output through matching and recommendations using the
    # same sample catalogue that is seeded into the database.
    current_jobs = database.list_jobs()
    job_matches = [
        {"job_id": job["id"], "title": job["title"], "company": job.get("company", ""),
         **calculate_match(skills, job.get("required_skills", []))}
        for job in current_jobs
    ]
    job_matches.sort(key=lambda match: (-match["matching_score"], match["job_id"]))
    recommendations = recommend_jobs(skills, top_n=len(current_jobs), jobs=current_jobs)

    roadmap = None
    progress = None
    if recommendations:
        target_job_id = recommendations[0]["job_id"]
        target_job = next(job for job in current_jobs if job["id"] == target_job_id)
        missing_skills = calculate_match(skills, target_job["required_skills"])["missing_skills"]
        roadmap_data = generate_roadmap(missing_skills)
        roadmap_id = database.create_roadmap(user["id"], resume_id, target_job_id, roadmap_data)
        roadmap_tasks = database.list_roadmap_tasks(user["id"], roadmap_id)
        roadmap = {"roadmap_id": roadmap_id, "job_id": target_job_id,
                   "missing_skills": missing_skills, "steps": roadmap_data["roadmap"],
                   "tasks": roadmap_tasks}
        progress = {"roadmap_id": roadmap_id, **calculate_progress(roadmap_tasks)}

    return {
        "resume_id": resume_id,
        "session_token": session_token,
        "filename": Path(file.filename).name,
        "analysis": analysis,
        "extracted_skills": skills,
        "skills_count": len(skills),
        "job_matches": job_matches,
        "recommendations": recommendations,
        "roadmap": roadmap,
        "progress": progress,
    }


@app.get("/resumes/{resume_id}")
def get_resume(resume_id: int, user=Depends(get_current_user)):
    # Return only the signed-in user's resume metadata and detected skills.
    from backend.database import get_connection
    with get_connection() as connection:
        row = connection.execute("SELECT id,filename,created_at FROM resumes WHERE id=? AND user_id=?",
                                 (resume_id, user["id"])).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Resume not found")
    return {**dict(row), "skills": database.get_resume_skills(resume_id)}


# Jobs and matching ---------------------------------------------------------
@app.get("/jobs")
def get_jobs():
    return database.list_jobs()


@app.post("/jobs/{job_id}/match")
def match_resume_to_job(job_id: int, resume_id: int, user=Depends(get_current_user)):
    resume = database.get_resume_skills(resume_id)
    if True:
        # Always verify resume ownership.
        from backend.database import get_connection
        with get_connection() as connection:
            exists = connection.execute("SELECT 1 FROM resumes WHERE id=? AND user_id=?", (resume_id, user["id"])).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Resume not found")
    from backend.database import get_connection
    with get_connection() as connection:
        job_row = connection.execute("SELECT 1 FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not job_row:
        raise HTTPException(status_code=404, detail="Job not found")
    job = next(j for j in database.list_jobs() if j["id"] == job_id)
    return {"job_id": job_id, "resume_id": resume_id, **calculate_match(resume, job["required_skills"])}


@app.post("/recommendations")
def recommendations(req: SkillRequest):
    strategy = (
        CoverageStrategy()
        if req.strategy == "coverage"
        else FewestGapsStrategy()
    )

    context = RecommendationContext(strategy)
    results = context.recommend(req.skills, database.list_jobs())

    return {"recommendations": [
        job for job in results
        if job["matching_score"] >= req.min_score
    ][:req.top_n]}


# Persistent roadmap / progress -------------------------------------------
@app.post("/roadmaps/generate", status_code=201)
def create_personal_roadmap(resume_id: int, job_id: int, user=Depends(get_current_user)):
    from backend.database import get_connection
    with get_connection() as connection:
        resume_row = connection.execute("SELECT id FROM resumes WHERE id=? AND user_id=?", (resume_id, user["id"])).fetchone()
        job_row = connection.execute("SELECT id FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not resume_row:
        raise HTTPException(status_code=404, detail="Resume not found")
    if not job_row:
        raise HTTPException(status_code=404, detail="Job not found")
    resume_skills = database.get_resume_skills(resume_id)
    job = next(j for j in database.list_jobs() if j["id"] == job_id)
    missing = calculate_match(resume_skills, job["required_skills"])["missing_skills"]
    roadmap_data = generate_roadmap(missing)
    roadmap_id = database.create_roadmap(user["id"], resume_id, job_id, roadmap_data)
    tasks = database.list_roadmap_tasks(user["id"], roadmap_id)
    return {"roadmap_id": roadmap_id, "missing_skills": missing, "tasks": tasks}


@app.post("/roadmaps/{roadmap_id}/tasks/{task_id}/complete")
def complete_persistent_task(roadmap_id: int, task_id: int, user=Depends(get_current_user)):
    if not database.mark_task_complete(user["id"], roadmap_id, task_id):
        raise HTTPException(status_code=404, detail="Roadmap task not found")
    tasks = database.list_roadmap_tasks(user["id"], roadmap_id)
    subject = TaskSubject()
    progress_observer = ProgressObserver()

    subject.attach(progress_observer)
    subject.attach(ActivityObserver())

    subject.complete_task(task_id, [
        {"id": t["id"], "skill": t["skill_name"],
         "type": t["task_type"], "completed": bool(t["completed"])}
        for t in tasks
    ])

    return {"updated": True,
            "progress": progress_observer.summary,
            "tasks": tasks}


@app.get("/roadmaps/{roadmap_id}/progress")
def get_persistent_progress(roadmap_id: int, user=Depends(get_current_user)):
    tasks = database.list_roadmap_tasks(user["id"], roadmap_id)
    if not tasks:
        from backend.database import get_connection
        with get_connection() as connection:
            exists = connection.execute("SELECT 1 FROM roadmaps WHERE id=? AND user_id=?", (roadmap_id, user["id"])).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Roadmap not found")
    summary = calculate_progress([{"id": t["id"], "skill": t["skill_name"],
                                   "type": t["task_type"], "completed": bool(t["completed"])} for t in tasks])
    return {"roadmap_id": roadmap_id, **summary}


# Existing stateless roadmap/progress endpoints retained for teammate tests.
@app.post("/roadmap")
def roadmap(req: RoadmapRequest):
    return generate_roadmap(req.missing_skills)


@app.post("/progress")
def progress(req: ProgressRequest):
    return calculate_progress(req.tasks, completed_skills=req.completed_skills)


@app.post("/progress/complete")
def progress_complete(req: CompleteTaskRequest):
    updated = complete_task(req.tasks, req.task_id)
    return {"updated": updated, "progress": calculate_progress(req.tasks), "tasks": req.tasks}


# Existing candidate CRUD retained unchanged at the API contract level.
@app.post("/candidates")
def create_candidate(candidate: Candidate):
    try:
        database.insert_candidate(candidate.name, str(candidate.email), json.dumps(candidate.skills))
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    return {"message": "Candidate added successfully!"}


@app.get("/candidates")
def get_candidates():
    return database.get_all_candidates()


@app.put("/candidates/{candidate_id}")
def update_candidate_api(candidate_id: int, candidate: Candidate):
    try:
        updated = database.update_candidate(candidate_id, candidate.name, str(candidate.email), json.dumps(candidate.skills))
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    if not updated:
        raise HTTPException(status_code=404, detail="Candidate not found!")
    return {"message": "Candidate updated successfully!"}


@app.delete("/candidates/{candidate_id}")
def delete_candidate_api(candidate_id: int):
    if not database.delete_candidate(candidate_id):
        raise HTTPException(status_code=404, detail="Candidate not found!")
    return {"message": "Candidate deleted successfully!"}


# Additional backend APIs
import hmac
from fastapi import Header
from pydantic import Field


class JobCreateRequest(BaseModel):
    title: str = Field(min_length=1)
    company: str = Field(min_length=1)
    description: str = ""
    required_skills: list[str] = Field(min_length=1)


@app.get("/resumes")
def list_user_resumes(user=Depends(get_current_user)):
    with database.get_connection() as conn:
        rows = conn.execute(
            "SELECT id, filename, created_at FROM resumes "
            "WHERE user_id=? ORDER BY id DESC",
            (user["id"],)
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/resumes/{resume_id}/skills")
def get_user_skills(resume_id: int, user=Depends(get_current_user)):
    return {
        "resume_id": resume_id,
        "skills": get_resume(resume_id, user)["skills"]
    }


@app.get("/jobs/{job_id}")
def get_job_details(job_id: int):
    for job in database.list_jobs():
        if job["id"] == job_id:
            return job
    raise HTTPException(status_code=404, detail="Job not found")


@app.post("/jobs", status_code=201)
def add_job(
    request: JobCreateRequest,
    user=Depends(get_current_user),
    x_admin_key: str = Header(default="")
):
    admin_key = os.getenv("SKILLBRIDGE_ADMIN_KEY", "")

    if not admin_key or not hmac.compare_digest(x_admin_key.encode(), admin_key.encode()):
        raise HTTPException(
            status_code=403,
            detail="Administrator access required"
        )

    skills = list(dict.fromkeys(
        s.strip() for s in request.required_skills if s.strip()
    ))

    if not request.title.strip() or not request.company.strip() or not skills:
        raise HTTPException(status_code=422, detail="Invalid job data")

    with database.get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO jobs(title, company, description) VALUES(?,?,?)",
            (request.title.strip(), request.company.strip(), request.description)
        )
        job_id = cursor.lastrowid

        for skill in skills:
            conn.execute(
                "INSERT OR IGNORE INTO skills(name) VALUES(?)",
                (skill,)
            )
            skill_id = conn.execute(
                "SELECT id FROM skills WHERE name=? COLLATE NOCASE",
                (skill,)
            ).fetchone()[0]

            conn.execute(
                "INSERT OR IGNORE INTO job_skills(job_id,skill_id) VALUES(?,?)",
                (job_id, skill_id)
            )

    return get_job_details(job_id)
