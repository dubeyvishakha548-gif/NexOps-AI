from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
import app.models
from app.models.knowledge_article import KnowledgeArticle
from app.services.knowledge_retrieval import retrieve_relevant_articles


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine)
    session = TestingSession()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def make_incident(**overrides):
    data = {
        "id": 1,
        "title": "API timeout failure",
        "description": "API requests timeout with connection refused",
        "error_message": "Connection timeout",
        "http_status": 500,
        "severity": "high",
        "status": "open",
    }
    data.update(overrides)
    return SimpleNamespace(**data)


def add_article(db, title, symptoms, root_cause, solution, tags=""):
    article = KnowledgeArticle(
        title=title,
        category="Networking",
        symptoms=symptoms,
        root_cause=root_cause,
        solution=solution,
        tags=tags,
    )
    db.add(article)
    db.commit()
    db.refresh(article)
    return article


def test_retrieves_relevant_knowledge_article(db):
    article = add_article(
        db,
        "API Timeout Troubleshooting",
        "API requests timeout repeatedly",
        "Network connection failure",
        "Check network connectivity and server logs",
        "timeout network",
    )

    results = retrieve_relevant_articles(db, make_incident())

    assert len(results) == 1
    assert results[0]["article_id"] == article.id
    assert results[0]["relevance_score"] >= 0.15


def test_irrelevant_article_is_not_retrieved(db):
    add_article(
        db,
        "Frontend CSS Styling",
        "Button alignment and layout problems",
        "Incorrect CSS configuration",
        "Review stylesheet and component layout",
        "css frontend",
    )

    results = retrieve_relevant_articles(db, make_incident())

    assert results == []


def test_retrieval_returns_maximum_three_articles(db):
    for index in range(5):
        add_article(
            db,
            f"API Timeout Guide {index}",
            "API request timeout and network connection failure",
            "Network timeout",
            "Check network connectivity",
            "timeout network connection",
        )

    results = retrieve_relevant_articles(db, make_incident())

    assert len(results) == 3


def test_empty_incident_evidence_returns_no_articles(db):
    incident = make_incident(
        title="",
        description="",
        error_message="",
        http_status=None,
    )

    results = retrieve_relevant_articles(db, incident)

    assert results == []
