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


def test_additional_apis(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setenv("SKILLBRIDGE_ADMIN_KEY", "test-admin-key")
    database.create_table()

    user = database.create_user("Student", "student@example.com", "hash")
    resume = database.save_resume(user, "cv.pdf", "Python", ["Python"])

    client = TestClient(app)
    headers = {"Authorization": "Bearer " + create_access_token(user)}

    response = client.get("/resumes", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 1

    response = client.get(f"/resumes/{resume}/skills", headers=headers)
    assert response.json()["skills"] == ["Python"]

    job = {
        "title": "Python Intern",
        "company": "Demo",
        "required_skills": ["Python"]
    }

    assert client.post("/jobs", json=job, headers=headers).status_code == 403

    headers["X-Admin-Key"] = "test-admin-key"

    response = client.post("/jobs", json=job, headers=headers)
    assert response.status_code == 201

    job_id = response.json()["id"]

    assert client.get(f"/jobs/{job_id}").status_code == 200

    response = client.post("/recommendations", json={"skills": ["Python"]})
    assert response.status_code == 200
    assert any(j["job_id"] == job_id for j in response.json()["recommendations"])
