# Aro — Your Personal AI Fitness Companion

**Your fitness journey, remembered. Your progress, understood.**

Aro is a voice-first AI fitness companion designed for people who work out independently. It helps users log workouts naturally, understand their progress, maintain consistency, and receive personalized feedback based on their fitness goals and workout history.

Built with Sarvam AI during the **Sarvam Year-End Hackathon 2026**.

## What Aro does

- **Voice-first workout logging:** Record workouts naturally in English, Hindi, or Hinglish.
- **Multilingual speech recognition:** Converts spoken workout updates into text using Sarvam Saaras.
- **Structured workout extraction:** Uses Sarvam 105B to extract exercise names, sets, reps, and weights.
- **Personalized AI coaching:** Provides cautious, goal-aware feedback using workout history and fitness profiles.
- **Fitness profiles:** Stores goals, experience level, weekly workout targets, session duration, and available equipment.
- **Progress tracking:** Displays workout history, exercise-specific performance charts, and personalized insights.
- **Consistency monitoring:** Tracks workout patterns against weekly targets over time.
- **Long-term performance trends:** Compares exercise performance across sessions using historical data.
- **Inactivity detection:** Identifies gaps in recorded workout activity without making assumptions about unlogged exercise.
- **Stalled progress detection:** Highlights potentially stable performance patterns when sufficient historical data exists.
- **Voice responses:** Uses Sarvam Bulbul to deliver coaching feedback through speech.
- **Workout safety:** Detects reported pain and pauses progression-related coaching for safety review.

## Built with

| Technology | Purpose |
|---|---|
| Python | Backend logic and validation |
| Streamlit | Application interface |
| SQLite | User profiles and workout history |
| Sarvam Saaras v4 | Speech-to-text |
| Sarvam 105B | Workout transcript parsing |
| Sarvam Bulbul v3 | Text-to-speech |
| Pytest | Automated testing |

## How it works

```text
User speaks a workout update
          ↓
Sarvam Saaras — Speech to Text
          ↓
Sarvam 105B — Structured Extraction
          ↓
Python — Validation and Safety Checks
          ↓
SQLite — Workout History
          ↓
Coaching and Long-Term Progress Insights
          ↓
Sarvam Bulbul — Voice Response
```

The LLM extracts information, while Python remains responsible for validation, safety decisions, workout logic, and progress calculations.

## Project structure

```text
Aero/
├── app.py
├── requirements.txt
├── .env.example
├── AGENTS.md
├── assets/
├── backend/
│   ├── database/
│   ├── routes/
│   ├── services/
│   └── utils/
├── frontend/
│   ├── member_app.py
│   └── trainer_dashboard.py
└── tests/
```

## Getting started

### 1. Clone the repository

```bash
git clone https://github.com/Khushiii008/aro.git
cd aro
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file using `.env.example` and add your Sarvam API credentials.

Keep your API keys private. Never commit `.env` to GitHub.

### 5. Run the application

```bash
streamlit run app.py
```

## Testing

Run the automated test suite:

```bash
pytest -q
```

**Latest reported result: 140 tests passed.**

Tests cover workout parsing, validation, authentication, member-specific data access, safety handling, coaching, speech services, progress insights, consistency monitoring, performance trends, inactivity, and long-term feedback.

## Development progress

| Phase | Focus | Status |
|---|---|---|
| 1 | Voice input and transcription | Complete |
| 2 | Workout extraction, authentication and logging | Complete |
| 3 | AI coaching, safety and progress tracking | Complete |
| 4 | Personal fitness profiles and personalized insights | Complete |
| 5 | Long-term monitoring and progress intelligence | Complete |
| 6 | UI polish, final testing and hackathon readiness | In progress |

## Safety principles

- Pain reports take priority over progression suggestions.
- Workout entries are validated before being saved.
- Historical weight changes alone are not treated as proof of fitness improvement.
- Insufficient data is acknowledged instead of producing misleading conclusions.
- Aro does not diagnose injuries or replace professional medical advice.

## Project

**GitHub:** https://github.com/Khushiii008/aro

**Built for:** Sarvam Year-End Hackathon 2026

Aro is an ongoing project. Features and reliability are being refined as development progresses.
