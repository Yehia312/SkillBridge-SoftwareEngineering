import sqlite3

from backend import database
from backend.services.job_matching import rank_jobs


def test_job_details_survive_existing_database_upgrade(tmp_path, monkeypatch):
    path = tmp_path / "jobs.db"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE jobs (id INTEGER PRIMARY KEY, title TEXT NOT NULL, company TEXT NOT NULL DEFAULT '', description TEXT NOT NULL DEFAULT '')")
    monkeypatch.setattr(database, "DB_PATH", path)
    database.create_table()
    database.create_table()
    database.seed_jobs([
        {"id": 1, "title": "Developer", "company": "Example", "status": "fulltime",
         "location": "Cairo, Egypt", "work_mode": "hybrid", "experience_needed": "2 years",
         "education_level": "Bachelor's Degree", "link": "https://wuzzuf.net/jobs/p/example",
         "required_skills": ["Python", "SQL"]},
        {"id": 2, "title": "Analyst", "required_skills": ["Python"]},
    ])
    matches = rank_jobs(["Python"], database.list_jobs())
    assert [job["job_id"] for job in matches] == [2, 1]
    assert matches[1]["matching_score"] == 50
    assert matches[1]["location"] == "Cairo, Egypt"
    assert matches[1]["work_mode"] == "hybrid"
    assert matches[1]["status"] == "fulltime"
    assert matches[1]["experience_needed"] == "2 years"
    assert matches[1]["education_level"] == "Bachelor's Degree"
    assert matches[1]["link"] == "https://wuzzuf.net/jobs/p/example"
    assert matches[0]["location"] is None
