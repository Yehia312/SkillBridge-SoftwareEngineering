import pytest
from fastapi.testclient import TestClient

from backend import database as db
from backend.main import app, SAMPLE_JOBS
from backend.auth import create_access_token


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.create_table()
    db.seed_jobs(SAMPLE_JOBS)

    with TestClient(app) as test_client:
        yield test_client


def register(client, email="student@example.com"):
    response = client.post(
        "/auth/register",
        json={
            "name": "Test Student",
            "email": email,
            "password": "Password123"
        }
    )
    assert response.status_code == 201
    return response.json()


def headers(account):
    return {
        "Authorization": f"Bearer {account['access_token']}"
    }


# Authentication and validation

def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_empty_registration_name(client):
    response = client.post("/auth/register", json={
        "name": " ",
        "email": "student@example.com",
        "password": "Password123"
    })
    assert response.status_code == 422


def test_short_registration_password(client):
    response = client.post("/auth/register", json={
        "name": "Student",
        "email": "student@example.com",
        "password": "123"
    })
    assert response.status_code == 422


def test_duplicate_registration(client):
    register(client)

    response = client.post("/auth/register", json={
        "name": "Another Student",
        "email": "student@example.com",
        "password": "Password123"
    })
    assert response.status_code == 409


def test_missing_token(client):
    assert client.get("/auth/me").status_code == 401


def test_invalid_token(client):
    response = client.get("/auth/me", headers={
        "Authorization": "Bearer invalid-token"
    })
    assert response.status_code == 401


def test_nonexistent_token_user(client):
    token = create_access_token(999999)

    response = client.get("/auth/me", headers={
        "Authorization": f"Bearer {token}"
    })
    assert response.status_code == 401


def test_wrong_login_password(client):
    register(client)

    response = client.post("/auth/login", json={
        "email": "student@example.com",
        "password": "WrongPassword"
    })
    assert response.status_code == 401


def test_empty_profile_name(client):
    account = register(client)

    response = client.patch(
        "/auth/me",
        headers=headers(account),
        json={
            "name": " ",
            "email": "student@example.com"
        }
    )
    assert response.status_code == 422


def test_short_new_password(client):
    account = register(client)

    response = client.post(
        "/auth/change-password",
        headers=headers(account),
        json={
            "current_password": "Password123",
            "new_password": "123"
        }
    )
    assert response.status_code == 422


def test_same_password(client):
    account = register(client)

    response = client.post(
        "/auth/change-password",
        headers=headers(account),
        json={
            "current_password": "Password123",
            "new_password": "Password123"
        }
    )
    assert response.status_code == 400


def test_delete_account_wrong_password(client):
    account = register(client)

    response = client.request(
        "DELETE",
        "/auth/me",
        headers=headers(account),
        json={"password": "WrongPassword"}
    )
    assert response.status_code == 400


def test_invalid_guest_token(client):
    account = register(client)

    response = client.post(
        "/auth/claim-guest",
        headers=headers(account),
        json={"guest_token": "invalid"}
    )
    assert response.status_code == 400


def test_claim_regular_account(client):
    account = register(client)
    other = register(client, "other@example.com")

    response = client.post(
        "/auth/claim-guest",
        headers=headers(account),
        json={"guest_token": other["access_token"]}
    )
    assert response.status_code == 400


# CV upload validation

def test_invalid_file_extension(client):
    response = client.post(
        "/resumes/upload",
        files={"file": ("cv.txt", b"example", "text/plain")}
    )
    assert response.status_code == 400


def test_empty_pdf(client):
    response = client.post(
        "/resumes/upload",
        files={"file": ("cv.pdf", b"", "application/pdf")}
    )
    assert response.status_code == 400


def test_oversized_pdf(client):
    content = b"x" * (10 * 1024 * 1024 + 1)

    response = client.post(
        "/resumes/upload",
        files={"file": ("cv.pdf", content, "application/pdf")}
    )
    assert response.status_code == 413


# Resume ownership

def test_resume_management(client):
    account = register(client)
    user_id = account["user"]["id"]

    resume_id = db.save_resume(
        user_id, "cv.pdf", "Python SQL", ["Python", "SQL"]
    )

    response = client.get(
        "/resumes", headers=headers(account)
    )
    assert response.status_code == 200
    assert len(response.json()) == 1

    response = client.get(
        f"/resumes/{resume_id}/skills",
        headers=headers(account)
    )
    assert response.status_code == 200
    assert set(response.json()["skills"]) == {"Python", "SQL"}

    response = client.delete(
        f"/resumes/{resume_id}",
        headers=headers(account)
    )
    assert response.status_code == 200

    response = client.get(
        f"/resumes/{resume_id}",
        headers=headers(account)
    )
    assert response.status_code == 404


