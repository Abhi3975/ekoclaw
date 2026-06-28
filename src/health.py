"""Health check endpoint for the FastAPI server."""

from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
async def health_check():
    return {"status": "ok", "service": "ekoclaw-api"}

