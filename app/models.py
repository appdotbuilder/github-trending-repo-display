from sqlmodel import SQLModel, Field, Column, JSON
from datetime import datetime
from typing import Optional, List, Dict


# Persistent model for GitHub repositories
class GitHubRepository(SQLModel, table=True):
    __tablename__ = "github_repositories"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=255, index=True)
    full_name: str = Field(max_length=500, unique=True, index=True)  # owner/repo format
    description: Optional[str] = Field(default=None, max_length=1000)
    stars_count: int = Field(default=0, index=True)
    primary_language: Optional[str] = Field(default=None, max_length=100, index=True)
    html_url: str = Field(max_length=500)  # GitHub URL
    owner_login: str = Field(max_length=255)
    owner_avatar_url: str = Field(max_length=500)
    topics: List[str] = Field(default=[], sa_column=Column(JSON))
    is_trending: bool = Field(default=True)
    fetched_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# Non-persistent schemas for API data handling
class GitHubRepositoryCreate(SQLModel, table=False):
    name: str = Field(max_length=255)
    full_name: str = Field(max_length=500)
    description: Optional[str] = Field(default=None, max_length=1000)
    stars_count: int = Field(default=0)
    primary_language: Optional[str] = Field(default=None, max_length=100)
    html_url: str = Field(max_length=500)
    owner_login: str = Field(max_length=255)
    owner_avatar_url: str = Field(max_length=500)
    topics: List[str] = Field(default=[])


class GitHubRepositoryUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)
    stars_count: Optional[int] = Field(default=None)
    primary_language: Optional[str] = Field(default=None, max_length=100)
    owner_avatar_url: Optional[str] = Field(default=None, max_length=500)
    topics: Optional[List[str]] = Field(default=None)
    is_trending: Optional[bool] = Field(default=None)


class RepositoryFilter(SQLModel, table=False):
    language: Optional[str] = Field(default=None, max_length=100)
    min_stars: Optional[int] = Field(default=None, ge=0)
    max_stars: Optional[int] = Field(default=None, ge=0)
    search_term: Optional[str] = Field(default=None, max_length=255)
    is_trending: Optional[bool] = Field(default=None)


class RepositorySortOption(SQLModel, table=False):
    field: str = Field(regex=r"^(stars_count|name|created_at|updated_at|fetched_at)$")
    direction: str = Field(default="desc", regex=r"^(asc|desc)$")


# Schema for repository response with computed fields
class GitHubRepositoryResponse(SQLModel, table=False):
    id: int
    name: str
    full_name: str
    description: Optional[str]
    stars_count: int
    primary_language: Optional[str]
    html_url: str
    owner_login: str
    owner_avatar_url: str
    topics: List[str]
    is_trending: bool
    fetched_at: str  # ISO format datetime string
    created_at: str  # ISO format datetime string
    updated_at: str  # ISO format datetime string


# Configuration model for app settings
class AppConfiguration(SQLModel, table=True):
    __tablename__ = "app_configuration"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    github_api_rate_limit: int = Field(default=5000)
    fetch_interval_minutes: int = Field(default=60)
    max_repositories: int = Field(default=100)
    default_languages: List[str] = Field(
        default=["Python", "JavaScript", "TypeScript", "Go", "Rust"], sa_column=Column(JSON)
    )
    color_palette: Dict[str, str] = Field(
        default={
            "primary": "#0E4D92",
            "background": "#F5F5F5",
            "accent": "#D4AF37",
            "secondary": "#6C7A89",
            "success": "#2E8B57",
            "warning": "#FFD400",
            "white": "#FFFFFF",
            "gold": "#CCB200",
            "dark": "#333333",
        },
        sa_column=Column(JSON),
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# Model for tracking API usage and rate limits
class GitHubApiUsage(SQLModel, table=True):
    __tablename__ = "github_api_usage"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    endpoint: str = Field(max_length=255)
    requests_made: int = Field(default=0)
    rate_limit_remaining: int = Field(default=0)
    rate_limit_reset: datetime
    last_request_at: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
