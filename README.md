# LatihanApa? 

**"LatihanApa?": A Retrieval-Augmented AI Agent for Personalized Workout Recommendation with a Hallucination-Aware Labeling Mechanism**

Aplikasi asisten *home workout* berbasis LLM untuk semua level kebugaran (pemula, menengah, lanjutan) menggunakan peralatan seadanya di rumah (tanpa alat, tembok, kursi, botol air, handuk, matras). Sistem ini dirancang untuk meminimalkan halusinasi angka kalori serta memastikan keamanan cedera pengguna secara deterministik.

## Fitur Utama
- **Retrieval-Augmented Generation (RAG):** Mencari gerakan dari katalog *home workout* lokal (`data/workouts.json`) menggunakan ChromaDB dan Gemini Embeddings (`models/gemini-embedding-001`).
- **Deterministic Tools:**
  - `calculate_workout_metrics_tool`: Menghitung estimasi kalori terbakar memakai rumus standar $\text{MET} \times \text{Berat Badan (kg)} \times \text{Durasi (jam)}$ dari `data/met_values.json`.
  - `check_injury_safety_tool`: Memvalidasi kontraindikasi gerakan terhadap riwayat cedera pengguna.
- **Session Memory:** Menyimpan konteks percakapan per `session_id` menggunakan LangGraph `MemorySaver`.
- **Hallucination-Aware Labeling Mechanism:** Melabeli setiap respons secara deterministik lewat Pydantic (`VERIFIED_WORKOUT`, `METRICS_CALCULATED`, `PARTIAL_ESTIMATE`, atau `UNVERIFIED_FALLBACK`).

## Tech Stack
- **Backend API:** FastAPI + Uvicorn + Pydantic
- **AI Orchestration:** LangChain + LangGraph + Google Gemini (`gemini-2.5-flash`)
- **Vector Database:** ChromaDB
- **Frontend UI:** Streamlit
- **Observability (Opsional):** LangSmith

## Struktur Proyek
```text
latihan-apa/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI endpoints (/recommend, /health)
│   ├── schemas.py       # Pydantic models & ReliabilityLabel
│   ├── rag.py           # Chroma indexing & retrieval
│   ├── tools.py         # RAG search, MET calculator, & injury filter
│   ├── agent.py         # LangGraph ReAct Agent + MemorySaver + Label Guard
│   └── ui.py            # Streamlit frontend
├── data/
│   ├── workouts.json    # Katalog 12 gerakan home workout lintas level
│   └── met_values.json  # Tabel nilai MET per gerakan
├── eval/
│   ├── test_cases.json  # Skenario uji (normal, cedera, & out-of-DB)
│   └── run_eval.py      # Skrip evaluasi otomatis
├── .env.example
└── requirements.txt

```

## Cara Menjalankan

1. **Install dependencies**
```bash
python -m pip install -r requirements.txt

```


2. **Konfigurasi Environment**
Salin `.env.example` menjadi `.env`, lalu isi `GOOGLE_API_KEY` milikmu.
3. **Jalankan Backend FastAPI (Terminal 1)**
```bash
python -m uvicorn app.main:app --reload

```


Akses dokumentasi Swagger UI di `http://127.0.0.1:8000/docs`.
4. **Jalankan UI Streamlit (Terminal 2)**
```bash
python -m streamlit run app/ui.py

```


Akses aplikasi di `http://localhost:8501`.
5. **Jalankan Evaluasi Otomatis**
```bash
python -m eval.run_eval

```



```

```
