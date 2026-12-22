import sqlite3

from fastapi.testclient import TestClient

from backend import database
from backend.auth import create_access_token, hash_password
from backend.main import app


def _setup_temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "auth_test.db")
    database.create_table()
    database.seed_jobs([
        {
            "id": 1,
            "title": "Backend Intern",
            "company": "SkillBridge",
            "required_skills": ["Python", "SQL", "Docker"],
        }
    ])


def test_register_login_validation_and_logout(tmp_path, monkeypatch):
    _setup_temp_db(tmp_path, monkeypatch)
    client = TestClient(app)

    # Short password rejected.
    bad_pw = client.post(
        "/auth/register",
        json={"name": "Alice", "email": "alice@example.com", "password": "short"},
    )
    assert bad_pw.status_code == 422

    # Valid registration normalizes email and returns bearer token.
    reg = client.post(
        "/auth/register",
        json={"name": "  Alice  ", "email": "Alice@Example.com", "password": "StrongPassword123"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    assert reg.json()["user"]["name"] == "Alice"
    assert reg.json()["user"]["email"] == "alice@example.com"

    # Duplicate email returns 409 regardless of case.
    dup = client.post(
        "/auth/register",
        json={"name": "Alice Two", "email": "alice@example.com", "password": "StrongPassword123"},
    )
    assert dup.status_code == 409

    # Wrong password rejected.
    wrong = client.post(
        "/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword123"},
    )
    assert wrong.status_code == 401

    # Login works case-insensitively.
    login = client.post(
        "/auth/login",
        json={"email": "ALICE@EXAMPLE.COM", "password": "StrongPassword123"},
    )
    assert login.status_code == 200
    login_token = login.json()["access_token"]

    # Logout revokes only that token.
    headers = {"Authorization": f"Bearer {login_token}"}
    assert client.post("/auth/logout", headers=headers).status_code == 200
    assert client.get("/auth/me", headers=headers).status_code == 401
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_profile_update_password_change_and_account_deletion(tmp_path, monkeypatch):
    _setup_temp_db(tmp_path, monkeypatch)
    client = TestClient(app)

    alice = client.post(
        "/auth/register",
        json={"name": "Alice", "email": "alice@example.com", "password": "OldPassword123"},
    ).json()
    client.post(
        "/auth/register",
        json={"name": "Bob", "email": "bob@example.com", "password": "BobPassword123"},
    )

    alice_headers = {"Authorization": f"Bearer {alice['access_token']}"}

    # Updating to an email already in use returns 409.
    conflict = client.patch(
        "/auth/me",
        json={"name": "Alice Updated", "email": "bob@example.com"},
        headers=alice_headers,
    )
    assert conflict.status_code == 409

    # Valid profile update persists.
    updated = client.patch(
        "/auth/me",
        json={"name": "Alice Smith", "email": "alice.smith@example.com"},
        headers=alice_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Alice Smith"
    assert updated.json()["email"] == "alice.smith@example.com"

    # Password change validates current password and invalidates old token.
    bad_current = client.post(
        "/auth/change-password",
        json={"current_password": "WrongPassword", "new_password": "NewPassword456"},
        headers=alice_headers,
    )
    assert bad_current.status_code == 400

    changed = client.post(
        "/auth/change-password",
        json={"current_password": "OldPassword123", "new_password": "NewPassword456"},
        headers=alice_headers,
    )
    assert changed.status_code == 200
    new_token = changed.json()["access_token"]
    assert client.get("/auth/me", headers=alice_headers).status_code == 401
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {new_token}"}).status_code == 200

    # Account deletion requires correct password and removes user data.
    new_headers = {"Authorization": f"Bearer {new_token}"}
    resume_id = database.save_resume(alice["user"]["id"], "cv.pdf", "Python", ["Python"])
    assert client.request("DELETE", "/auth/me", json={"password": "wrong"}, headers=new_headers).status_code == 400
    deleted = client.request(
        "DELETE", "/auth/me", json={"password": "NewPassword456"}, headers=new_headers
    )
    assert deleted.status_code == 200
    assert client.get("/auth/me", headers=new_headers).status_code == 401
    assert database.get_resume_skills(resume_id) == []


def test_saved_resumes_roadmaps_and_guest_claim(tmp_path, monkeypatch):
    _setup_temp_db(tmp_path, monkeypatch)
    client = TestClient(app)

    guest_id = database.create_user(
        "Guest", "guest-abc@guest.skillbridge.local", hash_password("RandomPass123")
    )
    guest_token = create_access_token(guest_id)
    guest_resume = database.save_resume(guest_id, "guest-cv.pdf", "Python SQL", ["Python", "SQL"])
    guest_roadmap = database.create_roadmap(
        guest_id,
        guest_resume,
        1,
        {"roadmap": [{"skill": "Docker", "tasks": [{"id": "t1", "title": "Learn Docker"}]}]},
    )

    owner = client.post(
        "/auth/register",
        json={"name": "Owner", "email": "owner@example.com", "password": "OwnerPassword123"},
    ).json()
    other = client.post(
        "/auth/register",
        json={"name": "Other", "email": "other@example.com", "password": "OtherPassword123"},
    ).json()

    owner_headers = {"Authorization": f"Bearer {owner['access_token']}"}
    other_headers = {"Authorization": f"Bearer {other['access_token']}"}

    # Cannot claim a non-guest real user's token.
    reject = client.post(
        "/auth/claim-guest",
        json={"guest_token": other["access_token"]},
        headers=owner_headers,
    )
    assert reject.status_code == 400

    # Claim transfers guest resume and roadmap into owner account and deletes guest user.
    claim = client.post(
        "/auth/claim-guest",
        json={"guest_token": guest_token},
        headers=owner_headers,
    )
    assert claim.status_code == 200
    assert claim.json() == {"resumes_moved": 1, "roadmaps_moved": 1}
    assert database.get_user_by_id(guest_id) is None

    resumes = client.get("/resumes", headers=owner_headers)
    assert resumes.status_code == 200
    assert len(resumes.json()) == 1
    assert resumes.json()[0]["skills"] == ["Python", "SQL"]
    assert resumes.json()[0]["skills_count"] == 2

    roadmaps = client.get("/roadmaps", headers=owner_headers)
    assert roadmaps.status_code == 200
    assert len(roadmaps.json()) == 1
    assert roadmaps.json()[0]["id"] == guest_roadmap
    assert roadmaps.json()[0]["job_title"] == "Backend Intern"
    assert roadmaps.json()[0]["progress"]["total_tasks"] == 1

    # Another user cannot read or delete owner's data.
    assert client.get(f"/roadmaps/{guest_roadmap}", headers=other_headers).status_code == 404
    assert client.delete(f"/resumes/{guest_resume}", headers=other_headers).status_code == 404

    # Owner can delete their own resume.
    assert client.delete(f"/resumes/{guest_resume}", headers=owner_headers).status_code == 200
    assert client.get("/resumes", headers=owner_headers).json() == []


def test_legacy_users_table_migration(tmp_path, monkeypatch):
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
        )
    monkeypatch.setattr(database, "DB_PATH", path)
    database.create_table()
    with database.get_connection() as connection:
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(users)")}
    assert "token_version" in columns
