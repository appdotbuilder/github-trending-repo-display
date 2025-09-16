import pytest
from app.repository_service import RepositoryDataService, repository_service
from app.models import GitHubRepositoryCreate, GitHubRepositoryUpdate, RepositoryFilter, RepositorySortOption
from app.database import reset_db


@pytest.fixture
def new_db():
    reset_db()
    yield
    reset_db()


@pytest.fixture
def sample_repo_data():
    return GitHubRepositoryCreate(
        name="awesome-project",
        full_name="user/awesome-project",
        description="A really awesome project",
        stars_count=1500,
        primary_language="Python",
        html_url="https://github.com/user/awesome-project",
        owner_login="user",
        owner_avatar_url="https://github.com/user.png",
        topics=["python", "web", "api"],
    )


@pytest.fixture
def service():
    return RepositoryDataService()


class TestRepositoryDataService:
    def test_create_repository_success(self, new_db, service, sample_repo_data):
        repo = service.create_repository(sample_repo_data)

        assert repo is not None
        assert repo.name == "awesome-project"
        assert repo.full_name == "user/awesome-project"
        assert repo.description == "A really awesome project"
        assert repo.stars_count == 1500
        assert repo.primary_language == "Python"
        assert repo.html_url == "https://github.com/user/awesome-project"
        assert repo.owner_login == "user"
        assert repo.topics == ["python", "web", "api"]
        assert repo.is_trending
        assert repo.id is not None

    def test_create_repository_with_minimal_data(self, new_db, service):
        minimal_data = GitHubRepositoryCreate(
            name="minimal",
            full_name="test/minimal",
            stars_count=0,
            html_url="https://github.com/test/minimal",
            owner_login="test",
            owner_avatar_url="https://github.com/test.png",
        )

        repo = service.create_repository(minimal_data)

        assert repo is not None
        assert repo.name == "minimal"
        assert repo.description is None
        assert repo.primary_language is None
        assert repo.topics == []

    def test_create_duplicate_repository_updates_existing(self, new_db, service, sample_repo_data):
        # Create initial repository
        repo1 = service.create_repository(sample_repo_data)
        initial_id = repo1.id if repo1 else None

        # Create updated data with same full_name
        updated_data = GitHubRepositoryCreate(
            name="awesome-project-updated",
            full_name="user/awesome-project",  # Same full_name
            description="Updated description",
            stars_count=2000,  # Increased stars
            primary_language="Python",
            html_url="https://github.com/user/awesome-project",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
            topics=["python", "web", "api", "updated"],
        )

        # This should update the existing repository
        repo2 = service.create_repository(updated_data)

        assert repo2 is not None
        assert repo2.id == initial_id  # Same ID
        assert repo2.stars_count == 2000  # Updated value
        assert repo2.description == "Updated description"
        assert "updated" in repo2.topics

    def test_get_repository_by_id_success(self, new_db, service, sample_repo_data):
        created_repo = service.create_repository(sample_repo_data)
        repo_id = created_repo.id if created_repo else None

        if repo_id is not None:
            retrieved_repo = service.get_repository_by_id(repo_id)

            assert retrieved_repo is not None
            assert retrieved_repo.id == repo_id
            assert retrieved_repo.name == "awesome-project"

    def test_get_repository_by_id_not_found(self, new_db, service):
        repo = service.get_repository_by_id(999999)
        assert repo is None

    def test_get_repository_by_full_name_success(self, new_db, service, sample_repo_data):
        service.create_repository(sample_repo_data)

        repo = service.get_repository_by_full_name("user/awesome-project")

        assert repo is not None
        assert repo.full_name == "user/awesome-project"
        assert repo.name == "awesome-project"

    def test_get_repository_by_full_name_not_found(self, new_db, service):
        repo = service.get_repository_by_full_name("nonexistent/repo")
        assert repo is None

    def test_list_repositories_no_filters(self, new_db, service):
        # Create test repositories
        repos_data = [
            GitHubRepositoryCreate(
                name="python-repo",
                full_name="user/python-repo",
                stars_count=1500,
                primary_language="Python",
                html_url="https://github.com/user/python-repo",
                owner_login="user",
                owner_avatar_url="https://github.com/user.png",
            ),
            GitHubRepositoryCreate(
                name="js-repo",
                full_name="user/js-repo",
                stars_count=800,
                primary_language="JavaScript",
                html_url="https://github.com/user/js-repo",
                owner_login="user",
                owner_avatar_url="https://github.com/user.png",
            ),
        ]

        for repo_data in repos_data:
            service.create_repository(repo_data)

        repositories = service.list_repositories()

        assert len(repositories) == 2
        # Should be sorted by stars descending by default
        assert repositories[0].stars_count >= repositories[1].stars_count

    def test_list_repositories_with_language_filter(self, new_db, service):
        # Create repositories with different languages
        python_repo = GitHubRepositoryCreate(
            name="python-repo",
            full_name="user/python-repo",
            primary_language="Python",
            stars_count=1000,
            html_url="https://github.com/user/python-repo",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
        )
        js_repo = GitHubRepositoryCreate(
            name="js-repo",
            full_name="user/js-repo",
            primary_language="JavaScript",
            stars_count=500,
            html_url="https://github.com/user/js-repo",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
        )

        service.create_repository(python_repo)
        service.create_repository(js_repo)

        # Filter by Python
        python_filter = RepositoryFilter(language="Python")
        python_repos = service.list_repositories(filters=python_filter)

        assert len(python_repos) == 1
        assert python_repos[0].primary_language == "Python"
        assert python_repos[0].name == "python-repo"

    def test_list_repositories_with_stars_filter(self, new_db, service):
        high_stars_repo = GitHubRepositoryCreate(
            name="popular-repo",
            full_name="user/popular-repo",
            stars_count=5000,
            html_url="https://github.com/user/popular-repo",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
        )
        low_stars_repo = GitHubRepositoryCreate(
            name="new-repo",
            full_name="user/new-repo",
            stars_count=10,
            html_url="https://github.com/user/new-repo",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
        )

        service.create_repository(high_stars_repo)
        service.create_repository(low_stars_repo)

        # Filter by minimum stars
        stars_filter = RepositoryFilter(min_stars=1000)
        filtered_repos = service.list_repositories(filters=stars_filter)

        assert len(filtered_repos) == 1
        assert filtered_repos[0].stars_count >= 1000

    def test_list_repositories_with_search_term(self, new_db, service):
        searchable_repo = GitHubRepositoryCreate(
            name="web-framework",
            full_name="user/web-framework",
            description="A modern web framework for Python",
            stars_count=1000,
            html_url="https://github.com/user/web-framework",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
        )
        other_repo = GitHubRepositoryCreate(
            name="data-tool",
            full_name="user/data-tool",
            description="Tool for data processing",
            stars_count=500,
            html_url="https://github.com/user/data-tool",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
        )

        service.create_repository(searchable_repo)
        service.create_repository(other_repo)

        # Search by description
        search_filter = RepositoryFilter(search_term="web framework")
        search_results = service.list_repositories(filters=search_filter)

        assert len(search_results) == 1
        assert "web" in search_results[0].description.lower()

    def test_list_repositories_with_sorting(self, new_db, service):
        repo1 = GitHubRepositoryCreate(
            name="zzz-repo",
            full_name="user/zzz-repo",
            stars_count=100,
            html_url="https://github.com/user/zzz-repo",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
        )
        repo2 = GitHubRepositoryCreate(
            name="aaa-repo",
            full_name="user/aaa-repo",
            stars_count=200,
            html_url="https://github.com/user/aaa-repo",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
        )

        service.create_repository(repo1)
        service.create_repository(repo2)

        # Sort by name ascending
        sort_option = RepositorySortOption(field="name", direction="asc")
        sorted_repos = service.list_repositories(sort_option=sort_option)

        assert len(sorted_repos) == 2
        assert sorted_repos[0].name == "aaa-repo"
        assert sorted_repos[1].name == "zzz-repo"

    def test_get_available_languages(self, new_db, service):
        # Create repositories with different languages
        langs = ["Python", "JavaScript", "Go", "Python"]  # Python appears twice

        for i, lang in enumerate(langs):
            repo_data = GitHubRepositoryCreate(
                name=f"repo-{i}",
                full_name=f"user/repo-{i}",
                primary_language=lang,
                stars_count=100,
                html_url=f"https://github.com/user/repo-{i}",
                owner_login="user",
                owner_avatar_url="https://github.com/user.png",
            )
            service.create_repository(repo_data)

        # Create one repo without language
        no_lang_repo = GitHubRepositoryCreate(
            name="no-lang-repo",
            full_name="user/no-lang-repo",
            stars_count=50,
            html_url="https://github.com/user/no-lang-repo",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
        )
        service.create_repository(no_lang_repo)

        available_languages = service.get_available_languages()

        assert "Python" in available_languages
        assert "JavaScript" in available_languages
        assert "Go" in available_languages
        assert len(available_languages) == 3  # Unique languages only

    def test_get_repository_count(self, new_db, service, sample_repo_data):
        service.create_repository(sample_repo_data)

        # Count without filters
        total_count = service.get_repository_count()
        assert total_count == 1

        # Count with language filter
        python_filter = RepositoryFilter(language="Python")
        python_count = service.get_repository_count(filters=python_filter)
        assert python_count == 1

        # Count with non-matching filter
        js_filter = RepositoryFilter(language="JavaScript")
        js_count = service.get_repository_count(filters=js_filter)
        assert js_count == 0

    def test_update_repository_success(self, new_db, service, sample_repo_data):
        created_repo = service.create_repository(sample_repo_data)
        repo_id = created_repo.id if created_repo else None

        if repo_id is not None:
            update_data = GitHubRepositoryUpdate(description="Updated description", stars_count=2500, is_trending=False)

            updated_repo = service.update_repository(repo_id, update_data)

            assert updated_repo is not None
            assert updated_repo.description == "Updated description"
            assert updated_repo.stars_count == 2500
            assert not updated_repo.is_trending
            # Other fields should remain unchanged
            assert updated_repo.name == "awesome-project"

    def test_update_repository_not_found(self, new_db, service):
        update_data = GitHubRepositoryUpdate(stars_count=1000)
        result = service.update_repository(999999, update_data)
        assert result is None

    def test_delete_repository_success(self, new_db, service, sample_repo_data):
        created_repo = service.create_repository(sample_repo_data)
        repo_id = created_repo.id if created_repo else None

        if repo_id is not None:
            # Verify repository exists
            assert service.get_repository_by_id(repo_id) is not None

            # Delete repository
            success = service.delete_repository(repo_id)
            assert success

            # Verify repository is deleted
            assert service.get_repository_by_id(repo_id) is None

    def test_delete_repository_not_found(self, new_db, service):
        success = service.delete_repository(999999)
        assert not success

    def test_mark_non_trending(self, new_db, service):
        # Create multiple repositories
        repo1_data = GitHubRepositoryCreate(
            name="trending-repo",
            full_name="user/trending-repo",
            stars_count=1000,
            html_url="https://github.com/user/trending-repo",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
        )
        repo2_data = GitHubRepositoryCreate(
            name="old-repo",
            full_name="user/old-repo",
            stars_count=500,
            html_url="https://github.com/user/old-repo",
            owner_login="user",
            owner_avatar_url="https://github.com/user.png",
        )

        service.create_repository(repo1_data)
        service.create_repository(repo2_data)

        # Mark only the first repo as still trending
        service.mark_non_trending(["user/trending-repo"])

        # Verify results
        trending_repo = service.get_repository_by_full_name("user/trending-repo")
        old_repo = service.get_repository_by_full_name("user/old-repo")

        assert trending_repo is not None
        assert old_repo is not None
        assert trending_repo.is_trending  # Should still be trending
        assert not old_repo.is_trending  # Should be marked as non-trending

    def test_bulk_create_repositories(self, new_db, service):
        repos_data = [
            GitHubRepositoryCreate(
                name="repo1",
                full_name="user/repo1",
                stars_count=100,
                html_url="https://github.com/user/repo1",
                owner_login="user",
                owner_avatar_url="https://github.com/user.png",
            ),
            GitHubRepositoryCreate(
                name="repo2",
                full_name="user/repo2",
                stars_count=200,
                html_url="https://github.com/user/repo2",
                owner_login="user",
                owner_avatar_url="https://github.com/user.png",
            ),
        ]

        created_repos = service.bulk_create_repositories(repos_data)

        assert len(created_repos) == 2
        assert all(repo.id is not None for repo in created_repos)

    def test_to_response_model(self, new_db, service, sample_repo_data):
        created_repo = service.create_repository(sample_repo_data)

        if created_repo is not None:
            response_model = service.to_response_model(created_repo)

            assert response_model.name == created_repo.name
            assert response_model.full_name == created_repo.full_name
            assert response_model.stars_count == created_repo.stars_count
            assert isinstance(response_model.created_at, str)  # Should be ISO format
            assert isinstance(response_model.updated_at, str)


class TestServiceSingleton:
    def test_repository_service_is_singleton(self):
        """Test that the global repository_service instance works"""
        assert repository_service is not None
        assert isinstance(repository_service, RepositoryDataService)
