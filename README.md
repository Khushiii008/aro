# Aro — Your Personal AI Fitness Companion

**Your fitness journey, remembered. Your progress, understood.**

Aro is a voice-first AI fitness companion designed to help individuals track workouts, understand their progress and receive personalized, safety-conscious fitness guidance.

Instead of manually logging every exercise, users can speak naturally in English, Hindi or Hinglish. Aro converts their speech into structured workout data, remembers their fitness journey and provides feedback based on their goals and recorded history.

Built with Python, Streamlit and Sarvam AI for the **Sarvam AI Year-End Hackathon 2026**.

---

## Features

### 1. Voice-Based Workout Logging
- Speech-to-text using Sarvam Saaras v4.
- Supports English, Hindi and Hinglish.
- Extracts exercise names, sets, repetitions and weights using Sarvam LLM.
- Validates extracted workout information using Python.
- Supports incomplete-entry handling and correction.

### 2. Authentication and Workout Management
- Member and trainer authentication.
- Secure password hashing using PBKDF2.
- Member-specific workout records.
- Workout history and undo functionality.
- SQLite database for persistent storage.

### 3. AI-Powered Coaching
- Workout feedback based on recorded history.
- Deterministic Python-based coaching decisions.
- Safety-aware progression recommendations.
- Multilingual coaching explanations.
- Voice responses using Sarvam Bulbul v3.

### 4. Safety and Validation
- English, Hindi and Hinglish pain detection.
- Negation-aware pain detection.
- Safety checks take priority over progression decisions.
- Suspicious weight-entry warnings and confirmation.
- No medical diagnosis or automatic unsafe progression.

### 5. Workout Progress Tracking
- Exercise-specific performance charts.
- Chronological workout history.
- Member-specific progress tracking.
- Undo-aware history updates.
- Transparent handling of insufficient data.

### 6. Personal Fitness Profiles
Members can create and update optional personal fitness profiles containing:

- Primary fitness goal.
- Experience level.
- Weekly workout target.
- Preferred session duration.
- Available equipment.

Profiles are member-specific and used to contextualize coaching and progress insights.

### 7. Personalized Progress Insights
Aro generates deterministic insights using recorded workout history and profile information.

- Workout consistency compared with weekly targets.
- Exercise performance comparisons over time.
- Goal-aware progress explanations.
- Four-week consistency analysis.
- Transparent messages when historical data is insufficient.

Aro does not treat increased weight alone as proof of overall fitness improvement.

---

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | Streamlit |
| Backend | Python |
| Database | SQLite |
| Speech-to-Text | Sarvam Saaras v4 |
| LLM | Sarvam 105B |
| Text-to-Speech | Sarvam Bulbul v3 |
| Authentication | PBKDF2 |
| Data Validation | Python |
| Testing | Pytest |

---

## Architecture

```text
Member
  |
  v
Voice Input (Streamlit)
  |
  v
Sarvam Saaras v4
(Speech-to-Text)
  |
  v
Sarvam LLM
(Workout Information Extraction)
  |
  v
Python Validation & Safety
  |
  v
SQLite Database
  |
  +---- Workout History
  |
  +---- Personal Fitness Profiles
  |
  v
Coaching & Progress Insights
  |
  v
Sarvam Bulbul v3
(Text-to-Speech)
  |
  v
Personalized Voice & Text Response
```

**Design principle:** AI handles language understanding, while Python remains responsible for validation, safety rules and workout progression decisions.

---

## Project Structure

```text
Aero/
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── AGENTS.md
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
│   │   ├── workout.py
│   │   └── profile.py
│   │
│   ├── services/
│   │   ├── coaching.py
│   │   ├── llm_parser.py
│   │   ├── speech_to_text.py
│   │   ├── text_to_speech.py
│   │   ├── safety.py
│   │   ├── workout_engine.py
│   │   ├── workout_progress.py
│   │   └── progress_insights.py
│   │
│   └── utils/
│       └── validators.py
│
├── frontend/
│   ├── member_app.py
│   └── trainer_dashboard.py
│
└── tests/
    └── ...
```

---

## Getting Started

### Prerequisites
- Python 3.12
- Sarvam AI API key

### 1. Clone the repository

```bash
git clone https://github.com/Khushiii008/aro.git
cd aro
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows**
```bash
.venv\Scripts\activate
```

**macOS/Linux**
```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Add your Sarvam API key:

```env
SARVAM_API_KEY=your_api_key_here
```

Never commit your `.env` file or expose API credentials.

### 5. Run the application

```bash
streamlit run app.py
```

---

## Testing

Run the automated test suite:

```bash
pytest -q
```

**Latest verified result: 93 tests passed.**

The tests cover authentication, workout parsing, database operations, member isolation, safety detection, coaching, speech services, progress tracking, fitness profiles and progress insights.

---

## Development Roadmap

| Phase | Focus | Status |
|---|---|---|
| Phase 1 | Voice Input & Transcription | Complete |
| Phase 2 | Workout Extraction, Authentication & Logging | Complete |
| Phase 3 | AI Coaching, Safety, TTS & Progress Tracking | Complete |
| Phase 4 | Personalization & Progress Insights | Complete |
| Phase 5 | Long-Term Monitoring | Planned |
| Phase 6 | Final UI Polish, Testing & Deployment | Planned |

---

## Safety Principles

- User safety takes priority over workout progression.
- Pain detection pauses progression recommendations.
- Workout information is validated before being stored.
- Coaching decisions rely on recorded information.
- Missing data is acknowledged rather than fabricated.
- Aro does not diagnose injuries or medical conditions.

---

## Current Status

Aro is an actively developed hackathon project. Phases 1–4 have been implemented, with long-term monitoring and final readiness remaining on the roadmap.

**Repository:** https://github.com/Khushiii008/aro

**Built with Sarvam AI for the Sarvam Year-End Hackathon 2026.**
