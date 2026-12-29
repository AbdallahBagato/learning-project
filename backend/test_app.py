"""Unit tests for the API.

No real database: get_connection() is replaced with a fake, so these
tests run anywhere (laptop, CI runner) with no Postgres installed.
"""

from unittest.mock import MagicMock, patch

import pytest

import app as app_module


@pytest.fixture(name="client")
def fixture_client():
    """Flask test client - sends fake HTTP requests to the app."""
    app_module.app.config.update(TESTING=True)
    return app_module.app.test_client()


def fake_db(count):
    """Return a fake DB connection whose query result is (count,)."""
    cursor = MagicMock()
    cursor.fetchone.return_value = (count,)
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cursor
    return conn


def test_health_ok(client):
    """Health returns 200 when the DB is reachable."""
    with patch.object(app_module, "get_connection", return_value=fake_db(1)):
        resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_health_db_down(client):
    """Health returns 503 when the DB connection fails."""
    error = app_module.OperationalError("db down")
    with patch.object(app_module, "get_connection", side_effect=error):
        resp = client.get("/api/health")
    assert resp.status_code == 503


def test_post_visit(client):
    """POST /api/visits returns the new count."""
    with patch.object(app_module, "get_connection", return_value=fake_db(42)):
        resp = client.post("/api/visits")
    assert resp.status_code == 200
    assert resp.get_json()["count"] == 42


def test_get_visits(client):
    """GET /api/visits returns the stored count."""
    with patch.object(app_module, "get_connection", return_value=fake_db(7)):
        resp = client.get("/api/visits")
    assert resp.status_code == 200
    assert resp.get_json()["count"] == 7
