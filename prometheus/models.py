from __future__ import annotations

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class SeriesCreate(BaseModel):
    name: str
    description: Optional[str] = ""


class Series(BaseModel):
    series_id: str
    name: str
    description: Optional[str] = ""
    created_at: str


class SessionCreate(BaseModel):
    title: Optional[str] = None


class Session(BaseModel):
    session_id: str
    series_id: str
    title: str
    created_at: str


class Message(BaseModel):
    role: str
    content: str
    timestamp: str


class Conversation(BaseModel):
    series: Series
    session: Session
    messages: List[Message]
    todos: List[dict]


class UserMessage(BaseModel):
    content: str = Field(..., description="User prompt for the agent")


class AgentResponse(BaseModel):
    assistant: str
    todos: List[dict]
    session: Session


class ArtifactsPayload(BaseModel):
    artifacts: Dict[str, Any] = Field(default_factory=dict)


class SearchResultMeta(BaseModel):
    filename: str
    modified_at: float
    size: int


class SearchResultList(BaseModel):
    results: List[SearchResultMeta]


class SearchResultPayload(BaseModel):
    filename: str
    content: Dict[str, Any]
