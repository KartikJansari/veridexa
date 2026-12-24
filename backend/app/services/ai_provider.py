import json
import logging
import re
import time
from typing import Any, Dict, List, Optional, Tuple
import httpx
import numpy as np

from app.core.config import settings

logger = logging.getLogger("veridexa.ai_provider")

# Mutable runtime configuration initialized from environment settings.
_runtime_ai_config: Dict[str, Any] = {
    "provider": (settings.AI_PROVIDER or "auto").lower().strip(),
    "gemini_model": settings.GEMINI_MODEL,
    "gemini_embedding_model": settings.GEMINI_EMBEDDING_MODEL,
    "openai_model": settings.OPENAI_MODEL,
    "openai_embedding_model": settings.OPENAI_EMBEDDING_MODEL,
}


def _has_key(val: Optional[str]) -> bool:
    return bool(val and val.strip() and not val.strip().startswith("your-"))


def resolve_provider() -> str:
    """
    Resolve the effective AI backend ('gemini', 'openai', or 'local')
    based on requested provider and configured API keys.
    """
    requested = (_runtime_ai_config.get("provider") or "auto").lower().strip()
    has_gemini = _has_key(settings.GEMINI_API_KEY)
    has_openai = _has_key(settings.OPENAI_API_KEY)

    if requested == "local":
        return "local"
    if requested == "gemini":
        return "gemini" if has_gemini else "local"
    if requested == "openai":
        return "openai" if has_openai else "local"

    # "auto": prefer configured cloud provider, otherwise safe local fallback
    if has_gemini:
        return "gemini"
    if has_openai:
        return "openai"
    return "local"


def get_ai_status() -> Dict[str, Any]:
    """Return active AI provider metadata without exposing secret API keys."""
    active = resolve_provider()
    return {
        "requested_provider": _runtime_ai_config.get("provider", "auto"),
        "active_provider": active,
        "fallback_active": active == "local",
        "gemini_configured": _has_key(settings.GEMINI_API_KEY),
        "openai_configured": _has_key(settings.OPENAI_API_KEY),
        "gemini_model": _runtime_ai_config["gemini_model"],
        "gemini_embedding_model": _runtime_ai_config["gemini_embedding_model"],
        "openai_model": _runtime_ai_config["openai_model"],
        "openai_embedding_model": _runtime_ai_config["openai_embedding_model"],
        "embedding_dimension": settings.EMBEDDING_DIMENSION,
    }


def update_ai_config(updates: Dict[str, Any]) -> Dict[str, Any]:
    """Update non-secret runtime AI provider/model preferences."""
    allowed_providers = {"auto", "gemini", "openai", "local"}
    if "provider" in updates and updates["provider"] is not None:
        prov = str(updates["provider"]).lower().strip()
        if prov not in allowed_providers:
            raise ValueError(f"Unsupported provider '{prov}'. Must be one of {sorted(allowed_providers)}.")
        _runtime_ai_config["provider"] = prov

    for key in ("gemini_model", "gemini_embedding_model", "openai_model", "openai_embedding_model"):
        if key in updates and updates[key]:
            _runtime_ai_config[key] = str(updates[key]).strip()

    return get_ai_status()


def _normalize_vector(vec: List[float]) -> List[float]:
    arr = np.array(vec, dtype=np.float32)
    norm = float(np.linalg.norm(arr))
    if norm > 0.0:
        arr = arr / norm
    return [round(float(x), 6) for x in arr]


def _extract_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    """Parse JSON safely from LLM text, stripping markdown code fences if present."""
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            return None
        try:
            parsed = json.loads(match.group(0))
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None


def _post_with_retry(
    client: httpx.Client,
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    json_body: Dict[str, Any],
    max_attempts: int = 3,
) -> httpx.Response:
    """POST with backoff on transient 429/502/503/504 or timeout errors."""
    retry_statuses = {429, 502, 503, 504}
    last_exc: Optional[Exception] = None
    for attempt in range(1, max_attempts + 1):
        try:
            resp = client.post(url, headers=headers, json=json_body)
            if resp.status_code in retry_statuses and attempt < max_attempts:
                if resp.status_code == 429:
                    retry_after = resp.headers.get("Retry-After")
                    delay = min(15.0, float(retry_after)) if retry_after and retry_after.isdigit() else 2.5 * attempt
                else:
                    delay = 0.8 * attempt
                time.sleep(delay)
                continue
            resp.raise_for_status()
            return resp
        except (httpx.TimeoutException, httpx.ConnectError) as exc:
            last_exc = exc
            if attempt < max_attempts:
                time.sleep(0.8 * attempt)
                continue
            raise
        except httpx.HTTPStatusError as exc:
            last_exc = exc
            if exc.response.status_code in retry_statuses and attempt < max_attempts:
                delay = 2.5 * attempt if exc.response.status_code == 429 else 0.8 * attempt
                time.sleep(delay)
                continue
            raise
    assert last_exc is not None
    raise last_exc


