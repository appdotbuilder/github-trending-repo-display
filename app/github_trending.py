from nicegui import ui
from typing import List, Optional
import logging
from app.github_service import fetch_and_update_trending_repos, get_available_languages
from app.repository_service import repository_service
from app.models import RepositoryFilter, RepositorySortOption, GitHubRepository

logger = logging.getLogger(__name__)


class GitHubTrendingApp:
    """Main GitHub trending repositories application"""

    def __init__(self):
        self.repositories: List[GitHubRepository] = []
        self.available_languages: List[str] = []
        self.selected_language: Optional[str] = None
        self.sort_field = "stars_count"
        self.sort_direction = "desc"
        self.search_term = ""
        self.is_loading = False

    async def initialize(self):
        """Initialize the application with data"""
        await self.load_available_languages()
        await self.refresh_repositories()

    async def load_available_languages(self):
        """Load available programming languages"""
        try:
            # Try to get languages from database first
            db_languages = repository_service.get_available_languages()
            if db_languages:
                self.available_languages = ["All"] + db_languages
            else:
                # Fallback to API if database is empty
                api_languages = await get_available_languages()
                self.available_languages = ["All"] + api_languages
        except Exception as e:
            logger.error(f"Error loading languages: {e}")
            # Fallback to default languages
            self.available_languages = ["All", "Python", "JavaScript", "TypeScript", "Java", "Go", "Rust"]

    async def refresh_repositories(self):
        """Refresh repositories from GitHub API and database"""
        try:
            self.is_loading = True

            # Fetch from GitHub API
            language_filter = self.selected_language if self.selected_language != "All" else None
            api_repos = await fetch_and_update_trending_repos(language=language_filter)

            # Store in database
            if api_repos:
                repository_service.bulk_create_repositories(api_repos)

            # Load from database with current filters
            await self.load_repositories_from_db()

        except Exception as e:
            logger.error(f"Error refreshing repositories: {e}")
            ui.notify(f"Error loading repositories: {str(e)}", type="negative")
        finally:
            self.is_loading = False

    async def load_repositories_from_db(self):
        """Load repositories from database with current filters"""
        try:
            # Create filter
            repo_filter = RepositoryFilter(
                language=self.selected_language if self.selected_language != "All" else None,
                search_term=self.search_term if self.search_term.strip() else None,
                is_trending=True,
            )

            # Create sort option
            sort_option = RepositorySortOption(field=self.sort_field, direction=self.sort_direction)

            # Load repositories
            self.repositories = repository_service.list_repositories(
                filters=repo_filter, sort_option=sort_option, limit=100
            )

        except Exception as e:
            logger.error(f"Error loading repositories from database: {e}")
            self.repositories = []

    async def handle_language_change(self, language: str):
        """Handle programming language filter change"""
        self.selected_language = language
        await self.load_repositories_from_db()

    async def handle_sort_change(self, field: str, direction: str):
        """Handle sort option change"""
        self.sort_field = field
        self.sort_direction = direction
        await self.load_repositories_from_db()

    async def handle_search_change(self, search_term: str):
        """Handle search term change"""
        self.search_term = search_term
        await self.load_repositories_from_db()


# Global app instance
github_app = GitHubTrendingApp()


def format_star_count(stars: int) -> str:
    """Format star count for display"""
    if stars >= 1000000:
        return f"{stars / 1000000:.1f}M"
    elif stars >= 1000:
        return f"{stars / 1000:.1f}k"
    else:
        return str(stars)


def get_language_color(language: Optional[str]) -> str:
    """Get color for programming language"""
    language_colors = {
        "Python": "#3776ab",
        "JavaScript": "#f1e05a",
        "TypeScript": "#2b7489",
        "Java": "#b07219",
        "Go": "#00add8",
        "Rust": "#dea584",
        "C++": "#f34b7d",
        "C#": "#239120",
        "PHP": "#4f5d95",
        "Ruby": "#701516",
        "Swift": "#fa7343",
        "Kotlin": "#f18e33",
        "Dart": "#00b4ab",
        "Scala": "#c22d40",
        "Shell": "#89e051",
        "HTML": "#e34c26",
        "CSS": "#1572b6",
    }
    return language_colors.get(language or "", "#6c7a89")


