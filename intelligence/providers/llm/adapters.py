"""Wire format: OpenAI chat completions, served by Groq, OpenAI, local servers and Gemini.

Gemini uses Google's OpenAI-compatible endpoint (Bearer key), so it needs no second adapter.
"""

from typing import Any

from intelligence.providers.llm.base import HTTPProvider


class OpenAICompatibleProvider(HTTPProvider):
    def _request(self, system: str, user: str) -> tuple[str, dict[str, str], dict[str, Any]]:
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0,
        }
        return f"{self.base_url}/chat/completions", headers, body

    def _parse(self, data: dict[str, Any]) -> tuple[str, str, int, int]:
        usage = data.get("usage") or {}
        return (
            data["choices"][0]["message"]["content"],
            str(data.get("model") or self.model),
            int(usage.get("prompt_tokens") or 0),
            int(usage.get("completion_tokens") or 0),
        )
