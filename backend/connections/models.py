"""Connection model: single source of truth for connected repos."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Provider(str, Enum):
    GITHUB = "github"
    GITLAB = "gitlab"
    BITBUCKET = "bitbucket"
    AZURE_DEVOPS = "azure_devops"


class Connection(BaseModel):
    id: str
    provider: Provider
    repo_url: str
    branch: str = "main"
    token_ref: Optional[str] = None  # env key or secret manager ref; never log actual token
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_sync_at: Optional[datetime] = None
    last_sync_commit: Optional[str] = None

    class Config:
        use_enum_values = True
