# Aro — Your Personal AI Fitness Companion 🎙️

**Your fitness journey, remembered. Your progress, understood.**

Aro is a multilingual, voice-first AI fitness companion powered by Sarvam AI. It helps individuals record workouts naturally, track their performance, monitor progress and receive ongoing, safety-conscious coaching.

Instead of manually entering every workout detail, users can simply speak in **English, Hindi or Hinglish**. Aro converts their speech into structured workout records and uses their recorded history to provide cautious, explainable feedback.

Built for the **Sarvam AI Year-End Hackathon 2026**.

---

## 🚀 Project Vision

Fitness progress is more than completing individual workouts. It involves consistency, understanding performance changes, remembering previous sessions and making informed decisions over time.

People who exercise independently often have to manage these things themselves.

Aro aims to make that journey easier through a personal AI companion that:

- Remembers workout history.
- Tracks exercise-specific performance.
- Helps users understand progress patterns.
- Monitors workout consistency as the product evolves.
- Provides ongoing guidance based on recorded information.
- Prioritizes safety over aggressive progression.

**Aro is designed to complement a person's fitness journey, not replace human trainers or medical professionals.**

---

## ✨ Features

### Phase 1 — Voice Transcription <badge color="success">Complete</badge>

Powered by **Sarvam Saaras v4**.

- Speech-to-text transcription.
- English, Hindi and Hinglish support.
- Automatic language detection.
- Hindi-English code-mixed speech handling.
- Voice recording through the Streamlit interface.

### Phase 2 — Workout Extraction, Authentication & Logging <badge color="success">Complete</badge>

**AI-powered workout extraction**

- Uses Sarvam LLM (`sarvam-105b`) to extract structured workout information.
- Identifies exercise, sets, reps and weight.
- Converts natural speech into structured JSON.
- Detects missing or invalid workout information.
- Requests missing details before saving.

**Authentication and storage**

- Member and trainer registration.
- Login and logout.
- PBKDF2-based password hashing.
- Session-based authentication.
- SQLite-based persistent workout storage.
- Member-scoped workout history.
- Undo the latest workout entry.

### Phase 3 — Coaching Intelligence & Progress Monitoring <badge color="success">Complete</badge>

This phase transforms Aro from a workout logging application into an intelligent, safety-conscious fitness companion.

**1. Safety-aware workout processing**

- Detects pain-related expressions in English, Hindi and Hinglish.
- Handles negation to reduce false pain detection.
- Identifies mentioned body parts.
- Flags ambiguous pain reports for safety review.
- Python-based safety checks remain authoritative over AI-generated output.
- Pauses workout progression when a safety review is required.
- Does not diagnose injuries or prescribe treatment.

**2. Rule-based coaching engine**

- Retrieves the authenticated member's workout history.
- Uses previous workout records to provide context.
- Explains when more workout information is needed.
- Avoids recommending weight increases based solely on historical numbers.
- Prioritizes safety before progression.
- Does not invent workout data or unsupported performance improvements.

**3. Multilingual AI coaching**

- Coaching explanations in English, Hindi and Hinglish.
- Language selection using transcription metadata and language cues.
- Conversational Hinglish responses.
- Coaching explanations grounded in available workout information.

**4. Voice responses using Sarvam Bulbul**

- Text-to-speech using `bulbul:v3`.
- English and Hindi voice output.
- Speaks the same coaching explanation displayed in the application.
- Audio caching to avoid unnecessary repeated generation.

**5. Workout progress monitoring**

- Exercise-specific weight selection.
- Chronological workout weight charts.
- Recent workout history table.
- Member-scoped progress data.
- Empty-history and insufficient-data handling.
- Charts display recorded weights, not an overall measure of fitness.

**6. Suspicious-weight confirmation**

- Flags unusually high workout weights.
- Detects unusually large increases compared with the member's previous recorded weight for the same exercise.
- Allows users to confirm or correct an entry.
- Does not silently modify or clamp entered values.

**Testing**

- 71 automated tests passing.
- Coverage across safety detection, coaching, voice processing, TTS, workout validation, progress tracking and authentication-related functionality.

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application and backend logic |
| Streamlit | User interface |
| Sarvam Saaras v4 | Speech-to-text |
| Sarvam LLM (`sarvam-105b`) | Workout information extraction |
| Sarvam Bulbul (`bulbul:v3`) | Text-to-speech |
| SQLite | Persistent database |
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
│   │   ├── workout_engine.py
│   │   └── workout_progress.py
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
    ├── test_workouts.py
    ├── test_text_to_speech.py
    ├── test_progress.py
    ├── test_voice.py
    └── test_weight_validation.py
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

**Current status: 71 passing automated tests.**

The test suite covers workout extraction, validation, authentication, database operations, voice processing, safety detection, coaching logic, text-to-speech, progress tracking and suspicious-weight confirmation.

---

## 🗺️ Development Roadmap

| Phase | Description | Status |
|---|---|---|
| Phase 1 | Voice transcription using Saaras | ✅ Complete |
| Phase 2 | Workout extraction, authentication and logging | ✅ Complete |
| Phase 3 | Coaching intelligence, safety, TTS and progress monitoring | ✅ Complete |
| Phase 4 | Personal fitness profiles and goal-aware coaching | 🚧 Next |
| Phase 5 | Long-term monitoring, consistency and progress insights | 📅 Planned |
| Phase 6 | UI refinement, final testing, deployment and hackathon readiness | 📅 Planned |

*The roadmap may evolve as the product is tested and refined.*

---

## 🔐 Safety Principles

Aro follows these principles:

- Validate workout information before storing it.
- Never silently invent missing workout details.
- Keep workout records scoped to authenticated members.
- Protect API credentials.
- Treat pain reports as a priority over workout progression.
- Never recommend progression solely from historical numbers.
- Avoid diagnosing injuries or replacing professional medical advice.
- Make coaching explanations understandable and grounded in available data.

---

## 🏆 Hackathon

**Event:** Sarvam AI Year-End Hackathon 2026

**Track:** Hit the Gym

**Developer:** Solo project

**Repository:** https://github.com/Khushiii008/aro

**Built using:** Sarvam AI

---

## 📌 Current Progress

Phases 1, 2 and 3 are complete.

Aro currently supports:

- Multilingual voice-based workout transcription.
- AI-powered workout information extraction.
- Member authentication and workout history.
- Safety-aware coaching and pain detection.
- English, Hindi and Hinglish coaching explanations.
- Voice responses through Sarvam Bulbul.
- Exercise-specific progress charts.
- Suspicious-weight confirmation.
- 71 passing automated tests.

The next development milestone is **personalization**: helping Aro understand individual fitness goals and connect those goals with workout history and progress over time.

**Aro — Your fitness journey, remembered. Your progress, understood.**

Built with ❤️ using Sarvam AI.
