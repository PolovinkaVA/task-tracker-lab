from app.models import User, db


def test_register_user(client, app):
    response = client.post(
        "/register",
        data={
            "username": "alice",
            "password": "password123",
            "confirm_password": "password123",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Registration completed" in response.data

    with app.app_context():
        assert User.query.filter_by(username="alice").first() is not None


def test_register_rejects_duplicate_username(client, registered_user):
    response = client.post(
        "/register",
        data={
            "username": "testuser",
            "password": "password123",
            "confirm_password": "password123",
        },
        follow_redirects=True,
    )

    assert b"already exists" in response.data


def test_login_success(client, registered_user):
    response = client.post(
        "/login",
        data={"username": "testuser", "password": "password123"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"successfully logged in" in response.data
    assert b"Your tasks" in response.data


def test_login_rejects_invalid_password(client, registered_user):
    response = client.post(
        "/login",
        data={"username": "testuser", "password": "wrong-password"},
        follow_redirects=True,
    )

    assert b"Invalid username or password" in response.data


def test_task_page_requires_authentication(client):
    response = client.get("/tasks", follow_redirects=True)
    assert response.status_code == 200
    assert b"Please log in first" in response.data


def test_logout(client, registered_user):
    login_response = client.post(
        "/login",
        data={"username": "testuser", "password": "password123"},
        follow_redirects=True,
    )
    assert b"successfully logged in" in login_response.data

    logout_response = client.get("/logout", follow_redirects=True)
    assert b"logged out" in logout_response.data
