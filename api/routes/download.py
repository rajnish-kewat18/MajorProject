"""
routes/download.py
------------------
AeroVision M-03 — /api/download/pdf and /api/download/docx Endpoints.

Triggers report generation (M-06) and streams the file to the browser.

GET /api/download/pdf  → application/pdf      (Content-Disposition: attachment)
GET /api/download/docx → application/vnd.openxmlformats (attachment)
"""

import sys
from pathlib import Path
import json
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

sys.path.append(str(Path(__file__).resolve().parents[3]))
from reports.generator import generate_pdf_report, generate_docx_report
from model_runtime import OUTPUTS_DIR

router = APIRouter()

SESSION_FILE = Path(OUTPUTS_DIR) / "session_data.json"


def load_session_data() -> dict:
    """
    Load the latest prediction + suggestion data saved during /api/predict
    and /api/suggestions calls.

    Returns:
        dict: Session data with keys 'predictions', 'suggestions',
              'image_filename', 'annotated_image_path'.

    Raises:
        HTTPException 404: If no session data exists yet.
    """
    if not SESSION_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail={
                "error":  "No session data found",
                "detail": "Please run /api/predict and /api/suggestions first."
            }
        )
    with SESSION_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/download/pdf")
def download_pdf():
    """
    Generate and download the full analysis report as a PDF file.

    Returns:
        FileResponse: PDF file stream with Content-Disposition: attachment.

    Raises:
        HTTP 404: If session data (predictions/suggestions) is missing.
        HTTP 500: If PDF generation fails.
    """
    session = load_session_data()

    try:
        pdf_path = generate_pdf_report(
            predictions          = session.get("predictions", {}),
            suggestions          = session.get("suggestions", {}),
            original_image_path  = session.get("original_image_path", ""),
            annotated_image_path = session.get("annotated_image_path", ""),
            image_filename       = session.get("image_filename", "aerial_image"),
            output_dir           = str(OUTPUTS_DIR),
        )

        return FileResponse(
            path             = pdf_path,
            media_type       = "application/pdf",
            filename         = "aerovision_report.pdf",
            headers          = {"Content-Disposition": "attachment; filename=aerovision_report.pdf"},
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={"error": "PDF generation failed", "detail": str(e)}
        )


@router.get("/download/docx")
def download_docx():
    """
    Generate and download the full analysis report as a Word (.docx) file.

    Returns:
        FileResponse: DOCX file stream with Content-Disposition: attachment.

    Raises:
        HTTP 404: If session data (predictions/suggestions) is missing.
        HTTP 500: If DOCX generation fails.
    """
    session = load_session_data()

    try:
        docx_path = generate_docx_report(
            predictions          = session.get("predictions", {}),
            suggestions          = session.get("suggestions", {}),
            original_image_path  = session.get("original_image_path", ""),
            annotated_image_path = session.get("annotated_image_path", ""),
            image_filename       = session.get("image_filename", "aerial_image"),
            output_dir           = str(OUTPUTS_DIR),
        )

        return FileResponse(
            path       = docx_path,
            media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename   = "aerovision_report.docx",
            headers    = {"Content-Disposition": "attachment; filename=aerovision_report.docx"},
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={"error": "DOCX generation failed", "detail": str(e)}
        )
