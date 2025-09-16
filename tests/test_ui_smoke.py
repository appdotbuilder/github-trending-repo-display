import pytest
import logging

logger = logging.getLogger(__name__)


def test_ui_module_imports():
    """Test that UI modules can be imported without errors"""
    try:
        from app.github_trending import create, format_star_count, get_language_color, GitHubTrendingApp

        # Test that functions work
        assert callable(create)
        assert callable(format_star_count)
        assert callable(get_language_color)

        # Test basic functionality
        assert format_star_count(1000) == "1.0k"
        assert get_language_color("Python") == "#3776ab"

        # Test app class
        app = GitHubTrendingApp()
        assert app is not None
        assert app.sort_field == "stars_count"

    except Exception as e:
        pytest.fail(f"UI module import or basic functionality failed: {e}")


def test_startup_module():
    """Test that startup module can be imported"""
    try:
        from app.startup import startup

        assert callable(startup)

    except Exception as e:
        pytest.fail(f"Startup module import failed: {e}")


def test_service_modules():
    """Test that service modules can be imported"""
    try:
        from app.github_service import github_service, GitHubAPIService
        from app.repository_service import repository_service, RepositoryDataService

        assert github_service is not None
        assert isinstance(github_service, GitHubAPIService)
        assert repository_service is not None
        assert isinstance(repository_service, RepositoryDataService)

    except Exception as e:
        pytest.fail(f"Service module imports failed: {e}")
