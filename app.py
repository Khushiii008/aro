import streamlit as st
from dotenv import load_dotenv
import os

from backend.routes.voice import process_voice_workout


load_dotenv()
api_key = os.getenv("SARVAM_API_KEY")

st.set_page_config(page_title="Aro Voice Transcription", page_icon="\U0001F399\ufe0f")
st.title("Aro Voice Transcription")
st.write("Record a workout update and view its transcription.")

recording = st.audio_input("Record your voice")

if recording is not None:
    st.audio(recording)

if recording is not None and st.button("Transcribe recording"):
    audio_bytes = recording.getvalue()

    if not audio_bytes:
        st.error("The recording is empty. Please record again.")
    elif not api_key:
        st.error("Sarvam API key is missing. Set SARVAM_API_KEY in your environment or .env file.")
    else:
        try:
            with st.spinner("Processing audio..."):
                result = process_voice_workout(audio_bytes, api_key)
        except Exception:
            st.error("Audio processing failed. Please try again.")
        else:
            if result.get("transcript"):
                st.subheader("Transcript")
                st.write(result["transcript"])

            if result.get("workout_data") is not None:
                st.subheader("Extracted workout data")
                st.json(result["workout_data"])

            validation = result.get("validation_result")
            if validation is not None:
                errors = validation.get("errors", {})
                missing_fields = validation.get("missing_fields", [])

                if errors:
                    st.error("Validation errors:")
                    for field, message in errors.items():
                        st.write(f"- {field}: {message}")

                if missing_fields:
                    st.warning("Missing workout information: " + ", ".join(missing_fields))

                if validation.get("is_valid") and validation.get("is_complete"):
                    st.success("Workout data passed validation.")

            if result.get("error"):
                st.error(result["error"])
            elif not result.get("transcript"):
                st.info("No speech was detected. Please record again.")
