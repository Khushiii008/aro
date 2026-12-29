import unittest
from unittest.mock import patch

from backend.routes import workout as workout_route
from backend.services.coaching import explain_coaching_decision, select_coaching_language
from backend.services.safety import assess_safety
from backend.services.workout_engine import (
    MAINTAIN_CURRENT_LOAD,
    MORE_DATA_NEEDED,
    PAUSE_PROGRESSION,
    evaluate_workout,
)


CURRENT_WORKOUT = {
    "exercise": "Squat",
    "sets": 3,
    "reps": 8,
    "weight_kg": 40,
}
HISTORY = [{"exercise": "squat", "sets": 3, "reps": 8, "weight_kg": 40}]
NO_PAIN = {"requires_safety_review": False}


class WorkoutEngineTests(unittest.TestCase):
    def test_pain_flag_pauses_progression(self):
        result = evaluate_workout(
            CURRENT_WORKOUT,
            HISTORY,
            {"requires_safety_review": True},
        )

        self.assertEqual(result["decision"], PAUSE_PROGRESSION)
        self.assertFalse(result["progression_allowed"])

    def test_detected_pain_pauses_progression(self):
        safety_result = assess_safety("My knee pains during the exercise.")
        result = evaluate_workout(CURRENT_WORKOUT, HISTORY, safety_result)

        self.assertEqual(result["decision"], PAUSE_PROGRESSION)
        self.assertFalse(result["progression_allowed"])

    def test_coaching_matches_historical_name_variants(self):
        result = evaluate_workout(
            {**CURRENT_WORKOUT, "exercise": "PUSH-ups"},
            [{**HISTORY[0], "exercise": "push-up"}],
            NO_PAIN,
        )

        self.assertEqual(result["decision"], MAINTAIN_CURRENT_LOAD)

    def test_negated_pain_does_not_automatically_pause_progression(self):
        result = evaluate_workout(CURRENT_WORKOUT, HISTORY, NO_PAIN)

        self.assertEqual(result["decision"], MAINTAIN_CURRENT_LOAD)
        self.assertFalse(result["progression_allowed"])

    def test_missing_workout_information_never_recommends_weight_increase(self):
        incomplete = {**CURRENT_WORKOUT, "weight_kg": None}

        result = evaluate_workout(incomplete, HISTORY, NO_PAIN)

        self.assertEqual(result["decision"], MORE_DATA_NEEDED)
        self.assertNotIn("increase", result["reason"].lower())
        self.assertFalse(result["progression_allowed"])

    def test_empty_history_returns_more_data_needed(self):
        result = evaluate_workout(CURRENT_WORKOUT, [], NO_PAIN)

        self.assertEqual(result["decision"], MORE_DATA_NEEDED)

    def test_history_without_performance_feedback_does_not_progress(self):
        result = evaluate_workout(CURRENT_WORKOUT, HISTORY, NO_PAIN)

        self.assertEqual(result["decision"], MAINTAIN_CURRENT_LOAD)
        self.assertIn("reliable performance feedback", result["reason"])
        self.assertFalse(result["progression_allowed"])

    def test_coaching_explanation_matches_engine_decision(self):
        member = {"id": 27, "username": "member", "role": "member"}
        with patch.object(workout_route, "get_workout_history", return_value=HISTORY) as history:
            result = workout_route.get_workout_coaching(member, CURRENT_WORKOUT, NO_PAIN)

        history.assert_called_once_with(27)
        self.assertEqual(result["decision"]["decision"], MAINTAIN_CURRENT_LOAD)
        self.assertEqual(
            result["explanation"],
            explain_coaching_decision(result["decision"]),
        )

    def test_route_preserves_pain_pause_in_returned_coaching(self):
        member = {"id": 27, "username": "member", "role": "member"}
        safety_result = {"requires_safety_review": True}
        with patch.object(workout_route, "get_workout_history", return_value=HISTORY):
            result = workout_route.get_workout_coaching(
                member, CURRENT_WORKOUT, safety_result
            )

        self.assertEqual(result["decision"]["decision"], PAUSE_PROGRESSION)
        self.assertIn("paused", result["explanation"].lower())
    def test_selects_english_hindi_and_hinglish_from_metadata_and_transcript(self):
        self.assertEqual(
            select_coaching_language("en-IN", 0.98, "I completed my squats."),
            "english",
        )
        self.assertEqual(
            select_coaching_language(
                "hi-IN", 0.96,
                "\u092e\u0947\u0930\u0947 \u0918\u0941\u091f\u0928\u0947 \u092e\u0947\u0902 \u0926\u0930\u094d\u0926 \u0939\u0948",
            ),
            "hindi",
        )
        self.assertEqual(
            select_coaching_language(None, None, "Mere kandhe mein dard hai."),
            "hinglish",
        )

    def test_uncertain_or_missing_language_uses_english_fallback_unless_transcript_is_clear(self):
        self.assertEqual(
            select_coaching_language("unknown", 0.2, "I completed my squats."),
            "english",
        )
        self.assertEqual(
            select_coaching_language(None, None, "\u0926\u0930\u094d\u0926 \u0915\u092e \u0939\u0948"),
            "hindi",
        )

    def test_pain_pause_explanation_is_safety_clear_in_all_languages(self):
        decision = {"decision": PAUSE_PROGRESSION}
        english = explain_coaching_decision(decision, "english")
        hindi = explain_coaching_decision(decision, "hindi")
        hinglish = explain_coaching_decision(decision, "hinglish")

        self.assertIn("paused for safety review", english)
        self.assertIn("\u0938\u0941\u0930\u0915\u094d\u0937\u093e \u0938\u092e\u0940\u0915\u094d\u0937\u093e", hindi)
        self.assertIn("safety review", hinglish)
        self.assertIn("progression pause", hinglish)

    def test_route_returns_tts_language_matching_localized_explanation(self):
        member = {"id": 27, "username": "member", "role": "member"}
        with patch.object(workout_route, "get_workout_history", return_value=HISTORY):
            result = workout_route.get_workout_coaching(
                member,
                CURRENT_WORKOUT,
                NO_PAIN,
                transcript="Mere kandhe mein dard nahi hai.",
                language_code="hi-IN",
                language_probability=0.94,
            )

        self.assertEqual(result["language"], "hinglish")
        self.assertEqual(result["tts_language_code"], "hi-IN")
        self.assertIn("current load maintain", result["explanation"])
    def test_route_maps_english_and_hindi_to_matching_tts_codes(self):
        member = {"id": 27, "username": "member", "role": "member"}
        cases = (
            ("I completed my squats.", "en-IN", 0.97, "english", "en-IN"),
            (
                "\u092e\u0947\u0930\u0947 \u0918\u0941\u091f\u0928\u0947 \u092e\u0947\u0902 \u0926\u0930\u094d\u0926 \u0939\u0948",
                "hi-IN", 0.97, "hindi", "hi-IN",
            ),
        )
        with patch.object(workout_route, "get_workout_history", return_value=HISTORY):
            for transcript, code, probability, language, tts_code in cases:
                with self.subTest(language=language):
                    result = workout_route.get_workout_coaching(
                        member,
                        CURRENT_WORKOUT,
                        NO_PAIN,
                        transcript=transcript,
                        language_code=code,
                        language_probability=probability,
                    )
                    self.assertEqual(result["language"], language)
                    self.assertEqual(result["tts_language_code"], tts_code)
    def test_route_rejects_non_member_and_does_not_fetch_history(self):
        with patch.object(workout_route, "get_workout_history") as history:
            with self.assertRaises(PermissionError):
                workout_route.get_workout_coaching(
                    {"id": 28, "role": "trainer"}, CURRENT_WORKOUT, NO_PAIN
                )
        history.assert_not_called()


    def test_goals_and_experience_context_explanations_without_changing_decisions(self):
        decision = evaluate_workout(CURRENT_WORKOUT, HISTORY, NO_PAIN)
        strength = explain_coaching_decision(
            decision,
            profile={"primary_goal": "Strength", "experience_level": "Beginner"},
        )
        endurance = explain_coaching_decision(
            decision,
            profile={"primary_goal": "Endurance", "experience_level": "Advanced"},
        )

        self.assertEqual(decision["decision"], MAINTAIN_CURRENT_LOAD)
        self.assertIn("strength goal", strength)
        self.assertIn("As a beginner", strength)
        self.assertIn("endurance", endurance.lower())
        self.assertIn("advanced level", endurance.lower())
        self.assertNotIn("increase", strength.lower())
        self.assertNotIn("increase", endurance.lower())

    def test_missing_or_unset_profile_keeps_existing_explanation(self):
        decision = evaluate_workout(CURRENT_WORKOUT, HISTORY, NO_PAIN)
        current = explain_coaching_decision(decision)

        self.assertEqual(explain_coaching_decision(decision, profile=None), current)
        self.assertEqual(
            explain_coaching_decision(decision, profile={"primary_goal": None}),
            current,
        )

    def test_route_uses_each_authenticated_members_own_profile(self):
        members = (
            {"id": 31, "username": "one", "role": "member"},
            {"id": 32, "username": "two", "role": "member"},
        )
        profiles = {
            31: {"primary_goal": "Strength", "experience_level": "Beginner"},
            32: {"primary_goal": "Endurance", "experience_level": "Advanced"},
        }
        with (
            patch.object(workout_route, "get_workout_history", return_value=HISTORY),
            patch.object(
                workout_route,
                "get_fitness_profile",
                side_effect=lambda user: profiles[user["id"]],
            ) as get_profile,
        ):
            first = workout_route.get_workout_coaching(members[0], CURRENT_WORKOUT, NO_PAIN)
            second = workout_route.get_workout_coaching(members[1], CURRENT_WORKOUT, NO_PAIN)

        self.assertEqual(get_profile.call_args_list[0].args[0], members[0])
        self.assertEqual(get_profile.call_args_list[1].args[0], members[1])
        self.assertIn("strength goal", first["explanation"])
        self.assertIn("endurance", second["explanation"].lower())

    def test_safety_explanation_is_unchanged_by_profile_in_all_languages(self):
        decision = {"decision": PAUSE_PROGRESSION}
        profile = {"primary_goal": "Strength", "experience_level": "Advanced"}

        for language in ("english", "hindi", "hinglish"):
            with self.subTest(language=language):
                self.assertEqual(
                    explain_coaching_decision(decision, language, profile),
                    explain_coaching_decision(decision, language),
                )
    def test_safety_pause_overrides_all_profile_context(self):
        member = {"id": 33, "username": "member", "role": "member"}
        with (
            patch.object(workout_route, "get_workout_history", return_value=HISTORY),
            patch.object(
                workout_route,
                "get_fitness_profile",
                return_value={
                    "primary_goal": "Strength",
                    "experience_level": "Advanced",
                },
            ),
        ):
            result = workout_route.get_workout_coaching(
                member,
                CURRENT_WORKOUT,
                {"requires_safety_review": True},
            )

        self.assertEqual(result["decision"]["decision"], PAUSE_PROGRESSION)
        self.assertIn("paused for safety review", result["explanation"].lower())
        self.assertNotIn("strength goal", result["explanation"].lower())
        self.assertNotIn("advanced level", result["explanation"].lower())

if __name__ == "__main__":
    unittest.main()
