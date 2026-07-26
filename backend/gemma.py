"""Gemma client — switchable provider.

    NIRNOY_PROVIDER = google | openrouter | ollama      (default: google)
    NIRNOY_API_KEY  = <key>                             (google / openrouter)
    NIRNOY_VISION_MODEL  — Reader B, the visual read
    NIRNOY_SYNTH_MODEL   — synthesis + Bangla

Per-reader models are separate on purpose: a medically-tuned model is better at
reading the film, a general Gemma is better at reasoning and at Bangla.
MedGemma is NOT hosted on any Gemma API — it is a local-only option.

Model tags are NEVER guessed. A wrong tag fails loudly at /api/health.
"""

import base64
import json
import os
import re
from pathlib import Path

try:  # load backend/.env so secrets never touch the shell history or the repo
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

PROVIDER = os.environ.get("NIRNOY_PROVIDER", "google").lower()
API_KEY = (
    os.environ.get("NIRNOY_API_KEY")
    or os.environ.get("GEMINI_API_KEY")
    or os.environ.get("GOOGLE_API_KEY")
    or os.environ.get("OPENROUTER_API_KEY")
    or ""
)

# Local default splits the two roles: MedGemma reads the film (medically
# pre-trained vision), general Gemma does the reasoning and the Bangla
# (MedGemma was tuned on medical English — its Bangla is weak).
_DEFAULTS = {
    "google": ("gemma-3-12b-it", "gemma-3-12b-it"),
    "openrouter": ("google/gemma-3-12b-it", "google/gemma-3-12b-it"),
    "ollama": ("medgemma-4b", "gemma3:4b"),
}
# Separate key for synthesis: independent quota from the vision call.
SYNTH_API_KEY = os.environ.get("NIRNOY_SYNTH_API_KEY") or API_KEY

_dv, _ds = _DEFAULTS.get(PROVIDER, _DEFAULTS["google"])
VISION_MODEL = os.environ.get("NIRNOY_VISION_MODEL", _dv)
SYNTH_MODEL = os.environ.get("NIRNOY_SYNTH_MODEL", _ds)

MAX_TOKENS = int(os.environ.get("NIRNOY_MAX_TOKENS", "1200"))
TEMPERATURE = float(os.environ.get("NIRNOY_TEMPERATURE", "0.2"))
TIMEOUT = float(os.environ.get("NIRNOY_TIMEOUT", "180"))

GOOGLE_BASE = "https://generativelanguage.googleapis.com/v1beta"
OPENROUTER_BASE = "https://openrouter.ai/api/v1"


# ---------------------------------------------------------------- providers


def _google(model: str, prompt: str, image: bytes | None, mime: str, key: str = "",
            json_mode: bool = False) -> str:
    import httpx

    key = key or API_KEY

    parts: list[dict] = [{"text": prompt}]
    if image:
        parts.append(
            {"inline_data": {"mime_type": mime, "data": base64.b64encode(image).decode()}}
        )
    cfg = {"temperature": TEMPERATURE, "maxOutputTokens": MAX_TOKENS}
    if json_mode:
        # Native structured output — far more reliable than instructing the
        # model to "return only JSON", which it ignored and restated the prompt.
        cfg["responseMimeType"] = "application/json"
    body = {"contents": [{"role": "user", "parts": parts}], "generationConfig": cfg}
    last = None
    for attempt in range(3):  # transient disconnects are common on this endpoint
        try:
            r = httpx.post(
                f"{GOOGLE_BASE}/models/{model}:generateContent",
                params={"key": key},
                json=body,
                timeout=TIMEOUT,
            )
            break
        except (httpx.TransportError, httpx.TimeoutException) as e:
            last = e
    else:
        raise RuntimeError(f"Google API unreachable after 3 tries: {last}")

    if r.status_code != 200:
        raise RuntimeError(f"Google API {r.status_code}: {r.text[:300]}")
    data = r.json()
    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        raise RuntimeError(f"Unexpected Google response: {json.dumps(data)[:300]}")
    # Gemma 4 emits reasoning as parts flagged thought=true. Concatenating them
    # would put chain-of-thought into the visual read and break JSON parsing.
    answer = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    return answer or "".join(p.get("text", "") for p in parts)


