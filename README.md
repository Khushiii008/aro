# Aro 🎙️

**A voice-first AI workout companion powered by Sarvam AI.**

> 🚧 **Status: Work in Progress**
>
> Aro is currently under active development as part of the Sarvam Year-End Hackathon 2026. Phase 1 (Voice-to-Text) is complete. Additional features are being developed.

## 💡 About the Project

Aro aims to make workout tracking more natural and accessible through voice interactions.

Instead of manually entering every workout detail, users will be able to speak their workout updates. Aro will process this information, maintain workout records, and provide personalized, rule-based workout guidance.

The project also aims to provide trainers with a dashboard to monitor member progress and identify important updates.

## ✨ Development Progress

### Phase 1 — Voice-to-Text <sup>Completed</sup>

- Streamlit-based audio recording interface.
- Sarvam Saaras v4 integration for speech recognition.
- Automatic language detection.
- Support for English, Hindi, and Hinglish.
- Audio transcription displayed in the application.

### Upcoming Features — In Progress

- Structured workout logging using Sarvam LLM.
- Workout data validation and SQLite storage.
- Workout progression and rest recommendations.
- Pain-report detection and safety checks.
- Sarvam Bulbul text-to-speech responses.
- Member authentication and role-based access.
- Trainer dashboard for member progress monitoring.

## 🛠️ Tech Stack

- **Language:** Python 3.12
- **Frontend:** Streamlit
- **AI / Speech:** Sarvam AI (Saaras)
- **Database:** SQLite (planned/in development)
- **Version Control:** Git and GitHub

## 📁 Project Structure

```text
Aero/
├── app.py
├── backend/
│   ├── database/
│   ├── routes/
│   ├── services/
│   └── utils/
├── frontend/
├── assets/
├── data/
├── tests/
├── requirements.txt
├── .env.example
└── AGENTS.md
```

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/Khushiii008/aro.git
cd aro
```

### 2. Create and activate a virtual environment

```bash
py -3.12 -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your API key

Create a `.env` file in the project root:

```env
SARVAM_API_KEY=your_api_key_here
```

Get your API key from [Sarvam AI](https://dashboard.sarvam.ai/).

### 5. Run the application

```bash
streamlit run app.py
```

## 🗺️ Roadmap

Aro is being developed incrementally:

- [x] Phase 1: Voice-to-Text
- [ ] Phase 2: Voice-based Workout Logging
- [ ] Phase 3: AI Workout Coaching
- [ ] Phase 4: Authentication and Trainer Dashboard
- [ ] Phase 5: Testing and Refinement
- [ ] Phase 6: Deployment and Final Submission

## 🤝 Built For

**Sarvam Year-End Hackathon 2026**

Track: Hit the Gym

---

*Built step by step. Still in progress. 🚀*