def generate_embeddings_batch(texts: List[str]) -> Tuple[Optional[List[List[float]]], str]:
    """
    Generate unit-normalized dense embeddings for a list of texts using the active cloud provider.
    Returns (vectors, provider_name) or (None, 'local') if local fallback should be used.
    """
    if not texts:
        return [], resolve_provider()

    provider = resolve_provider()
    if provider == "local":
        return None, "local"

    dim = settings.EMBEDDING_DIMENSION
    timeout = settings.AI_TIMEOUT_SECONDS

    try:
        with httpx.Client(timeout=timeout) as client:
            if provider == "gemini":
                model = _runtime_ai_config["gemini_embedding_model"]
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents"
                requests_payload = [
                    {
                        "model": f"models/{model}",
                        "content": {"parts": [{"text": t[:8000]}]},
                        "outputDimensionality": dim,
                    }
                    for t in texts
                ]
                resp = _post_with_retry(
                    client,
                    url,
                    headers={"x-goog-api-key": settings.GEMINI_API_KEY},
                    json_body={"requests": requests_payload},
                )
                data = resp.json()
                embeddings = data.get("embeddings", [])
                if len(embeddings) != len(texts):
                    return None, "local"
                return [_normalize_vector(item["values"]) for item in embeddings], "gemini"

            if provider == "openai":
                model = _runtime_ai_config["openai_embedding_model"]
                resp = _post_with_retry(
                    client,
                    "https://api.openai.com/v1/embeddings",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    json_body={
                        "model": model,
                        "input": [t[:8000] for t in texts],
                        "dimensions": dim,
                    },
                )
                data = resp.json().get("data", [])
                data.sort(key=lambda x: x.get("index", 0))
                if len(data) != len(texts):
                    return None, "local"
                return [_normalize_vector(item["embedding"]) for item in data], "openai"
    except Exception as exc:
        logger.warning("Cloud embedding request failed (%s); falling back to local engine: %s", provider, exc)

    return None, "local"


def generate_embedding(text: str) -> Tuple[Optional[List[float]], str]:
    """Generate a single unit-normalized dense embedding via the active cloud provider."""
    if not text or not text.strip():
        return [0.0] * settings.EMBEDDING_DIMENSION, resolve_provider()
    batch_vecs, provider = generate_embeddings_batch([text])
    if batch_vecs is None or not batch_vecs:
        return None, "local"
    return batch_vecs[0], provider


def generate_structured_json(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.1,
) -> Tuple[Optional[Dict[str, Any]], str]:
    """
    Execute a structured JSON completion against Gemini or OpenAI.
    Returns (parsed_json_dict, provider_name) or (None, 'local') on fallback.
    """
    provider = resolve_provider()
    if provider == "local":
        return None, "local"

    timeout = settings.AI_TIMEOUT_SECONDS
    try:
        with httpx.Client(timeout=timeout) as client:
            if provider == "gemini":
                model = _runtime_ai_config["gemini_model"]
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
                payload = {
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": {
                        "temperature": temperature,
                        "responseMimeType": "application/json",
                    },
                }
                resp = _post_with_retry(
                    client,
                    url,
                    headers={"x-goog-api-key": settings.GEMINI_API_KEY},
                    json_body=payload,
                )
                data = resp.json()
                candidates = data.get("candidates", [])
                if not candidates:
                    return None, "local"
                parts = candidates[0].get("content", {}).get("parts", [])
                raw_text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
                parsed = _extract_json_object(raw_text)
                if parsed is not None:
                    return parsed, "gemini"
                return None, "local"

            if provider == "openai":
                model = _runtime_ai_config["openai_model"]
                resp = _post_with_retry(
                    client,
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    json_body={
                        "model": model,
                        "temperature": temperature,
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                choices = resp.json().get("choices", [])
                if not choices:
                    return None, "local"
                raw_text = choices[0].get("message", {}).get("content", "")
                parsed = _extract_json_object(raw_text)
                if parsed is not None:
                    return parsed, "openai"
                return None, "local"
    except Exception as exc:
        logger.warning("Cloud LLM completion failed (%s); falling back to local engine: %s", provider, exc)

    return None, "local"
