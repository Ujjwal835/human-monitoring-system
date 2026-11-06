from fastapi import FastAPI

from app.api.health import router as health_router

app = FastAPI(
    title="Human Monitoring System API",
    description="Backend API for AI-powered human monitoring and event management.",
    version="1.0.0",
)

app.include_router(health_router)