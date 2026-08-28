"""
Module F -- Collaboration, Documents & Knowledge

Covers: project-scoped discussion threads with attachments and
approval/baseline markers, and a searchable knowledge base
(processes, capabilities, test procedures, FAQs, contacts).
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user, User
from app.models import collaboration as m
from app.schemas import collaboration as s

router = APIRouter(prefix="/api/collaboration", tags=["F. Collaboration, Documents & Knowledge"])


@router.post("/threads", response_model=s.ThreadOut)
def create_thread(payload: s.ThreadCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    obj = m.CollaborationThread(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/threads", response_model=List[s.ThreadOut])
def list_threads(project_id: Optional[int] = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(m.CollaborationThread)
    if project_id:
        q = q.filter(m.CollaborationThread.project_id == project_id)
    return q.all()


@router.post("/threads/{thread_id}/messages", response_model=s.MessageOut)
def post_message(
    thread_id: int,
    payload: s.MessageCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not db.get(m.CollaborationThread, thread_id):
        raise HTTPException(404, "Thread not found")
    data = payload.model_dump()
    data["thread_id"] = thread_id
    obj = m.ThreadMessage(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/threads/{thread_id}/messages", response_model=List[s.MessageOut])
def list_messages(thread_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(m.ThreadMessage).filter(m.ThreadMessage.thread_id == thread_id).order_by(m.ThreadMessage.created_at).all()


@router.post("/knowledge", response_model=s.KnowledgeArticleOut)
def create_knowledge_article(
    payload: s.KnowledgeArticleCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    obj = m.KnowledgeArticle(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/knowledge", response_model=List[s.KnowledgeArticleOut])
def search_knowledge(
    q: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Simple keyword search across title/body/tags -- global search requirement (#7)."""
    query = db.query(m.KnowledgeArticle)
    if category:
        query = query.filter(m.KnowledgeArticle.category == category)
    results = query.all()
    if q:
        needle = q.lower()
        results = [
            r for r in results
            if needle in r.title.lower() or needle in r.body.lower() or (r.tags and needle in r.tags.lower())
        ]
    return results
