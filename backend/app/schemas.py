"""Pydantic schemas for API."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ConnectionCreate(BaseModel):
    provider: str
    repo_url: str
    branch: str = "main"
    token_ref: Optional[str] = None


class ConnectionResponse(BaseModel):
    id: str
    provider: str
    repo_url: str
    branch: str
    token_ref: Optional[str] = None
    created_at: datetime
    last_sync_at: Optional[datetime] = None
    last_sync_commit: Optional[str] = None


class SyncResponse(BaseModel):
    success: bool
    message: str
    commit_sha: Optional[str] = None
