from fastapi import APIRouter
from app.api.v1.endpoints import dashboard, upload, health

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(upload.router, prefix="/data", tags=["data"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
