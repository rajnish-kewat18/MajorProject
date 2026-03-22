"""
routes/suggest.py
-----------------
AeroVision M-03 — /api/suggestions Endpoint.
"""

import sys
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

sys.path.append(str(Path(__file__).resolve().parents[2]))

from suggestions.gpt_agent import run_suggestions
from api.session import save_session

router = APIRouter()


class PredictionsPayload(BaseModel):
    predictions: dict[str, float]


@router.post("/suggestions")
async def get_suggestions(payload: PredictionsPayload):
    if not payload.predictions:
        raise HTTPException(
            status_code=422,
            detail={"error": "Missing predictions", "detail": "Request body must include a non-empty 'predictions' dict."}
        )

    try:
        result = run_suggestions(payload.predictions)

        # ── Save suggestions to session so download endpoints can access them ─
        save_session(
            predictions = payload.predictions,
            suggestions = result,
        )

        return JSONResponse(content=result)

    except ConnectionError as e:
        raise HTTPException(status_code=503, detail={"error": "Groq API unreachable", "detail": str(e)})
    except Exception as e:
        raise HTTPException(status_code=500, detail={"error": "Suggestion generation failed", "detail": str(e)})