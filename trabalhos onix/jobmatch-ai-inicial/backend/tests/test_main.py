from fastapi.testclient import TestClient
import pytest

from app.main import app


client = TestClient(app)


def test_health_returns_ok() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("payload", "expected_score"),
    [
        (
            {
                "skills": 100,
                "experience": 100,
                "education": 100,
                "location": 100,
                "others": 100,
            },
            100,
        ),
        (
            {
                "skills": 0,
                "experience": 0,
                "education": 0,
                "location": 0,
                "others": 0,
            },
            0,
        ),
        (
            {
                "skills": 80,
                "experience": 60,
                "education": 50,
                "location": 100,
                "others": 30,
            },
            69,
        ),
    ],
)
def test_score_returns_weighted_result(
    payload: dict[str, int], expected_score: float
) -> None:
    response = client.post("/matches/score", json=payload)

    assert response.status_code == 200
    assert response.json() == {"score": expected_score}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("skills", -0.1),
        ("experience", 100.1),
        ("education", -1),
        ("location", 101),
        ("others", -5),
    ],
)
def test_score_rejects_values_outside_range(field: str, value: float) -> None:
    payload = {
        "skills": 50,
        "experience": 50,
        "education": 50,
        "location": 50,
        "others": 50,
    }
    payload[field] = value

    response = client.post("/matches/score", json=payload)

    assert response.status_code == 422


def test_score_rejects_missing_criterion() -> None:
    response = client.post(
        "/matches/score",
        json={
            "skills": 50,
            "experience": 50,
            "education": 50,
            "location": 50,
        },
    )

    assert response.status_code == 422
