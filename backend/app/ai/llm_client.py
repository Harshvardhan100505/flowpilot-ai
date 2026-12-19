import json
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.core.exceptions import ServiceUnavailableError


class OpenAIClient:
    """Thin async wrapper around OpenAI Chat Completions API with structured JSON and tool calling."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        settings = get_settings()
        self.api_key = (api_key or settings.OPENAI_API_KEY or "").strip()
        self.model = model or settings.OPENAI_MODEL
        self.base_url = settings.OPENAI_BASE_URL.rstrip("/")
        self.timeout = settings.OPENAI_TIMEOUT_SECONDS

    def ensure_configured(self) -> None:
        if not self.api_key:
            raise ServiceUnavailableError(
                "OpenAI API key is not configured. Set OPENAI_API_KEY in the backend environment "
                "or configure the OpenAI integration in Settings → Integrations."
            )

    async def chat_completion(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        temperature: float = 0.2,
    ) -> Dict[str, Any]:
        self.ensure_configured()
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        if response_format:
            payload["response_format"] = response_format

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise ServiceUnavailableError("OpenAI API request timed out.") from exc
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError(f"Failed to reach OpenAI API: {exc}") from exc

        if resp.status_code >= 400:
            raise ServiceUnavailableError(
                f"OpenAI API returned HTTP {resp.status_code}. Check your API key, model name, and quota."
            )
        return resp.json()

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
    ) -> Dict[str, Any]:
        raw = await self.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=temperature,
        )
        content = raw["choices"][0]["message"].get("content", "")
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ServiceUnavailableError(
                f"LLM returned malformed JSON output: {exc}"
            ) from exc
        if not isinstance(parsed, dict):
            raise ServiceUnavailableError("LLM output must be a JSON object.")
        return parsed
