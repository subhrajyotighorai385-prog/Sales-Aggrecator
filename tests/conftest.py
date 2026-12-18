"""Shared pytest fixtures for the HVA suite."""
import pytest

from app import create_app


@pytest.fixture()
def app(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "DATABASE": str(tmp_path / "test.db"),
            "SEED_DEMO_DATA": True,
            "CSRF_ENABLED": True,
        }
    )
    return application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth_client(client):
    """A client logged into the seeded demo workspace."""
    with client.session_transaction() as session:
        session["_csrf_token"] = "test-token"
    response = client.post(
        "/login",
        data={
            "identity": "demo",
            "password": "demo1234",
            "_csrf_token": "test-token",
        },
    )
    assert response.status_code == 302
    return client


def csrf_post(client, url, data=None, follow_redirects=False):
    """POST with a session-bound CSRF token, as a browser form would."""
    with client.session_transaction() as session:
        token = session.get("_csrf_token") or "test-token"
        session["_csrf_token"] = token
    payload = dict(data or {})
    payload["_csrf_token"] = token
    return client.post(url, data=payload, follow_redirects=follow_redirects)
