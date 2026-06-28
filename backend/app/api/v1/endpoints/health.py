from fastapi import APIRouter
from app.models.schemas import HealthCheck

router = APIRouter()

@router.get("/", response_model=HealthCheck)
def get_health_status():
    return HealthCheck(
        status="active",
        version="1.0.0",
        environment="development"
    )
