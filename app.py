import os
from html import escape as html_escape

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
from backend.routes.workout import (
    get_member_workout_history,
    get_workout_coaching,
    review_manual_workout,
)
from backend.services.safety import assess_safety, safety_guidance
from backend.services.workout_progress import (
    build_weight_chart_data,
    get_exercise_options,
    get_recent_workouts,
)
from backend.services.text_to_speech import get_or_synthesize_speech
from backend.utils.exercises import exercise_key
from backend.utils.validators import (
    assess_weight_entry,
    validate_workout_data,
    weight_confirmation_required,
)


WORKOUT_FIELDS = ("exercise", "sets", "reps", "weight_kg")
ARO_LOGO = (
    '<svg class="aro-logo-mark" viewBox="0 0 48 48" role="img" '
    'aria-label="Aro mark" xmlns="http://www.w3.org/2000/svg">'
    '<rect x="1" y="1" width="46" height="46" rx="15" fill="#216B50"/>'
    '<path d="M13.5 35 21.6 14.4a2.55 2.55 0 0 1 4.8 0L34.5 35" '
    'fill="none" stroke="#FAFCFA" stroke-width="3.4" stroke-linecap="round"/>'
    '<path d="M17.2 25h5l2-4.2 3.2 7 2.1-3.7h2.8" '
    'fill="none" stroke="#A8DCC1" stroke-width="2.8" stroke-linecap="round" '
    'stroke-linejoin="round"/>'
    '</svg>'
)


st.set_page_config(page_title="Aro Voice Workout", page_icon="\U0001F399\ufe0f")

