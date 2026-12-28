import os

import streamlit as st
from dotenv import load_dotenv

from backend.database.db import initialize_database
from backend.database.operations import (
    authenticate_user,
    register_user,
    save_workout,
    undo_last_workout,
)
from backend.routes.profile import get_fitness_profile, update_fitness_profile
from backend.routes.progress import get_member_progress
from backend.routes.voice import process_voice_workout
from backend.routes.workout import get_member_workout_history, get_workout_coaching
from backend.services.workout_progress import (
    build_weight_chart_data,
    get_exercise_options,
    get_recent_workouts,
)
from backend.services.text_to_speech import get_or_synthesize_speech
from backend.utils.validators import (
    assess_weight_entry,
    validate_workout_data,
    weight_confirmation_required,
)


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
    st.session_state.pop("weight_confirmation", None)
    st.session_state.pop("voice_result", None)
    st.session_state.pop("coaching_result", None)
    st.session_state.pop("coaching_error", None)
    st.session_state.pop("coaching_audio", None)
    st.session_state.pop("coaching_audio_cache_key", None)
    st.session_state.pop("speech_error", None)
    st.session_state.pop("authenticated_user", None)
    st.rerun()

if user["role"] != "member":
    st.info("Workout recording and history are available to member accounts.")
    st.stop()

try:
    fitness_profile = get_fitness_profile(user)
except Exception:
    fitness_profile = None
    st.error("Fitness profile is temporarily unavailable.")
else:
    with st.expander("Fitness profile", expanded=fitness_profile is None):
        profile = fitness_profile or {}
        goal_options = (
            "Not set",
            "Strength",
            "Muscle building",
            "Endurance",
            "General fitness",
            "Flexibility",
        )
        experience_options = ("Not set", "Beginner", "Intermediate", "Advanced")
        days_options = ("Not set", 1, 2, 3, 4, 5, 6, 7)
        current_goal = profile.get("primary_goal") or "Not set"
        current_experience = profile.get("experience_level") or "Not set"
        current_days = profile.get("target_workout_days_per_week") or "Not set"

        with st.form("fitness_profile_form"):
            primary_goal = st.selectbox(
                "Primary fitness goal",
                goal_options,
                index=goal_options.index(current_goal)
                if current_goal in goal_options
                else 0,
            )
            experience_level = st.selectbox(
                "Experience level",
                experience_options,
                index=experience_options.index(current_experience)
                if current_experience in experience_options
                else 0,
            )
            target_days = st.selectbox(
                "Target workout days per week",
                days_options,
                index=days_options.index(current_days)
                if current_days in days_options
                else 0,
            )
            duration = st.number_input(
                "Preferred workout duration (minutes)",
                min_value=1,
                value=profile.get("preferred_workout_duration_minutes"),
                step=5,
            )
            available_equipment = st.multiselect(
                "Available equipment",
                ("Gym", "Home equipment", "Bodyweight"),
                default=profile.get("available_equipment") or [],
            )
            profile_submitted = st.form_submit_button("Save profile")

        if profile_submitted:
            profile_data = {
                "primary_goal": None if primary_goal == "Not set" else primary_goal,
                "experience_level": (
                    None if experience_level == "Not set" else experience_level
                ),
                "target_workout_days_per_week": (
                    None if target_days == "Not set" else target_days
                ),
                "preferred_workout_duration_minutes": duration,
                "available_equipment": available_equipment,
            }
            try:
                update_fitness_profile(user, profile_data)
            except ValueError as exc:
                st.error(str(exc))
            except Exception:
                st.error("Fitness profile could not be saved. Please try again.")
            else:
                st.success("Fitness profile saved.")
st.write("Record a workout update and view its transcription and extracted details.")
recording = st.audio_input("Record your voice")

if recording is not None:
    st.audio(recording)

