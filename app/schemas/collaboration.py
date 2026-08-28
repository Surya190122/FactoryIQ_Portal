from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ThreadCreate(BaseModel):
    project_id: Optional[int] = None
    title: str
    created_by: str


class ThreadOut(ORMBase):
    id: int
    project_id: Optional[int] = None
    title: str
    created_by: str
    created_at: datetime


class MessageCreate(BaseModel):
    thread_id: int
    author: str
    body: str
    attachment_uri: Optional[str] = None
    is_approval: Optional[str] = None


class MessageOut(ORMBase):
    id: int
    thread_id: int
    author: str
    body: str
    attachment_uri: Optional[str] = None
    is_approval: Optional[str] = None
    created_at: datetime


class KnowledgeArticleCreate(BaseModel):
    category: str
    title: str
    body: str
    tags: Optional[str] = None


class KnowledgeArticleOut(ORMBase):
    id: int
    category: str
    title: str
    body: str
    tags: Optional[str] = None
    updated_at: datetime
