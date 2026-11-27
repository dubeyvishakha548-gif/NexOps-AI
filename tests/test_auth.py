def create_test_user(client):
    return client.post(
        "/auth/signup",
        json={
            "full_name": "Test User",
            "email": "test@example.com",
            "password": "TestPass@123",
        },
    )


def test_signup(client):
    response = create_test_user(client)
    assert response.status_code == 201
    assert response.json()["email"] == "test@example.com"


def test_json_login_and_profile(client):
    create_test_user(client)

    response = client.post(
        "/auth/login",
        json={
            "email": "test@example.com",
            "password": "TestPass@123",
        },
    )

    assert response.status_code == 200
    token = response.json()["access_token"]

    profile = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert profile.status_code == 200
    assert profile.json()["email"] == "test@example.com"


def test_oauth2_login(client):
    create_test_user(client)

    response = client.post(
        "/auth/token",
        data={
            "username": "test@example.com",
            "password": "TestPass@123",
        },
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_invalid_password(client):
    create_test_user(client)

    response = client.post(
        "/auth/login",
        json={
            "email": "test@example.com",
            "password": "WrongPass@123",
        },
    )

    assert response.status_code == 401
