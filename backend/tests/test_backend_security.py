from fastapi.testclient import TestClient
from backend import database
from backend.main import app
from backend.auth import create_access_token


def test_resume_ownership(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.create_table()
    owner = database.create_user("Owner", "owner@example.com", "hash")
    other = database.create_user("Other", "other@example.com", "hash")
    resume = database.save_resume(owner, "cv.pdf", "Python", ["Python"])

    database.seed_jobs([
        {"id": 1, "title": "Intern", "required_skills": ["Python"]}
    ])

    client = TestClient(app)

    response = client.post(
        f"/jobs/1/match?resume_id={resume}",
        headers={"Authorization": "Bearer " + create_access_token(other)}
    )

    assert response.status_code == 404


def test_roadmap_persistence(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.create_table()

    jobs = [{"id": 1, "title": "Intern", "required_skills": ["Python"]}]
    database.seed_jobs(jobs)

    user = database.create_user("Student", "student@example.com", "hash")
    roadmap = database.create_roadmap(user, None, 1, {"roadmap": []})

    database.seed_jobs(jobs)

    with database.get_connection() as conn:
        row = conn.execute(
            "SELECT job_id FROM roadmaps WHERE id=?", (roadmap,)
        ).fetchone()

    assert row["job_id"] == 1
