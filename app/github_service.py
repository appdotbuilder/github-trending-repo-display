import httpx
import logging
from datetime import datetime, timedelta
from typing import List, Optional
from app.models import GitHubRepositoryCreate, GitHubApiUsage
from app.database import get_session

logger = logging.getLogger(__name__)


class GitHubAPIService:
    """Service for fetching data from GitHub API"""

    BASE_URL = "https://api.github.com"

    def __init__(self, token: Optional[str] = None):
        self.token = token
        self.headers = {"Accept": "application/vnd.github.v3+json", "User-Agent": "GitHub-Trending-App/1.0"}
        if token:
            self.headers["Authorization"] = f"token {token}"

    async def fetch_trending_repositories(
        self, language: Optional[str] = None, since: str = "daily", per_page: int = 100
    ) -> List[GitHubRepositoryCreate]:
        """
        Fetch trending repositories from GitHub

        Args:
            language: Programming language filter (e.g., 'python', 'javascript')
            since: Time period ('daily', 'weekly', 'monthly')
            per_page: Number of repositories to fetch (max 100)

        Returns:
            List of GitHubRepositoryCreate objects
        """
        try:
            # GitHub doesn't have a direct trending API, so we use search with specific criteria
            query_parts = ["stars:>1", "pushed:>2024-01-01"]

            if language:
                query_parts.append(f"language:{language}")

            # Calculate date range based on 'since' parameter
            match since:
                case "daily":
                    date_threshold = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
                    query_parts.append(f"created:>{date_threshold}")
                case "weekly":
                    date_threshold = (datetime.now() - timedelta(weeks=1)).strftime("%Y-%m-%d")
                    query_parts.append(f"created:>{date_threshold}")
                case "monthly":
                    date_threshold = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
                    query_parts.append(f"created:>{date_threshold}")

            query = " ".join(query_parts)

            url = f"{self.BASE_URL}/search/repositories"
            params = {"q": query, "sort": "stars", "order": "desc", "per_page": min(per_page, 100)}

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=self.headers, params=params)
                response.raise_for_status()

                data = response.json()
                repositories = []

                for repo_data in data.get("items", []):
                    repo = GitHubRepositoryCreate(
                        name=repo_data["name"],
                        full_name=repo_data["full_name"],
                        description=repo_data.get("description"),
                        stars_count=repo_data["stargazers_count"],
                        primary_language=repo_data.get("language"),
                        html_url=repo_data["html_url"],
                        owner_login=repo_data["owner"]["login"],
                        owner_avatar_url=repo_data["owner"]["avatar_url"],
                        topics=repo_data.get("topics", []),
                    )
                    repositories.append(repo)

                # Track API usage
                await self._track_api_usage("search/repositories", response.headers)

                return repositories

        except httpx.HTTPError as e:
            logger.error(f"HTTP error fetching trending repositories: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error fetching trending repositories: {e}")
            raise

    async def get_popular_languages(self) -> List[str]:
        """Fetch popular programming languages from GitHub"""
        try:
            # Use a simple query to get repositories with various languages
            url = f"{self.BASE_URL}/search/repositories"
            params = {"q": "stars:>10000", "sort": "stars", "order": "desc", "per_page": 100}

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=self.headers, params=params)
                response.raise_for_status()

                data = response.json()
                languages = set()

                for repo in data.get("items", []):
                    if repo.get("language"):
                        languages.add(repo["language"])

                # Track API usage
                await self._track_api_usage("search/repositories", response.headers)

                return sorted(list(languages))

        except httpx.HTTPError as e:
            logger.error(f"HTTP error fetching popular languages: {e}")
            return ["Python", "JavaScript", "TypeScript", "Java", "Go", "Rust", "C++", "C#"]
        except Exception as e:
            logger.error(f"Unexpected error fetching popular languages: {e}")
            return ["Python", "JavaScript", "TypeScript", "Java", "Go", "Rust", "C++", "C#"]

    async def _track_api_usage(self, endpoint: str, headers) -> None:
        """Track GitHub API usage for rate limiting"""
        try:
            rate_limit_remaining = int(headers.get("x-ratelimit-remaining", 0))
            rate_limit_reset = datetime.fromtimestamp(int(headers.get("x-ratelimit-reset", 0)))

            api_usage = GitHubApiUsage(
                endpoint=endpoint,
                requests_made=1,
                rate_limit_remaining=rate_limit_remaining,
                rate_limit_reset=rate_limit_reset,
            )

            with get_session() as session:
                session.add(api_usage)
                session.commit()

        except Exception as e:
            logger.warning(f"Failed to track API usage: {e}")


# Global service instance
github_service = GitHubAPIService()


async def fetch_and_update_trending_repos(language: Optional[str] = None) -> List[GitHubRepositoryCreate]:
    """Convenience function to fetch trending repositories"""
    return await github_service.fetch_trending_repositories(language=language)


async def get_available_languages() -> List[str]:
    """Convenience function to get available programming languages"""
    return await github_service.get_popular_languages()
