import json
import pytest
from backend import database as db


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.create_table()


def test_candidate_crud(isolated_db):
    db.insert_candidate(
        "Ahmed", "ahmed@test.com", json.dumps(["Python"])
    )

    candidates = db.get_all_candidates()
    assert len(candidates) == 1

    candidate_id = candidates[0]["id"]

    assert db.update_candidate(
        candidate_id,
        "Ahmed Updated",
        "ahmed@test.com",
        json.dumps(["SQL"])
    )

    assert db.get_all_candidates()[0]["skills"] == ["SQL"]
    assert db.delete_candidate(candidate_id)
    assert db.get_all_candidates() == []


def test_duplicate_candidate_email(isolated_db):
    db.insert_candidate("Ahmed", "a@test.com", "[]")

    with pytest.raises(ValueError):
        db.insert_candidate("Ali", "a@test.com", "[]")


def test_update_duplicate_candidate_email(isolated_db):
    db.insert_candidate("Ahmed", "a@test.com", "[]")
    db.insert_candidate("Ali", "b@test.com", "[]")

    candidate_id = db.get_all_candidates()[1]["id"]

    with pytest.raises(ValueError):
        db.update_candidate(
            candidate_id, "Ali", "a@test.com", "[]"
        )


def test_nonexistent_candidate(isolated_db):
    assert not db.update_candidate(
        999, "Unknown", "unknown@test.com", "[]"
    )
    assert not db.delete_candidate(999)


def test_nonexistent_user(isolated_db):
    assert db.get_user_by_id(999) is None
    assert db.get_user_by_email("missing@test.com") is None
    assert db.get_user_auth_state(999) is None

    assert db.update_user_profile(
        999, "Unknown", "unknown@test.com"
    ) is None

    assert not db.delete_user(999)


def test_update_missing_user_password(isolated_db):
    with pytest.raises(ValueError, match="User not found"):
        db.update_user_password(999, "new_hash")


def test_duplicate_user_profile_email(isolated_db):
    db.create_user("Ahmed", "a@test.com", "hash")
    user_id = db.create_user("Ali", "b@test.com", "hash")

    with pytest.raises(ValueError):
        db.update_user_profile(user_id, "Ali", "a@test.com")


def test_missing_roadmap(isolated_db):
    user_id = db.create_user("Ahmed", "a@test.com", "hash")

    assert db.get_user_roadmap(user_id, 999) is None
    assert db.list_roadmap_tasks(user_id, 999) == []
    assert not db.mark_task_complete(user_id, 999, 999)


def test_transfer_same_user(isolated_db):
    user_id = db.create_user("Ahmed", "a@test.com", "hash")

    assert db.transfer_guest_data(user_id, user_id) == {
        "resumes_moved": 0,
        "roadmaps_moved": 0
    }


def test_invalid_guest_transfer(isolated_db):
    source = db.create_user("Ahmed", "a@test.com", "hash")
    target = db.create_user("Ali", "b@test.com", "hash")

    with pytest.raises(ValueError):
        db.transfer_guest_data(source, target)


def test_successful_guest_transfer(isolated_db):
    guest = db.create_user(
        "Guest", "123@guest.skillbridge.local", "hash"
    )
    target = db.create_user("Ahmed", "a@test.com", "hash")

    resume_id = db.save_resume(
        guest, "cv.pdf", "Python developer", ["Python"]
    )

    roadmap_id = db.create_roadmap(
        guest, resume_id, None,
        {
            "roadmap": [
                {
                    "skill": "Python",
                    "tasks": [
                        {"id": "project1", "title": "Build API"}
                    ]
                }
            ]
        }
    )

    tasks = db.list_roadmap_tasks(guest, roadmap_id)
    assert db.mark_task_complete(
        guest, roadmap_id, tasks[0]["id"]
    )

    result = db.transfer_guest_data(guest, target)

    assert result["resumes_moved"] == 1
    assert result["roadmaps_moved"] == 1
    assert db.get_user_by_id(guest) is None
    assert len(db.list_user_resumes(target)) == 1
    assert len(db.list_user_roadmaps(target)) == 1

    with db.get_connection() as connection:
        progress = connection.execute(
            "SELECT user_id FROM user_progress WHERE task_id=?",
            (tasks[0]["id"],)
        ).fetchone()

    assert progress["user_id"] == target


def test_empty_token_revocation(isolated_db):
    assert not db.is_token_revoked(None)
    assert not db.is_token_revoked("")
    