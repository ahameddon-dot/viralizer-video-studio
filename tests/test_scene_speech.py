import unittest

from scene_speech import SILENCE, VISIBLE_DIALOGUE, VOICE_OVER, scene_narration, scene_speech_mode


class SceneSpeechTests(unittest.TestCase):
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
