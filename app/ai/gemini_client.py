"""Google Gemini API client wrapper with JSON parsing and safe mock-mode awareness."""

import json
import logging
import re
from typing import Any

from google import genai
from google.genai import types

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class GeminiClient:
    """Thin wrapper over google-genai for text and structured JSON generation."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: genai.Client | None = None

    @property
    def is_mock_mode(self) -> bool:
        return self.settings.use_mock_ai

    def _get_client(self) -> genai.Client:
        if self._client is None:
            self._client = genai.Client(api_key=self.settings.GEMINI_API_KEY)
        return self._client

    def generate_text(self, prompt: str, temperature: float = 0.4) -> str:
        """Generate plain text from Gemini."""
        if self.is_mock_mode:
            raise RuntimeError("GeminiClient.generate_text called while AI_MOCK_MODE is active.")

        client = self._get_client()
        response = client.models.generate_content(
            model=self.settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=temperature),
        )
        return (response.text or "").strip()

    def generate_json(self, prompt: str, temperature: float = 0.3) -> Any:
        """Generate and parse JSON output from Gemini."""
        if self.is_mock_mode:
            raise RuntimeError("GeminiClient.generate_json called while AI_MOCK_MODE is active.")

        client = self._get_client()
        response = client.models.generate_content(
            model=self.settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=temperature,
                response_mime_type="application/json",
            ),
        )
        raw_text = (response.text or "").strip()
        return self._parse_json_payload(raw_text)

    @staticmethod
    def _parse_json_payload(raw_text: str) -> Any:
        """Parse JSON robustly, stripping markdown code fences if present."""
        cleaned = raw_text.strip()
        fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
        if fence_match:
            cleaned = fence_match.group(1).strip()
        return json.loads(cleaned)


gemini_client = GeminiClient()
