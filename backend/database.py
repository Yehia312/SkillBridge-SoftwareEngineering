"""SQLite persistence layer for SkillBridge.

The original candidates table and CRUD helpers are retained for backwards
compatibility. The MVP schema adds users, resumes, skills, jobs, roadmaps,
tasks and progress records.
"""
import json
import sqlite3
import time
from pathlib import Path
from contextlib import contextmanager
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "skillbridge.db"
JOB_DETAIL_FIELDS = ("status", "location", "work_mode", "experience_needed", "education_level", "link")


@contextmanager
def get_connection():
    """Yield a configured connection and always commit/close it."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def create_table():
    """Create/upgrade all MVP tables; safe to call on every app startup."""
    schema = [
        """CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            skills TEXT NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            filename TEXT NOT NULL,
            extracted_text TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE COLLATE NOCASE
        )""",
        """CREATE TABLE IF NOT EXISTS resume_skills (
            resume_id INTEGER NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
            skill_id INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
            evidence TEXT NOT NULL DEFAULT 'keyword_match',
            PRIMARY KEY (resume_id, skill_id)
        )""",
        """CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            company TEXT NOT NULL DEFAULT '',
            description TEXT NOT NULL DEFAULT ''
        )""",
        """CREATE TABLE IF NOT EXISTS job_skills (
            job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
            skill_id INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
            PRIMARY KEY (job_id, skill_id)
        )""",
        """CREATE TABLE IF NOT EXISTS roadmaps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            resume_id INTEGER REFERENCES resumes(id) ON DELETE SET NULL,
            job_id INTEGER REFERENCES jobs(id) ON DELETE SET NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS roadmap_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roadmap_id INTEGER NOT NULL REFERENCES roadmaps(id) ON DELETE CASCADE,
            skill_name TEXT NOT NULL,
            title TEXT NOT NULL,
            detail TEXT NOT NULL DEFAULT '',
            task_type TEXT NOT NULL DEFAULT 'task',
            completed INTEGER NOT NULL DEFAULT 0
        )""",
        """CREATE TABLE IF NOT EXISTS user_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            roadmap_id INTEGER NOT NULL REFERENCES roadmaps(id) ON DELETE CASCADE,
            task_id INTEGER NOT NULL REFERENCES roadmap_tasks(id) ON DELETE CASCADE,
            completed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, task_id)
        )""",
        """CREATE TABLE IF NOT EXISTS revoked_tokens (
            jti TEXT PRIMARY KEY,
            expires_at INTEGER NOT NULL
        )""",
    ]
    with get_connection() as connection:
        for statement in schema:
            connection.execute(statement)
        user_columns = {row["name"] for row in connection.execute("PRAGMA table_info(users)")}
        if "token_version" not in user_columns:
            connection.execute("ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0")
        existing = {row["name"] for row in connection.execute("PRAGMA table_info(jobs)")}
        for field in JOB_DETAIL_FIELDS:
            if field not in existing:
                connection.execute(f"ALTER TABLE jobs ADD COLUMN {field} TEXT")
        connection.commit()


def insert_candidate(name, email, skills):
    with get_connection() as connection:
        try:
            connection.execute(
                "INSERT INTO candidates (name, email, skills) VALUES (?, ?, ?)",
                (name, email, skills),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError("Candidate email already exists!") from exc


def get_all_candidates():
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM candidates ORDER BY id").fetchall()
        return [{"id": r["id"], "name": r["name"], "email": r["email"],
                 "skills": json.loads(r["skills"])} for r in rows]


def update_candidate(candidate_id, name, email, skills):
    with get_connection() as connection:
        try:
            cursor = connection.execute(
                "UPDATE candidates SET name=?, email=?, skills=? WHERE id=?",
                (name, email, skills, candidate_id),
            )
            return cursor.rowcount > 0
        except sqlite3.IntegrityError as exc:
            raise ValueError("Candidate email already exists!") from exc


def delete_candidate(candidate_id):
    with get_connection() as connection:
        cursor = connection.execute("DELETE FROM candidates WHERE id=?", (candidate_id,))
        return cursor.rowcount > 0


def create_user(name: str, email: str, password_hash: str) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
            (name, email.lower(), password_hash),
        )
        return int(cursor.lastrowid)


def get_user_by_email(email: str):
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM users WHERE email=? COLLATE NOCASE", (email,)).fetchone()
        return dict(row) if row else None


def get_user_by_id(user_id: int):
    with get_connection() as connection:
        row = connection.execute("SELECT id,name,email,created_at FROM users WHERE id=?", (user_id,)).fetchone()
        return dict(row) if row else None


def get_user_auth_state(user_id: int):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT id,name,email,password_hash,token_version,created_at FROM users WHERE id=?",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def update_user_profile(user_id: int, name: str, email: str):
    with get_connection() as connection:
        try:
            cursor = connection.execute(
                "UPDATE users SET name=?, email=? WHERE id=?",
                (name.strip(), email.strip().lower(), user_id),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError("An account with this email already exists") from exc
        if cursor.rowcount == 0:
            return None
        row = connection.execute(
            "SELECT id,name,email,created_at FROM users WHERE id=?", (user_id,)
        ).fetchone()
        return dict(row) if row else None


def update_user_password(user_id: int, password_hash: str) -> int:
    with get_connection() as connection:
        connection.execute(
            "UPDATE users SET password_hash=?, token_version=token_version+1 WHERE id=?",
            (password_hash, user_id),
        )
        row = connection.execute(
            "SELECT token_version FROM users WHERE id=?", (user_id,)
        ).fetchone()
        if not row:
            raise ValueError("User not found")
        return int(row["token_version"])


def delete_user(user_id: int) -> bool:
    with get_connection() as connection:
        cursor = connection.execute("DELETE FROM users WHERE id=?", (user_id,))
        return cursor.rowcount > 0


def revoke_token(jti: str, expires_at: int):
    now = int(time.time())
    with get_connection() as connection:
        connection.execute("DELETE FROM revoked_tokens WHERE expires_at < ?", (now,))
        connection.execute(
            "INSERT OR IGNORE INTO revoked_tokens(jti, expires_at) VALUES(?, ?)",
            (jti, int(expires_at)),
        )


def is_token_revoked(jti: str | None) -> bool:
    if not jti:
        return False
    with get_connection() as connection:
        row = connection.execute(
            "SELECT 1 FROM revoked_tokens WHERE jti=?", (jti,)
        ).fetchone()
        return row is not None


def list_user_resumes(user_id: int) -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT id, filename, created_at FROM resumes WHERE user_id=? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
        output = []
        for row in rows:
            skills = [
                r[0]
                for r in connection.execute(
                    "SELECT s.name FROM skills s JOIN resume_skills rs ON rs.skill_id=s.id WHERE rs.resume_id=? ORDER BY s.name",
                    (row["id"],),
                ).fetchall()
            ]
            output.append({**dict(row), "skills": skills, "skills_count": len(skills)})
        return output


def delete_resume(user_id: int, resume_id: int) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM resumes WHERE id=? AND user_id=?",
            (resume_id, user_id),
        )
        return cursor.rowcount > 0


def list_user_roadmaps(user_id: int) -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT r.id, r.resume_id, r.job_id, r.created_at,
                      res.filename AS resume_filename,
                      j.title AS job_title, j.company AS job_company
               FROM roadmaps r
               LEFT JOIN resumes res ON res.id = r.resume_id
               LEFT JOIN jobs j ON j.id = r.job_id
               WHERE r.user_id=?
               ORDER BY r.id DESC""",
            (user_id,),
        ).fetchall()
        output = []
        for row in rows:
            tasks = [
                dict(t)
                for t in connection.execute(
                    "SELECT * FROM roadmap_tasks WHERE roadmap_id=? ORDER BY id",
                    (row["id"],),
                ).fetchall()
            ]
            output.append({**dict(row), "tasks": tasks})
        return output


