import os
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="LatihanApa?", page_icon="🏋️", layout="centered")
st.title("🏋️ LatihanApa?")
st.caption("Home Workout Recommendation Agent with Hallucination-Aware Labeling")

with st.sidebar:
    st.header("Profil Latihan")
    session_id = st.text_input("Session ID", value="user-001")
    level = st.selectbox("Level Kebugaran", ["pemula", "menengah", "lanjutan"])
    weight_kg = st.number_input("Berat Badan (kg)", min_value=30.0, max_value=200.0, value=60.0)
    equipment = st.multiselect(
        "Alat Seadanya di Rumah",
        ["tanpa alat", "tembok", "kursi", "botol air", "handuk", "matras"],
        default=["tanpa alat", "kursi"],
    )
    injuries_raw = st.text_input("Riwayat Cedera (pisahkan koma)", placeholder="contoh: cedera lutut")
    injuries = [i.strip() for i in injuries_raw.split(",") if i.strip()]

    if st.button("Reset Chat"):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []


def render_labels(labels: list[str], note: str) -> None:
    badge_map = {
        "VERIFIED_WORKOUT": "🟢 VERIFIED_WORKOUT",
        "METRICS_CALCULATED": "🟢 METRICS_CALCULATED",
        "PARTIAL_ESTIMATE": "🟡 PARTIAL_ESTIMATE",
        "UNVERIFIED_FALLBACK": "🔴 UNVERIFIED_FALLBACK",
    }
    st.markdown(" ".join(f"`{badge_map.get(lbl, lbl)}`" for lbl in labels))
    if "UNVERIFIED_FALLBACK" in labels:
        st.warning(note)
    elif "PARTIAL_ESTIMATE" in labels:
        st.info(note)
    else:
        st.success(note)


def render_workout(data: dict) -> None:
    render_labels(data.get("reliability_labels", []), data.get("verification_note", ""))
    st.subheader(data.get("program_title", "Rekomendasi Latihan"))

    if data.get("recommended_exercises"):
        st.markdown("**Gerakan yang Dipilih:**")
        for i, ex in enumerate(data["recommended_exercises"]):
            sr = data["sets_and_reps"][i] if i < len(data.get("sets_and_reps", [])) else ""
            st.markdown(f"- **{ex}** {f'({sr})' if sr else ''}")

    if data.get("steps"):
        st.markdown("**Panduan Pelaksanaan:**")
        st.markdown("\n".join(f"{i}. {step}" for i, step in enumerate(data["steps"], 1)))

    metrics = data.get("metrics")
    if metrics:
        c1, c2 = st.columns(2)
        c1.metric("Total Durasi", f"{metrics.get('total_duration_min', 0)} menit")
        c2.metric("Estimasi Kalori Terbakar", f"{metrics.get('estimated_calories_kcal', 0)} kkal")
        if metrics.get("missing_movements"):
            st.caption(f"Belum ada di tabel MET: {', '.join(metrics['missing_movements'])}")


for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.write(msg["content"])
        else:
            render_workout(msg["content"])

if prompt := st.chat_input("Mau latihan apa hari ini di rumah?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Menyusun program & menghitung kalori MET..."):
            try:
                resp = requests.post(
                    f"{API_URL}/recommend",
                    json={
                        "session_id": session_id,
                        "query": prompt,
                        "weight_kg": weight_kg,
                        "level": level,
                        "equipment": equipment,
                        "injuries": injuries,
                    },
                    timeout=60,
                )
                resp.raise_for_status()
                data = resp.json()
                render_workout(data)
                st.session_state.messages.append({"role": "assistant", "content": data})
            except requests.RequestException as err:
                st.error(f"Gagal menghubungi API: {err}")