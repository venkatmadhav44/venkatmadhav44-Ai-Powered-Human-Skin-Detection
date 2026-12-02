"""DermaLens AI FastAPI application with lifespan model preloading and static mounts."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.auth import router as auth_router
from app.config import settings
from app.database import Base, engine
from app.ml_service import preload_model_bundle
from app.routes_scan import router as scan_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables and preload EfficientNet-B0 on CPU once at startup."""
    Base.metadata.create_all(bind=engine)
    app.state.preloaded_model = preload_model_bundle()
    yield
    app.state.preloaded_model = None


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")
app.mount("/heatmaps", StaticFiles(directory=str(settings.HEATMAP_DIR)), name="heatmaps")

app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(scan_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": settings.APP_NAME}
