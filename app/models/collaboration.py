"""
Module F: Collaboration, Documents & Knowledge
Threaded discussions, markup/annotation workflows, knowledge base.
"""
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.database import Base


class CollaborationThread(Base):
    """Project-scoped communication thread with attachments."""
    __tablename__ = "collaboration_threads"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    title = Column(String, nullable=False)
    created_by = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    messages = relationship("ThreadMessage", back_populates="thread", cascade="all,delete-orphan")


class ThreadMessage(Base):
    __tablename__ = "thread_messages"

    id = Column(Integer, primary_key=True, index=True)
    thread_id = Column(Integer, ForeignKey("collaboration_threads.id"))
    author = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    attachment_uri = Column(String, nullable=True)
    is_approval = Column(String, nullable=True)  # None/Approved/Rejected -- approvals/baselines
    created_at = Column(DateTime, default=datetime.utcnow)

    thread = relationship("CollaborationThread", back_populates="messages")


class KnowledgeArticle(Base):
    """Knowledge base: processes, capabilities, test procedures, FAQs, contacts."""
    __tablename__ = "knowledge_articles"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String, nullable=False)  # Process/Capability/TestProcedure/FAQ/Contact
    title = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    tags = Column(String, nullable=True)  # comma-separated for simple search/filter
    updated_at = Column(DateTime, default=datetime.utcnow)
