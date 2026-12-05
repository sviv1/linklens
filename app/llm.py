"""Minimal client for any OpenAI-compatible API (chat completions + embeddings)."""

import json

import httpx

from app.config import settings


class LLMUnavailable(RuntimeError):
    pass


def _headers() -> dict[str, str]:
    if not settings.llm_enabled:
        raise LLMUnavailable("LLM is not configured; set LLM_API_KEY or LLM_BASE_URL")
    return {"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else {}


async def chat_json(http: httpx.AsyncClient, system: str, user: str) -> dict:
    resp = await http.post(
        f"{settings.llm_base_url}/chat/completions",
        headers=_headers(),
        json={
            "model": settings.llm_model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        },
        timeout=settings.llm_timeout_seconds,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise LLMUnavailable("Model did not return valid JSON") from exc
    if not isinstance(data, dict):
        raise LLMUnavailable("Model returned JSON that is not an object")
    return data


async def embed(http: httpx.AsyncClient, text: str) -> list[float]:
    resp = await http.post(
        f"{settings.llm_base_url}/embeddings",
        headers=_headers(),
        json={"model": settings.embed_model, "input": text[:8000]},
        timeout=settings.llm_timeout_seconds,
    )
    resp.raise_for_status()
    vector = resp.json()["data"][0]["embedding"]
    if len(vector) != settings.embed_dim:
        raise LLMUnavailable(f"Embedding has {len(vector)} dimensions; EMBED_DIM is {settings.embed_dim}")
    return vector
