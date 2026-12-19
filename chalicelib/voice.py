"""Read results aloud with Amazon Polly, for people who find reading hard.

Polly's Kajal voice speaks both Indian English and Hindi. Without AWS, the web page
falls back to the browser's own speech, so the button still works on a laptop.
"""

from __future__ import annotations

import base64

from botocore.exceptions import BotoCoreError, ClientError

from . import cloud

VOICES = {"en": ("en-IN", "Kajal"), "hi": ("hi-IN", "Kajal")}
MAX_CHARS = 1500


class VoiceUnavailable(RuntimeError):
    pass


def speak(text: str, lang: str = "en") -> dict:
    if not cloud.flag("USE_POLLY"):
        raise VoiceUnavailable("Amazon Polly isn't switched on here; the page uses the browser's voice instead.")
    language, voice = VOICES.get(lang, VOICES["en"])
    try:
        resp = cloud.client("polly").synthesize_speech(
            Text=text[:MAX_CHARS], OutputFormat="mp3", VoiceId=voice, LanguageCode=language, Engine="neural")
    except (BotoCoreError, ClientError) as exc:
        raise VoiceUnavailable("Amazon Polly couldn't read this; the page uses the browser's voice instead.") from exc
    audio = resp["AudioStream"].read()
    return {"audio": "data:audio/mpeg;base64," + base64.b64encode(audio).decode(), "voice": voice, "language": language}
