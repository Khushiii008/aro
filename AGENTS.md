# Project Instructions

## Project
aro is a voice-first AI workout companion built with Python 3.12, a Streamlit frontend, Sarvam AI for speech-to-text, LLM processing, and text-to-speech, and a SQLite database with a Python backend.

## Architecture
- `frontend/`: member app and trainer dashboard
- `backend/routes/`: application routes
- `backend/services/`: Sarvam integrations, workout intelligence, and safety
- `backend/database/`: database operations and models
- `backend/utils/`: validation
- `tests/`: automated tests

## Development Rules
- Keep code modular and readable; prefer simple, reliable implementations over unnecessary complexity.
- Use the LLM to extract structured information. Python validates that information and controls workout decisions.
- Pain reports override workout progression. Never diagnose injuries.
- Never expose API keys, and do not read `.env` unnecessarily.
- Never commit secrets or local databases.
- Make only changes explicitly requested.
- Explain important implementation decisions.
