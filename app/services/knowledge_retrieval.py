import re

from sqlalchemy.orm import Session

from app.models.knowledge_article import KnowledgeArticle


STOP_WORDS = {
    "the", "and", "for", "with", "from", "this", "that",
    "have", "has", "was", "were", "are", "not", "but",
    "into", "when", "then", "what", "where", "which",
    "api", "issue", "error", "incident", "service",
}


def tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {
        word for word in words
        if len(word) > 2 and word not in STOP_WORDS
    }


def retrieve_relevant_articles(
    db: Session,
    incident,
    limit: int = 3,
) -> list[dict]:
    incident_text = " ".join([
        getattr(incident, "title", "") or "",
        getattr(incident, "description", "") or "",
        getattr(incident, "error_message", "") or "",
        str(getattr(incident, "http_status", "") or ""),
    ])

    incident_terms = tokenize(incident_text)

    if not incident_terms:
        return []

    articles = db.query(KnowledgeArticle).all()
    scored_articles = []

    for article in articles:
        article_text = " ".join([
            article.title or "",
            article.category or "",
            article.symptoms or "",
            article.root_cause or "",
            article.solution or "",
            article.tags or "",
        ])

        article_terms = tokenize(article_text)
        matched_terms = incident_terms.intersection(article_terms)

        if not matched_terms:
            continue

        score = len(matched_terms) / len(incident_terms)

        scored_articles.append({
            "article_id": article.id,
            "title": article.title,
            "category": article.category,
            "root_cause": article.root_cause,
            "solution": article.solution,
            "matched_terms": sorted(matched_terms),
            "relevance_score": round(score, 3),
        })

    scored_articles.sort(
        key=lambda item: item["relevance_score"],
        reverse=True,
    )

    return [
        article for article in scored_articles[:limit]
        if article["relevance_score"] >= 0.15
    ]
