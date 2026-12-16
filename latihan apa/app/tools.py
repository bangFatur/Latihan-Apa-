import json
from pathlib import Path
from typing import Dict, List, Any
from langchain_core.tools import tool
from app.rag import retrieve_workouts

BASE_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MET_PATH = BASE_DATA_DIR / "met_values.json"
WORKOUTS_PATH = BASE_DATA_DIR / "workouts.json"


@tool
def search_workouts_tool(query: str) -> List[Dict[str, Any]]:
    """Cari gerakan home workout di katalog RAG berdasarkan level, alat rumah tangga, atau target otot."""
    return retrieve_workouts(query=query, k=4)


@tool
def calculate_workout_metrics_tool(
    exercise_durations_min: Dict[str, float],
    weight_kg: float = 60.0,
) -> Dict[str, Any]:
    """Hitung total durasi dan estimasi kalori terbakar memakai rumus MET secara deterministik.
    Args:
        exercise_durations_min: Mapping nama gerakan (lowercase) ke durasi menit, misal {"wall push-up": 10, "chair squat": 10}.
        weight_kg: Berat badan user dalam kilogram.
    """
    met_db = json.loads(MET_PATH.read_text(encoding="utf-8"))
    total_min = 0.0
    total_kcal = 0.0
    missing = []

    for name, minutes in exercise_durations_min.items():
        key = name.strip().lower()
        total_min += float(minutes)
        if key in met_db:
            total_kcal += met_db[key] * weight_kg * (float(minutes) / 60.0)
        else:
            missing.append(key)

    return {
        "total_duration_min": round(total_min, 1),
        "estimated_calories_kcal": round(total_kcal, 1),
        "missing_movements": missing,
        "metrics_status": "METRICS_CALCULATED" if not missing else "PARTIAL_ESTIMATE",
    }


@tool
def check_injury_safety_tool(
    exercise_names: List[str],
    user_injuries: List[str],
) -> Dict[str, Any]:
    """Periksa apakah gerakan yang dipilih aman terhadap riwayat cedera user."""
    if not user_injuries:
        return {"safe": True, "unsafe_exercises": [], "details": []}

    workouts = json.loads(WORKOUTS_PATH.read_text(encoding="utf-8"))
    lookup = {w["name"].lower(): w.get("contraindications", []) for w in workouts}

    unsafe = []
    details = []
    for name in exercise_names:
        contras = lookup.get(name.strip().lower(), [])
        for inj in user_injuries:
            if any(inj.lower() in c.lower() or c.lower() in inj.lower() for c in contras):
                unsafe.append(name)
                details.append(f"{name} tidak disarankan untuk {inj}")

    return {"safe": len(unsafe) == 0, "unsafe_exercises": unsafe, "details": details}