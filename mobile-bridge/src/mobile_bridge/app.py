"""Minimal bridge shell. No generation or proxy routes are enabled yet."""

from fastapi import FastAPI
from .settings import Settings
from .routes.profiles import build_profiles_router
from .routes.generations import build_generations_router


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings()
    app = FastAPI(
        title="Voicebox Mobile Bridge",
        version="0.1.0",
        docs_url=None if config.bridge_env == "production" else "/docs",
        redoc_url=None,
        openapi_url=None if config.bridge_env == "production" else "/openapi.json",
    )
    app.state.settings = config
    app.include_router(build_profiles_router(config))
    app.include_router(build_generations_router(config))

    @app.get("/health", include_in_schema=config.bridge_env != "production")
    async def health() -> dict[str, str]:
        # Deliberately does not reveal upstream address or host diagnostics.
        return {"status": "bridge_ready", "generation_api": "authenticated_routes_enabled"}

    return app


app = create_app()
