import pytest
from fastapi.testclient import TestClient

from main import app
from db import USERS_DB, get_initial_hashed_password
from models import User


@pytest.fixture(autouse=True)
def setup_database_for_tests():
    USERS_DB.clear()
    USERS_DB["admin"] = User(
        username="admin",
        hashed_password=get_initial_hashed_password("admin123").decode('utf-8'),
        roles=["ROLE_ADMIN", "ROLE_USER"]
    )
    USERS_DB["user1"] = User(
        username="user1",
        hashed_password=get_initial_hashed_password("password").decode('utf-8'),
        roles=["ROLE_USER"]
    )


def get_auth_token(client: TestClient, username: str, password: str) -> str:
    response = client.post(
        "/login",
        json={"username": username, "password": password}
    )
    if response.status_code == 200:
        return response.json()["access_token"]
    raise Exception("Failed to get auth token")


def test_login_correct_credentials():
    client = TestClient(app)
    response = client.post(
        "/login",
        json={"username": "admin", "password": "admin123"}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password():
    client = TestClient(app)
    response = client.post(
        "/login",
        json={"username": "admin", "password": "wrong_password"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials"


def test_login_nonexistent_user():
    client = TestClient(app)
    response = client.post(
        "/login",
        json={"username": "nonexistent", "password": "any_password"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials"


def test_user_details_with_valid_token():
    client = TestClient(app)
    token = get_auth_token(client, "admin", "admin123")
    response = client.get(
        "/user_details",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["username"] == "admin"
    assert "ROLE_ADMIN" in response.json()["roles"]


def test_user_details_without_token():
    client = TestClient(app)
    response = client.get("/user_details")
    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_user_details_with_invalid_token():
    client = TestClient(app)
    response = client.get(
        "/user_details",
        headers={"Authorization": "Bearer not.a.real.token"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"


def test_create_user_with_admin_permissions():
    client = TestClient(app)
    admin_token = get_auth_token(client, "admin", "admin123")

    response = client.post(
        "/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"username": "new_user", "password": "pass", "roles": ["ROLE_USER"]}
    )
    assert response.status_code == 200
    assert response.json()["username"] == "new_user"
    assert "new_user" in USERS_DB


def test_create_user_without_admin_permissions():
    client = TestClient(app)
    user_token = get_auth_token(client, "user1", "password")

    response = client.post(
        "/users",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"username": "unauthorized_user", "password": "pass", "roles": ["ROLE_USER"]}
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "Access denied. Requires role: ROLE_ADMIN"
    assert "unauthorized_user" not in USERS_DB