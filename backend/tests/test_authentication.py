"""Automated authentication tests for TECH-03."""

from datetime import datetime, timedelta, timezone

import jwt


def test_valid_login(client):
    response = client.post(
        "/auth/login",
        json={
            "username": "anna",
            "password": "ExampleTest123",
        },
    )

    assert response.status_code == 200
    assert response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"


def test_invalid_password(client):
    response = client.post(
        "/auth/login",
        json={
            "username": "anna",
            "password": "wrong",
        },
    )

    assert response.status_code == 401


def test_unknown_user(client):
    response = client.post(
        "/auth/login",
        json={
            "username": "unknown",
            "password": "ExampleTest123",
        },
    )

    assert response.status_code == 401


def test_valid_token(client, as_editor):
    response = client.get(
        "/editor/itineraries",
        headers=as_editor,
    )

    assert response.status_code == 200


def test_invalid_token(client):
    response = client.get(
        "/editor/itineraries",
        headers={"Authorization": "Bearer invalid"},
    )

    assert response.status_code == 401


def test_expired_token(client):
    now = datetime.now(timezone.utc)

    token = jwt.encode(
        {
            "sub": "ed-1",
            "iat": now - timedelta(hours=1),
            "exp": now - timedelta(minutes=1),
        },
        client.app.state.secret_key,
        algorithm="HS256",
    )

    response = client.get(
        "/editor/itineraries",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_missing_token(client):
    response = client.get("/editor/itineraries")

    assert response.status_code == 403


def test_old_authentication_rejected(client):
    response = client.get(
        "/editor/itineraries",
        headers={"X-User-Id": "ed-1"},
    )

    assert response.status_code == 403


def test_tourist_cannot_manage_itineraries(client, as_tourist):
    response = client.get(
        "/editor/itineraries",
        headers=as_tourist,
    )

    assert response.status_code == 403


def test_operator_cannot_manage_itineraries(client, as_operator):
    response = client.get(
        "/editor/itineraries",
        headers=as_operator,
    )

    assert response.status_code == 403


def test_public_catalog_without_authentication(client):
    response = client.get("/catalog")

    assert response.status_code == 200
    