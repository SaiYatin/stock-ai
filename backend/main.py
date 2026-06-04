"""
FastAPI application factory.

Creates the main application with CORS, lifespan management,
and all API routers.
"""

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import get_settings
from backend.database import engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown."""
    # Startup
    yield
    # Shutdown: dispose DB engine
    await engine.dispose()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="Stock-AI",
        description="Pipeline-oriented financial intelligence platform for Indian stock markets",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Health check
    @app.get("/health", tags=["System"])
    async def health_check():
        return {"status": "healthy", "version": "0.1.0"}

    # Register API routers (imported here to avoid circular imports)
    from backend.api.stocks import router as stocks_router
    from backend.api.portfolio import router as portfolio_router
    from backend.api.analytics import router as analytics_router
    from backend.api.recommendations import router as recommendations_router
    from backend.api.pipelines import router as pipelines_router

    app.include_router(stocks_router, prefix=settings.app_api_prefix, tags=["Stocks"])
    app.include_router(portfolio_router, prefix=settings.app_api_prefix, tags=["Portfolio"])
    app.include_router(analytics_router, prefix=settings.app_api_prefix, tags=["Analytics"])
    app.include_router(
        recommendations_router, prefix=settings.app_api_prefix, tags=["Recommendations"]
    )
    app.include_router(pipelines_router, prefix=settings.app_api_prefix, tags=["Pipelines"])

    return app


# Application instance for uvicorn
app = create_app()
