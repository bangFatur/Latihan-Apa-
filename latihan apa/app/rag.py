import json
from pathlib import Path
from typing import List, Dict, Any
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "workouts.json"
CHROMA_DIR = Path(__file__).resolve().parent.parent / "chroma_db"
MAX_DISTANCE_THRESHOLD = 0.65


def get_vectorstore() -> Chroma:
    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
    if CHROMA_DIR.exists() and any(CHROMA_DIR.iterdir()):
        return Chroma(persist_directory=str(CHROMA_DIR), embedding_function=embeddings)

    workouts = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    docs = []
    for w in workouts:
        content = (
            f"Gerakan: {w['name']} | Level: {w['level']}\n"
            f"Alat: {', '.join(w['equipment'])}\n"
            f"Target Otot: {', '.join(w['target_muscles'])}\n"
            f"Durasi Default: {w['default_duration_min']} menit | {w['sets_reps']}\n"
            f"Kontraindikasi: {', '.join(w['contraindications']) or 'Tidak ada'}\n"
            f"Langkah: {' | '.join(w['steps'])}"
        )
        docs.append(
            Document(
                page_content=content,
                metadata={
                    "workout_id": w["id"],
                    "name": w["name"],
                    "level": w["level"],
                },
            )
        )
    return Chroma.from_documents(docs, embeddings, persist_directory=str(CHROMA_DIR))


def retrieve_workouts(query: str, k: int = 4) -> List[Dict[str, Any]]:
    vs = get_vectorstore()
    results = vs.similarity_search_with_score(query, k=k)
    output = []
    for doc, distance in results:
        output.append({
            "workout_id": doc.metadata.get("workout_id"),
            "name": doc.metadata.get("name"),
            "level": doc.metadata.get("level"),
            "content": doc.page_content,
            "distance": round(float(distance), 4),
            "verified_from_db": distance <= MAX_DISTANCE_THRESHOLD,
        })
    return output