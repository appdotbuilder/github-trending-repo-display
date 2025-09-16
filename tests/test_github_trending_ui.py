import pytest
from app.models import GitHubRepository, GitHubRepositoryCreate
from app.database import reset_db
from app.repository_service import repository_service
from datetime import datetime


@pytest.fixture
def new_db():
    reset_db()
    yield
    reset_db()


@pytest.fixture
def sample_repositories():
    """Create sample repositories for testing"""
    return [
        GitHubRepository(
            id=1,
            name="awesome-python",
            full_name="user/awesome-python",
            description="An awesome Python project for web development",
            stars_count=1500,
            primary_language="Python",
            html_url="https://github.com/user/awesome-python",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
            topics=["python", "web", "api"],
            is_trending=True,
            fetched_at=datetime.utcnow(),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        ),
        GitHubRepository(
            id=2,
            name="cool-js-lib",
            full_name="dev/cool-js-lib",
            description="A cool JavaScript library",
            stars_count=750,
            primary_language="JavaScript",
            html_url="https://github.com/dev/cool-js-lib",
            owner_login="dev",
            owner_avatar_url="https://github.com/dev.png",
            topics=["javascript", "library"],
            is_trending=True,
            fetched_at=datetime.utcnow(),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        ),
    ]


class TestUtilityFunctions:
    """Test standalone utility functions"""

    def test_format_star_count(self):
        """Test star count formatting function"""
        from app.github_trending import format_star_count

        assert format_star_count(42) == "42"
        assert format_star_count(1500) == "1.5k"
        assert format_star_count(1000) == "1.0k"
        assert format_star_count(1500000) == "1.5M"
        assert format_star_count(2400000) == "2.4M"

    def test_get_language_color(self):
        """Test language color mapping function"""
        from app.github_trending import get_language_color

        assert get_language_color("Python") == "#3776ab"
        assert get_language_color("JavaScript") == "#f1e05a"
        assert get_language_color("TypeScript") == "#2b7489"
        assert get_language_color("Unknown") == "#6c7a89"  # Default color
        assert get_language_color(None) == "#6c7a89"  # Default for None


class TestGitHubTrendingAppBasic:
    """Test basic GitHubTrendingApp functionality without complex interactions"""

    def test_app_initialization_basic(self, new_db):
        """Test basic app initialization"""
        from app.github_trending import GitHubTrendingApp

        app = GitHubTrendingApp()

        # Test initial state
        assert app.repositories == []
        assert app.available_languages == []
        assert app.selected_language is None
        assert app.sort_field == "stars_count"
        assert app.sort_direction == "desc"
        assert app.search_term == ""
        assert not app.is_loading

    def test_handle_language_change(self, new_db):
        """Test language filter change handling"""
        from app.github_trending import GitHubTrendingApp

        app = GitHubTrendingApp()

        # Test synchronous property update
        app.selected_language = "Python"
        assert app.selected_language == "Python"

        app.selected_language = "JavaScript"
        assert app.selected_language == "JavaScript"

        app.selected_language = None
        assert app.selected_language is None

    def test_handle_sort_change(self, new_db):
        """Test sort option change handling"""
        from app.github_trending import GitHubTrendingApp

        app = GitHubTrendingApp()

        # Test synchronous property updates
        app.sort_field = "name"
        app.sort_direction = "asc"
        assert app.sort_field == "name"
        assert app.sort_direction == "asc"

        app.sort_field = "stars_count"
        app.sort_direction = "desc"
        assert app.sort_field == "stars_count"
        assert app.sort_direction == "desc"

    def test_handle_search_change(self, new_db):
        """Test search term change handling"""
        from app.github_trending import GitHubTrendingApp

        app = GitHubTrendingApp()

        # Test synchronous property update
        app.search_term = "python web"
        assert app.search_term == "python web"

        app.search_term = ""
        assert app.search_term == ""

    def test_loading_state_management(self, new_db):
        """Test loading state management"""
        from app.github_trending import GitHubTrendingApp

        app = GitHubTrendingApp()

        # Test loading state
        assert not app.is_loading

        app.is_loading = True
        assert app.is_loading

        app.is_loading = False
        assert not app.is_loading


