"""
main.py
-------
AeroVision M-03 — FastAPI REST API Backend.

Central nervous system of AeroVision connecting:
    M-01 (Model Prediction) → M-02 (Annotation) → M-05 (GPT-4) → M-06 (Reports)

Run with:
    uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

Base URL: http://localhost:8000
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Load environment variables from .env
load_dotenv()

# ── Local route imports ────────────────────────────────────────────────────────
from api.routes.predict   import router as predict_router
from api.routes.suggest   import router as suggest_router
from api.routes.download  import router as download_router
from api.routes.health    import router as health_router

# ══════════════════════════════════════════════════════════════════════════════
# APP INITIALISATION
# ══════════════════════════════════════════════════════════════════════════════

app = FastAPI(
    title       = "AeroVision API",
    description = "Aerial Intelligence Platform — REST API Backend",
    version     = "1.0.0",
)

# ── CORS — allow React frontend on localhost:5173 (Vite default) ──────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins     = ["http://localhost:5173", "http://localhost:3000"],
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)

# ── Static file serving — annotated images ────────────────────────────────────
OUTPUTS_DIR = r"C:\Users\Admin\OneDrive\Desktop\MajorProject\outputs"
os.makedirs(OUTPUTS_DIR, exist_ok=True)
app.mount("/outputs", StaticFiles(directory=OUTPUTS_DIR), name="outputs")

# ── Register routers ──────────────────────────────────────────────────────────
app.include_router(health_router,  prefix="/api")
app.include_router(predict_router, prefix="/api")
app.include_router(suggest_router, prefix="/api")
app.include_router(download_router,prefix="/api")