if recording is not None and st.button("Process recording"):
    st.session_state.pop("voice_result", None)
    st.session_state.pop("coaching_result", None)
    st.session_state.pop("coaching_error", None)
    st.session_state.pop("coaching_audio", None)
    st.session_state.pop("coaching_audio_cache_key", None)
    st.session_state.pop("speech_error", None)
    st.session_state.pop("pending_workout", None)
    st.session_state.pop("weight_confirmation", None)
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

    safety_result = result.get("safety_result", {})
    if safety_result.get("requires_safety_review"):
        st.warning(
            "Pain was reported. Workout progression is paused for safety review. "
            "The workout details remain available for logging."
        )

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
                    st.session_state.pop("weight_confirmation", None)
                else:
                    result["workout_data"] = workout_data
                    result["validation_result"] = validation
                    if validation["is_valid"] and validation["is_complete"]:
                        st.session_state["pending_workout"] = {
                            field: workout_data[field] for field in WORKOUT_FIELDS
                        }
                    else:
                        st.session_state.pop("pending_workout", None)
                        st.session_state.pop("weight_confirmation", None)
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
        member = st.session_state["authenticated_user"]
        try:
            member_history = get_member_workout_history(member)
        except Exception:
            member_history = []
            st.warning("Previous weights could not be checked right now.")

        weight_assessment = assess_weight_entry(pending_workout, member_history)
        confirmation_id = tuple(pending_workout[field] for field in WORKOUT_FIELDS)
        confirmation_pending = (
            st.session_state.get("weight_confirmation") == confirmation_id
        )
        needs_confirmation = weight_confirmation_required(
            pending_workout,
            member_history,
            confirmed=not weight_assessment["is_suspicious"],
        )
        should_save = False

        if needs_confirmation and not confirmation_pending:
            if st.button("Save workout"):
                st.session_state["weight_confirmation"] = confirmation_id
                st.rerun()
        elif needs_confirmation:
            st.warning(
                "This weight looks unusual. Check it before saving. "
                "You can confirm the entered value or correct it below."
            )
            for reason in weight_assessment["reasons"]:
                st.write(f"- {reason}")

            with st.form("correct_suspicious_weight"):
                corrected_weight = st.number_input(
                    "Correct weight (kg)",
                    min_value=0.0,
                    value=float(pending_workout["weight_kg"]),
                    step=0.5,
                )
                correction_submitted = st.form_submit_button("Use corrected weight")

            if correction_submitted:
                corrected_workout = dict(pending_workout)
                corrected_workout["weight_kg"] = corrected_weight
                corrected_validation = validate_workout_data(corrected_workout)
                if corrected_validation["is_valid"] and corrected_validation["is_complete"]:
                    st.session_state["pending_workout"] = corrected_workout
                    st.session_state.pop("weight_confirmation", None)
                    st.rerun()
                st.error("Enter a valid non-negative weight.")

            if st.button("Confirm and save entered weight"):
                should_save = True
        elif st.button("Save workout"):
            should_save = True

        if should_save:
            member_id = member["id"]
            workout_to_save = {
                field: pending_workout[field] for field in WORKOUT_FIELDS
            }
            try:
                save_workout(member_id, workout_to_save)
            except Exception:
                st.error("Workout could not be saved. Please try again.")
            else:
                st.session_state.pop("pending_workout", None)
                st.session_state.pop("weight_confirmation", None)
                st.success("Workout saved.")
                st.session_state.pop("coaching_result", None)
                st.session_state.pop("coaching_error", None)
                st.session_state.pop("coaching_audio", None)
                st.session_state.pop("coaching_audio_cache_key", None)
                st.session_state.pop("speech_error", None)
                try:
                    coaching_result = get_workout_coaching(
                        member,
                        workout_to_save,
                        result.get("safety_result", {}),
                        transcript=result.get("transcript"),
                        language_code=result.get("language_code"),
                        language_probability=result.get("language_probability"),
                    )
                except Exception:
                    st.session_state["coaching_error"] = (
                        "Workout was saved, but coaching is temporarily unavailable."
                    )
                else:
                    st.session_state["coaching_result"] = coaching_result
                    st.session_state.pop("coaching_audio", None)
                    st.session_state.pop("coaching_audio_cache_key", None)
                    st.session_state.pop("speech_error", None)
                    try:
                        audio_bytes = get_or_synthesize_speech(
                            st.session_state,
                            coaching_result.get("explanation"),
                            api_key,
                            coaching_result.get("tts_language_code", "en-IN"),
                        )
                    except Exception:
                        st.session_state["speech_error"] = (
                            "Speech generation failed. The coaching explanation is still available."
                        )
                    else:
                        st.session_state["coaching_audio"] = audio_bytes
    else:
        st.session_state.pop("pending_workout", None)
        st.session_state.pop("weight_confirmation", None)
