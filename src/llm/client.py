import requests
import json
from typing import Dict, Optional, Any
from ..config import settings
from ..logger import logger

class LLMClient:
    """
    Minimal OpenAI-compatible LLM client with support for:
      - Direct DeepSeek (if DEEPSEEK_API_KEY provided)
      - OpenRouter fallback (if OPENROUTER_API_KEY provided)
    It provides chat completion-like interface: send messages, get text response.
    """

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        # Priority: explicit key > DEEPSEEK > OPENROUTER
        self.api_key = api_key or settings.DEEPSEEK_API_KEY or settings.OPENROUTER_API_KEY
        self.base_url = base_url or settings.DEEPSEEK_BASE_URL
        if not self.api_key:
            logger.warning("LLMClient: No API key provided. LLM calls will fail unless you set DEEPSEEK_API_KEY or OPENROUTER_API_KEY")

        # If using OpenRouter without a DeepSeek base URL, use OpenRouter chat endpoint:
        if self.api_key and not settings.DEEPSEEK_API_KEY and settings.OPENROUTER_API_KEY:
            # OpenRouter endpoint pattern (hosted): https://api.openrouter.ai/v1/chat/completions
            self.base_url = "https://api.openrouter.ai/v1"
            self._is_openrouter = True
        else:
            self._is_openrouter = False

    def chat(self, messages: list, model: str = "gpt-4o-mini", max_tokens: int = 512, temperature: float = 0.0) -> Dict[str, Any]:
        """
        messages: [{role: "system"/"user"/"assistant", "content": "..."}]
        Returns the assistant content and raw response.
        """
        if not self.api_key:
            raise RuntimeError("No LLM API key configured")

        if self._is_openrouter:
            url = f"{self.base_url}/chat/completions"
            headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
            payload = {
                "model": model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature
            }
            r = requests.post(url, headers=headers, json=payload, timeout=30)
        else:
            # assuming DeepSeek / OpenAI-compatible endpoint
            url = f"{self.base_url}/chat/completions"
            headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
            payload = {
                "model": model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature
            }
            r = requests.post(url, headers=headers, json=payload, timeout=30)

        if r.status_code >= 400:
            logger.error("LLM API error %s: %s", r.status_code, r.text)
            raise RuntimeError(f"LLM API error {r.status_code}: {r.text}")

        data = r.json()
        # Attempt to extract assistant text like OpenAI
        try:
            content = data["choices"][0]["message"]["content"]
        except Exception:
            # fallback: try other shapes
            content = data.get("choices", [{}])[0].get("text") or json.dumps(data)
        return {"text": content, "raw": data}
