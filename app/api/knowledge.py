from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.knowledge_article import KnowledgeArticle
from app.models.user import User
from app.schemas.knowledge import KnowledgeArticleCreate, KnowledgeArticleResponse

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base"])


@router.post("/articles", response_model=KnowledgeArticleResponse, status_code=201)
def create_article(
    article: KnowledgeArticleCreate,
    current_user: User = Depends(require_role("admin", "operator")),
    db: Session = Depends(get_db),
):
    new_article = KnowledgeArticle(**article.model_dump())
    db.add(new_article)
    db.commit()
    db.refresh(new_article)
    return new_article


@router.get("/articles", response_model=list[KnowledgeArticleResponse])
def list_articles(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(KnowledgeArticle).order_by(
        KnowledgeArticle.created_at.desc()
    ).all()


@router.get("/search", response_model=list[KnowledgeArticleResponse])
def search_articles(
    q: str = Query(min_length=2, max_length=300),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    term = f"%{q.strip()}%"
    return db.query(KnowledgeArticle).filter(
        or_(
            KnowledgeArticle.title.ilike(term),
            KnowledgeArticle.category.ilike(term),
            KnowledgeArticle.symptoms.ilike(term),
            KnowledgeArticle.root_cause.ilike(term),
            KnowledgeArticle.solution.ilike(term),
            KnowledgeArticle.tags.ilike(term),
        )
    ).order_by(KnowledgeArticle.created_at.desc()).all()


@router.get("/articles/{article_id}", response_model=KnowledgeArticleResponse)
def get_article(
    article_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    article = db.get(KnowledgeArticle, article_id)
    if article is None:
        raise HTTPException(status_code=404, detail="Knowledge article not found")
    return article
