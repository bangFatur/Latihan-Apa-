from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class ReliabilityLabel(str, Enum):
    VERIFIED_WORKOUT = "VERIFIED_WORKOUT"         # Gerakan ditemukan di RAG di atas threshold
    METRICS_CALCULATED = "METRICS_CALCULATED"     # Kalori & durasi dihitung oleh tool MET
    PARTIAL_ESTIMATE = "PARTIAL_ESTIMATE"         # Gerakan ada di RAG, sebagian nilai MET belum tersedia
    UNVERIFIED_FALLBACK = "UNVERIFIED_FALLBACK"   # Permintaan di luar katalog home workout lokal


class WorkoutMetrics(BaseModel):
    total_duration_min: float = 0.0
    estimated_calories_kcal: float = 0.0
    missing_movements: List[str] = Field(default_factory=list)


class WorkoutRequest(BaseModel):
    session_id: str = Field(..., example="user-001")
    query: str = Field(..., example="Saya pemula di rumah cuma ada kursi dan tembok, latihan apa yang cocok?")
    weight_kg: float = Field(default=60.0, gt=0)
    level: str = Field(default="pemula", example="pemula")
    equipment: List[str] = Field(default_factory=lambda: ["tanpa alat"])
    injuries: List[str] = Field(default_factory=list, example=["cedera lutut"])


class WorkoutResponse(BaseModel):
    session_id: str
    program_title: str
    recommended_exercises: List[str]
    sets_and_reps: List[str]
    steps: List[str]
    metrics: Optional[WorkoutMetrics] = None
    reliability_labels: List[ReliabilityLabel]
    verification_note: str