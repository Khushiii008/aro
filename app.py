import os

import streamlit as st
from dotenv import load_dotenv

from backend.database.db import initialize_database
from backend.database.operations import (
    authenticate_user,
    get_workout_history,
    register_user,
    save_workout,
    undo_last_workout,
)
from backend.routes.voice import process_voice_workout
from backend.utils.validators import validate_workout_data


WORKOUT_FIELDS = ("exercise", "sets", "reps", "weight_kg")


st.set_page_config(page_title="Aro Voice Workout", page_icon="\U0001F399\ufe0f")

try:
    initialize_database()
except Exception:
    st.error("The database could not be initialized. Please try again later.")
    st.stop()

load_dotenv()
api_key = os.getenv("SARVAM_API_KEY")

user = st.session_state.get("authenticated_user")
if not isinstance(user, dict) or not {"id", "username", "role"} <= user.keys():
    st.title("Aro")
    st.write("Sign in or create an account to use the voice workout companion.")

    screen = st.radio("Account", ("Log in", "Register"), horizontal=True)

    if screen == "Log in":
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log in")

        if submitted:
            try:
                authenticated_user = authenticate_user(username, password)
            except ValueError as exc:
                st.error(str(exc))
            except Exception:
                st.error("Login is temporarily unavailable. Please try again.")
            else:
                if authenticated_user is None:
                    st.error("Username or password is incorrect.")
                else:
                    st.session_state["authenticated_user"] = {
                        "id": authenticated_user["id"],
                        "username": authenticated_user["username"],
                        "role": authenticated_user["role"],
                    }
                    st.rerun()

    else:
        with st.form("registration_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            role = st.selectbox("Register as", ("member", "trainer"))
            submitted = st.form_submit_button("Create account")

        if submitted:
            try:
                user_id = register_user(username, password, role)
            except ValueError as exc:
                st.error(str(exc))
            except Exception:
                st.error("Registration is temporarily unavailable. Please try again.")
            else:
                if user_id is None:
                    st.error("That username is already registered. Choose another.")
                else:
                    st.success("Account created. You can now log in.")

    st.stop()

st.title("Aro Voice Workout")
st.write(f"Signed in as **{user['username']}** ({user['role']}).")
if st.button("Log out"):
    st.session_state.pop("pending_workout", None)
    st.session_state.pop("voice_result", None)
    st.session_state.pop("authenticated_user", None)
    st.rerun()

if user["role"] != "member":
    st.info("Workout recording and history are available to member accounts.")
    st.stop()

st.write("Record a workout update and view its transcription and extracted details.")
recording = st.audio_input("Record your voice")

if recording is not None:
    st.audio(recording)

if recording is not None and st.button("Process recording"):
    st.session_state.pop("voice_result", None)
    st.session_state.pop("pending_workout", None)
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
            result = {
                "transcript": None,
                "workout_data": None,
                "validation_result": None,
                "error": "Audio processing failed. Please try again.",
            }

        st.session_state["voice_result"] = result
        validation = result.get("validation_result")
        workout_data = result.get("workout_data")
        if (
            isinstance(workout_data, dict)
            and validation is not None
            and validation.get("is_valid")
            and validation.get("is_complete")
        ):
            st.session_state["pending_workout"] = {
                field: workout_data[field] for field in WORKOUT_FIELDS
            }

result = st.session_state.get("voice_result")
if result is not None:
    if result.get("transcript"):
        st.subheader("Transcript")
        st.write(result["transcript"])

    if result.get("workout_data") is not None:
        st.subheader("Extracted workout data")
        st.json(result["workout_data"])

    if result.get("error"):
        st.error(result["error"])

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

            with st.form("missing_workout_fields"):
                supplied_values = {}
                for field in missing_fields:
                    if field == "exercise":
                        supplied_values[field] = st.text_input("Exercise", value="")
                    elif field in ("sets", "reps"):
                        supplied_values[field] = st.number_input(
                            field.capitalize(),
                            min_value=1,
                            value=None,
                            step=1,
                            format="%d",
                        )
                    elif field == "weight_kg":
                        supplied_values[field] = st.number_input(
                            "Weight (kg)",
                            min_value=0.0,
                            value=None,
                            step=0.5,
                        )

                submitted = st.form_submit_button("Validate workout")

            if submitted:
                workout_data = dict(result.get("workout_data") or {})
                for field, value in supplied_values.items():
                    if field == "exercise" and not value.strip():
                        value = None
                    workout_data[field] = value

                try:
                    validation = validate_workout_data(workout_data)
                except Exception:
                    result["error"] = "Workout validation failed"
                    result["validation_result"] = None
                    st.session_state.pop("pending_workout", None)
                else:
                    result["workout_data"] = workout_data
                    result["validation_result"] = validation
                    if validation["is_valid"] and validation["is_complete"]:
                        st.session_state["pending_workout"] = {
                            field: workout_data[field] for field in WORKOUT_FIELDS
                        }
                    else:
                        st.session_state.pop("pending_workout", None)
                st.session_state["voice_result"] = result
                st.rerun()

        elif validation.get("is_valid") and validation.get("is_complete"):
            st.success("Workout data is valid and complete.")

    elif not result.get("error") and not result.get("transcript"):
        st.info("No speech was detected. Please record again.")

pending_workout = st.session_state.get("pending_workout")
if pending_workout is not None:
    try:
        pending_validation = validate_workout_data(pending_workout)
    except Exception:
        pending_validation = {"is_valid": False, "is_complete": False}

    if pending_validation.get("is_valid") and pending_validation.get("is_complete"):
        if st.button("Save workout"):
            member_id = st.session_state["authenticated_user"]["id"]
            workout_to_save = {
                field: pending_workout[field] for field in WORKOUT_FIELDS
            }
            try:
                save_workout(member_id, workout_to_save)
            except Exception:
                st.error("Workout could not be saved. Please try again.")
            else:
                st.session_state.pop("pending_workout", None)
                st.success("Workout saved.")
    else:
        st.session_state.pop("pending_workout", None)

st.subheader("Workout history")
member_id = st.session_state["authenticated_user"]["id"]
if st.button("Undo last workout"):
    try:
        deleted = undo_last_workout(member_id)
    except Exception:
        st.error("Workout could not be undone. Please try again.")
    else:
        if deleted:
            st.success("The last workout was removed.")
        else:
            st.info("There is no workout to undo.")

try:
    history = get_workout_history(member_id)
except Exception:
    st.error("Workout history is temporarily unavailable.")
else:
    if history:
        st.table(history)
    else:
        st.info("No workouts have been saved yet.")