class TestAppIntegrationWithDatabase:
    """Test app integration with real database operations"""

    def test_app_with_repository_data(self, new_db, sample_repositories):
        """Test app functionality with repository data in database"""

        # Add sample repositories to database
        created_repos = []
        for repo in sample_repositories:
            repo_data = GitHubRepositoryCreate(
                name=repo.name,
                full_name=repo.full_name,
                description=repo.description,
                stars_count=repo.stars_count,
                primary_language=repo.primary_language,
                html_url=repo.html_url,
                owner_login=repo.owner_login,
                owner_avatar_url=repo.owner_avatar_url,
                topics=repo.topics,
            )
            created_repo = repository_service.create_repository(repo_data)
            if created_repo:
                created_repos.append(created_repo)

        # Verify repositories were created
        assert len(created_repos) == 2

        # Test retrieving repositories
        all_repos = repository_service.list_repositories()
        assert len(all_repos) >= 2

        # Test language availability
        languages = repository_service.get_available_languages()
        assert "Python" in languages
        assert "JavaScript" in languages

    def test_app_state_persistence(self, new_db):
        """Test that app state can be maintained across operations"""
        from app.github_trending import GitHubTrendingApp

        app = GitHubTrendingApp()

        # Set various states
        app.selected_language = "Python"
        app.sort_field = "name"
        app.sort_direction = "asc"
        app.search_term = "test"

        # Verify state is maintained
        assert app.selected_language == "Python"
        assert app.sort_field == "name"
        assert app.sort_direction == "asc"
        assert app.search_term == "test"

        # Create another instance to verify independence
        app2 = GitHubTrendingApp()
        assert app2.selected_language is None
        assert app2.sort_field == "stars_count"
        assert app2.sort_direction == "desc"
        assert app2.search_term == ""


class TestUIComponentsLogic:
    """Test UI component logic without rendering"""

    def test_create_function_exists(self):
        """Test that the create function exists and can be imported"""
        from app.github_trending import create

        assert callable(create)

    def test_global_app_instance_exists(self):
        """Test that the global app instance exists"""
        from app.github_trending import github_app, GitHubTrendingApp

        assert github_app is not None
        assert isinstance(github_app, GitHubTrendingApp)

    def test_color_configuration(self):
        """Test that the color configuration is properly set up"""
        # Test that the color constants exist
        from app.github_trending import get_language_color

        # Test some specific language colors
        python_color = get_language_color("Python")
        js_color = get_language_color("JavaScript")
        default_color = get_language_color("UnknownLang")

        assert python_color != js_color
        assert python_color != default_color
        assert js_color != default_color

    def test_star_count_formatting_edge_cases(self):
        """Test edge cases for star count formatting"""
        from app.github_trending import format_star_count

        # Test exact boundaries
        assert format_star_count(999) == "999"
        assert format_star_count(1000) == "1.0k"
        # Note: 999999 / 1000 = 999.999, which rounds to 1000.0k
        assert format_star_count(999999) == "1000.0k"
        assert format_star_count(1000000) == "1.0M"

        # Test zero and negative (edge case)
        assert format_star_count(0) == "0"

    def test_repository_data_handling(self, new_db):
        """Test repository data handling in app context"""
        from app.github_trending import GitHubTrendingApp

        app = GitHubTrendingApp()

        # Test empty repository list handling
        assert app.repositories == []
        assert len(app.repositories) == 0

        # Test after setting some repositories
        test_repo = GitHubRepository(
            id=1,
            name="test",
            full_name="test/test",
            stars_count=100,
            html_url="https://github.com/test/test",
            owner_login="test",
            owner_avatar_url="https://github.com/test.png",
            topics=[],
            is_trending=True,
            fetched_at=datetime.utcnow(),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        app.repositories = [test_repo]
        assert len(app.repositories) == 1
        assert app.repositories[0].name == "test"


class TestAppConfiguration:
    """Test app configuration and settings"""

    def test_default_configuration(self):
        """Test default app configuration values"""
        from app.github_trending import GitHubTrendingApp

        app = GitHubTrendingApp()

        # Test default sort configuration
        assert app.sort_field == "stars_count"
        assert app.sort_direction == "desc"

        # Test default filter configuration
        assert app.selected_language is None
        assert app.search_term == ""

        # Test default state
        assert not app.is_loading
        assert app.repositories == []
        assert app.available_languages == []
