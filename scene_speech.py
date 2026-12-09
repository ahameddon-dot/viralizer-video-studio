import re
from typing import Any


VISIBLE_DIALOGUE = "visible_dialogue"
VOICE_OVER = "voice_over"
SILENCE = "silence"


def visible_speaker_id(scene: dict[str, Any], context: Any = None) -> str:
    """Choose a deterministic PixVerse voice that matches explicit character gender."""
    evidence = f"{_speech_intent_text(scene)} {_speech_intent_text(context)}".lower()
    if re.search(r"\b(?:female|woman|girl|she|her|mother|waitress|actress)\b", evidence):
        return "1"
    # PixVerse voice 4 is its English-capable male preset. Male is also the
    # deterministic fallback; `auto` can randomly turn the same character into
    # a different voice between scenes.
    return "4"


def content_subject_from_idea(idea: str) -> str:
    """Keep production controls out of the title and spoken copy."""
    text = str(idea or "").strip()
    controls = (
        "The user's explicit requested format", "SPEECH MODE LOCK:",
        "Approved concept:", "Output:", "FORMAT LOCK:", "SOURCE LOCK:",
    )
    cut = min((text.find(marker) for marker in controls if text.find(marker) >= 0), default=len(text))
    subject = " ".join(text[:cut].split()).strip(" .:-")
    return (subject or "the requested topic")[:500]


def explicit_dialogue_from_idea(idea: str) -> str:
    """Return the customer's literal on-camera line instead of paraphrasing it."""
    text = " ".join(str(idea or "").split())
    quoted = re.search(
        r"\b(?:says?|say|speaks?(?:\s+naturally)?|dialogue)\s*:\s*[\"“‘'](.+?)[\"”’']",
        text, re.I,
    )
    if quoted:
        return quoted.group(1).strip()
    match = re.search(
        r"\b(?:he|she|they|character|chef|host|presenter)\s+"
        r"(?:says?|speaks?(?:\s+naturally)?)\s*:\s*(.+)$",
        text, re.I,
    )
    if not match:
        match = re.search(r"\b(?:says?|speaks?(?:\s+naturally)?)\s*:\s*(.+)$", text, re.I)
    if not match:
        return ""
    spoken = match.group(1).strip()
    # Unquoted prompts often append camera directions after the requested
    # sentence. Production directions are never words for TTS or lip sync.
    stop = re.search(
        r"\s+(?:accurate\s+(?:mouth|lip)|lip[ -]?sync|mouth\s+movement|"
        r"keep\s+the\s+camera|camera\s+(?:must|should)|no\s+narration|"
        r"do\s+not|don't|avoid|visual\s+style|shot\s+direction|aspect\s+ratio)\b",
        spoken, re.I,
    )
    if stop:
        spoken = spoken[:stop.start()].strip()
    return spoken.strip(" \"“”‘’'")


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
