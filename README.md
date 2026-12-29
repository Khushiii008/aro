# Aro — Your Personal AI Fitness Companion

**Your fitness journey, remembered. Your progress, understood.**

People who train on their own often have workout notes scattered across apps, notebooks, or memory. That makes it hard to see what changed over time or get advice grounded in the sessions they actually completed. Aro brings workout logging, history, and coaching into one continuous record.

Aro is a personal AI fitness companion built with Streamlit and Python. Members can log a workout by speaking naturally in English, Hindi, or Hinglish, or enter it manually. Aro validates each entry, saves it to the member's history, and uses that history and an optional fitness profile to inform progress views and coaching. Workout decisions and safety checks stay in deterministic Python code.

> Built for the **Sarvam Year-End Hackathon 2026**, with Sarvam AI services for speech recognition, workout extraction, and coaching audio.

## 🚀 Live Demo

[**Open the Aro live demo**](https://khushiii008-aro-app-ttuwa9.streamlit.app/)

## Key features

- **Voice workout entry:** Record a short workout update in English, Hindi, or Hinglish.
- **Manual workout entry:** Enter an exercise, sets, reps, weight in kilograms, and an optional pain or discomfort note.
- **Review before saving:** Check extracted or entered details, correct missing values, and confirm the workout.
- **Workout history:** Keep a member-scoped record of saved workouts, with an option to undo the latest entry.
- **Progress views:** Review recorded workouts, per-exercise weight charts, long-term performance patterns, and weekly consistency.
- **Personal fitness profile:** Optionally record a primary goal, experience level, weekly workout target, preferred session duration, and available equipment.
- **Personalized coaching:** Use the current workout, matching history, and profile context to provide cautious feedback. Aro does not increase training load from an LLM response.
- **Safety awareness:** Screen workout text and optional notes for pain and potential emergency symptoms. Pain pauses progression recommendations; emergency signals receive immediate guidance.
- **Member and trainer roles:** Member workout and profile data are restricted to member accounts. Trainer accounts currently receive an informational welcome screen.

## End-to-end workflow

1. A member signs in or creates a member account.
2. The member chooses **Voice recording** or **Manual entry**.
3. For voice, Aro records audio in the Streamlit app. For manual entry, the member supplies exercise details directly.
4. Voice audio is transcribed by Saaras v4. For voice entries only, the transcript is sent to Sarvam 105B to extract exercise, sets, reps, and weight.
5. Python normalizes the exercise name and validates workout fields. A deterministic safety check evaluates the transcript or manual entry and pain note.
6. Aro shows a review before confirmation. A member can correct missing workout fields. Potential emergency signals stop the voice parsing path and prevent workout saving.
7. Confirmed, valid workouts are saved to SQLite under the authenticated member.
8. Coaching uses the saved workout, that member's matching history, and their optional profile. Bulbul v3 can speak the coaching explanation aloud.
9. Progress and history views summarize recorded sessions over time.

Manual entry does not call Saaras or the workout extraction model. It shares the same Python validation, safety, saving, and coaching path as voice entry.

## Sarvam AI integrations

| Service | Where it is used | Role in Aro |
|---|---|---|
| **Saaras v4** | `backend/services/speech_to_text.py`, called by `backend/routes/voice.py` | Transcribes the member's recorded WAV audio. The integration requests codemix recognition for English, Hindi, and Hinglish and carries Saaras language metadata forward. |
| **Sarvam 105B** | `backend/services/llm_parser.py`, called by `backend/routes/voice.py` | Receives the transcript and extracts a JSON workout record with exercise, sets, reps, and weight. Python validates the result before it can be saved. |
| **Bulbul v3** | `backend/services/text_to_speech.py`, called from `app.py` after coaching is generated | Converts the coaching explanation to WAV audio. Aro requests English or Hindi speech based on the selected coaching language. |

Sarvam 105B does not decide whether a workout is valid, determine safety, or calculate progress. Those decisions are made by the application code.

## Technology stack

- **Python 3.12** — application, validation, safety, and progress logic
- **Streamlit** — member and trainer-facing interface
- **SQLite** — local user, profile, and workout storage
- **Sarvam AI Python SDK (`sarvamai`)** — Saaras, Sarvam 105B, and Bulbul integrations
- **python-dotenv** — local environment configuration
- **Python `unittest`** — automated test suite

## Architecture overview

```text
Streamlit app (`app.py`)
        |
        +-- Voice route -------- Saaras v4 -------- Sarvam 105B
        +-- Manual review ------ Python validation and safety
        +-- Workout/progress/profile routes
        |                         |
        |                       SQLite
        |
        +-- Coaching decision -- deterministic Python engine
                   |
                   +-- coaching text -- Bulbul v3 audio (optional)
```

The LLM extracts workout fields from voice transcripts. It does not control workout calculations or safety decisions. Workout history and profiles are accessed using the authenticated member's ID.

## Project structure

```text
.
├── app.py
├── requirements.txt
├── .env.example
├── backend/
│   ├── database/       # SQLite setup and data operations
│   ├── routes/         # Voice, workout, profile, progress, trainer routes
│   ├── services/       # Sarvam clients, coaching, safety, progress logic
│   └── utils/          # Validation and exercise-name normalization
└── tests/              # Automated unittest suite
```

## Local setup

### 1. Create and activate a virtual environment

Python 3.12 is the project target.

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
source .venv/bin/activate
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Configure the Sarvam API key

Copy `.env.example` to `.env` and replace the placeholder with a Sarvam API key:

```dotenv
SARVAM_API_KEY=your_sarvam_api_key_here
```

`SARVAM_API_KEY` is used for Saaras transcription, Sarvam 105B extraction, and Bulbul speech. Keep `.env` private; it is ignored by Git. Without a key, the app can still be opened and manual workout entry remains available, but Sarvam-powered voice processing and spoken coaching require configuration.

## Run Aro

From the repository root:

```bash
streamlit run app.py
```

The app initializes its SQLite database locally on first run. Register a member account to use workout logging, progress, history, and profile features. Trainer accounts currently see the trainer welcome screen.

## Run automated tests

The test suite uses Python's standard library `unittest` runner:

```bash
python -m unittest discover -s tests
```

## Safety design and limitations

- Workout fields are validated in Python before saving.
- Pain and injury language is screened deterministically in workout text and optional manual notes. A detected pain report displays guidance and pauses progression recommendations.
- Potential emergency symptoms receive a prominent message to stop exercise and seek immediate assistance. The message includes India's emergency number, **112**.
- Aro does not diagnose a condition or prescribe medication or treatment. Emergency and pain detection uses language patterns and can miss unfamiliar wording, transcription errors, or context. It is not a substitute for medical assessment or emergency services.
- Progress summaries describe recorded data. Missing workout records do not prove that a person did not exercise, and logged weight alone is not treated as overall fitness progress.

## Screenshots

Screenshots are not included yet. Add current application captures here before submission:

| Screen | Screenshot |
|---|---|
| Member workout review | *Screenshot placeholder* |
| Progress and history | *Screenshot placeholder* |
| Profile | *Screenshot placeholder* |
| Trainer welcome | *Screenshot placeholder* |

## Implemented and possible future work

**Implemented:** local Streamlit application, member accounts, voice and manual workout entry, member-specific SQLite history and profiles, deterministic validation and safety checks, progress summaries, coaching, and optional spoken coaching.

**Possible future work (not implemented):** hosted deployment, wearable integrations, and expanded trainer workflows. Aro currently has no trainer dashboard or wearable sync.

## Hackathon and Sarvam attribution

Aro was built for the **Sarvam Year-End Hackathon 2026**. It uses Sarvam AI's Saaras v4 for speech-to-text, Sarvam 105B for natural-language workout extraction, and Bulbul v3 for text-to-speech coaching, as described above.