st.markdown(
    """
    <style>
    :root {
        --aro-forest: #216B50;
        --aro-mint: #A8DCC1;
        --aro-paper: #E4F3EB;
        --aro-card: #FAFCFA;
        --aro-ink: #20332A;
        --aro-body: #3D594A;
        --aro-muted: #50685A;
        --aro-border: #C2D5C8;
    }
    .stApp { background: var(--aro-paper); color: var(--aro-ink); }
    [data-testid="stAppViewContainer"] { background: var(--aro-paper); }
    .block-container { max-width: 1160px; padding: 4.8rem 2rem 3rem; }
    [data-testid="stHeader"] {
        background: var(--aro-paper); border-bottom: 1px solid var(--aro-border);
    }
    .main h1 { color: var(--aro-ink); font-weight: 750; letter-spacing: -0.03em; }
    .main h2, .main h3 { color: var(--aro-forest); font-weight: 700; letter-spacing: -0.02em; }
    .main [data-testid="stMarkdownContainer"] p,
    .main [data-testid="stMarkdownContainer"] li { color: var(--aro-body); opacity: 1; }
    .main [data-testid="stMarkdownContainer"] a { color: var(--aro-forest); }
    [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] * {
        color: var(--aro-ink); opacity: 1;
    }
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {
        color: var(--aro-muted); opacity: 1;
    }
    [data-testid="stNumberInput"] [data-baseweb="input"],
    [data-testid="stTextArea"] [data-baseweb="textarea"] {
        background: var(--aro-card); border: 1px solid var(--aro-border);
        border-radius: 11px; min-height: 2.7rem;
    }
    [data-testid="stTextInput"] [data-baseweb="input"],
    [data-testid="stTextInput"] input,
    [data-testid="stTextInput"] input:focus,
    [data-testid="stTextInput"] input:active,
    [data-testid="stTextInput"] input:-webkit-autofill,
    [data-testid="stTextInput"] input:-webkit-autofill:hover,
    [data-testid="stTextInput"] input:-webkit-autofill:focus,
    [data-testid="stTextInput"] input:-webkit-autofill:active {
        background: var(--aro-card) !important;
        color: var(--aro-ink) !important;
        caret-color: var(--aro-forest) !important;
        -webkit-text-fill-color: var(--aro-ink) !important;
        border: 1px solid var(--aro-border);
        border-radius: 11px; min-height: 2.7rem;
    }
    [data-testid="stTextInput"] input:-webkit-autofill,
    [data-testid="stTextInput"] input:-webkit-autofill:hover,
    [data-testid="stTextInput"] input:-webkit-autofill:focus,
    [data-testid="stTextInput"] input:-webkit-autofill:active {
        -webkit-box-shadow: 0 0 0 1000px var(--aro-card) inset !important;
        box-shadow: 0 0 0 1000px var(--aro-card) inset !important;
    }
    [data-testid="stNumberInput"] input,
    [data-testid="stTextArea"] textarea {
        background: var(--aro-card); color: var(--aro-ink);
        caret-color: var(--aro-forest); -webkit-text-fill-color: var(--aro-ink);
    }
    [data-testid="stTextInput"] button[aria-label="Show password"],
    [data-testid="stTextInput"] button[aria-label="Hide password"] {
        color: var(--aro-forest) !important; background: var(--aro-card) !important;
        border-color: var(--aro-border) !important;
    }
    [data-testid="stTextInput"] button[aria-label="Show password"]:hover,
    [data-testid="stTextInput"] button[aria-label="Hide password"]:hover {
        background: #E5F4EB !important;
    }
    [data-testid="stTextInput"] input::placeholder,
    [data-testid="stTextArea"] textarea::placeholder {
        color: var(--aro-muted); opacity: 1;
    }
    [data-testid="stTextInput"] input:disabled,
    [data-testid="stNumberInput"] input:disabled,
    [data-testid="stTextArea"] textarea:disabled {
        background: #EAF2ED; color: #596B60;
        -webkit-text-fill-color: #596B60; opacity: 1;
    }
    [data-testid="stTextInput"] [data-baseweb="input"]:focus-within,
    [data-testid="stNumberInput"] [data-baseweb="input"]:focus-within,
    [data-testid="stTextArea"] [data-baseweb="textarea"]:focus-within {
        border-color: var(--aro-forest);
        box-shadow: 0 0 0 3px rgba(168, 220, 193, 0.58);
    }
    [data-testid="stSelectbox"] [data-baseweb="select"] > div,
    [data-testid="stMultiSelect"] [data-baseweb="select"] > div {
        background: var(--aro-card); color: var(--aro-ink);
        border-color: var(--aro-border); border-radius: 9px;
    }
    [data-testid="stSelectbox"] [data-baseweb="select"] *,
    [data-testid="stMultiSelect"] [data-baseweb="select"] * { color: var(--aro-ink); }
    [data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within,
    [data-testid="stMultiSelect"] [data-baseweb="select"] > div:focus-within {
        border-color: var(--aro-forest);
        box-shadow: 0 0 0 3px rgba(168, 220, 193, 0.58);
    }
    [data-baseweb="popover"] [role="option"] { color: var(--aro-ink); opacity: 1; }
    [data-baseweb="popover"] [role="option"]:hover,
    [data-baseweb="popover"] [role="option"][aria-selected="true"] {
        background: #D5EDE0; color: var(--aro-forest);
    }
    [data-testid="stRadio"] div[role="radiogroup"] { gap: 0.6rem; }
    [data-testid="stRadio"] div[role="radiogroup"] label {
        background: var(--aro-card); color: var(--aro-ink);
        border: 1px solid var(--aro-border); border-radius: 10px;
        padding: 0.45rem 0.85rem; opacity: 1;
    }
    [data-testid="stRadio"] div[role="radiogroup"] label * {
        color: inherit; opacity: 1;
    }
    [data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {
        background: var(--aro-forest); border-color: var(--aro-forest);
        color: #FFFFFF; box-shadow: inset 0 0 0 1px var(--aro-mint);
    }
    [data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) * {
        color: #FFFFFF;
    }
    [data-testid="stRadio"] div[role="radiogroup"] label:focus-within {
        outline: 3px solid var(--aro-mint); outline-offset: 2px;
    }
    [data-testid="stRadio"] div[role="radiogroup"] label:disabled,
    [data-testid="stRadio"] div[role="radiogroup"] label[aria-disabled="true"] {
        background: #EAF2ED; color: #596B60; opacity: 1;
    }
    [data-testid="stMetric"] {
        background: var(--aro-card); border: 1px solid var(--aro-border);
        border-radius: 14px; padding: 1rem 1.1rem;
    }
    [data-testid="stMetricLabel"] { color: var(--aro-muted); }
    [data-testid="stMetricValue"] { color: var(--aro-forest); }
    .stButton > button, .stFormSubmitButton > button {
        border-radius: 0.7rem; min-height: 2.7rem; font-weight: 650;
    }
    .stButton > button *, .stFormSubmitButton > button * { color: inherit; opacity: 1; }
    .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
        background: var(--aro-forest); border-color: var(--aro-forest);
        color: #FFFFFF; box-shadow: 0 3px 8px rgba(33, 107, 80, 0.16);
    }
    .stButton > button[kind="secondary"], .stFormSubmitButton > button[kind="secondary"] {
        background: var(--aro-card); border: 1px solid #A9C8B6; color: var(--aro-forest);
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover {
        border-color: var(--aro-mint); filter: brightness(0.97);
    }
    .stButton > button:focus-visible, .stFormSubmitButton > button:focus-visible {
        outline: 3px solid var(--aro-mint); outline-offset: 2px;
    }
    .stButton > button:disabled, .stFormSubmitButton > button:disabled {
        background: #EAF2ED; color: #596B60; opacity: 1;
    }
    [data-testid="stExpander"] {
        background: var(--aro-card); border: 1px solid var(--aro-border); border-radius: 14px;
    }
    [data-testid="stAudioInput"] {
        background: var(--aro-card); color: var(--aro-ink);
        border: 1px solid var(--aro-border); border-radius: 14px;
        padding: 0.35rem 0.55rem;
    }
    [data-testid="stAudioInputActionButton"] {
        background: #E5F4EB; color: var(--aro-forest);
        border: 1px solid #9FC5AE; border-radius: 10px;
    }
    [data-testid="stAudioInputActionButton"]:focus-visible {
        outline: 3px solid var(--aro-mint); outline-offset: 2px;
    }
    [data-testid="stAudioInputWaveformTimeCode"] { color: var(--aro-muted); }
    [data-testid="stAudioInputWaveSurfer"] { background: transparent; }
    [data-testid="stSidebar"] { background: var(--aro-forest); }
    [data-testid="stSidebar"] * { color: var(--aro-card); }
    [data-testid="stSidebar"] a { color: var(--aro-mint); text-decoration: none; line-height: 2; }
    [data-testid="stSidebar"] a:hover { text-decoration: underline; }
    [data-testid="stAlert"] { border-radius: 12px; }
    [data-testid="stTabs"] [role="tablist"] {
        gap: 0.45rem; border-bottom: 1px solid var(--aro-border); padding-bottom: 0.15rem;
    }
    [data-testid="stTabs"] [role="tab"] {
        color: var(--aro-ink) !important; border-radius: 10px 10px 0 0;
        padding: 0.65rem 0.9rem; font-weight: 700; white-space: nowrap;
        opacity: 1 !important; background: transparent !important;
    }
    [data-testid="stTabs"] [role="tab"] *,
    [data-testid="stTabs"] [role="tab"] svg {
        color: inherit !important; fill: currentColor; opacity: 1 !important;
    }
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
        color: var(--aro-forest) !important; background: #D5EDE0 !important;
        box-shadow: inset 0 -3px 0 var(--aro-forest);
    }
    [data-testid="stTabs"] [role="tab"]:hover {
        color: var(--aro-forest) !important; background: #EDF7F1 !important;
    }
    [data-testid="stTabs"] [role="tab"]:focus-visible {
        color: var(--aro-forest) !important;
        outline: 3px solid var(--aro-mint); outline-offset: 2px;
    }
    .aro-login-kicker {
        display: inline-block; max-width: 100%; color: var(--aro-forest);
        background: #D4EDE0; border-radius: 999px; padding: 0.35rem 0.8rem;
        font-weight: 650; line-height: 1.35; overflow-wrap: anywhere;
    }
    .aro-welcome {
        background: linear-gradient(135deg, #D4EDE0 0%, #FAFCFA 82%);
        border-left: 5px solid var(--aro-forest); border-radius: 0 18px 18px 0;
        padding: 1.4rem 1.5rem; margin: 0.5rem 0 1rem;
    }
    .aro-brand-lockup {
        display: flex; align-items: center; gap: 0.7rem;
        color: var(--aro-forest); font-size: clamp(2.2rem, 4vw, 2.8rem);
        font-weight: 780; line-height: 1.12; letter-spacing: -0.04em;
        margin: 0.8rem 0 0.25rem;
    }
    .aro-logo-mark {
        display: block; flex: 0 0 auto; width: 2.8rem; height: 2.8rem;
        filter: drop-shadow(0 4px 8px rgba(33, 107, 80, 0.16));
    }
    .aro-review-label {
        color: var(--aro-muted); font-size: 0.82rem; font-weight: 650;
        margin-bottom: 0.2rem;
    }
    .aro-review-value {
        color: var(--aro-forest); font-size: 1.05rem; font-weight: 700;
        overflow-wrap: anywhere;
    }
    .aro-trainer-welcome { text-align: center; padding: 0.6rem 0.2rem; }
    .aro-trainer-brand {
        display: flex; align-items: center; justify-content: center;
        gap: 0.55rem; color: var(--aro-forest); font-size: 1.2rem;
        font-weight: 750; margin: 0.2rem 0 1rem;
    }
    .aro-trainer-brand .aro-logo-mark { width: 2.45rem; height: 2.45rem; }
    .aro-trainer-title {
        color: var(--aro-ink); font-size: clamp(1.8rem, 4vw, 2.5rem);
        font-weight: 750; letter-spacing: -0.03em; margin: 0.25rem 0 0.65rem;
    }
    .aro-trainer-copy {
        color: var(--aro-body); font-size: 1.05rem; line-height: 1.65;
        margin: 0 auto 1.25rem; max-width: 42rem;
    }
    .aro-trainer-notice {
        background: #EAF4EE; border: 1px solid var(--aro-border);
        border-left: 4px solid var(--aro-forest); border-radius: 12px;
        color: var(--aro-forest); line-height: 1.55; padding: 0.9rem 1rem;
        text-align: left;
    }
    [data-testid="stForm"], [data-testid="stVerticalBlockBorderWrapper"] > div,
    [data-testid="stExpander"], [data-testid="stDataFrame"] {
        background: var(--aro-card); border-color: var(--aro-border);
        border-radius: 14px; box-shadow: 0 4px 14px rgba(33, 75, 56, 0.05);
    }
    [data-testid="stDataFrame"] { overflow: hidden; }
    [data-testid="stMetric"] {
        background: var(--aro-card); border-color: var(--aro-border);
        box-shadow: 0 3px 12px rgba(33, 75, 56, 0.05);
    }
    [data-testid="stMetricLabel"] { color: var(--aro-muted); }
    [data-testid="stMetricValue"] { color: var(--aro-forest); }
    [data-testid="stAlert"] { border: 1px solid var(--aro-border); }
    .main hr { border-color: var(--aro-border); }
    @media (max-width: 700px) {
        .block-container {
            box-sizing: border-box; width: 100%; padding: 4.4rem 0.9rem 2.25rem;
        }
        [data-testid="stTabs"] [role="tablist"] {
            display: flex; flex-wrap: wrap; gap: 0.4rem;
            overflow: visible; white-space: normal;
        }
        [data-testid="stTabs"] [role="tab"] {
            box-sizing: border-box; flex: 1 1 calc(50% - 0.4rem);
            min-width: 0; max-width: none; padding: 0.65rem 0.45rem;
            white-space: normal; text-align: center; line-height: 1.25;
        }
        [data-testid="stHorizontalBlock"] {
            display: flex !important; flex-direction: column !important;
            gap: 0.85rem !important;
        }
        [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
            box-sizing: border-box; width: 100% !important;
            min-width: 0 !important; flex: 1 1 auto !important;
        }
        [data-testid="stVerticalBlockBorderWrapper"] { min-width: 0; }
        [data-testid="stDataFrame"], [data-testid="stVegaLiteChart"],
        [data-testid="stArrowVegaLiteChart"] { max-width: 100%; }
        .stButton > button, .stFormSubmitButton > button {
            width: 100%; min-height: 2.8rem;
        }
        [data-testid="stAudioInputActionButton"] { min-width: 2.8rem; min-height: 2.8rem; }
        .aro-logo-mark { width: 2.45rem; height: 2.45rem; }
        .aro-brand-lockup { gap: 0.55rem; margin-top: 0.55rem; }
        .aro-welcome { padding: 1.1rem; }
        [data-testid="stAudioInput"] { max-width: 100%; }
    }
    @media (max-width: 380px) {
        .block-container { padding-left: 0.7rem; padding-right: 0.7rem; }
        [data-testid="stTabs"] [role="tab"] { font-size: 0.9rem; }
        .aro-login-kicker { font-size: 0.78rem; padding: 0.32rem 0.65rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

try:
    initialize_database()
except Exception:
    st.error("The database could not be initialized. Please try again later.")
    st.stop()

load_dotenv()
api_key = os.getenv("SARVAM_API_KEY")

user = st.session_state.get("authenticated_user")
if not isinstance(user, dict) or not {"id", "username", "role"} <= user.keys():
    intro_column, account_column = st.columns([1.1, 1], gap="large")
    with intro_column:
        st.markdown('<span class="aro-login-kicker">YOUR WORKOUT COMPANION</span>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="aro-brand-lockup">{ARO_LOGO}<span>Aro</span></div>',
            unsafe_allow_html=True,
        )
        st.header("Find your rhythm.")
        st.write("Voice-first workout logging and personal progress, all in one place.")
        st.markdown(
            '<div class="aro-welcome"><strong>Your log. Your pace.</strong></div>',
            unsafe_allow_html=True,
        )

    with account_column:
        with st.container(border=True):
            st.subheader("Welcome to Aro")
            st.caption("Sign in or create an account.")
            screen = st.radio("Account", ("Log in", "Register"), horizontal=True)

            if screen == "Log in":
                with st.form("login_form"):
                    username = st.text_input("Username", placeholder="Enter your username")
                    password = st.text_input("Password", type="password", placeholder="Enter your password")
                    submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)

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
                    username = st.text_input("Username", placeholder="Choose a username")
                    password = st.text_input("Password", type="password", placeholder="Create a password")
                    role = st.radio(
                        "Register as", ("member", "trainer"), horizontal=True
                    )
                    submitted = st.form_submit_button(
                        "Create account", type="primary", use_container_width=True
                    )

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

st.sidebar.title("Aro")
st.sidebar.caption(f"Signed in as {user['username']}")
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
    left_space, welcome_column, right_space = st.columns([1, 2.2, 1])
    with welcome_column:
        with st.container(border=True):
            st.markdown(
                '<div class="aro-trainer-welcome">'
                f'<div class="aro-trainer-brand">{ARO_LOGO}<span>Aro</span></div>'
                '<h1 class="aro-trainer-title">Welcome to Aro</h1>'
                '<p class="aro-trainer-copy">Your personal AI fitness companion, built to help individuals track workouts, understand progress and stay consistent.</p>'
                '<div class="aro-trainer-notice">Workout recording and progress tracking are currently available to member accounts.</div>'
                '</div>',
                unsafe_allow_html=True,
            )
    st.stop()

member = st.session_state["authenticated_user"]
member_id = member["id"]
result = st.session_state.get("voice_result")
st.markdown("<div class='aro-login-kicker'>YOUR PERSONAL FITNESS SPACE</div>", unsafe_allow_html=True)
st.header(f"Welcome back, {user['username']}")
st.caption("Ready when you are.")

workout_tab, progress_tab, history_tab, profile_tab = st.tabs(
    [
        "\U0001F399\ufe0f Workout",
        "\U0001F4C8 Progress",
        "\U0001F4CB History",
        "\u2699\ufe0f Profile",
    ],
    key="aro_member_navigation",
    on_change="rerun",
)

if workout_tab.open:
    st.header("Log a workout")
    manual_submitted = False
    input_method = st.radio(
        "Choose how to log",
        ("Voice recording", "Manual entry"),
        horizontal=True,
        key="workout_input_method",
    )
    previous_input_method = st.session_state.get("_workout_input_method_seen")
    if previous_input_method is not None and previous_input_method != input_method:
        for state_key in (
            "voice_result", "coaching_result", "coaching_error", "coaching_audio",
            "coaching_audio_cache_key", "speech_error", "pending_workout",
            "weight_confirmation",
        ):
            st.session_state.pop(state_key, None)
    st.session_state["_workout_input_method_seen"] = input_method

    if input_method == "Voice recording":
        with st.container(border=True):
            st.caption("Speak naturally in English, Hindi, or Hinglish. Keep each recording under 30 seconds.")
            recording = st.audio_input("Record your voice", sample_rate=16000)
            process_clicked = st.button(
                "Process recording", type="primary", disabled=recording is None
            )
    else:
        recording = None
        process_clicked = False
        with st.container(border=True):
            st.caption("Enter your session details. Use 0 kg for bodyweight exercises.")
            with st.form("manual_workout_form"):
                manual_exercise = st.text_input("Exercise name", placeholder="e.g. Squat")
                manual_left, manual_right = st.columns(2)
                with manual_left:
                    manual_sets = st.number_input(
                        "Sets", min_value=1, value=None, step=1, format="%d"
                    )
                    manual_reps = st.number_input(
                        "Reps", min_value=1, value=None, step=1, format="%d"
                    )
                with manual_right:
                    manual_weight = st.number_input(
                        "Weight (kg)", min_value=0.0, value=0.0, step=0.5
                    )
                    st.caption("Enter 0 for bodyweight or no added load.")
                manual_pain_note = st.text_area(
                    "Pain or discomfort to flag for safety (optional)",
                    placeholder="Describe any pain you noticed during this session",
                    height=90,
                )
                manual_submitted = st.form_submit_button(
                    "Review workout", type="primary", use_container_width=True
                )

        if manual_submitted:
            for state_key in (
                "voice_result", "coaching_result", "coaching_error", "coaching_audio",
                "coaching_audio_cache_key", "speech_error", "pending_workout",
                "weight_confirmation",
            ):
                st.session_state.pop(state_key, None)
            manual_workout = {
                "exercise": manual_exercise,
                "sets": manual_sets,
                "reps": manual_reps,
                "weight_kg": manual_weight,
            }
            try:
                result = review_manual_workout(manual_workout, manual_pain_note)
            except Exception:
                result = {
                    "transcript": manual_pain_note.strip(),
                    "safety_text": f"{manual_exercise} {manual_pain_note}",
                    "workout_data": manual_workout,
                    "validation_result": None,
                    "safety_result": assess_safety(
                        f"{manual_exercise} {manual_pain_note}"
                    ),
                    "error": "Workout validation failed. Please review the values and try again.",
                    "source": "manual",
                }
            manual_validation = result.get("validation_result")
            st.session_state["voice_result"] = result
            if (
                manual_validation is not None
                and manual_validation["is_valid"]
                and manual_validation["is_complete"]
            ):
                st.session_state["pending_workout"] = {
                    field: manual_workout[field] for field in WORKOUT_FIELDS
                }

    if input_method == "Voice recording" and recording is not None and process_clicked:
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
    safety_result = result.get("safety_result", {}) if isinstance(result, dict) else {}
    emergency_detected = safety_result.get("emergency_detected") is True
    if result is not None:
        if result.get("transcript"):
            st.subheader(
                "Safety note" if result.get("source") == "manual" else "Transcript"
            )
            st.write(result["transcript"])

        guidance = safety_guidance(
            safety_result,
            result.get("safety_text", result.get("transcript")),
            result.get("language_code"),
        )
        if emergency_detected and guidance:
            st.error("🚨 " + guidance)
        elif safety_result.get("requires_safety_review") and guidance:
            st.warning("⚠️ " + guidance)

        if result.get("workout_data") is not None:
            st.subheader("Workout review")
            workout_data = result["workout_data"]
            weight_value = workout_data.get("weight_kg")
            review_values = (
                ("Exercise", workout_data.get("exercise") or "Not provided"),
                ("Sets", workout_data.get("sets") if workout_data.get("sets") is not None else "Not provided"),
                ("Reps", workout_data.get("reps") if workout_data.get("reps") is not None else "Not provided"),
                (
                    "Weight",
                    f"{weight_value:g} kg"
                    if isinstance(weight_value, (int, float))
                    and not isinstance(weight_value, bool)
                    else "Not provided",
                ),
            )
            with st.container(border=True):
                review_columns = st.columns((2, 1, 1, 1.4))
                for review_column, (label, value) in zip(review_columns, review_values):
                    review_column.markdown(
                        f'<div class="aro-review-label">{html_escape(label)}</div>'
                        f'<div class="aro-review-value">{html_escape(str(value))}</div>',
                        unsafe_allow_html=True,
                    )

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

            if missing_fields and emergency_detected:
                st.caption(
                    "Workout entry is paused while you seek immediate emergency assistance."
                )
            elif missing_fields:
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

                    submitted = st.form_submit_button("Validate workout", type="primary")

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
                if st.button(
                    "Save workout", type="primary", disabled=emergency_detected
                ):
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

                if st.button(
                    "Confirm and save entered weight",
                    type="primary",
                    disabled=emergency_detected,
                ):
                    should_save = True
            elif st.button(
                "Save workout", type="primary", disabled=emergency_detected
            ):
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
        st.subheader("Your coaching")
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

if progress_tab.open:
    st.header("Your progress")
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

    if insights is not None:
        weekly = insights["weekly_consistency"]
        inactivity = insights["inactivity"]
        current_week = weekly["weeks"][-1]
        target = weekly["target_days_per_week"]
        with st.container(border=True):
            st.subheader("Activity at a glance")
            metric_columns = st.columns(3)
            metric_columns[0].metric(
                "This week",
                current_week["workout_days"],
                help="Distinct workout dates recorded so far this week.",
            )
            metric_columns[1].metric(
                "Weekly target", f"{target} days" if target is not None else "Not set"
            )
            metric_columns[2].metric(
                "Last recorded workout",
                inactivity["last_recorded_date"] or "No record",
            )

    if long_term_summary is not None:
        with st.container(border=True):
            st.subheader("Long-term view")
            st.write(long_term_summary["summary"])
    if insights is not None:
        weekly_consistency = insights["weekly_consistency"]
        st.subheader("Weekly consistency")
        completed_weeks = weekly_consistency["weeks"][:-1]
        current_week = weekly_consistency["weeks"][-1]
        if weekly_consistency["target_days_per_week"] is not None:
            completed_target_weeks = sum(
                week["status"] == "met_target" for week in completed_weeks
            )
            target_days = weekly_consistency["target_days_per_week"]
            st.markdown(
                f"**{completed_target_weeks} of {len(completed_weeks)} completed weeks** "
                f"met your target of {target_days} days."
            )
            consistency_chart = [
                {
                    "Week starting": week["week_start"],
                    "Logged workout days": week["workout_days"],
                    "Weekly target": week["target_days"],
                }
                for week in completed_weeks
            ]
            st.bar_chart(
                consistency_chart,
                x="Week starting",
                y=["Logged workout days", "Weekly target"],
                color=["#A8DCC1", "#216B50"],
                x_label="Week starting",
                y_label="Workout days",
                height=260,
            )
        else:
            st.info("Add a weekly target in Profile to compare completed weeks.")
        st.info(f"Current week - in progress: {current_week['workout_days']} recorded day(s).")
        st.caption("Counts reflect workout days logged in Aro.")
        with st.expander("Weekly consistency details"):
            st.dataframe(
                [
                    {
                        "Week": f"{week['week_start']} to {week['week_end']}",
                        "Logged days": week["workout_days"],
                        "Target": week["target_days"] if week["target_days"] is not None else "Not set",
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
                ],
                hide_index=True,
                use_container_width=True,
            )

        inactivity = insights["inactivity"]
        st.subheader("Activity check-in")
        inactivity_labels = {
            "no_history": "No workout history yet",
            "unavailable": "Workout dates unavailable",
            "recent_activity": "Recent recorded activity",
            "moderate_gap": "Moderate gap in recorded activity",
            "extended_gap": "Extended gap in recorded activity",
        }
        st.markdown(f"**{inactivity_labels[inactivity['status']]}**")
        if inactivity["last_recorded_date"] is None:
            st.caption("No valid past workout date is available.")
        else:
            elapsed = inactivity["days_since_last_workout"]
            st.caption(
                f"Last logged workout: {inactivity['last_recorded_date']} - "
                f"{elapsed} day(s) ago."
            )

        st.subheader("Exercise-specific performance trends")
        st.caption("Trend status requires six dated sessions; undated entries are not compared.")
        trend_status = {
            "improving": "Improving",
            "stable": "Stable",
            "declining": "Declining",
            "mixed": "Mixed",
            "goal_not_measurable": "Not enough data yet",
        }
        trends_by_exercise = {
            exercise_key(item["exercise"]): item
            for item in insights["performance_trends"]
            if isinstance(item.get("exercise"), str)
        }
        exercise_names = get_exercise_options(history)
        if not exercise_names:
            st.caption("Save a workout to start tracking exercise trends.")
        for exercise in exercise_names:
            matching_sessions = [
                record
                for record in history
                if isinstance(record.get("exercise"), str)
                and exercise_key(record["exercise"]) == exercise_key(exercise)
            ]
            trend = trends_by_exercise.get(exercise_key(exercise))
            status = trend.get("trend") if trend else "insufficient_data"
            if status == "insufficient_data":
                status_label = (
                    "Building history"
                    if len(matching_sessions) < 6
                    else "Not enough data yet"
                )
            else:
                status_label = trend_status.get(status, "Not enough data yet")
            with st.container(border=True):
                exercise_col, sessions_col, status_col = st.columns([2.2, 1, 1.2])
                exercise_col.markdown(f"**{exercise}**")
                sessions_col.caption(f"{len(matching_sessions)} sessions")
                status_col.markdown(f"**{status_label}**")

        if exercise_names:
            with st.expander("Trend details and recorded evidence"):
                for exercise in exercise_names:
                    trend = trends_by_exercise.get(exercise_key(exercise))
                    st.markdown(f"**{exercise}**")
                    if trend is None:
                        continue
                    for metric, label, unit in (
                        ("weight_kg", "Load", " kg"),
                        ("sets", "Sets", ""),
                        ("reps", "Reps per set", ""),
                    ):
                        comparison = trend["metric_comparisons"][metric]
                        if comparison is not None:
                            st.caption(
                                f"{label}: {comparison['earlier_median']:g}{unit} to "
                                f"{comparison['recent_median']:g}{unit} ({comparison['direction']})."
                            )

        st.subheader("Possible stalled progress")
        stalled_progress = insights["stalled_progress"]
        plateau_items = stalled_progress["items"]
        possible_plateaus = [
            item["exercise"]
            for item in plateau_items
            if item["status"] == "possible_plateau"
        ]
        if possible_plateaus:
            st.warning("Possible plateau: " + ", ".join(possible_plateaus))
        elif any(item["status"] == "insufficient_data" for item in plateau_items) or not plateau_items:
            st.caption("More workout history is needed to assess a plateau.")
        elif all(item["status"] == "not_measurable" for item in plateau_items):
            st.caption("Your logged measures cannot assess flexibility progress.")
        else:
            st.caption("No possible plateau is currently flagged.")
        if possible_plateaus:
            with st.expander("Plateau evidence"):
                for item in plateau_items:
                    if item["status"] == "possible_plateau":
                        st.write(f"{item['exercise']}: " + "; ".join(item["evidence"]))


if history_tab.open:
    st.header("Workout history")
    st.caption("Your latest recorded sessions.")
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
        history = get_member_workout_history(member)
    except Exception:
        history = []
        st.error("Workout history is temporarily unavailable.")
    if history:
        st.subheader("Recorded weight by exercise")
        exercises = get_exercise_options(history)
        if exercises:
            selected_exercise = st.selectbox("Exercise", exercises, key="progress_exercise")
            chart_data = build_weight_chart_data(history, selected_exercise)
            if len(chart_data) >= 2:
                st.caption(f"Recorded weight over time: {selected_exercise}")
                st.line_chart(
                    chart_data,
                    x="logged_at",
                    y="weight_kg",
                    color="#A8DCC1",
                    x_label="Date",
                    y_label="Weight (kg)",
                    height=320,
                )
            else:
                st.info("Not enough logged sessions for this exercise to show a weight trend yet.")
            st.caption("This chart shows recorded weight for one exercise. Weight alone does not measure overall fitness progress.")
        st.subheader("Recent sessions")
        recent_history = get_recent_workouts(history)
        st.dataframe(
            [
                {
                    "Date": record.get("logged_at") or "Not recorded",
                    "Exercise": record.get("exercise") or "Not recorded",
                    "Sets": str(record["sets"]) if record.get("sets") is not None else "-",
                    "Reps": str(record["reps"]) if record.get("reps") is not None else "-",
                    "Weight (kg)": (
                        f"{record['weight_kg']:g}"
                        if record.get("weight_kg") is not None
                        else "-"
                    ),
                }
                for record in recent_history
            ],
            hide_index=True,
            use_container_width=True,
        )
    else:
        st.info("No workout history yet. Save your first workout to start building a personal progress record.")

if profile_tab.open:
    try:
        fitness_profile = get_fitness_profile(user)
    except Exception:
        fitness_profile = None
        st.error("Fitness profile is temporarily unavailable.")
    else:
        with st.container(border=True):
            st.subheader("Your fitness profile")
            st.caption("Optional details used to personalize coaching.")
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
                profile_left, profile_right = st.columns(2)
                with profile_left:
                    primary_goal = st.selectbox(
                        "Primary fitness goal",
                        goal_options,
                        index=goal_options.index(current_goal)
                        if current_goal in goal_options
                        else 0,
                    )
                    target_days = st.selectbox(
                        "Target workout days per week",
                        days_options,
                        index=days_options.index(current_days)
                        if current_days in days_options
                        else 0,
                    )
                with profile_right:
                    experience_level = st.selectbox(
                        "Experience level",
                        experience_options,
                        index=experience_options.index(current_experience)
                        if current_experience in experience_options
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
                profile_submitted = st.form_submit_button("Save profile", type="primary")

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
