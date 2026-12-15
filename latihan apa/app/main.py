from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from app.schemas import WorkoutRequest, WorkoutResponse
from app.agent import run_workout_recommendation

app = FastAPI(
    title="LatihanApa? API",
    description="RAG Home Workout Agent with Hallucination-Aware Labeling",
    version="1.0.0",
)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/recommend", response_model=WorkoutResponse)
def recommend_workout(payload: WorkoutRequest):
    return run_workout_recommendation(
        session_id=payload.session_id,
        query=payload.query,
        weight_kg=payload.weight_kg,
        level=payload.level,
        equipment=payload.equipment,
        injuries=payload.injuries,
    )