import json
from typing import Any, List
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, ToolMessage
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from app.tools import (
    search_workouts_tool,
    calculate_workout_metrics_tool,
    check_injury_safety_tool,
)
from app.schemas import WorkoutResponse, WorkoutMetrics, ReliabilityLabel

SYSTEM_PROMPT = """Kamu adalah asisten kebugaran rumahan "LatihanApa?".
Aturan ketat:
1. Fokus hanya pada home workout (alat seadanya di rumah, bukan alat gym berat).
2. SELALU panggil `search_workouts_tool` untuk mencari gerakan dari katalog lokal.
3. SELALU panggil `check_injury_safety_tool` jika user memiliki cedera, dan buang gerakan yang tidak aman.
4. SELALU panggil `calculate_workout_metrics_tool` untuk menghitung durasi dan kalori; DILARANG mengarang angka kalori.
5. Jika `search_workouts_tool` tidak menemukan gerakan dengan `verified_from_db: true` atau user meminta alat gym (barbell/machine), nyatakan jujur bahwa gerakan tidak tersedia di katalog home workout.
6. Jawab HANYA dalam JSON valid dengan field:
   program_title (string), recommended_exercises (list string nama gerakan), sets_and_reps (list string), steps (list string)."""

_memory = MemorySaver()
_llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.0)
_tools = [search_workouts_tool, calculate_workout_metrics_tool, check_injury_safety_tool]
_agent = create_react_agent(_llm, tools=_tools, checkpointer=_memory, prompt=SYSTEM_PROMPT)


def _derive_labels_and_metrics(
    messages: List[Any],
) -> tuple[List[ReliabilityLabel], WorkoutMetrics | None]:
    labels: List[ReliabilityLabel] = []
    metrics_obj = None
    workout_verified = False

    for msg in messages:
        if isinstance(msg, ToolMessage):
            try:
                data = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
            except Exception:
                continue

            if msg.name == "search_workouts_tool" and isinstance(data, list):
                if any(item.get("verified_from_db") for item in data):
                    workout_verified = True

            if msg.name == "calculate_workout_metrics_tool" and isinstance(data, dict):
                metrics_obj = WorkoutMetrics(
                    total_duration_min=data.get("total_duration_min", 0.0),
                    estimated_calories_kcal=data.get("estimated_calories_kcal", 0.0),
                    missing_movements=data.get("missing_movements", []),
                )
                status = data.get("metrics_status")
                if status == "METRICS_CALCULATED":
                    labels.append(ReliabilityLabel.METRICS_CALCULATED)
                elif status == "PARTIAL_ESTIMATE":
                    labels.append(ReliabilityLabel.PARTIAL_ESTIMATE)

    if workout_verified:
        labels.insert(0, ReliabilityLabel.VERIFIED_WORKOUT)
    else:
        labels.insert(0, ReliabilityLabel.UNVERIFIED_FALLBACK)

    return labels, metrics_obj


def run_workout_recommendation(
    session_id: str,
    query: str,
    weight_kg: float = 60.0,
    level: str = "pemula",
    equipment: List[str] | None = None,
    injuries: List[str] | None = None,
) -> WorkoutResponse:
    eq_text = ", ".join(equipment) if equipment else "tanpa alat"
    inj_text = ", ".join(injuries) if injuries else "Tidak ada"

    user_prompt = (
        f"Pertanyaan: {query}\n"
        f"Profil -> Level: {level} | Berat badan: {weight_kg} kg | "
        f"Alat di rumah: {eq_text} | Cedera: {inj_text}"
    )
    config = {"configurable": {"thread_id": session_id}}
    result = _agent.invoke({"messages": [HumanMessage(content=user_prompt)]}, config=config)
    messages = result["messages"]
    raw_content = messages[-1].content
    if isinstance(raw_content, list):
        raw_content = "\n".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in raw_content
        )

    cleaned = raw_content.strip().removeprefix("```json").removesuffix("```").strip()

    cleaned = raw_content.strip().removeprefix("```json").removesuffix("```").strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        parsed = {
            "program_title": "Rekomendasi Home Workout",
            "recommended_exercises": [],
            "sets_and_reps": [],
            "steps": [raw_content],
        }

    labels, metrics = _derive_labels_and_metrics(messages)
    note = (
        "Terverifikasi dari katalog home workout & kalkulator MET."
        if ReliabilityLabel.VERIFIED_WORKOUT in labels
        else "Peringatan: Permintaan di luar katalog home workout lokal (fallback)."
    )

    return WorkoutResponse(
        session_id=session_id,
        program_title=parsed.get("program_title", "Program Latihan"),
        recommended_exercises=parsed.get("recommended_exercises", []),
        sets_and_reps=parsed.get("sets_and_reps", []),
        steps=parsed.get("steps", []),
        metrics=metrics,
        reliability_labels=labels,
        verification_note=note,
    )