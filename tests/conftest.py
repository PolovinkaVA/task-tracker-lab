from types import SimpleNamespace

import pytest

from app import create_app
from app.models import User, db


@pytest.fixture()
def app():
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        }
    )

    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def registered_user(app):
    with app.app_context():
        user = User(username="testuser")
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()
        return SimpleNamespace(id=user.id, username=user.username)


@pytest.fixture()
def logged_in_client(client, registered_user):
    client.post(
        "/login",
        data={"username": "testuser", "password": "password123"},
        follow_redirects=True,
    )
    return client
