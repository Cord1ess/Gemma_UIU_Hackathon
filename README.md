# Nirnoy (নির্ণয়)

**Point-of-care TB screening triage for rural Bangladesh.** Chest X-ray in, Bangla referral decision out, running entirely on a clinic laptop with no internet.

> **Screening support — not a diagnosis.** Chest radiography is a WHO *triage* test. Confirmation is bacteriological (sputum GeneXpert MTB/RIF). This tool decides who is sent for that test.

Bangladesh carries **3.6% of the world's TB burden**, incidence is stuck at **221 per 100,000**, and **44,000 people died of TB in 2023**. Rural clinics have X-ray machines. They do not have radiologists.

- [IDEA.md](IDEA.md) — the concept and roadmap
- [IMPLEMENTATION.md](IMPLEMENTATION.md) — build plan
- [DESIGN.md](DESIGN.md) — design system

---

## How Gemma is used

Not as a narrator for a classifier. Three readers feed one reasoning step:

| | Reader | What it does |
|---|---|---|
| **A** | TorchXRayVision DenseNet-121 | 18 radiological findings with probabilities. **No TB label** — it reports findings, not diagnoses |
| **B** | Gemma vision | Independent visual read of the same film, blind to Reader A |
| **C** | Patient record | History, comorbidity, prior treatment — **a classifier cannot read this** |

**Gemma synthesises all three** into a triage band, a differential, and a Bangla referral. Delete Gemma and you do not lose the prose — you lose the entire clinical layer.

### The case that proves it

| | Film | Record | Result |
|---|---|---|---|
| 1 | Upper-lobe fibrosis, volume loss | *(none)* | 🔴 **REFER NOW** |
| 2 | **Same film** | TB treated 2019, course completed, asymptomatic | 🟢 **LOW CONCERN** — post-treatment scarring |

Identical pixels. Opposite decision. That gap is what the language model is for.

---

[![Project Demo](https://img.youtube.com/vi/y_9XFZe_YXc/maxresdefault.jpg)](https://www.youtube.com/watch?v=y_9XFZe_YXc)

## Setup

### Prerequisites
- Node.js 20+ · Python 3.12 + [uv](https://docs.astral.sh/uv/)
- A [Google AI Studio](https://aistudio.google.com/apikey) key (free tier), **or** Ollama for fully local operation

### Backend

```powershell
cd backend
uv venv --python 3.12
uv pip install -r requirements.txt      # includes torch — several GB
copy .env.example .env                  # then add your API key
.\.venv\Scripts\python.exe -m uvicorn main:app --port 8000
```

Or from the repo root: `.\start-backend.ps1`

Check it: <http://127.0.0.1:8000/api/health>

```json
{ "ok": true, "vision_model": "gemma-4-31b-it",
  "synth_model": "gemma-4-26b-a4b-it", "txrv": true }
```

> **`NIRNOY_MAX_TOKENS` matters more than it looks.** Gemma 4 reasons at length
> before answering. Below ~4000 it is truncated mid-thought and never emits the
> JSON, so the rule-based fallback takes over. 6000 is the speed/reliability
> balance we settled on.

### Fully local (no internet)

```powershell
ollama pull hf.co/unsloth/medgemma-4b-it-GGUF:Q4_K_M   # medical vision
ollama pull gemma3:4b                                   # synthesis + Bangla
# then set NIRNOY_PROVIDER=ollama in .env
```

### Frontend

```powershell
cd frontend
npm install
npm run dev        # http://localhost:5173, proxies /api to :8000
```

Or from the repo root: `.\start-frontend.ps1`

---

## Architecture

```
📷 chest X-ray
      ↓
 ┌────────────────┬─────────────────┬──────────────┐
 │ TorchXRayVision │  Gemma vision   │   Patient    │
 │ 18 findings     │  independent    │   record     │
 └────────┬────────┴────────┬────────┴──────┬───────┘
          └────────┬────────┴───────────────┘
                   ↓
          GEMMA SYNTHESIS
                   ↓
   band · differential · concordance ·
   record modifiers · Bangla referral slip
```

| Layer | Choice |
|---|---|
| Frontend | SvelteKit (static), zero runtime deps, plain CSS, Bangla-first bilingual, light/dark |
| Backend | FastAPI, NDJSON streaming so the UI narrates each pipeline stage live |
| Database | SQLite — one file, **no patient names**, clinic reference only |
| Reader A | TorchXRayVision `densenet121-res224-all` |
| Gemma | Switchable provider — Google API or local Ollama, separate model per reader |

## It always returns a result

A clinician must never be left with a spinner and an error. Every failure path
degrades to something renderable:

| Failure | Behaviour |
|---|---|
| Reader A unavailable | Gemma reads the film alone |
| Reader B unavailable | Reader A's findings carry the result |
| Synthesis fails or returns unparseable output | **Deterministic rule-based triage** (`fallback.py`) from findings + record rules |
| Unreadable image | `INSUFFICIENT` result, not an error page |
| Database write fails | Result is still returned |
| Malformed stream line | Skipped, run continues |

Every field is sanitised before it reaches the UI, and degraded results say so
in both languages rather than passing themselves off as a full reading.

## Validation

Reader A was checked against two sources, and we report both outcomes.

**Indiana chest X-ray collection — discriminates well.** Effusion 0.97 and
Nodule 0.89 on labelled abnormals; normal films peak at 0.23–0.27.

**A second labelled TB/Normal set — no separation** (−0.051, the wrong
direction). Histogram equalisation and CLAHE both failed to rescue it. The two
classes came from different sources (mode `L`, mean ~150 vs RGB, mean ~110), so
this is cross-dataset domain shift.

We report this rather than hide it, and it is precisely why the system does not
rely on a classifier alone. **Reader A has no tuberculosis label and is not a TB
detector** — it is an instrument. TB suspicion comes from findings *plus history*
*plus* Gemma's reasoning. Reproduce with `check_samples.py` and `check_labelled.py`.

---

## Limitations

Stated first, not last.

- **Not clinical-grade.** Google states this of MedGemma directly; it is true here
- **Not validated on Bangladeshi films.** The DenseNet is trained on NIH/CheXpert/MIMIC data
- **Screening only.** No output of this system confirms tuberculosis
- Reader A has no TB label by design — TB suspicion is inferred from findings plus history
- Sample scenarios are illustrative, not a clinical evaluation

## Roadmap

Chest X-ray is modality #1 of a platform. Adding one is a registry entry, not a rewrite — see [IDEA.md §7](IDEA.md): CBC report → dengue triage, sputum smear → AFB (closes the TB loop), blood smear → malaria, skin lesion → arsenicosis, fundus → diabetic retinopathy.