def create_repository_card(repo: GitHubRepository) -> None:
    """Create a repository card component"""
    with (
        ui.card()
        .classes(
            "w-full max-w-sm hover:shadow-lg transition-shadow duration-300 cursor-pointer bg-white border border-gray-200"
        )
        .on("click", lambda: ui.navigate.to(repo.html_url, new_tab=True))
    ):
        # Repository header with owner avatar and name
        with ui.row().classes("items-center gap-3 mb-3"):
            ui.image(repo.owner_avatar_url).classes("w-8 h-8 rounded-full")
            with ui.column().classes("gap-1 flex-1"):
                ui.label(repo.name).classes("text-lg font-bold text-gray-800 truncate")
                ui.label(f"by {repo.owner_login}").classes("text-sm text-gray-600")

        # Description
        if repo.description:
            ui.label(repo.description).classes("text-sm text-gray-700 mb-3 line-clamp-3")
        else:
            ui.label("No description available").classes("text-sm text-gray-500 italic mb-3")

        # Statistics row
        with ui.row().classes("items-center justify-between mb-3"):
            # Stars
            with ui.row().classes("items-center gap-1"):
                ui.icon("star").classes("text-yellow-500 text-sm")
                ui.label(format_star_count(repo.stars_count)).classes("text-sm font-medium text-gray-700")

            # Language
            if repo.primary_language:
                with ui.row().classes("items-center gap-1"):
                    ui.element("div").classes("w-3 h-3 rounded-full").style(
                        f"background-color: {get_language_color(repo.primary_language)}"
                    )
                    ui.label(repo.primary_language).classes("text-sm text-gray-600")

        # Topics (if any)
        if repo.topics:
            with ui.row().classes("gap-1 flex-wrap"):
                for topic in repo.topics[:3]:  # Show max 3 topics
                    ui.label(topic).classes("px-2 py-1 text-xs bg-blue-100 text-blue-800 rounded-full")
                if len(repo.topics) > 3:
                    ui.label(f"+{len(repo.topics) - 3}").classes(
                        "px-2 py-1 text-xs bg-gray-100 text-gray-600 rounded-full"
                    )


