import unittest

from scene_speech import SILENCE, VISIBLE_DIALOGUE, VOICE_OVER, content_subject_from_idea, explicit_dialogue_from_idea, scene_narration, scene_speech_mode


class SceneSpeechTests(unittest.TestCase):
    def test_production_controls_are_not_part_of_the_spoken_subject(self):
        idea = "Masala dosa with coconut chutney.\nThe user's explicit requested format and source type override defaults.\nSPEECH MODE LOCK: MAIN CHARACTER SPEAKS."
        self.assertEqual(content_subject_from_idea(idea), "Masala dosa with coconut chutney")

    def test_explicit_character_dialogue_is_not_rewritten_as_scene_description(self):
        idea = (
            "A chef speaks directly to camera. He says: Fresh ingredients make simple food unforgettable. "
            "Cook with care, serve it hot, and share every bite with someone you love. "
            "Keep the camera locked on his face; no narration-only shots."
        )
        self.assertEqual(
            "Fresh ingredients make simple food unforgettable. Cook with care, serve it hot, and share every bite with someone you love.",
            explicit_dialogue_from_idea(idea),
        )

    def test_quoted_dialogue_is_preserved_verbatim(self):
        self.assertEqual(
            "This is exactly what I say.",
            explicit_dialogue_from_idea('The presenter says: “This is exactly what I say.” Use a warm kitchen.'),
        )
    def test_explicit_visible_dialogue_is_lip_synced(self):
        scene = {"dialogue": "Welcome to the kitchen.", "speech_mode": "on camera"}
        self.assertEqual(scene_narration(scene), "Welcome to the kitchen.")
        self.assertEqual(scene_speech_mode(scene), VISIBLE_DIALOGUE)


    def test_narrated_b_roll_remains_voice_over(self):
        scene = {"narration": "Fresh vada meets hot tea.", "visual": "Close-up of food on a banana leaf."}
        self.assertEqual(scene_speech_mode(scene), VOICE_OVER)


    def test_empty_scene_is_silent(self):
        self.assertEqual(scene_speech_mode({"visual": "A quiet landscape."}), SILENCE)


    def test_visible_speech_cue_is_detected(self):
        scene = {"narration": "Here is today's update.", "motion_prompt": "The host speaks to camera."}
        self.assertEqual(scene_speech_mode(scene), VISIBLE_DIALOGUE)

    def test_generic_person_with_narration_is_not_forced_to_move_their_mouth(self):
        scene = {"narration": "A baker shapes the dough.", "visual": "A baker works at a counter."}
        self.assertEqual(scene_speech_mode(scene), VOICE_OVER)

    def test_direct_to_camera_concept_intent_survives_generic_scene(self):
        scene = {
            "narration": "Fresh ingredients make simple food unforgettable.",
            "visual": "A friendly chef stands in a warm kitchen.",
        }
        concept = {
            "hook": "A friendly South Indian chef speaks directly to camera in every scene.",
            "storyboard": [scene],
        }
        self.assertEqual(scene_speech_mode(scene, concept), VISIBLE_DIALOGUE)

    def test_scene_voice_over_override_wins_over_concept_presenter_intent(self):
        scene = {
            "narration": "Fresh ingredients make simple food unforgettable.",
            "speech_mode": "voice_over",
            "visual": "Close-up food B-roll.",
        }
        concept = {"direction": "The presenter speaks directly to camera in other scenes."}
        self.assertEqual(scene_speech_mode(scene, concept), VOICE_OVER)


if __name__ == "__main__":
    unittest.main()
