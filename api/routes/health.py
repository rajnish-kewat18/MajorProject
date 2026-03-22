"""
routes/health.py
----------------
AeroVision M-03 — Health Check Endpoint.

GET /api/health → {"status": "ok"}
"""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()


@router.get("/health")
def health_check():
    """
    Health check endpoint to verify the API is running.

    Returns:
        JSON: {"status": "ok"}
    """
    return JSONResponse(content={"status": "ok"})
