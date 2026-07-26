"""Isolate the Reader B failure: text-only vs image, and inspect the raw error."""
import base64
from pathlib import Path

import httpx

import gemma

SAMPLES = Path(__file__).resolve().parent.parent / "assets" / "samples"
KEY = gemma.API_KEY
M = gemma.VISION_MODEL
URL = f"{gemma.GOOGLE_BASE}/models/{M}:generateContent"

print("model:", M)

print("\n--- 1. text only ---")
try:
    r = httpx.post(URL, params={"key": KEY},
                   json={"contents": [{"role": "user", "parts": [{"text": "Reply with the word OK."}]}]},
                   timeout=90)
    print(r.status_code, r.text[:300])
except Exception as e:
    print("EXC:", type(e).__name__, e)

print("\n--- 2. with image ---")
img = (SAMPLES / "fibrosis_2.png").read_bytes()
print("image bytes:", len(img), "-> b64:", len(base64.b64encode(img)))
try:
    r = httpx.post(
        URL, params={"key": KEY},
        json={"contents": [{"role": "user", "parts": [
            {"text": "Describe this image in one sentence."},
            {"inline_data": {"mime_type": "image/png",
                             "data": base64.b64encode(img).decode()}},
        ]}]},
        timeout=180)
    print(r.status_code, r.text[:400])
except Exception as e:
    print("EXC:", type(e).__name__, e)

print("\n--- 3. with image, camelCase inlineData ---")
try:
    r = httpx.post(
        URL, params={"key": KEY},
        json={"contents": [{"role": "user", "parts": [
            {"text": "Describe this image in one sentence."},
            {"inlineData": {"mimeType": "image/png",
                            "data": base64.b64encode(img).decode()}},
        ]}]},
        timeout=180)
    print(r.status_code, r.text[:400])
except Exception as e:
    print("EXC:", type(e).__name__, e)
