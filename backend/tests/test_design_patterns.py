from fastapi.testclient import TestClient
from backend.main import app
from backend import database

from backend.services.design_patterns import (
    CoverageStrategy,
    FewestGapsStrategy,
    RecommendationContext,
    TaskSubject,
    ProgressObserver,
    ActivityObserver
)


JOBS = [
    {
        "id": 1,
        "title": "Backend Intern",
        "required_skills": [
            "Python", "SQL", "Git", "Docker", "React"
        ]
    },
    {
        "id": 2,
        "title": "Frontend Intern",
        "required_skills": ["JavaScript"]
    }
]


def test_strategy_switching():
    skills = ["Python", "SQL", "Git"]

    context = RecommendationContext(CoverageStrategy())
    assert context.recommend(skills, JOBS)[0]["job_id"] == 1

    context.set_strategy(FewestGapsStrategy())
    assert context.recommend(skills, JOBS)[0]["job_id"] == 2


def test_observer_notification(caplog):
    caplog.set_level("INFO")

    subject = TaskSubject()
    progress = ProgressObserver()

    subject.attach(progress)
    subject.attach(ActivityObserver())

    tasks = [
        {"id": 1, "completed": True},
        {"id": 2, "completed": False}
    ]

    subject.complete_task(1, tasks)

    assert progress.summary["progress_percentage"] == 50
    assert "Task completion processed" in caplog.text

    subject.detach(progress)
    tasks[1]["completed"] = True
    subject.complete_task(2, tasks)

    assert progress.summary["progress_percentage"] == 50


def test_strategy_api(monkeypatch):
    monkeypatch.setattr(database, "list_jobs", lambda: JOBS)

    client = TestClient(app)

    response = client.post("/recommendations", json={
        "skills": ["Python", "SQL", "Git"],
        "strategy": "fewest_gaps"
    })

    assert response.status_code == 200
    assert response.json()["recommendations"][0]["job_id"] == 2
