import re
from typing import Any


VISIBLE_DIALOGUE = "visible_dialogue"
VOICE_OVER = "voice_over"
SILENCE = "silence"


def scene_narration(scene: dict[str, Any]) -> str:
    for key in ("dialogue", "narration", "spoken_text"):
        value = re.sub(r"\s+", " ", str(scene.get(key) or "")).strip()
        if value:
            return value
    return ""


def _speech_intent_text(value: Any) -> str:
    """Flatten the small concept/scene payload into text for intent recovery."""
    if isinstance(value, dict):
        return " ".join(_speech_intent_text(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return " ".join(_speech_intent_text(item) for item in value)
    return str(value or "")


def scene_speech_mode(scene: dict[str, Any], context: Any = None) -> str:
    """Classify speech without treating every narrated shot as lip-synced dialogue."""
    narration = scene_narration(scene)
    if not narration:
        return SILENCE
    explicit = str(
        scene.get("speech_mode")
        or scene.get("speech_type")
        or scene.get("audio_mode")
        or ""
    ).strip().lower().replace("-", "_").replace(" ", "_")
    if explicit in {VISIBLE_DIALOGUE, "dialogue", "on_camera", "on_camera_dialogue", "lip_sync", "lipsync"}:
        return VISIBLE_DIALOGUE
    if explicit in {VOICE_OVER, "voiceover", "narration", "off_camera", "off_screen"}:
        return VOICE_OVER
    if scene.get("lip_sync") is True:
        return VISIBLE_DIALOGUE
    presenter = scene.get("presenter")
    if isinstance(presenter, dict) and presenter.get("present") is True:
        return VISIBLE_DIALOGUE
    visual = " ".join(
        str(scene.get(key) or "")
        for key in ("visual", "visual_prompt", "image_prompt", "motion_prompt", "description", "shot")
    ).lower()
    visible_speech_cues = (
        "speaks to camera", "speaking to camera", "talks to camera", "talking to camera",
        "addresses the camera", "delivers the line", "says the line", "visible dialogue",
        "mouth sync", "lip sync", "lip-sync", "on-camera host", "on camera host",
    )
    if any(cue in visual for cue in visible_speech_cues):
        return VISIBLE_DIALOGUE

    # Storyboard generation can paraphrase a direct-to-camera request into a
    # generic scene description and leave only `narration` on the scene.  Keep
    # the approved production intent as a fallback so that the animation path
    # does not silently turn visible dialogue into an off-screen narrator.
    intent = _speech_intent_text(context).lower()
    direct_speech_cues = visible_speech_cues + (
        "speaks directly to camera", "speak directly to camera",
        "talks directly to camera", "talk directly to camera",
        "character speaks", "presenter speaks", "chef speaks",
        "host speaks", "speaking on camera", "on-camera dialogue",
    )
    return VISIBLE_DIALOGUE if any(cue in intent for cue in direct_speech_cues) else VOICE_OVER
