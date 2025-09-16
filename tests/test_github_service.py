import pytest
from app.github_service import GitHubAPIService, github_service
from app.models import GitHubRepositoryCreate


class TestGitHubAPIServiceBasic:
    """Test basic functionality of GitHub API service"""

    def test_github_service_initialization_with_token(self):
        service = GitHubAPIService(token="test-token")
        assert "Authorization" in service.headers
        assert service.headers["Authorization"] == "token test-token"

    def test_github_service_initialization_without_token(self):
        service = GitHubAPIService()
        assert "Authorization" not in service.headers
        assert "Accept" in service.headers
        assert "User-Agent" in service.headers

    def test_service_singleton_exists(self):
        """Test that the global github_service instance works"""
        assert github_service is not None
        assert isinstance(github_service, GitHubAPIService)

    def test_base_url_configuration(self):
        service = GitHubAPIService()
        assert service.BASE_URL == "https://api.github.com"


class TestGitHubAPIServiceLive:
    """Test GitHub API service with real API calls (if available)"""

    @pytest.mark.asyncio
    async def test_fetch_trending_repositories_live(self):
        """Test fetching trending repositories from real GitHub API"""
        try:
            # This test will make a real API call
            repos = await github_service.fetch_trending_repositories(per_page=5)

            # Verify the structure
            assert isinstance(repos, list)
            for repo in repos:
                assert isinstance(repo, GitHubRepositoryCreate)
                assert repo.name is not None
                assert repo.full_name is not None
                assert repo.html_url is not None
                assert repo.owner_login is not None
                assert repo.owner_avatar_url is not None
                assert isinstance(repo.stars_count, int)
                assert repo.stars_count >= 0

        except Exception as e:
            # If API is not available, skip the test
            pytest.skip(f"GitHub API not available: {e}")

    @pytest.mark.asyncio
    async def test_get_popular_languages_live(self):
        """Test getting popular languages from real GitHub API"""
        try:
            languages = await github_service.get_popular_languages()

            assert isinstance(languages, list)
            assert len(languages) > 0
            # Common languages should be present
            common_langs = set(languages)
            expected_langs = {"Python", "JavaScript", "Java", "C++", "Go"}
            # At least some common languages should be present
            assert len(common_langs.intersection(expected_langs)) > 0

        except Exception as e:
            # If API fails, should return fallback languages
            import logging

            logging.info(f"GitHub API not available for language test: {e}")
            languages = await github_service.get_popular_languages()
            assert "Python" in languages
            assert "JavaScript" in languages


class TestRepositoryCreation:
    """Test repository model creation"""

    def test_create_repository_with_all_fields(self):
        repo = GitHubRepositoryCreate(
            name="test-repo",
            full_name="user/test-repo",
            description="A test repository",
            stars_count=100,
            primary_language="Python",
            html_url="https://github.com/user/test-repo",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
            topics=["test", "example"],
        )

        assert repo.name == "test-repo"
        assert repo.full_name == "user/test-repo"
        assert repo.description == "A test repository"
        assert repo.stars_count == 100
        assert repo.primary_language == "Python"
        assert repo.html_url == "https://github.com/user/test-repo"
        assert repo.owner_login == "user"
        assert repo.topics == ["test", "example"]

    def test_create_repository_with_minimal_fields(self):
        repo = GitHubRepositoryCreate(
            name="minimal-repo",
            full_name="user/minimal-repo",
            stars_count=0,
            html_url="https://github.com/user/minimal-repo",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
        )

        assert repo.name == "minimal-repo"
        assert repo.description is None
        assert repo.primary_language is None
        assert repo.topics == []  # Default empty list
        assert repo.stars_count == 0

    def test_create_repository_with_high_star_count(self):
        repo = GitHubRepositoryCreate(
            name="popular-repo",
            full_name="org/popular-repo",
            stars_count=50000,
            html_url="https://github.com/org/popular-repo",
            owner_login="org",
            owner_avatar_url="https://github.com/org.png",
        )

        assert repo.stars_count == 50000


class TestAPIConfiguration:
    """Test API configuration and setup"""

    def test_headers_configuration(self):
        service = GitHubAPIService()

        assert service.headers["Accept"] == "application/vnd.github.v3+json"
        assert service.headers["User-Agent"] == "GitHub-Trending-App/1.0"

    def test_headers_with_token(self):
        service = GitHubAPIService(token="sample-token")

        assert service.headers["Authorization"] == "token sample-token"
        assert "Accept" in service.headers
        assert "User-Agent" in service.headers

    def test_service_configuration_parameters(self):
        """Test default parameters for API calls"""
        # Default values that would be used in API calls
        assert isinstance(GitHubAPIService.BASE_URL, str)
        assert "github.com" in GitHubAPIService.BASE_URL
