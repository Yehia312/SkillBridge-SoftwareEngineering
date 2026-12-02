# SkillBridge

SkillBridge is an intelligent career-gap analyzer MVP.

## Backend setup

From the repository root:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
```

API documentation: http://127.0.0.1:8000/docs

Run tests from the repository root:

```bash
pytest -q
```

The current local MVP uses SQLite (`backend/skillbridge.db`, created automatically). Set `SKILLBRIDGE_SECRET_KEY` to a long random value before deploying; the built-in default is for local development only.

## Main MVP endpoints

- `POST /auth/register` and `POST /auth/login` — create an account / receive a JWT.
- `GET /auth/me` — current authenticated user.
- `POST /resumes/upload` — upload a text-based PDF CV (Bearer token required).
- `GET /resumes/{resume_id}` — retrieve the user's resume skills.
- `GET /jobs` — sample job catalogue.
- `POST /jobs/{job_id}/match?resume_id={resume_id}` — calculate match percentage and missing/matched skills.
- `POST /roadmaps/generate?resume_id={resume_id}&job_id={job_id}` — persist a learning roadmap.
- `POST /roadmaps/{roadmap_id}/tasks/{task_id}/complete` — mark a task complete and return updated progress.
- `GET /roadmaps/{roadmap_id}/progress` — retrieve saved progress.

The original candidate CRUD and stateless recommendation/roadmap/progress endpoints are retained for compatibility.

## CV extraction note

The upload endpoint currently uses a lightweight keyword matcher over the required skills in the sample jobs dataset. It supports text-based PDFs, not scanned-image PDFs. This is an MVP adapter and should be replaced or extended with the dedicated CV Analyzer module when that module is available for integration.
