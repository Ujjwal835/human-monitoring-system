from fastapi import FastAPI

from app.api.health import router as health_router
from app.api.cameras import router as cameras_router
from app.api.internal import router as internal_router

app = FastAPI(
    title="Human Monitoring System API",
    description="Backend API for AI-powered human monitoring and event management.",
    version="1.0.0",
)

app.include_router(health_router)
app.include_router(cameras_router)
app.include_router(internal_router)