from tests.conftest import register_and_login


def test_register_returns_user_without_password(client):
    response = client.post(
        "/auth/register", json={"email": "Ana@Example.com", "password": "secret123"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "ana@example.com"
    assert "password" not in body and "hashed_password" not in body


def test_duplicate_email_is_rejected(client):
    payload = {"email": "ana@example.com", "password": "secret123"}
    client.post("/auth/register", json=payload)
    assert client.post("/auth/register", json=payload).status_code == 409


def test_short_password_is_rejected(client):
    response = client.post("/auth/register", json={"email": "a@b.com", "password": "123"})
    assert response.status_code == 422


def test_login_with_wrong_password_fails(client):
    client.post("/auth/register", json={"email": "ana@example.com", "password": "secret123"})
    response = client.post(
        "/auth/login", data={"username": "ana@example.com", "password": "wrong-pass"}
    )
    assert response.status_code == 401


def test_me_returns_current_user(client):
    headers = register_and_login(client, "ana@example.com")
    response = client.get("/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == "ana@example.com"


def test_protected_route_without_token(client):
    assert client.get("/transactions").status_code == 401


def test_invalid_token_is_rejected(client):
    response = client.get("/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert response.status_code == 401
