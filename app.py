import streamlit as st
from dotenv import load_dotenv
import os

from backend.services.speech_to_text import transcribe_audio


load_dotenv()
api_key = os.getenv("SARVAM_API_KEY")

st.set_page_config(page_title="Aro Voice Transcription", page_icon="🎙️")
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
            with st.spinner("Transcribing audio..."):
                result = transcribe_audio(audio_bytes, api_key)
        except Exception:
            st.error("Transcription failed. Please try again.")
        else:
            if result["transcript"]:
                st.subheader("Transcript")
                st.write(result["transcript"])

                st.write("Detected language:", result["language_code"])
                st.write("Language confidence:", result["language_probability"])
            else:
                st.info("No speech was detected. Please record again.")