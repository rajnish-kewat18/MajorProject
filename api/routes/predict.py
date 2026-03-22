"""
/api/predict endpoint.
"""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse


ROOT = str(Path(__file__).resolve().parents[2])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from annotate import annotate_image
from api.session import save_session
from model_runtime import OUTPUTS_DIR
from predict import predict as run_prediction


router = APIRouter()

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tiff", ".tif"}
MAX_FILE_SIZE_MB = 20

UPLOAD_DIR = Path(OUTPUTS_DIR) / "uploads"
ANNOTATED_PATH = Path(OUTPUTS_DIR) / "annotated_result.png"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/predict")
async def predict(file: UploadFile = File(...)):
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail={"error": "Invalid file format", "detail": f"Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"},
        )

    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=413,
            detail={"error": "File too large", "detail": f"Max {MAX_FILE_SIZE_MB}MB. Got: {size_mb:.1f}MB"},
        )

    upload_path = UPLOAD_DIR / file.filename
    with upload_path.open("wb") as f:
        f.write(contents)

    try:
        prediction_result = run_prediction(str(upload_path))
        mask_path = prediction_result.get("mask_path")
        annotated_path = annotate_image(str(upload_path), mask_path)

        save_session(
            predictions=prediction_result["predictions"],
            original_image_path=str(upload_path),
            annotated_image_path=annotated_path,
            image_filename=file.filename,
        )

        return JSONResponse(
            content={
                "predictions": prediction_result["predictions"],
                "class_names": prediction_result["class_names"],
                "num_classes": prediction_result["num_classes"],
                "annotated_image_url": "/api/annotated-image",
            }
        )

    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail={"error": "Model not found", "detail": str(e)})
    except Exception as e:
        raise HTTPException(status_code=500, detail={"error": "Inference failed", "detail": str(e)})


@router.get("/annotated-image")
def get_annotated_image():
    if not ANNOTATED_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail={"error": "Annotated image not found", "detail": "Please run /api/predict first."},
        )
    return FileResponse(path=str(ANNOTATED_PATH), media_type="image/png", filename="annotated_result.png")
