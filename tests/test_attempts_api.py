"""API tests for the full attempt lifecycle, including the notification outbox."""

import pytest
from sqlalchemy import select

from app.models.notification import Notification
from app.models.option import Option
from app.models.question import Question
from app.models.quiz import Quiz
from app.models.user import User


@pytest.fixture
def scenario(db):
    """Seed a user and a 2-question quiz; return ids and the correct/wrong option ids."""
    user = User(email="u@example.com", name="U")
    quiz = Quiz(title="AI", description=None)
    q1 = Question(text="Q1", explanation="e1", position=0)
    q1.options = [
        Option(text="wrong", is_correct=False, position=0),
        Option(text="right", is_correct=True, position=1),
    ]
    q2 = Question(text="Q2", explanation="e2", position=1)
    q2.options = [
        Option(text="right", is_correct=True, position=0),
        Option(text="wrong", is_correct=False, position=1),
    ]
    quiz.questions = [q1, q2]
    db.add(user)
    db.add(quiz)
    db.commit()
    db.refresh(user)
    db.refresh(quiz)
    return {
        "user_id": user.id,
        "quiz_id": quiz.id,
        "questions": [q.id for q in quiz.questions],
        "correct": {q.id: next(o.id for o in q.options if o.is_correct) for q in quiz.questions},
        "wrong": {q.id: next(o.id for o in q.options if not o.is_correct) for q in quiz.questions},
    }


def _start(client, s):
    return client.post(f"/quizzes/{s['quiz_id']}/attempts", json={"user_id": s["user_id"]}).json()[
        "id"
    ]


def test_start_attempt_hides_correctness(client, scenario):
    resp = client.post(
        f"/quizzes/{scenario['quiz_id']}/attempts", json={"user_id": scenario["user_id"]}
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "in_progress"
    assert body["total_questions"] == 2
    assert body["score"] is None
    for q in body["questions"]:
        assert q["selected_option_id"] is None
        assert q["is_correct"] is None
        assert q["correct_option_id"] is None
        assert q["explanation"] is None
        assert all("is_correct" not in o for o in q["options"])


def test_start_attempt_conflict_when_in_progress(client, scenario):
    url = f"/quizzes/{scenario['quiz_id']}/attempts"
    client.post(url, json={"user_id": scenario["user_id"]})
    assert client.post(url, json={"user_id": scenario["user_id"]}).status_code == 409


def test_start_attempt_user_not_found(client, scenario):
    resp = client.post(f"/quizzes/{scenario['quiz_id']}/attempts", json={"user_id": 999999})
    assert resp.status_code == 404


def test_start_attempt_quiz_not_found(client, scenario):
    resp = client.post("/quizzes/999999/attempts", json={"user_id": scenario["user_id"]})
    assert resp.status_code == 404


def test_answer_option_mismatch_422(client, scenario):
    aid = _start(client, scenario)
    q0, q1 = scenario["questions"]
    foreign_option = scenario["correct"][q1]  # belongs to q1, used for q0
    resp = client.post(
        f"/quizzes/{scenario['quiz_id']}/attempts/{aid}/answers",
        json={"question_id": q0, "option_id": foreign_option},
    )
    assert resp.status_code == 422


def test_submit_requires_all_answers_422(client, scenario):
    aid = _start(client, scenario)
    q0 = scenario["questions"][0]
    client.post(
        f"/quizzes/{scenario['quiz_id']}/attempts/{aid}/answers",
        json={"question_id": q0, "option_id": scenario["correct"][q0]},
    )
    resp = client.post(f"/quizzes/{scenario['quiz_id']}/attempts/{aid}/submit")
    assert resp.status_code == 422


def test_full_flow_scores_and_sends_notification(client, scenario, db):
    aid = _start(client, scenario)
    base = f"/quizzes/{scenario['quiz_id']}/attempts/{aid}"
    q0, q1 = scenario["questions"]
    client.post(f"{base}/answers", json={"question_id": q0, "option_id": scenario["correct"][q0]})
    client.post(f"{base}/answers", json={"question_id": q1, "option_id": scenario["wrong"][q1]})

    resp = client.post(f"{base}/submit")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "submitted"
    assert body["score"] == 1
    assert body["score_percentage"] == 50
    assert "practicing" in body["motivation"]

    item0 = next(q for q in body["questions"] if q["question_id"] == q0)
    assert item0["is_correct"] is True
    assert item0["correct_option_id"] == scenario["correct"][q0]
    assert item0["explanation"] == "e1"

    notes = db.execute(select(Notification).where(Notification.attempt_id == aid)).scalars().all()
    assert len(notes) == 1
    assert notes[0].status == "sent"
    assert notes[0].to_email == "u@example.com"


def test_submit_twice_conflict(client, scenario):
    aid = _start(client, scenario)
    for q in scenario["questions"]:
        client.post(
            f"/quizzes/{scenario['quiz_id']}/attempts/{aid}/answers",
            json={"question_id": q, "option_id": scenario["correct"][q]},
        )
    assert client.post(f"/quizzes/{scenario['quiz_id']}/attempts/{aid}/submit").status_code == 200
    assert client.post(f"/quizzes/{scenario['quiz_id']}/attempts/{aid}/submit").status_code == 409


def test_retake_preserves_previous(client, scenario):
    aid = _start(client, scenario)
    for q in scenario["questions"]:
        client.post(
            f"/quizzes/{scenario['quiz_id']}/attempts/{aid}/answers",
            json={"question_id": q, "option_id": scenario["correct"][q]},
        )
    client.post(f"/quizzes/{scenario['quiz_id']}/attempts/{aid}/submit")

    aid2 = _start(client, scenario)
    assert aid2 != aid
    history = client.get("/attempts", params={"user_id": scenario["user_id"]})
    assert history.status_code == 200
    assert len(history.json()) == 2


def test_history_requires_user_id_422(client):
    assert client.get("/attempts").status_code == 422