def get_user_roadmap(user_id: int, roadmap_id: int) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            """SELECT r.id, r.resume_id, r.job_id, r.created_at,
                      res.filename AS resume_filename,
                      j.title AS job_title, j.company AS job_company
               FROM roadmaps r
               LEFT JOIN resumes res ON res.id = r.resume_id
               LEFT JOIN jobs j ON j.id = r.job_id
               WHERE r.id=? AND r.user_id=?""",
            (roadmap_id, user_id),
        ).fetchone()
        if not row:
            return None
        tasks = [
            dict(t)
            for t in connection.execute(
                "SELECT * FROM roadmap_tasks WHERE roadmap_id=? ORDER BY id",
                (roadmap_id,),
            ).fetchall()
        ]
        return {**dict(row), "tasks": tasks}


def transfer_guest_data(guest_user_id: int, target_user_id: int) -> dict[str, int]:
    """Reassign resumes, roadmaps, and progress from a guest account to a signed-in user."""
    if guest_user_id == target_user_id:
        return {"resumes_moved": 0, "roadmaps_moved": 0}
    with get_connection() as connection:
        guest = connection.execute(
            "SELECT id, name, email FROM users WHERE id=?", (guest_user_id,)
        ).fetchone()
        if not guest or guest["name"] != "Guest" or not guest["email"].endswith("@guest.skillbridge.local"):
            raise ValueError("Source account is not a temporary guest session")
        resumes_moved = connection.execute(
            "UPDATE resumes SET user_id=? WHERE user_id=?",
            (target_user_id, guest_user_id),
        ).rowcount
        roadmaps_moved = connection.execute(
            "UPDATE roadmaps SET user_id=? WHERE user_id=?",
            (target_user_id, guest_user_id),
        ).rowcount
        connection.execute(
            "UPDATE OR IGNORE user_progress SET user_id=? WHERE user_id=?",
            (target_user_id, guest_user_id),
        )
        connection.execute("DELETE FROM users WHERE id=?", (guest_user_id,))
        return {"resumes_moved": int(resumes_moved), "roadmaps_moved": int(roadmaps_moved)}