def _openrouter(model: str, prompt: str, image: bytes | None, mime: str, key: str = "") -> str:
    import httpx

    key = key or API_KEY

    content: list[dict] = [{"type": "text", "text": prompt}]
    if image:
        url = f"data:{mime};base64,{base64.b64encode(image).decode()}"
        content.append({"type": "image_url", "image_url": {"url": url}})
    r = httpx.post(
        f"{OPENROUTER_BASE}/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "messages": [{"role": "user", "content": content}],
            "temperature": TEMPERATURE,
            "max_tokens": MAX_TOKENS,
        },
        timeout=TIMEOUT,
    )
    if r.status_code != 200:
        raise RuntimeError(f"OpenRouter {r.status_code}: {r.text[:300]}")
    return r.json()["choices"][0]["message"]["content"]


def _ollama(model: str, prompt: str, image: bytes | None, mime: str, key: str = "") -> str:
    import ollama

    msg: dict = {"role": "user", "content": prompt}
    if image:
        msg["images"] = [base64.b64encode(image).decode()]
    client = ollama.Client(host=os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434"))
    res = client.chat(
        model=model,
        messages=[msg],
        options={"num_predict": MAX_TOKENS, "temperature": TEMPERATURE},
    )
    return res["message"]["content"]


_CALL = {"google": _google, "openrouter": _openrouter, "ollama": _ollama}


def _chat(model: str, prompt: str, image: bytes | None = None, mime: str = "image/png",
          key: str | None = None, json_mode: bool = False) -> str:
    fn = _CALL.get(PROVIDER)
    if fn is None:
        raise RuntimeError(f"Unknown NIRNOY_PROVIDER '{PROVIDER}'")
    if PROVIDER in ("google", "openrouter") and not (key or API_KEY):
        raise RuntimeError("No API key. Set NIRNOY_API_KEY.")
    if PROVIDER == "google":
        return fn(model, prompt, image, mime, key or API_KEY, json_mode)
    return fn(model, prompt, image, mime, key or API_KEY)


# ---------------------------------------------------------------- public API


def visual_read(prompt: str, image_bytes: bytes, mime: str = "image/png") -> str:
    return _chat(VISION_MODEL, prompt, image_bytes, mime, key=API_KEY).strip()


def synthesise(prompt: str) -> dict:
    """Uses its own key when one is configured — separate quota from the vision
    call, so a rate limit on one does not take out the other."""
    return _parse_json(_chat(SYNTH_MODEL, prompt, key=SYNTH_API_KEY, json_mode=True))


def available() -> tuple[bool, str]:
    """(reachable, detail). Drives the connection banner. Must be fast —
    it runs on page load."""
    if PROVIDER == "ollama":
        if not _port_open():
            return False, "Ollama is not running (nothing listening on 11434)"
        return True, f"ollama · {VISION_MODEL}"

    if not API_KEY:
        return False, "No API key set (NIRNOY_API_KEY)"

    import httpx

    try:
        if PROVIDER == "google":
            r = httpx.get(f"{GOOGLE_BASE}/models", params={"key": API_KEY}, timeout=6)
            if r.status_code != 200:
                return False, f"Google API {r.status_code}: {r.text[:160]}"
            names = [m["name"].split("/")[-1] for m in r.json().get("models", [])]
            missing = [m for m in {VISION_MODEL, SYNTH_MODEL} if m not in names]
            if missing:
                gemmas = [n for n in names if "gemma" in n.lower()]
                return False, f"model(s) {missing} not available. Gemma models on this key: {gemmas}"
            return True, f"google · {VISION_MODEL}"

        r = httpx.get(
            f"{OPENROUTER_BASE}/key",
            headers={"Authorization": f"Bearer {API_KEY}"},
            timeout=6,
        )
        if r.status_code != 200:
            return False, f"OpenRouter {r.status_code}: {r.text[:160]}"
        return True, f"openrouter · {VISION_MODEL}"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def _port_open(timeout=0.3) -> bool:
    """Fail fast — the ollama client burns ~2.4s on internal retries when the
    daemon is down, far too slow for a health check on page load."""
    import socket
    from urllib.parse import urlparse

    u = urlparse(os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434"))
    try:
        with socket.create_connection((u.hostname, u.port or 11434), timeout):
            return True
    except OSError:
        return False


# ---------------------------------------------------------------- JSON

_FENCE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.MULTILINE)


def _parse_json(raw: str) -> dict:
    """Models emit markdown fences regardless of instructions. Strip
    defensively, then fall back to the first {...} block."""
    text = _FENCE.sub("", raw).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass
    raise ValueError(f"Model did not return JSON. First 200 chars: {raw[:200]}")
