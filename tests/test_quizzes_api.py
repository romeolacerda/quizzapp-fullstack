"""API tests for quiz create/list/detail."""


def _quiz_payload():
    return {
        "title": "AI Basics",
        "description": "Intro concepts",
        "questions": [
            {
                "text": "What does LLM stand for?",
                "explanation": "Large Language Model.",
                "options": [
                    {"text": "Large Language Model", "is_correct": True},
                    {"text": "Linear Logic Machine", "is_correct": False},
                ],
            }
        ],
    }


def test_create_quiz_success(client):
    resp = client.post("/quizzes", json=_quiz_payload())
    assert resp.status_code == 201
    body = resp.json()
    assert body["title"] == "AI Basics"
    assert len(body["questions"]) == 1
    options = body["questions"][0]["options"]
    assert len(options) == 2
    # Correctness and explanation must never be exposed.
    assert all("is_correct" not in o for o in options)
    assert "explanation" not in body["questions"][0]


def test_create_quiz_requires_exactly_one_correct(client):
    payload = _quiz_payload()
    payload["questions"][0]["options"][0]["is_correct"] = False  # now zero correct
    resp = client.post("/quizzes", json=payload)
    assert resp.status_code == 422


def test_get_quiz_not_found(client):
    assert client.get("/quizzes/99999").status_code == 404


def test_list_and_get_quiz(client):
    client.post("/quizzes", json=_quiz_payload())
    listing = client.get("/quizzes")
    assert listing.status_code == 200
    assert len(listing.json()) == 1

    quiz_id = listing.json()[0]["id"]
    detail = client.get(f"/quizzes/{quiz_id}")
    assert detail.status_code == 200
    assert detail.json()["questions"][0]["text"] == "What does LLM stand for?"