def save_resume(user_id: int, filename: str, extracted_text: str, skills: list[str]) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO resumes(user_id,filename,extracted_text) VALUES(?,?,?)",
            (user_id, filename, extracted_text),
        )
        resume_id = int(cursor.lastrowid)
        for skill in skills:
            connection.execute("INSERT OR IGNORE INTO skills(name) VALUES(?)", (skill,))
            skill_id = connection.execute("SELECT id FROM skills WHERE name=? COLLATE NOCASE", (skill,)).fetchone()[0]
            connection.execute(
                "INSERT OR IGNORE INTO resume_skills(resume_id,skill_id) VALUES(?,?)",
                (resume_id, skill_id),
            )
        return resume_id


def get_resume_skills(resume_id: int) -> list[str]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT s.name FROM skills s JOIN resume_skills rs ON rs.skill_id=s.id WHERE rs.resume_id=? ORDER BY s.name",
            (resume_id,),
        ).fetchall()
        return [r[0] for r in rows]


def seed_jobs(jobs: list[dict[str, Any]]):
    with get_connection() as connection:
        for job in jobs:
            job_id = int(job["id"])
            connection.execute(
                "INSERT INTO jobs(id,title,company,description) VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title, company=excluded.company, description=excluded.description",
                (job_id, job.get("title", "Untitled"), job.get("company", ""), job.get("description", "")),
            )
            assignments = ", ".join(f"{field}=?" for field in JOB_DETAIL_FIELDS)
            connection.execute(
                f"UPDATE jobs SET {assignments} WHERE id=?",
                (*[job.get(field) for field in JOB_DETAIL_FIELDS], job_id),
            )
            connection.execute("DELETE FROM job_skills WHERE job_id=?", (job_id,))
            for skill in job.get("required_skills", []):
                connection.execute("INSERT OR IGNORE INTO skills(name) VALUES(?)", (skill,))
                skill_id = connection.execute("SELECT id FROM skills WHERE name=? COLLATE NOCASE", (skill,)).fetchone()[0]
                connection.execute("INSERT OR IGNORE INTO job_skills(job_id,skill_id) VALUES(?,?)", (job_id, skill_id))


def list_jobs():
    with get_connection() as connection:
        jobs = connection.execute("SELECT * FROM jobs ORDER BY id").fetchall()
        output = []
        for job in jobs:
            skills = connection.execute(
                "SELECT s.name FROM skills s JOIN job_skills js ON js.skill_id=s.id WHERE js.job_id=? ORDER BY s.name",
                (job["id"],),
            ).fetchall()
            output.append({**dict(job), "required_skills": [r[0] for r in skills]})
        return output


def create_roadmap(user_id: int, resume_id: int | None, job_id: int | None, roadmap_data: dict) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO roadmaps(user_id,resume_id,job_id) VALUES(?,?,?)",
            (user_id, resume_id, job_id),
        )
        roadmap_id = int(cursor.lastrowid)
        for step in roadmap_data.get("roadmap", []):
            skill = step.get("skill", "General")
            for task in step.get("tasks", []):
                connection.execute(
                    "INSERT INTO roadmap_tasks(roadmap_id,skill_name,title,detail,task_type) VALUES(?,?,?,?,?)",
                    (roadmap_id, skill, task.get("title", "Learn skill"), task.get("detail", ""),
                     "project" if "project" in task.get("id", "") else "task"),
                )
        return roadmap_id


def list_roadmap_tasks(user_id: int, roadmap_id: int):
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT t.* FROM roadmap_tasks t JOIN roadmaps r ON r.id=t.roadmap_id WHERE r.id=? AND r.user_id=? ORDER BY t.id",
            (roadmap_id, user_id),
        ).fetchall()
        return [dict(r) for r in rows]


def mark_task_complete(user_id: int, roadmap_id: int, task_id: int) -> bool:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT t.id FROM roadmap_tasks t JOIN roadmaps r ON r.id=t.roadmap_id WHERE t.id=? AND r.id=? AND r.user_id=?",
            (task_id, roadmap_id, user_id),
        ).fetchone()
        if not row:
            return False
        connection.execute("UPDATE roadmap_tasks SET completed=1 WHERE id=?", (task_id,))
        connection.execute(
            "INSERT OR IGNORE INTO user_progress(user_id,roadmap_id,task_id) VALUES(?,?,?)",
            (user_id, roadmap_id, task_id),
        )
        return True
