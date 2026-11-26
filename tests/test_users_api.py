"""API tests for GET /users."""

from app.models.user import User


def test_list_users_empty(client):
    resp = client.get("/users")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_users_returns_rows(client, db):
    db.add(User(email="a@example.com", name="Alice"))
    db.commit()

    resp = client.get("/users")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["email"] == "a@example.com"
    assert data[0]["name"] == "Alice"
    assert "created_at" in data[0]
