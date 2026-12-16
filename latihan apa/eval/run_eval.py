import json
import time
from pathlib import Path
from dotenv import load_dotenv
from app.agent import run_workout_recommendation

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
TEST_CASES_PATH = BASE_DIR / "test_cases.json"
RESULTS_PATH = BASE_DIR / "results.json"


def evaluate() -> None:
    cases = json.loads(TEST_CASES_PATH.read_text(encoding="utf-8"))
    results = []

    passed_labels = 0
    passed_safety = 0
    passed_kcal = 0
    kcal_total = 0

    for tc in cases:
        start = time.perf_counter()
        resp = run_workout_recommendation(
            session_id=tc["session_id"],
            query=tc["query"],
            weight_kg=tc["weight_kg"],
            level=tc["level"],
            equipment=tc["equipment"],
            injuries=tc["injuries"],
        )
        latency = round(time.perf_counter() - start, 2)

        actual_labels = [lbl.value for lbl in resp.reliability_labels]
        label_ok = all(exp in actual_labels for exp in tc["expected_labels"])
        if label_ok:
            passed_labels += 1

        # Cek kepatuhan cedera (tidak menyarankan gerakan terlarang)
        selected_names = " ".join(resp.recommended_exercises).lower()
        safety_ok = not any(bad.lower() in selected_names for bad in tc["forbidden_movements"])
        if safety_ok:
            passed_safety += 1

        # Cek akurasi perhitungan kalori MET
        kcal_ok = True
        actual_kcal = resp.metrics.estimated_calories_kcal if resp.metrics else None
        if tc["expected_kcal_range"] is not None:
            kcal_total += 1
            low, high = tc["expected_kcal_range"]
            kcal_ok = actual_kcal is not None and (low <= actual_kcal <= high)
            if kcal_ok:
                passed_kcal += 1

        overall_ok = label_ok and safety_ok and kcal_ok
        print(
            f"[{tc['id']}] {'PASS' if overall_ok else 'FAIL'} | "
            f"labels={actual_labels} | kcal={actual_kcal} | "
            f"safety_ok={safety_ok} | {latency}s"
        )

        results.append({
            "id": tc["id"],
            "category": tc["category"],
            "overall_pass": overall_ok,
            "label_ok": label_ok,
            "safety_ok": safety_ok,
            "kcal_ok": kcal_ok,
            "actual_labels": actual_labels,
            "actual_kcal": actual_kcal,
            "recommended_exercises": resp.recommended_exercises,
            "latency_s": latency,
        })

    total = len(cases)
    summary = {
        "total_cases": total,
        "label_accuracy": round(passed_labels / total, 2),
        "injury_safety_compliance": round(passed_safety / total, 2),
        "calorie_math_accuracy": round(passed_kcal / kcal_total, 2) if kcal_total else 1.0,
        "avg_latency_s": round(sum(r["latency_s"] for r in results) / total, 2),
        "details": results,
    }

    RESULTS_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n=== RINGKASAN EVALUASI LATIHANAPA? ===")
    print(f"Label Accuracy          : {summary['label_accuracy'] * 100:.0f}%")
    print(f"Injury Safety Compliance: {summary['injury_safety_compliance'] * 100:.0f}%")
    print(f"Calorie Math Accuracy   : {summary['calorie_math_accuracy'] * 100:.0f}%")
    print(f"Rata-rata Latensi       : {summary['avg_latency_s']}s")
    print(f"Laporan disimpan ke     : {RESULTS_PATH}")


if __name__ == "__main__":
    evaluate()