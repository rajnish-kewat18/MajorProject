"""
session.py
----------
AeroVision M-03 — Session Data Manager.

Persists the latest prediction and suggestion results to disk so that
the /api/download endpoints can assemble the full report.

This is a simple file-based session store suitable for single-user
local deployment as per PRD Section 2.2 (Out of Scope: multi-user auth).
"""

import json
from datetime import datetime
from pathlib import Path

from model_runtime import OUTPUTS_DIR

SESSION_FILE = Path(OUTPUTS_DIR) / "session_data.json"


def save_session(
    predictions:          dict,
    suggestions:          dict  = None,
    original_image_path:  str   = "",
    annotated_image_path: str   = "",
    image_filename:       str   = "",
) -> None:
    """
    Save current session data to session_data.json.

    Called after /api/predict and /api/suggestions to persist results
    for use by /api/download/pdf and /api/download/docx.

    Args:
        predictions          (dict): Land-feature percentage dict from M-01.
        suggestions          (dict): GPT-4 suggestions dict from M-05.
        original_image_path  (str):  Path to the uploaded aerial image.
        annotated_image_path (str):  Path to the annotated result PNG.
        image_filename       (str):  Original filename of the uploaded image.
    """
    Path(OUTPUTS_DIR).mkdir(parents=True, exist_ok=True)

    # Load existing session to preserve fields not being updated
    existing = {}
    if SESSION_FILE.exists():
        with SESSION_FILE.open("r", encoding="utf-8") as f:
            try:
                existing = json.load(f)
            except Exception:
                existing = {}

    # Merge new data over existing
    session = {
        **existing,
        "timestamp":            datetime.now().isoformat(),
        "predictions":          predictions          or existing.get("predictions", {}),
        "suggestions":          suggestions          or existing.get("suggestions", {}),
        "original_image_path":  original_image_path  or existing.get("original_image_path", ""),
        "annotated_image_path": annotated_image_path or existing.get("annotated_image_path", ""),
        "image_filename":       image_filename        or existing.get("image_filename", ""),
    }

    with SESSION_FILE.open("w", encoding="utf-8") as f:
        json.dump(session, f, indent=2)


def load_session() -> dict:
    """
    Load the current session data from disk.

    Returns:
        dict: Session data, or empty dict if no session exists.
    """
    if not SESSION_FILE.exists():
        return {}
    with SESSION_FILE.open("r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except Exception:
            return {}
