"""Strict Pydantic v2 request and response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class SymptomInput(BaseModel):
    itch_level: Literal["none", "mild", "severe"] = "mild"
    night_itching: bool = False
    ring_shaped_border: bool = False
    duration_days: Optional[int] = Field(default=None, ge=0, le=3650)
    body_location: Optional[str] = Field(default=None, max_length=120)


class PredictionItem(BaseModel):
    disease: str
    confidence: float
    confidence_percent: float


class DailyRoutineSlot(BaseModel):
    time_window: str
    steps: list[str]


class DailySchedule(BaseModel):
    morning: DailyRoutineSlot
    afternoon: DailyRoutineSlot
    night: DailyRoutineSlot


class TreatmentOverview(BaseModel):
    summary: str
    is_contagious: bool
    confidence_note: str


class TreatmentPlan(BaseModel):
    disease: str
    overview: TreatmentOverview
    recommended_actives_and_care: list[str]
    daily_schedule: DailySchedule
    precautions_and_triggers: list[str]
    doctor_escalation_warning: str


class ScanResponse(BaseModel):
    id: int
    user_id: int
    image_filename: str
    image_url: str
    heatmap_url: str
    predicted_disease: str
    top_confidence: float
    top_confidence_percent: float
    low_confidence_warning: bool
    top_3_predictions: list[PredictionItem]
    symptoms: SymptomInput
    treatment_plan: TreatmentPlan
    created_at: datetime


class ScanDeleteResponse(BaseModel):
    deleted: bool
    scan_id: int
