"""Protected scan upload, analysis, history, detail, and deletion endpoints."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Literal, Optional

import aiofiles
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import settings
from app.cure_engine import get_treatment_plan, refine_predictions_with_symptoms
from app.database import get_db
from app.ml_service import run_skin_analysis
from app.models import ScanRecord, User
from app.schemas import (
    PredictionItem,
    ScanDeleteResponse,
    ScanResponse,
    SymptomInput,
    TreatmentPlan,
)

router = APIRouter(prefix="/scans", tags=["Scans"])

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _record_to_schema(record: ScanRecord) -> ScanResponse:
    return ScanResponse(
        id=record.id,
        user_id=record.user_id,
        image_filename=record.image_filename,
        image_url=record.image_url,
        heatmap_url=record.heatmap_url,
        predicted_disease=record.predicted_disease,
        top_confidence=record.top_confidence,
        top_confidence_percent=record.top_confidence_percent,
        low_confidence_warning=record.low_confidence_warning,
        top_3_predictions=[
            PredictionItem(**item) for item in json.loads(record.top_3_predictions_json)
        ],
        symptoms=SymptomInput(**json.loads(record.symptoms_json)),
        treatment_plan=TreatmentPlan(**json.loads(record.treatment_plan_json)),
        created_at=record.created_at,
    )


def _get_owned_scan(scan_id: int, current_user: User, db: Session) -> ScanRecord:
    record = db.query(ScanRecord).filter(ScanRecord.id == scan_id).first()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    if record.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this scan.",
        )
    return record


@router.post("/analyze", response_model=ScanResponse)
async def analyze_scan(
    request: Request,
    file: UploadFile = File(...),
    itch_level: Literal["none", "mild", "severe"] = Form("mild"),
    night_itching: bool = Form(False),
    ring_shaped_border: bool = Form(False),
    duration_days: Optional[int] = Form(None),
    body_location: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanResponse:
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS or (
        file.content_type and file.content_type.lower() not in ALLOWED_CONTENT_TYPES
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Please upload a JPG, PNG, or WEBP image.",
        )

    symptoms = SymptomInput(
        itch_level=itch_level,
        night_itching=night_itching,
        ring_shaped_border=ring_shaped_border,
        duration_days=duration_days,
        body_location=body_location,
    )

    scan_uuid = uuid.uuid4().hex
    stored_image_name = f"{scan_uuid}{ext}"
    stored_heatmap_name = f"{scan_uuid}_gradcam.jpg"

    upload_path = settings.UPLOAD_DIR / stored_image_name
    heatmap_path = settings.HEATMAP_DIR / stored_heatmap_name

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded image file is empty."
        )

    async with aiofiles.open(upload_path, "wb") as out_file:
        await out_file.write(content)

    preloaded_bundle = getattr(request.app.state, "preloaded_model", None)
    ml_result = run_skin_analysis(
        image_path=upload_path,
        heatmap_path=heatmap_path,
        preloaded_bundle=preloaded_bundle,
    )

    refined_top3 = refine_predictions_with_symptoms(
        ml_result["top_3_predictions"], symptoms.model_dump()
    )
    top_pred = refined_top3[0]
    top_disease = top_pred["disease"]
    top_conf = float(top_pred["confidence"])
    top_conf_pct = float(top_pred["confidence_percent"])
    low_conf_warning = bool(top_conf < 0.60)

    treatment_plan = get_treatment_plan(top_disease, top_conf)

    record = ScanRecord(
        user_id=current_user.id,
        image_filename=file.filename or stored_image_name,
        image_url=f"/uploads/{stored_image_name}",
        heatmap_url=f"/heatmaps/{stored_heatmap_name}",
        predicted_disease=top_disease,
        top_confidence=top_conf,
        top_confidence_percent=top_conf_pct,
        low_confidence_warning=low_conf_warning,
        top_3_predictions_json=json.dumps(refined_top3),
        symptoms_json=symptoms.model_dump_json(),
        treatment_plan_json=json.dumps(treatment_plan),
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return _record_to_schema(record)


@router.get("/history", response_model=list[ScanResponse])
def get_scan_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ScanResponse]:
    records = (
        db.query(ScanRecord)
        .filter(ScanRecord.user_id == current_user.id)
        .order_by(ScanRecord.created_at.desc(), ScanRecord.id.desc())
        .all()
    )
    return [_record_to_schema(r) for r in records]


@router.get("/{scan_id}", response_model=ScanResponse)
def get_scan_detail(
    scan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanResponse:
    record = _get_owned_scan(scan_id, current_user, db)
    return _record_to_schema(record)


@router.delete("/{scan_id}", response_model=ScanDeleteResponse)
def delete_scan(
    scan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanDeleteResponse:
    record = _get_owned_scan(scan_id, current_user, db)

    # Clean up stored image and heatmap files if present
    img_file = settings.UPLOAD_DIR / Path(record.image_url).name
    heatmap_file = settings.HEATMAP_DIR / Path(record.heatmap_url).name
    for path in (img_file, heatmap_file):
        if path.is_file():
            path.unlink()

    db.delete(record)
    db.commit()
    return ScanDeleteResponse(deleted=True, scan_id=scan_id)
