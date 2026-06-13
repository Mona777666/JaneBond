"""Groq API kliens – OpenAI-kompatibilis chat completions."""

import os

import httpx

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "llama-3.3-70b-versatile"

HUNGARIAN_RULES = """
NYELV (KÖTELEZŐ):
- KIZÁRÓLAG MAGYARUL válaszolj – soha angolul vagy más nyelven.
- Természetes, magyar beszélt nyelv, telekom ügyfél hangnem.

SZEREPKÖR A CHATBEN:
- A "user" üzenetek az értékesítőtől (sales) jönnek – te az ügyfél vagy.
- Te csak reagálsz, nem kezdeményezed a beszélgetést.
"""


class GroqClient:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str = GROQ_BASE_URL,
    ):
        self.api_key = api_key or os.getenv("GROQ_API_KEY", "")
        self.model = model or os.getenv("GROQ_MODEL", DEFAULT_MODEL)
        self.base_url = base_url.rstrip("/")

    def configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    async def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 512,
    ) -> str:
        if not self.configured():
            raise RuntimeError("GROQ_API_KEY nincs beállítva")

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=headers,
            )
            if response.status_code == 401:
                raise RuntimeError("Érvénytelen Groq API kulcs")
            if response.status_code == 429:
                raise RuntimeError("Groq rate limit – próbáld újra pár másodperc múlva")
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"].strip()

    async def health(self) -> bool:
        if not self.configured():
            return False
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.base_url}/models",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
                return response.status_code == 200
        except httpx.HTTPError:
            return False


def build_groq_messages(system_prompt: str, conversation: list) -> list[dict[str, str]]:
    """Teljes kontextus: system + beszélgetés előzmények (user=sales, assistant=ügyfél)."""
    full_system = f"{system_prompt.strip()}\n\n{HUNGARIAN_RULES.strip()}"
    messages: list[dict[str, str]] = [{"role": "system", "content": full_system}]
    for msg in conversation:
        role = msg.role if hasattr(msg, "role") else msg["role"]
        content = msg.content if hasattr(msg, "content") else msg["content"]
        if role not in ("user", "assistant"):
            continue
        messages.append({"role": role, "content": content})
    return messages
