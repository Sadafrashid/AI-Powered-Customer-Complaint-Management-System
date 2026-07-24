"""
Thin wrapper around the Groq SDK.

We primarily use `gemma2-9b-it` (fast, cheap, mandated by the assignment) and
fall back to `llama-3.3-70b-versatile` for calls that need stronger reasoning
(risk assessment, root cause / CAPA suggestions) or when the primary model's
JSON output fails to parse.
"""
import json
import re
from typing import Optional

from groq import Groq

from app.config import settings

_client: Optional[Groq] = None


def get_client() -> Groq:
    global _client
    if _client is None:
        _client = Groq(api_key=settings.groq_api_key)
    return _client


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    return text


def chat_json(system_prompt: str, user_prompt: str, use_strong_model: bool = False, temperature: float = 0.2) -> dict:
    """
    Calls Groq chat completion and parses a JSON object from the response.
    Retries once with the stronger fallback model if parsing fails.
    """
    model = settings.groq_model_fallback if use_strong_model else settings.groq_model_primary
    client = get_client()

    def _call(m: str) -> str:
        resp = client.chat.completions.create(
            model=m,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
        )
        return resp.choices[0].message.content

    raw = _call(model)
    try:
        return json.loads(_strip_code_fences(raw))
    except Exception:
        # Retry once with the stronger model for robustness
        if not use_strong_model:
            raw2 = _call(settings.groq_model_fallback)
            try:
                return json.loads(_strip_code_fences(raw2))
            except Exception:
                return {}
        return {}


def chat_text(system_prompt: str, user_prompt: str, use_strong_model: bool = False, temperature: float = 0.4) -> str:
    model = settings.groq_model_fallback if use_strong_model else settings.groq_model_primary
    client = get_client()
    resp = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return resp.choices[0].message.content
