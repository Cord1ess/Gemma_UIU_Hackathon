"""Nirnoy engine — FastAPI.

Run:  uvicorn main:app --reload --port 8000   (from backend/)
"""

import io
import json
import time
import traceback

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from PIL import Image

import db
import fallback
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
        """Outer guard: no exception may kill the stream. The clinician always
        gets a rendered result, even if every model call fails."""
        try:
            yield from _pipeline()
        except Exception as e:
            traceback.print_exc()
            yield json.dumps({"result": fallback.build(
                {}, sym, rec, "", f"{type(e).__name__}: {e}")}) + "\n"

    def _pipeline():
        t0 = time.time()
        yield _stage("received", "done", (time.time() - t0) * 1000)

        try:
            pil = Image.open(io.BytesIO(raw))
            pil.load()
        except Exception as e:
            yield _stage("received", "failed", 0, "unreadable image")
            yield json.dumps({"result": fallback.build(
                {}, sym, rec, "", f"Unreadable image: {e}")}) + "\n"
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

        # Reader B — degrades to Reader A only rather than dying
        yield _stage("readerB", "active")
        t = time.time()
        mime = image.content_type or "image/png"
        visual = ""
        try:
            visual = gemma.visual_read(prompts.VISION_PROMPT, raw, mime)
        except Exception as e:
            yield _stage("readerB", "failed", (time.time() - t) * 1000, str(e)[:120])
        else:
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
        result, err = None, None
        for attempt in range(2):
            p = prompt if attempt == 0 else prompt + (
                "\n\nCRITICAL: Output the JSON object ONLY. No preamble, no "
                "restatement of the task, no explanation. Start with { and end with }."
            )
            try:
                result = gemma.synthesise(p)
                break
            except Exception as e:
                err = e

        if result is None:
            # Never leave the clinician with nothing — deterministic triage.
            yield _stage("synthesis", "failed", (time.time() - t) * 1000, "using rule-based fallback")
            result = fallback.build(findings, sym, rec, visual, str(err)[:160])
        else:
            yield _stage("synthesis", "done", (time.time() - t) * 1000)

        result = _sanitise(result, findings, visual)

        try:  # a DB failure must never cost the clinician their result
            pid = db.create_patient(pat) if any(pat.values()) else None
            result["screening_id"] = db.save_screening(pid, result, sym, rec)
            result["patient_id"] = pid
        except Exception as e:
            result["save_error"] = str(e)[:160]

        yield json.dumps({"result": result}) + "\n"

    return StreamingResponse(run(), media_type="application/x-ndjson")


def _checked(d: dict) -> str:
    return ", ".join(k.replace("_", " ") for k, v in d.items() if v)


VALID_BANDS = {"REFER_NOW", "REVIEW", "LOW_CONCERN", "INSUFFICIENT"}
VALID_CONC = {"HIGH", "MODERATE", "DISCORDANT", "N/A"}
VALID_LIKE = {"LIKELY", "POSSIBLE", "UNLIKELY"}


def _sanitise(r: dict, findings: dict, visual: str) -> dict:
    """The model returns free-form JSON. Coerce every field the UI reads so a
    malformed value degrades to something renderable instead of a blank panel."""
    if not isinstance(r, dict):
        r = {}

    band = str(r.get("band", "")).upper().replace(" ", "_").replace("-", "_")
    r["band"] = band if band in VALID_BANDS else "INSUFFICIENT"

    conc = str(r.get("concordance", "N/A")).upper()
    r["concordance"] = conc if conc in VALID_CONC else "N/A"

    for k in ("headline_en", "headline_bn", "reasoning_en", "reasoning_bn", "next_test"):
        v = r.get(k)
        r[k] = v.strip() if isinstance(v, str) else ""

    if not r["reasoning_en"] and not r["reasoning_bn"]:
        r["reasoning_en"] = "The model did not return reasoning text for this screening."

    if not r["next_test"]:
        r["next_test"] = {
            "REFER_NOW": "Sputum GeneXpert MTB/RIF — today",
            "REVIEW": "Clinician review",
            "LOW_CONCERN": "Routine care",
            "INSUFFICIENT": "Repeat the chest X-ray",
        }[r["band"]]

    kf = r.get("key_findings")
    r["key_findings"] = [str(x) for x in kf if x] if isinstance(kf, list) else []

    mods = r.get("record_modifiers")
    r["record_modifiers"] = [str(x) for x in mods if x] if isinstance(mods, list) else []

    diff = r.get("differential")
    clean = []
    if isinstance(diff, list):
        for d in diff:
            if not isinstance(d, dict):
                continue
            cond = str(d.get("condition", "")).strip()
            if not cond:
                continue
            lk = str(d.get("likelihood", "")).upper()
            clean.append({
                "condition": cond,
                "likelihood": lk if lk in VALID_LIKE else "POSSIBLE",
                "rationale": str(d.get("rationale", "") or ""),
            })
    r["differential"] = clean

    r["specialist_raw"] = findings if isinstance(findings, dict) else {}
    r["gemma_visual_read"] = visual or ""
    return r


@app.get("/api/patients")
def api_patients():
    return db.list_patients()


@app.get("/api/stats")
def api_stats():
    return db.stats()
