def create_operator_token(client):
    client.post(
        "/auth/signup",
        json={
            "full_name": "Knowledge Tester",
            "email": "knowledge@example.com",
            "password": "TestPass@123",
        },
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "knowledge@example.com",
            "password": "TestPass@123",
        },
    )
    return response.json()["access_token"]


def test_create_knowledge_article(client):
    token = create_operator_token(client)

    response = client.post(
        "/knowledge/articles",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "API Timeout Troubleshooting",
            "category": "Networking",
            "symptoms": "API requests repeatedly time out",
            "root_cause": "Network connectivity issue",
            "solution": "Check network connectivity and server logs",
            "tags": "timeout,network,api",
        },
    )

    assert response.status_code == 201
    assert response.json()["title"] == "API Timeout Troubleshooting"
    assert response.json()["id"] > 0


def test_list_knowledge_articles(client):
    token = create_operator_token(client)

    client.post(
        "/knowledge/articles",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Database Connection Issue",
            "category": "Database",
            "symptoms": "Database connection fails",
            "root_cause": "Incorrect database configuration",
            "solution": "Verify database credentials and connection settings",
        },
    )

    response = client.get(
        "/knowledge/articles",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_search_knowledge_articles(client):
    token = create_operator_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/knowledge/articles",
        headers=headers,
        json={
            "title": "API Timeout Troubleshooting",
            "category": "Networking",
            "symptoms": "API requests repeatedly time out",
            "root_cause": "Network connectivity issue",
            "solution": "Check network connectivity and server logs",
            "tags": "timeout,network",
        },
    )

    response = client.get(
        "/knowledge/search?q=timeout",
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "API Timeout Troubleshooting"


def test_knowledge_article_not_found(client):
    token = create_operator_token(client)

    response = client.get(
        "/knowledge/articles/999",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404


def test_knowledge_requires_authentication(client):
    response = client.get("/knowledge/articles")

    assert response.status_code == 401
