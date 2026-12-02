from uuid import uuid4
from fastapi.testclient import TestClient
from backend.main import app
from backend import database

client = TestClient(app)


def _new_user():
    email = f"phase1-{uuid4().hex}@example.com"
    response = client.post("/auth/register", json={
        "name": "Phase One Tester", "email": email, "password": "StrongPass123"
    })
    assert response.status_code == 201
    return response.json(), email


def test_register_login_and_authenticated_profile():
    registered, email = _new_user()
    token = registered["access_token"]
    assert registered["token_type"] == "bearer"
    profile = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert profile.status_code == 200
    assert profile.json()["email"] == email

    login = client.post("/auth/login", json={"email": email, "password": "StrongPass123"})
    assert login.status_code == 200
    assert "access_token" in login.json()


def test_jobs_are_seeded_and_listed():
    response = client.get("/jobs")
    assert response.status_code == 200
    assert len(response.json()) >= 8
    assert all("required_skills" in job for job in response.json())


def test_persistent_roadmap_and_progress():
    registered, _ = _new_user()
    user_id = registered["user"]["id"]
    token = registered["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Store a test resume through the same persistence layer used by upload.
    resume_id = database.save_resume(user_id, "test-cv.pdf", "Python SQL Git", ["Python", "SQL", "Git"])
    jobs = client.get("/jobs").json()
    job = next((j for j in jobs if set(j["required_skills"]) - {"Python", "SQL", "Git"}), jobs[0])
    created = client.post(f"/roadmaps/generate?resume_id={resume_id}&job_id={job['id']}", headers=headers)
    assert created.status_code == 201
    body = created.json()
    assert "roadmap_id" in body

    if body["tasks"]:
        task_id = body["tasks"][0]["id"]
        completed = client.post(f"/roadmaps/{body['roadmap_id']}/tasks/{task_id}/complete", headers=headers)
        assert completed.status_code == 200
        assert completed.json()["progress"]["completed_tasks_count"] == 1
        progress = client.get(f"/roadmaps/{body['roadmap_id']}/progress", headers=headers)
        assert progress.status_code == 200
        assert progress.json()["completed_tasks_count"] == 1
