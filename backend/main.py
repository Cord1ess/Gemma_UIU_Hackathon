"""Nirnoy engine — FastAPI.

Run:  uvicorn main:app --reload --port 8000   (from backend/)
"""

import io
import json
import time

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from PIL import Image

import db
import gemma
import prompts
from specialists import txrv

app = FastAPI(title="Nirnoy engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:4173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

db.init()


@app.get("/api/health")
def health():
    llm_ok, detail = gemma.available()
    return {
        "ok": llm_ok,
        "llm": llm_ok,
        "detail": detail,
        "provider": gemma.PROVIDER,
        "vision_model": gemma.VISION_MODEL,
        "synth_model": gemma.SYNTH_MODEL,
        "txrv": txrv.available(),
    }


def _stage(key, state, ms=0, message=None):
    e = {"stage": key, "state": state, "ms": round(ms, 1)}
    if message:
        e["message"] = message
    return json.dumps(e) + "\n"


@app.post("/api/screen")
async def api_screen(
    image: UploadFile = File(...),
    symptoms: str = Form("{}"),
    record: str = Form("{}"),
    patient: str = Form("{}"),
):
    raw = await image.read()
    sym = json.loads(symptoms)
    rec = json.loads(record)
    pat = json.loads(patient)

    def run():
        t0 = time.time()
        yield _stage("received", "done", (time.time() - t0) * 1000)

        try:
            pil = Image.open(io.BytesIO(raw))
        except Exception:
            yield json.dumps({"error": "Could not read that image file."}) + "\n"
            return

        # Reader A
        yield _stage("readerA", "active")
        t = time.time()
        try:
            findings = txrv.analyse(pil)
        except Exception as e:
            findings = {}
            yield _stage("readerA", "failed", (time.time() - t) * 1000, str(e)[:120])
        else:
            yield _stage("readerA", "done", (time.time() - t) * 1000)

        # Reader B
        yield _stage("readerB", "active")
        t = time.time()
        mime = image.content_type or "image/png"
        try:
            visual = gemma.visual_read(prompts.VISION_PROMPT, raw, mime)
        except Exception as e:
            yield _stage("readerB", "failed", (time.time() - t) * 1000, str(e)[:120])
            yield json.dumps({"error": f"Gemma unreachable: {e}"}) + "\n"
            return
        yield _stage("readerB", "done", (time.time() - t) * 1000)

        # Record
        yield _stage("record", "active")
        t = time.time()
        sym_txt = _checked(sym) or "None reported"
        rec_txt = _checked(rec) or "No relevant history reported"
        yield _stage("record", "done", (time.time() - t) * 1000)

        # Synthesis
        yield _stage("synthesis", "active")
        t = time.time()
        prompt = prompts.SYNTHESIS_PROMPT.format(
            specialist_findings=json.dumps(findings, indent=1) if findings else "unavailable",
            gemma_visual_read=visual,
            symptoms=sym_txt,
            medical_record=rec_txt,
        )
        try:
            result = gemma.synthesise(prompt)
        except Exception as e:
            yield _stage("synthesis", "failed", (time.time() - t) * 1000, str(e)[:120])
            yield json.dumps({"error": str(e)}) + "\n"
            return
        yield _stage("synthesis", "done", (time.time() - t) * 1000)

        result["specialist_raw"] = findings
        result["gemma_visual_read"] = visual
        result.setdefault("band", "INSUFFICIENT")

        pid = db.create_patient(pat) if any(pat.values()) else None
        result["screening_id"] = db.save_screening(pid, result, sym, rec)
        result["patient_id"] = pid

        yield json.dumps({"result": result}) + "\n"

    return StreamingResponse(run(), media_type="application/x-ndjson")


def _checked(d: dict) -> str:
    return ", ".join(k.replace("_", " ") for k, v in d.items() if v)


@app.get("/api/patients")
def api_patients():
    return db.list_patients()


@app.get("/api/stats")
def api_stats():
    return db.stats()
