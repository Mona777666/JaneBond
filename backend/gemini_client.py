"""Google AI Studio (Gemini) – hangfelismerés és természetes TTS."""

import asyncio
import base64
import os
import re

from google import genai
from google.genai import types

DEFAULT_MODEL = "gemini-2.5-flash"
DEFAULT_TTS_MODEL = "gemini-2.5-flash-preview-tts"
DEFAULT_TTS_VOICE = "Aoede"

TRANSCRIBE_PROMPT = """Feladat: szó szerinti hangátirat (transzkripció).

Hallgasd meg a csatolt hangfelvételt. Egy értékesítő magyarul beszél az ügyfélnek.
Írd le KIZÁRÓLAG azt, amit TÉNYLEGESEN hallasz a felvételen – szó szerint.
TILOS kitalálni szöveget, coachingot, tréning-visszajelzést, példamondatot vagy forgatókönyvet.
TILOS összefoglalni vagy átfogalmazni – csak az elhangzott szavak kellenek.
Ha nincs érthető beszéd a felvételen, válaszolj pontosan: [nem érthető]
Csak az átiratot add vissza, idézőjel, címke és magyarázat nélkül."""

_HALLUCINATION_MARKERS = re.compile(
    r"(coach|coaching|tréning|trening|visszajelz|forgatókönyv|példamondat|"
    r"javasolt válasz|teljesítményértékel|szimulációs program)",
    re.IGNORECASE,
)


class GeminiClient:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        tts_model: str | None = None,
        tts_voice: str | None = None,
    ):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY", "")
        self.model = model or os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
        self.tts_model = tts_model or os.getenv("GEMINI_TTS_MODEL", DEFAULT_TTS_MODEL)
        self.tts_voice = tts_voice or os.getenv("GEMINI_TTS_VOICE", DEFAULT_TTS_VOICE)
        self._client: genai.Client | None = None
        if self.api_key.strip():
            self._client = genai.Client(api_key=self.api_key.strip())

    def configured(self) -> bool:
        return self._client is not None

    @staticmethod
    def _clean_transcript(text: str) -> str:
        cleaned = (text or "").strip().strip('"').strip("'")
        if cleaned.startswith("[") and cleaned.endswith("]"):
            inner = cleaned[1:-1].strip().lower()
            if inner in ("nem érthető", "nem ertheto", "nincs beszéd", "nincs beszed"):
                return ""
        if _HALLUCINATION_MARKERS.search(cleaned) and len(cleaned) > 120:
            return ""
        return cleaned

    async def transcribe_sales_hungarian(self, audio_bytes: bytes, mime_type: str) -> str:
        if not self._client:
            raise RuntimeError("GEMINI_API_KEY nincs beállítva (Google AI Studio)")

        def _run() -> str:
            response = self._client.models.generate_content(
                model=self.model,
                contents=[
                    types.Content(
                        role="user",
                        parts=[
                            types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
                            types.Part.from_text(text=TRANSCRIBE_PROMPT),
                        ],
                    )
                ],
                config=types.GenerateContentConfig(temperature=0.0, max_output_tokens=256),
            )
            return self._clean_transcript(response.text or "")

        return await asyncio.to_thread(_run)

    async def synthesize_customer_hungarian(self, text: str) -> tuple[str, str]:
        """Ügyfél válasz felolvasása – magyar Gemini TTS (csak a válasz szövege)."""
        if not self._client:
            raise RuntimeError("GEMINI_API_KEY nincs beállítva")

        spoken = (text or "").strip()
        if not spoken:
            return "", ""

        def _run() -> tuple[bytes, str]:
            response = self._client.models.generate_content(
                model=self.tts_model,
                contents=spoken,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        language_code="hu-HU",
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name=self.tts_voice,
                            )
                        ),
                    ),
                ),
            )
            if not response.candidates:
                return b"", ""
            for part in response.candidates[0].content.parts:
                inline = getattr(part, "inline_data", None)
                if inline and inline.data and (inline.mime_type or "").startswith("audio"):
                    return inline.data, inline.mime_type or "audio/wav"
            return b"", ""

        audio_bytes, mime = await asyncio.to_thread(_run)
        if not audio_bytes:
            return "", ""
        return base64.b64encode(audio_bytes).decode("ascii"), mime
