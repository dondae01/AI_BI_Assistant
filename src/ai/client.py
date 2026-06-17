"""Google Gemini API client wrapper with token tracking."""

import os

from google import genai
from google.genai import types

MODEL = "gemini-2.0-flash"


class AIClient:
    def __init__(self, api_key: str | None = None):
        key = api_key or os.environ.get("GOOGLE_API_KEY")
        if not key:
            raise ValueError("GOOGLE_API_KEY is not set. Add it to your .env file.")
        self._client = genai.Client(api_key=key)
        self.model_name = MODEL
        self._usage = {"input_tokens": 0, "output_tokens": 0}

    def complete(self, system: str, user: str, max_tokens: int = 2048, **kwargs) -> str:
        """Single-turn completion."""
        config = types.GenerateContentConfig(
            system_instruction=system,
            max_output_tokens=max_tokens,
        )
        response = self._client.models.generate_content(
            model=self.model_name,
            contents=user,
            config=config,
        )
        self._track_usage(response)
        return response.text

    def chat(self, messages: list[dict], system: str = "", max_tokens: int = 1024) -> str:
        """Multi-turn chat completion.

        Accepts messages in {"role": "user"/"assistant", "content": "..."} format
        and converts to Gemini's Content/Part format internally.
        """
        config = types.GenerateContentConfig(
            system_instruction=system or None,
            max_output_tokens=max_tokens,
        )

        # Split prior turns from the current user message
        prior = messages[:-1]
        current = messages[-1]["content"]

        history = [
            types.Content(
                role="model" if msg["role"] == "assistant" else "user",
                parts=[types.Part(text=msg["content"])],
            )
            for msg in prior
        ]

        session = self._client.chats.create(
            model=self.model_name,
            history=history,
            config=config,
        )
        response = session.send_message(current)
        self._track_usage(response)
        return response.text

    def _track_usage(self, response) -> None:
        meta = getattr(response, "usage_metadata", None)
        if meta:
            self._usage["input_tokens"] += getattr(meta, "prompt_token_count", 0) or 0
            self._usage["output_tokens"] += getattr(meta, "candidates_token_count", 0) or 0

    @property
    def usage(self) -> dict:
        return dict(self._usage)

    def usage_summary(self) -> str:
        total = self._usage["input_tokens"] + self._usage["output_tokens"]
        return (
            f"Tokens used — input: {self._usage['input_tokens']:,}  "
            f"output: {self._usage['output_tokens']:,}  "
            f"total: {total:,}"
        )