def test_resume_ownership(client):
    owner = register(client)
    other = register(client, "other@example.com")

    resume_id = db.save_resume(
        owner["user"]["id"], "cv.pdf", "Python", ["Python"]
    )

    response = client.get(
        f"/resumes/{resume_id}",
        headers=headers(other)
    )
    assert response.status_code == 404

    response = client.delete(
        f"/resumes/{resume_id}",
        headers=headers(other)
    )
    assert response.status_code == 404


# Jobs and administrator permissions

def test_job_not_found(client):
    assert client.get("/jobs/999999").status_code == 404


def test_add_job_without_admin_key(client, monkeypatch):
    monkeypatch.setenv("SKILLBRIDGE_ADMIN_KEY", "test-admin")
    account = register(client)

    response = client.post(
        "/jobs",
        headers=headers(account),
        json={
            "title": "Developer",
            "company": "Test Company",
            "required_skills": ["Python"]
        }
    )
    assert response.status_code == 403


def test_add_job_success(client, monkeypatch):
    monkeypatch.setenv("SKILLBRIDGE_ADMIN_KEY", "test-admin")
    account = register(client)

    request_headers = headers(account)
    request_headers["X-Admin-Key"] = "test-admin"

    response = client.post(
        "/jobs",
        headers=request_headers,
        json={
            "title": "Test Developer",
            "company": "Test Company",
            "description": "Backend development",
            "required_skills": ["Python", "SQL", "Python"]
        }
    )
    assert response.status_code == 201
    assert response.json()["title"] == "Test Developer"
    assert set(response.json()["required_skills"]) == {
        "Python", "SQL"
    }


def test_invalid_job_data(client, monkeypatch):
    monkeypatch.setenv("SKILLBRIDGE_ADMIN_KEY", "test-admin")
    account = register(client)

    request_headers = headers(account)
    request_headers["X-Admin-Key"] = "test-admin"

    response = client.post(
        "/jobs",
        headers=request_headers,
        json={
            "title": " ",
            "company": "Test Company",
            "required_skills": [" "]
        }
    )
    assert response.status_code == 422


# Roadmap and progress

def test_missing_roadmap(client):
    account = register(client)

    for endpoint in [
        "/roadmaps/999999",
        "/roadmaps/999999/progress"
    ]:
        response = client.get(
            endpoint, headers=headers(account)
        )
        assert response.status_code == 404


def test_missing_roadmap_task(client):
    account = register(client)

    response = client.post(
        "/roadmaps/999999/tasks/999999/complete",
        headers=headers(account)
    )
    assert response.status_code == 404


def test_generate_roadmap_missing_resume(client):
    account = register(client)

    response = client.post(
        "/roadmaps/generate",
        params={"resume_id": 999999, "job_id": 1},
        headers=headers(account)
    )
    assert response.status_code == 404


def test_generate_roadmap_missing_job(client):
    account = register(client)

    resume_id = db.save_resume(
        account["user"]["id"],
        "cv.pdf", "Python", ["Python"]
    )

    response = client.post(
        "/roadmaps/generate",
        params={"resume_id": resume_id, "job_id": 999999},
        headers=headers(account)
    )
    assert response.status_code == 404


# Candidate CRUD

def test_candidate_crud(client):
    candidate = {
        "name": " Test Candidate ",
        "email": "candidate@example.com",
        "skills": ["Python", "python", "SQL", ""]
    }

    response = client.post("/candidates", json=candidate)
    assert response.status_code == 200

    response = client.get("/candidates")
    assert response.status_code == 200

    saved = response.json()[0]
    candidate_id = saved["id"]

    assert saved["name"] == "Test Candidate"
    assert saved["skills"] == ["Python", "SQL"]

    response = client.post("/candidates", json=candidate)
    assert response.status_code == 409

    candidate["name"] = "Updated Candidate"

    response = client.put(
        f"/candidates/{candidate_id}", json=candidate
    )
    assert response.status_code == 200

    response = client.delete(f"/candidates/{candidate_id}")
    assert response.status_code == 200

    response = client.delete(f"/candidates/{candidate_id}")
    assert response.status_code == 404

    response = client.put(
        f"/candidates/{candidate_id}", json=candidate
    )
    assert response.status_code == 404


def test_candidate_empty_name(client):
    response = client.post("/candidates", json={
        "name": " ",
        "email": "candidate@example.com",
        "skills": ["Python"]
    })
    assert response.status_code == 422