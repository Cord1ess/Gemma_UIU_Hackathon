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

## Setup

### Prerequisites
- Node.js 20+ (`node --version`)
- Python 3.12 + [uv](https://docs.astral.sh/uv/)
- [Ollama](https://ollama.com) with a Gemma vision model pulled

```powershell
ollama list                 # find your Gemma vision tag
$env:NIRNOY_MODEL = "<tag>" # if it is not gemma3:4b
```

### Backend

```powershell
cd backend
uv venv --python 3.12
uv pip install -r requirements.txt      # includes torch — several GB
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```

Or from the repo root: `.\start-backend.ps1`

Check it: <http://127.0.0.1:8000/api/health>

```json
{ "ok": true, "ollama": true, "txrv": true, "model": "..." }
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
| Frontend | SvelteKit (static), zero runtime deps, plain CSS |
| Backend | FastAPI, NDJSON streaming for live pipeline stages |
| Database | SQLite — one file, **no patient names**, clinic reference only |
| Specialist | TorchXRayVision `densenet121-res224-all` |
| LLM | Gemma via Ollama, fully local |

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
