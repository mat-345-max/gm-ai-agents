from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes.agent_routes import router as agent_router


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    debug=settings.debug,
    docs_url="/docs",
    redoc_url="/redoc",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(agent_router)


@app.get("/", tags=["root"])
async def root() -> dict[str, str]:
    return {
        "message": "GM Agentes Service online",
        "environment": settings.app_env,
    }


@app.get("/health", tags=["health"])
async def health() -> dict[str, object]:
    return {
        "ok": True,
        "service": settings.app_name,
        "environment": settings.app_env,
        "groq_enabled": settings.groq_enabled,
        "catalog_api_url": settings.catalog_api_url,
        "faq_api_url": settings.faq_api_url,
        "recommendation_api_url": settings.recommendation_api_url,
    }