coaching_error = st.session_state.get("coaching_error")
if coaching_error:
    st.warning(coaching_error)

coaching_result = st.session_state.get("coaching_result")
if isinstance(coaching_result, dict):
    decision = coaching_result.get("decision", {})
    status = decision.get("decision") if isinstance(decision, dict) else None
    st.subheader("Coaching")
    if status == "pause_progression":
        st.warning("Progression paused due to a safety flag.")
    elif status == "more_data_needed":
        st.info("More workout data is needed before coaching can continue.")
    elif status == "maintain_current_load":
        st.info("Maintain the current load.")
    else:
        st.info("A coaching decision is not available right now.")

    explanation = coaching_result.get("explanation")
    if explanation:
        st.write(explanation)
speech_error = st.session_state.get("speech_error")
if speech_error:
    st.warning(speech_error)

coaching_audio = st.session_state.get("coaching_audio")
if coaching_audio:
    st.audio(coaching_audio, format="audio/wav")
member = st.session_state["authenticated_user"]
member_id = member["id"]
st.subheader("Workout progress")
st.subheader("Workout history")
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
safety_result = result.get("safety_result") if isinstance(result, dict) else None
try:
    progress = get_member_progress(member, safety_result)
    history = progress["history"]
    insights = progress["insights"]
    long_term_summary = progress["long_term_summary"]
except Exception:
    st.error("Workout history is temporarily unavailable.")
    history = []
    insights = None
    long_term_summary = None

if long_term_summary is not None:
    st.subheader("Long-term summary")
    st.write(long_term_summary["summary"])
    if long_term_summary["positive_patterns"]:
        st.write("**What is going well**")
        for item in long_term_summary["positive_patterns"]:
            st.write(f"- {item}")
    if long_term_summary["areas_to_watch"]:
        st.write("**What may need attention**")
        for item in long_term_summary["areas_to_watch"]:
            st.write(f"- {item}")
    if long_term_summary["profile_context"]:
        st.caption(long_term_summary["profile_context"])
