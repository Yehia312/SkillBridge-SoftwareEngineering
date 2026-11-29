from fastapi.testclient import TestClient
from backend.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_recommendations_endpoint():
    payload = {
        "skills": ["python", "sql"],
        "min_score": 0.0,
        "top_n": 3,
    }
    response = client.post("/recommendations", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "recommendations" in data


def test_roadmap_and_progress_flow():
    roadmap_response = client.post(
        "/roadmap",
        json={"missing_skills": ["docker", "fastapi"]},
    )
    assert roadmap_response.status_code == 200
    roadmap_data = roadmap_response.json()
    assert roadmap_data is not None

    tasks = [
        {"id": 1, "title": "Learn Docker basics", "completed": False},
        {"id": 2, "title": "Build FastAPI service", "completed": False},
    ]

    complete_response = client.post(
        "/progress/complete",
        json={"tasks": tasks, "task_id": 1},
    )
    assert complete_response.status_code == 200
    complete_data = complete_response.json()
    assert "progress" in complete_data
    assert "tasks" in complete_data

    progress_response = client.post(
        "/progress",
        json={"tasks": complete_data["tasks"], "completed_skills": ["python"]},
    )
    assert progress_response.status_code == 200
    assert progress_response.json() is not None