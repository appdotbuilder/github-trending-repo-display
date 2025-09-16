from typing import List, Optional
from datetime import datetime
from sqlmodel import Session, select, desc, asc, func, or_
from app.database import get_session
from app.models import (
    GitHubRepository,
    GitHubRepositoryCreate,
    GitHubRepositoryUpdate,
    GitHubRepositoryResponse,
    RepositoryFilter,
    RepositorySortOption,
)
import logging

logger = logging.getLogger(__name__)


class RepositoryDataService:
    """Service for managing GitHub repository data in the database"""

    def create_repository(self, repo_data: GitHubRepositoryCreate) -> Optional[GitHubRepository]:
        """Create a new repository record"""
        try:
            with get_session() as session:
                # Check if repository already exists
                existing = session.exec(
                    select(GitHubRepository).where(GitHubRepository.full_name == repo_data.full_name)
                ).first()

                if existing is not None:
                    # Update existing repository
                    return self._update_existing_repository(session, existing, repo_data)

                # Create new repository
                repo = GitHubRepository(
                    name=repo_data.name,
                    full_name=repo_data.full_name,
                    description=repo_data.description,
                    stars_count=repo_data.stars_count,
                    primary_language=repo_data.primary_language,
                    html_url=repo_data.html_url,
                    owner_login=repo_data.owner_login,
                    owner_avatar_url=repo_data.owner_avatar_url,
                    topics=repo_data.topics,
                    is_trending=True,
                    fetched_at=datetime.utcnow(),
                )

                session.add(repo)
                session.commit()
                session.refresh(repo)
                return repo

        except Exception as e:
            logger.error(f"Error creating repository {repo_data.full_name}: {e}")
            return None

    def _update_existing_repository(
        self, session: Session, existing: GitHubRepository, new_data: GitHubRepositoryCreate
    ) -> GitHubRepository:
        """Update an existing repository with new data"""
        existing.description = new_data.description
        existing.stars_count = new_data.stars_count
        existing.primary_language = new_data.primary_language
        existing.owner_avatar_url = new_data.owner_avatar_url
        existing.topics = new_data.topics
        existing.is_trending = True
        existing.fetched_at = datetime.utcnow()
        existing.updated_at = datetime.utcnow()

        session.add(existing)
        session.commit()
        session.refresh(existing)
        return existing

    def bulk_create_repositories(self, repos_data: List[GitHubRepositoryCreate]) -> List[GitHubRepository]:
        """Create multiple repositories efficiently"""
        created_repos = []

        for repo_data in repos_data:
            repo = self.create_repository(repo_data)
            if repo is not None:
                created_repos.append(repo)

        return created_repos

    def get_repository_by_id(self, repo_id: int) -> Optional[GitHubRepository]:
        """Get a repository by its ID"""
        try:
            with get_session() as session:
                return session.get(GitHubRepository, repo_id)
        except Exception as e:
            logger.error(f"Error getting repository by ID {repo_id}: {e}")
            return None

    def get_repository_by_full_name(self, full_name: str) -> Optional[GitHubRepository]:
        """Get a repository by its full name (owner/repo)"""
        try:
            with get_session() as session:
                return session.exec(select(GitHubRepository).where(GitHubRepository.full_name == full_name)).first()
        except Exception as e:
            logger.error(f"Error getting repository by full name {full_name}: {e}")
            return None

    def list_repositories(
        self,
        filters: Optional[RepositoryFilter] = None,
        sort_option: Optional[RepositorySortOption] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[GitHubRepository]:
        """List repositories with optional filtering and sorting"""
        try:
            with get_session() as session:
                query = select(GitHubRepository)

                # Apply filters
                if filters is not None:
                    if filters.language is not None:
                        query = query.where(GitHubRepository.primary_language == filters.language)

                    if filters.min_stars is not None:
                        query = query.where(GitHubRepository.stars_count >= filters.min_stars)

                    if filters.max_stars is not None:
                        query = query.where(GitHubRepository.stars_count <= filters.max_stars)

                    if filters.search_term is not None:
                        search_term = filters.search_term.lower()
                        query = query.where(
                            or_(
                                func.lower(GitHubRepository.name).contains(search_term),
                                func.lower(GitHubRepository.description).contains(search_term),
                                func.lower(GitHubRepository.full_name).contains(search_term),
                            )
                        )

                    if filters.is_trending is not None:
                        query = query.where(GitHubRepository.is_trending == filters.is_trending)

                # Apply sorting
                if sort_option is not None:
                    sort_column = getattr(GitHubRepository, sort_option.field)
                    if sort_option.direction == "desc":
                        query = query.order_by(desc(sort_column))
                    else:
                        query = query.order_by(asc(sort_column))
                else:
                    # Default sort by stars descending
                    query = query.order_by(desc(GitHubRepository.stars_count))

                # Apply pagination
                query = query.offset(offset).limit(limit)

                return list(session.exec(query).all())

        except Exception as e:
            logger.error(f"Error listing repositories: {e}")
            return []

    def get_available_languages(self) -> List[str]:
        """Get list of available programming languages from the database"""
        try:
            with get_session() as session:
                all_repos = session.exec(select(GitHubRepository)).all()
                languages = list(
                    set([repo.primary_language for repo in all_repos if repo.primary_language is not None])
                )

                return sorted([lang for lang in languages if lang is not None])

        except Exception as e:
            logger.error(f"Error getting available languages: {e}")
            return []

    def get_repository_count(self, filters: Optional[RepositoryFilter] = None) -> int:
        """Get the total count of repositories matching the filters"""
        try:
            with get_session() as session:
                query = select(func.count())

                # Apply same filters as list_repositories
                if filters is not None:
                    if filters.language is not None:
                        query = query.where(GitHubRepository.primary_language == filters.language)

                    if filters.min_stars is not None:
                        query = query.where(GitHubRepository.stars_count >= filters.min_stars)

                    if filters.max_stars is not None:
                        query = query.where(GitHubRepository.stars_count <= filters.max_stars)

                    if filters.search_term is not None:
                        search_term = filters.search_term.lower()
                        query = query.where(
                            or_(
                                func.lower(GitHubRepository.name).contains(search_term),
                                func.lower(GitHubRepository.description).contains(search_term),
                                func.lower(GitHubRepository.full_name).contains(search_term),
                            )
                        )

                    if filters.is_trending is not None:
                        query = query.where(GitHubRepository.is_trending == filters.is_trending)

                result = session.exec(query).one()
                return result

        except Exception as e:
            logger.error(f"Error getting repository count: {e}")
            return 0

    def update_repository(self, repo_id: int, update_data: GitHubRepositoryUpdate) -> Optional[GitHubRepository]:
        """Update a repository"""
        try:
            with get_session() as session:
                repo = session.get(GitHubRepository, repo_id)
                if repo is None:
                    return None

                # Update fields if provided
                if update_data.name is not None:
                    repo.name = update_data.name
                if update_data.description is not None:
                    repo.description = update_data.description
                if update_data.stars_count is not None:
                    repo.stars_count = update_data.stars_count
                if update_data.primary_language is not None:
                    repo.primary_language = update_data.primary_language
                if update_data.owner_avatar_url is not None:
                    repo.owner_avatar_url = update_data.owner_avatar_url
                if update_data.topics is not None:
                    repo.topics = update_data.topics
                if update_data.is_trending is not None:
                    repo.is_trending = update_data.is_trending

                repo.updated_at = datetime.utcnow()

                session.add(repo)
                session.commit()
                session.refresh(repo)
                return repo

        except Exception as e:
            logger.error(f"Error updating repository {repo_id}: {e}")
            return None

    def delete_repository(self, repo_id: int) -> bool:
        """Delete a repository"""
        try:
            with get_session() as session:
                repo = session.get(GitHubRepository, repo_id)
                if repo is None:
                    return False

                session.delete(repo)
                session.commit()
                return True

        except Exception as e:
            logger.error(f"Error deleting repository {repo_id}: {e}")
            return False

    def mark_non_trending(self, exclude_full_names: List[str]) -> None:
        """Mark repositories as non-trending except for the specified ones"""
        try:
            with get_session() as session:
                query = select(GitHubRepository)
                if exclude_full_names:
                    # Get all repos and filter in Python instead of SQL
                    all_repos = session.exec(query).all()
                    repos_to_update = [repo for repo in all_repos if repo.full_name not in exclude_full_names]
                else:
                    repos_to_update = session.exec(query).all()

                for repo in repos_to_update:
                    repo.is_trending = False
                    repo.updated_at = datetime.utcnow()
                    session.add(repo)

                session.commit()

        except Exception as e:
            logger.error(f"Error marking repositories as non-trending: {e}")

    def to_response_model(self, repo: GitHubRepository) -> GitHubRepositoryResponse:
        """Convert a repository to response model"""
        return GitHubRepositoryResponse(
            id=repo.id if repo.id is not None else 0,
            name=repo.name,
            full_name=repo.full_name,
            description=repo.description,
            stars_count=repo.stars_count,
            primary_language=repo.primary_language,
            html_url=repo.html_url,
            owner_login=repo.owner_login,
            owner_avatar_url=repo.owner_avatar_url,
            topics=repo.topics,
            is_trending=repo.is_trending,
            fetched_at=repo.fetched_at.isoformat(),
            created_at=repo.created_at.isoformat(),
            updated_at=repo.updated_at.isoformat(),
        )


# Global service instance
repository_service = RepositoryDataService()