if insights is not None:
    st.subheader("Progress insights")
    weekly_consistency = insights["weekly_consistency"]
    st.write(weekly_consistency["summary"])
    pattern_labels = {
        "consistent": "Consistent recorded activity",
        "improving": "Recorded activity is improving",
        "declining": "Recorded activity is declining",
        "irregular": "Recorded activity is irregular",
        "insufficient_history": "Not enough recorded history to identify a pattern",
    }
    st.write("Pattern: " + pattern_labels[weekly_consistency["pattern"]])
    st.table(
        [
            {
                "Week": f"{week['week_start']} to {week['week_end']}",
                "Logged workout days": week["workout_days"],
                "Weekly target": (
                    week["target_days"]
                    if week["target_days"] is not None
                    else "Not set"
                ),
                "Status": (
                    "In progress"
                    if week["is_current_week"]
                    else "No target"
                    if week["target_days"] is None
                    else "Target met in logs"
                    if week["status"] == "met_target"
                    else "Below logged target"
                ),
            }
            for week in weekly_consistency["weeks"]
        ]
    )
    st.caption("Counts use distinct recorded dates. Missing logs do not prove that no workout happened.")
    undated_records = weekly_consistency["undated_records"]
    if undated_records:
        st.caption(f"{undated_records} workout record(s) with missing or invalid dates were excluded.")
    inactivity = insights["inactivity"]
    inactivity_labels = {
        "no_history": "No workout history yet",
        "unavailable": "No valid past workout date available",
        "recent_activity": "Recent recorded activity",
        "moderate_gap": "Moderate gap in recorded activity",
        "extended_gap": "Extended gap in recorded activity",
    }
    st.subheader("Activity check-in")
    st.write(inactivity_labels[inactivity["status"]])
    if inactivity["last_recorded_date"] is not None:
        st.caption(
            f"Last recorded workout: {inactivity['last_recorded_date']} "
            f"({inactivity['days_since_last_workout']} days ago)."
        )
    st.write(inactivity["message"])
    st.subheader("Exercise-specific performance trends")
    trend_labels = {
        "improving": "Improving recorded performance",
        "stable": "Stable recorded performance",
        "declining": "Declining recorded performance",
        "mixed": "Mixed recorded pattern",
        "insufficient_data": "Not enough comparable history",
        "goal_not_measurable": "Goal measure not present in workout logs",
    }
    if not insights["performance_trends"]:
        st.info("No dated exercise sessions are available for comparison yet.")
    for trend in insights["performance_trends"]:
        st.markdown(
            f"**{trend['exercise']} - {trend_labels[trend['trend']]}** "
            f"({trend['session_count']} recorded sessions)"
        )
        st.write(trend["explanation"])
        metrics = trend["metric_comparisons"]
        for metric, label, unit in (
            ("weight_kg", "Load", " kg"),
            ("sets", "Sets", ""),
            ("reps", "Reps per set", ""),
        ):
            comparison = metrics[metric]
            if comparison is not None:
                st.caption(
                    f"{label}: earlier median {comparison['earlier_median']:g}{unit}; "
                    f"recent median {comparison['recent_median']:g}{unit} "
                    f"({comparison['direction']})."
                )
    st.subheader("Possible stalled progress")
    stalled_progress = insights["stalled_progress"]
    st.write(stalled_progress["summary"])
    if stalled_progress["items"]:
        plateau_labels = {
            "possible_plateau": "Possible plateau",
            "insufficient_data": "Not enough reliable data",
            "not_measurable": "Goal measure not available",
            "not_stalled": "No plateau detected",
        }
        for item in stalled_progress["items"]:
            st.markdown(f"**{item['exercise']} - {plateau_labels[item['status']]}**")
            st.write(item["explanation"])
            if item["evidence"]:
                st.caption("Evidence: " + "; ".join(item["evidence"]))
    else:
        st.info("No exercise history is available for plateau checks yet.")
    if insights["performance"]:
        with st.expander("Earliest and latest recorded values"):
            for insight in insights["performance"]:
                st.write(f"- {insight}")
    st.caption(insights["goal_context"])
    if insights["experience_context"]:
        st.caption(insights["experience_context"])

if history:
    exercises = get_exercise_options(history)
    if exercises:
        selected_exercise = st.selectbox("Exercise", exercises, key="progress_exercise")
        chart_data = build_weight_chart_data(history, selected_exercise)
        if len(chart_data) >= 2:
            st.line_chart(
                {
                    "logged_at": [row["logged_at"] for row in chart_data],
                    "weight_kg": [row["weight_kg"] for row in chart_data],
                },
                x="logged_at",
                y="weight_kg",
            )
        else:
            st.info("Not enough logged sessions for this exercise to show a weight trend yet.")
        st.caption("This chart shows logged weight for this exercise only; it does not measure overall fitness.")
    st.subheader("Recent workout history")
    recent_history = get_recent_workouts(history)
    st.table(
        [
            {
                "Date": record.get("logged_at"),
                "Exercise": record.get("exercise"),
                "Sets": record.get("sets"),
                "Reps": record.get("reps"),
                "Weight (kg)": record.get("weight_kg"),
            }
            for record in recent_history
        ]
    )
else:
    st.info("No workout history yet. Save workouts to start tracking logged weights.")
