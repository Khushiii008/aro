# Aro — Your AI Workout Companion 🎙️

**A voice-first AI workout companion powered by Sarvam AI.**

Aro makes workout logging easier through natural speech. Members can report their workouts in English, Hindi, or Hinglish, while AI extracts structured workout information, validates it, and securely stores it.

Built for the **Sarvam AI Year-End Hackathon 2026**.

---

## 🚀 Project Overview

Traditional workout tracking requires manually entering exercises, sets, reps, and weights. This can interrupt the workout experience and make consistent tracking inconvenient.

Aro aims to make fitness tracking conversational.

Members simply speak about their workouts. Aro transcribes their speech, extracts workout details, checks for missing information, and saves validated records.

The long-term goal is to evolve Aro into an intelligent coaching companion that understands workout progress and provides safety-first recommendations.

## ✨ Features

### Phase 1 — Voice Transcription ✅

- Speech-to-text using **Sarvam Saaras v4**.
- Supports English, Hindi, and Hinglish.
- Automatic language detection.
- Handles Hindi-English code-mixed speech.
- Streamlit-based voice recording interface.

### Phase 2 — Workout Logging & Authentication ✅

**AI-powered workout extraction**
- Uses Sarvam LLM (`sarvam-105b`) to extract structured workout information.
- Identifies:
  - Exercise
  - Sets
  - Reps
  - Weight (kg)
- Returns structured JSON.
- Identifies missing and invalid workout information.
- Collects missing details before saving.

**Validation and storage**
- Python-based workout validation.
- Persistent workout storage using SQLite.
- Each workout is associated with its authenticated member.
- Members can view their workout history.
- Members can undo their latest workout.

**Authentication**
- Member and trainer registration.
- Login and logout.
- PBKDF2-based password hashing.
- Session-based authentication.
- Role-aware application access.

**Testing**
- 20 automated tests passing.

### Phase 3 — Coaching Intelligence 🚧

Currently in development.

Planned features:
- Analyze previous workout history.
- Recommend appropriate weight progression.
- Suggest rest periods.
- Detect pain reports and prioritize safety.
- Generate personalized coaching responses.
- Voice responses using Sarvam Bulbul TTS.

### Phase 4 — Trainer Dashboard & Deployment 📅

Planned features:
- Trainer dashboard.
- Monitor assigned members.
- Track workout progress.
- Identify inactivity and performance stalls.
- Deploy the application for public access.

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Backend logic |
| Streamlit | User interface |
| Sarvam Saaras v4 | Speech-to-text |
| Sarvam LLM (`sarvam-105b`) | Workout information extraction |
| SQLite | Database |
| python-dotenv | Environment configuration |
| unittest | Automated testing |

---

## 📁 Project Structure

```text
Aro/
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── AGENTS.md
│
├── assets/
│
├── backend/
│   ├── main.py
│   │
│   ├── database/
│   │   ├── db.py
│   │   ├── models.py
│   │   └── operations.py
│   │
│   ├── routes/
│   │   ├── trainer.py
│   │   ├── voice.py
│   │   └── workout.py
│   │
│   ├── services/
│   │   ├── coaching.py
│   │   ├── llm_parser.py
│   │   ├── speech_to_text.py
│   │   ├── text_to_speech.py
│   │   ├── safety.py
│   │   └── workout_engine.py
│   │
│   └── utils/
│       └── validators.py
│
├── frontend/
│   ├── member_app.py
│   └── trainer_dashboard.py
│
└── tests/
    ├── test_parser.py
    ├── test_safety.py
    ├── test_speech.py
    ├── test_workout.py
    ├── test_database.py
    ├── test_auth.py
    └── test_workouts.py
```

---

## ⚙️ Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/Khushiii008/aro.git
cd aro
```

### 2. Create a virtual environment

Python 3.12 is recommended.

```bash
py -3.12 -m venv .venv
```

Activate it on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a template.

Add your Sarvam API key:

```env
SARVAM_API_KEY=your_sarvam_api_key
```

Never commit your actual `.env` file or expose your API key publicly.

### 5. Run the application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal.

---

## 🧪 Running Tests

Run the automated test suite:

```bash
python -m unittest discover -s tests -v
```

The current test suite contains **20 passing tests** covering authentication, database operations, and workout functionality.

---

## 🏗️ Development Roadmap

| Phase | Description | Status |
|---|---|---|
| Phase 1 | Voice transcription | ✅ Completed |
| Phase 2 | Workout logging & authentication | ✅ Completed |
| Phase 3 | Coaching intelligence | 🚧 In progress |
| Phase 4 | Trainer dashboard & deployment | 📅 Upcoming |
| Phase 5 | Extended testing | 📅 Upcoming |
| Phase 6 | Final hackathon submission | 📅 Upcoming |

---

## 🔐 Safety Principles

Aro is designed around the following principles:

- Validate workout information before storing it.
- Never silently invent missing workout details.
- Keep user workout records associated with authenticated accounts.
- Protect API credentials.
- Pain reports must take priority over workout progression.
- Aro must not diagnose injuries or replace professional medical advice.

---

## 🏆 Hackathon

**Event:** Sarvam AI Year-End Hackathon 2026

**Track:** Hit the Gym

**Developer:** Solo project

**Repository:** [github.com/Khushiii008/aro](https://github.com/Khushiii008/aro)

---

## 📌 Current Progress

Phase 1 and Phase 2 are complete.

Aro can currently transcribe spoken workout updates, extract structured workout information, collect missing details, validate records, authenticate users, and store workout history.

Development is now focused on transforming Aro from a workout logging application into an intelligent, safety-first AI workout companion.

**Built with ❤️ using Sarvam AI.**