def create():
    """Create the GitHub trending repositories application"""

    # Apply custom color palette
    ui.colors(
        primary="#0E4D92",  # Primary blue
        secondary="#6C7A89",  # Secondary gray
        accent="#D4AF37",  # Gold accent
        positive="#2E8B57",  # Sea green
        negative="#DC3545",  # Red (standard)
        warning="#FFD400",  # Yellow warning
        info="#0E4D92",  # Same as primary
    )

    # Add custom CSS for the color palette
    ui.add_head_html("""
        <style>
        :root {
            --color-primary: #0E4D92;
            --color-background: #F5F5F5;
            --color-accent: #D4AF37;
            --color-secondary: #6C7A89;
            --color-success: #2E8B57;
            --color-warning: #FFD400;
            --color-white: #FFFFFF;
            --color-gold: #CCB200;
            --color-dark: #333333;
        }
        
        .bg-custom-primary { background-color: var(--color-primary); }
        .bg-custom-background { background-color: var(--color-background); }
        .bg-custom-accent { background-color: var(--color-accent); }
        .text-custom-primary { color: var(--color-primary); }
        .text-custom-accent { color: var(--color-accent); }
        .border-custom-accent { border-color: var(--color-accent); }
        
        .line-clamp-3 {
            display: -webkit-box;
            -webkit-line-clamp: 3;
            -webkit-box-orient: vertical;
            overflow: hidden;
        }
        
        body {
            background-color: var(--color-background);
        }
        </style>
    """)

    @ui.page("/")
    async def index():
        # Initialize the app
        await github_app.initialize()

        # Header
        with ui.column().classes("w-full bg-custom-primary text-white py-6"):
            with ui.row().classes("w-full max-w-7xl mx-auto px-4 items-center justify-between"):
                ui.label("GitHub Trending Repositories").classes("text-3xl font-bold")
                ui.button("Refresh", on_click=lambda: refresh_data_async(), color="accent").classes("px-4 py-2")

        # Controls section
        with ui.column().classes("w-full max-w-7xl mx-auto px-4 py-6"):
            with ui.card().classes("w-full p-4 mb-6 bg-white shadow-sm"):
                with ui.row().classes("gap-4 items-end w-full flex-wrap"):
                    # Language filter
                    with ui.column().classes("gap-1"):
                        ui.label("Programming Language").classes("text-sm font-medium text-gray-700")
                        ui.select(
                            options=github_app.available_languages,
                            value="All",
                            on_change=lambda e: handle_language_change_async(e.value),
                        ).classes("w-48")

                    # Search
                    with ui.column().classes("gap-1 flex-1 min-w-64"):
                        ui.label("Search Repositories").classes("text-sm font-medium text-gray-700")
                        ui.input(
                            placeholder="Search by name or description...",
                            on_change=lambda e: handle_search_change_async(e.value),
                        ).classes("w-full")

                    # Sort options
                    with ui.column().classes("gap-1"):
                        ui.label("Sort By").classes("text-sm font-medium text-gray-700")
                        ui.select(
                            options=[
                                "Stars (High to Low)",
                                "Stars (Low to High)",
                                "Name (A-Z)",
                                "Name (Z-A)",
                                "Recently Added",
                            ],
                            value="Stars (High to Low)",
                            on_change=lambda e: handle_sort_change_async(e.value),
                        ).classes("w-48")

            # Loading indicator
            loading_container = ui.column().classes("w-full text-center py-8")

            # Repositories grid
            repos_container = ui.column().classes("w-full")

            @ui.refreshable
            async def show_repositories():
                repos_container.clear()

                if github_app.is_loading:
                    with loading_container:
                        loading_container.clear()
                        with ui.row().classes("items-center gap-2 justify-center"):
                            ui.spinner(size="lg", color="primary")
                            ui.label("Loading trending repositories...").classes("text-lg text-gray-600")
                else:
                    loading_container.clear()

                    if not github_app.repositories:
                        with repos_container:
                            with ui.card().classes("w-full p-8 text-center bg-white"):
                                ui.icon("search_off").classes("text-6xl text-gray-400 mb-4")
                                ui.label("No repositories found").classes("text-xl text-gray-600 mb-2")
                                ui.label("Try adjusting your search criteria or refresh the data.").classes(
                                    "text-gray-500"
                                )
                    else:
                        with repos_container:
                            # Repository count
                            ui.label(f"Found {len(github_app.repositories)} repositories").classes(
                                "text-lg font-medium text-gray-700 mb-4"
                            )

                            # Grid of repository cards
                            with ui.element("div").classes(
                                "grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6"
                            ):
                                for repo in github_app.repositories:
                                    create_repository_card(repo)

        # Async event handlers
        async def handle_language_change_async(language: str):
            await github_app.handle_language_change(language)
            show_repositories.refresh()

        async def handle_search_change_async(search_term: str):
            await github_app.handle_search_change(search_term)
            show_repositories.refresh()

        async def handle_sort_change_async(sort_option: str):
            match sort_option:
                case "Stars (High to Low)":
                    await github_app.handle_sort_change("stars_count", "desc")
                case "Stars (Low to High)":
                    await github_app.handle_sort_change("stars_count", "asc")
                case "Name (A-Z)":
                    await github_app.handle_sort_change("name", "asc")
                case "Name (Z-A)":
                    await github_app.handle_sort_change("name", "desc")
                case "Recently Added":
                    await github_app.handle_sort_change("fetched_at", "desc")

            show_repositories.refresh()

        async def refresh_data_async():
            await github_app.refresh_repositories()
            show_repositories.refresh()

        # Initial render
        await show_repositories()

    @ui.page("/about")
    def about():
        with ui.column().classes("w-full max-w-4xl mx-auto px-4 py-8"):
            ui.label("About GitHub Trending").classes("text-3xl font-bold text-custom-primary mb-6")

            with ui.card().classes("p-6 mb-6 bg-white shadow-sm"):
                ui.label("This application displays trending GitHub repositories with the following features:").classes(
                    "text-lg mb-4"
                )

                with ui.column().classes("gap-2 ml-4"):
                    ui.label("• Real-time data from GitHub API").classes("text-gray-700")
                    ui.label("• Filter repositories by programming language").classes("text-gray-700")
                    ui.label("• Sort by stars, name, or date added").classes("text-gray-700")
                    ui.label("• Search repositories by name or description").classes("text-gray-700")
                    ui.label("• Responsive grid layout").classes("text-gray-700")
                    ui.label("• Click on any repository card to visit its GitHub page").classes("text-gray-700")

            ui.link("← Back to Repositories", "/").classes("text-custom-primary hover:text-custom-accent")
