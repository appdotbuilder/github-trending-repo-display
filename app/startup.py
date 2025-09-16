from app.database import create_tables
import app.github_trending


def startup() -> None:
    # this function is called before the first request
    create_tables()
    app.github_trending.create()
