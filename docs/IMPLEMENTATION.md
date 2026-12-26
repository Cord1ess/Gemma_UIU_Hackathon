# Nirnoy — Implementation Plan

> **Hackathon document, kept as written.** This plan assumed a Streamlit app with a modality registry. The project shipped as SvelteKit and FastAPI, for chest X-rays only. See [Architecture](ARCHITECTURE.md) for the system as built.

**Window: 3 hours. Team: 3–4.**
Read [IDEA.md](IDEA.md) for the concept. This document is the build.

---

## 0. The rule that governs every decision below

> **A working ugly demo beats a beautiful broken one.**

Every item here is tagged **CORE** (ship or fail) or **STRETCH** (only if CORE is green). When the clock pressures you, cut STRETCH without discussion. Do not negotiate with a feature at minute 140.

**Hard freeze: T+2:30.** No commits after that except the README. Teams lose by pushing at 2:58.

---

## 1. Architecture

Designed so chest X-ray is **modality #1 of a platform**, not the whole application. Adding modality #2 is a config entry, not a rewrite.

```
                         ┌─────────────────┐
                         │  Streamlit UI   │
                         │  modality picker │
                         └────────┬────────┘
                                  │
                         ┌────────▼────────┐
                         │    ROUTER       │  looks up MODALITIES[id]
                         └────────┬────────┘
                                  │
              ┌───────────────────┼───────────────────┐
              ▼                   ▼                   ▼
      ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
      │  Reader A    │   │  Reader B    │   │  Reader C    │
      │  specialist  │   │ Gemma vision │   │ patient      │
      │  (TorchXRay) │   │  independent │   │ RECORD +     │
      │  18 findings │   │  visual read │   │ symptoms     │
      └──────┬───────┘   └──────┬───────┘   └──────┬───────┘
             └──────────────────┼──────────────────┘
                                ▼
                    ┌───────────────────────┐
                    │  GEMMA SYNTHESIS      │  ← the product
                    │  reason → triage JSON │
                    └───────────┬───────────┘
                                ▼
                    ┌───────────────────────┐
                    │ band · differential · │
                    │ concordance · record  │
                    │ modifiers · Bangla    │
                    │ referral slip         │
                    └───────────────────────┘
```

`specialist` is **optional per modality**. Chest X-ray has TorchXRayVision. A CBC report has none — Gemma reads it alone. The router handles both without branching in the UI.

---

## 2. File tree

```
nirnoy/
├── app.py                  # Streamlit entry — UI only, no logic
├── core/
│   ├── registry.py         # MODALITIES dict  ← extensibility lives here
│   ├── router.py           # run_analysis(modality_id, image, context)
│   ├── gemma.py            # Ollama client: vision read + synthesis
│   └── schema.py           # TriageResult dataclass + JSON contract
├── modalities/
│   ├── cxr_tb.py           # v1 — CORE
│   ├── cbc_dengue.py       # v2 — stub, registered but disabled
│   └── smear_malaria.py    # v3 — stub, registered but disabled
├── specialists/
│   └── txrv.py             # TorchXRayVision wrapper + preprocessing
├── assets/samples/         # 5–8 test X-rays
├── requirements.txt
└── README.md
```

**Keep `app.py` free of clinical logic.** If a judge asks "how do you add another disease?", you open `registry.py` and point at one dict. That answer is worth more than any feature.

---

## 3. Setup — T+0:00 to T+0:20, everyone together

Do not split until this is green. If it fails you need to know at minute 15, not minute 90.

```powershell
uv venv
.venv\Scripts\activate
uv pip install streamlit torchxrayvision torch torchvision scikit-image ollama pillow pandas
```

```powershell
# Ollama — check available Gemma vision tags before pulling.
# Tag names change; verify at https://ollama.com/library rather than guessing.
ollama list
ollama pull <gemma-vision-tag>
```

### ⚠️ Gate 1 — TorchXRayVision returns real numbers

```python
import torchxrayvision as xrv, skimage, torch, torchvision

img = skimage.io.imread("assets/samples/test.png")
if img.ndim == 3: img = img.mean(2)
img = xrv.datasets.normalize(img, 255)      # → [-1024, 1024]
img = img[None, ...]

tf = torchvision.transforms.Compose([
    xrv.datasets.XRayCenterCrop(),
    xrv.datasets.XRayResizer(224),
])
img = torch.from_numpy(tf(img))

model = xrv.models.DenseNet(weights="densenet121-res224-all")
out = model(img[None, ...])
print(dict(zip(model.pathologies, out[0].detach().numpy())))
```

> **Use `densenet121-res224-all`.** Every other weight set has untrained labels that predict *randomly* — they will silently poison your demo with confident nonsense. This is the single easiest way to lose without noticing.

> **Do not write your own preprocessing.** The normalisation to [-1024, 1024] and the 224 centre-crop are not optional. Skip them and you get plausible-looking garbage.

### ⚠️ Gate 2 — Gemma reads an image at acceptable speed

Time one vision call end to end.

| Result | Action |
|---|---|
| < 20 s | Proceed as planned |
| 20–45 s | Shorten prompts, cap `num_predict`, proceed |
| > 45 s | **Drop to a smaller Gemma variant immediately.** Do not negotiate |

Remember the dev laptop is Intel Arc / CPU-only — no CUDA. Budget accordingly.

**If both gates pass by T+0:20, you will ship. If Gate 1 fails by T+0:25, cut Reader A entirely and run Gemma-only** — the dual-reader story is nice, the working demo is mandatory.

---

## 4. Core contracts

### `core/schema.py`

```python
from dataclasses import dataclass, field
from typing import Literal, Optional

Band = Literal["REFER_NOW", "REVIEW", "LOW_CONCERN", "INSUFFICIENT"]

@dataclass
class DifferentialItem:
    condition: str                       # "Pulmonary tuberculosis"
    likelihood: Literal["LIKELY", "POSSIBLE", "UNLIKELY"]
    rationale: str                       # what supports or argues against it

@dataclass
class TriageResult:
    band: Band
    headline_en: str
    headline_bn: str
    reasoning_en: str
    reasoning_bn: str
    next_test: str                       # "Sputum GeneXpert MTB/RIF"
    key_findings: list[str] = field(default_factory=list)
    differential: list[DifferentialItem] = field(default_factory=list)
    record_modifiers: list[str] = field(default_factory=list)   # why history moved the band
    concordance: Literal["HIGH", "MODERATE", "DISCORDANT", "N/A"] = "N/A"
    specialist_raw: dict = field(default_factory=dict)
    gemma_visual_read: str = ""
```

> **Never use the word "diagnosis" in the codebase, the UI, or the write-up.** The project's defensibility rests on being a screening triage tool. `differential` is what a clinician actually produces from incomplete information, and it is the honest word. One careless label undoes the whole safety framing.

`record_modifiers` is worth rendering prominently — it is the list of history items that changed the outcome, and it is the most legible evidence that Gemma is reasoning rather than narrating.

Every modality returns this same object. The UI renders it without knowing which modality produced it — that is what makes the platform extensible.

### `core/registry.py` — **the extensibility point**

```python
from dataclasses import dataclass
from typing import Callable, Optional, Literal

@dataclass
class Modality:
    id: str
    label_en: str
    label_bn: str
    input_type: Literal["image", "document"]
    specialist: Optional[Callable]        # None → Gemma reads alone
    vision_prompt: str
    synthesis_prompt: str                 # takes {specialist}, {visual}, {context}
    context_fields: list[str]             # symptom checkboxes the UI renders
    next_test: str
    enabled: bool                         # False → greyed out in the picker
    roadmap_note: str = ""

MODALITIES: dict[str, Modality] = {
    "cxr_tb":       CXR_TB,               # v1 — enabled
    "cbc_dengue":   CBC_DENGUE,           # v2 — enabled=False
    "smear_malaria": SMEAR_MALARIA,       # v3 — enabled=False
    "skin_arsenic":  SKIN_ARSENIC,        # v4 — enabled=False
}
```

**Show the disabled modalities in the UI dropdown, greyed out.** It costs two minutes and communicates the entire platform vision without a word of explanation. A judge sees "Chest X-ray → TB ✅ / CBC report → Dengue 🔒 / Blood smear → Malaria 🔒" and understands instantly that this is infrastructure, not a one-off.

---

## 5. The synthesis prompt — this is the project

Everything else is plumbing. This is where Gemma earns its place, so it gets the most careful work.

```
You are a clinical decision-support assistant for a rural health clinic in
Bangladesh with no radiologist on site. You provide SCREENING TRIAGE, never a
diagnosis.

CONTEXT — Bangladesh TB epidemiology:
- TB incidence 221 per 100,000; Bangladesh carries 3.6% of global TB burden
- Chest X-ray is a TRIAGE test. Confirmation is bacteriological (sputum
  GeneXpert MTB/RIF). Your task is to decide who is sent for that test.
- Confirmatory testing is rationed. Over-referral wastes scarce cartridges;
  under-referral means a missed case who keeps transmitting.

READER A — automated radiological findings (DenseNet, 18 labels, 0–1):
{specialist_findings}

READER B — independent visual read of the same film:
{gemma_visual_read}

PATIENT PRESENTATION:
{symptoms}

PATIENT RECORD (history, comorbidity, prior treatment, current medication):
{medical_record}

RECORD RULES — history can and must override imaging:
- Prior completed TB treatment + fibrosis + NO active symptoms → this is
  post-treatment SCARRING, not active disease. DOWNGRADE.
- Prior TB treatment + active symptoms → relapse risk. Suspect MDR-TB and
  recommend GeneXpert with rifampicin-resistance testing.
- Diabetes → roughly 3x TB risk. UPGRADE.
- HIV positive → major risk multiplier AND atypical, easily-missed
  presentations. UPGRADE even on subtle findings.
- Antibiotic course completed without improvement → argues against bacterial
  pneumonia. UPGRADE toward TB.
- Household TB contact → documented exposure. UPGRADE.
- Smoking history or age > 60 → widen differential toward malignancy. Prefer
  REVIEW over REFER_NOW.

TASK:
1. Identify which findings are TB-suggestive. Weight upper-lobe predominance,
   cavitation, nodularity, fibrosis with volume loss, pleural effusion.
2. State whether the two readers AGREE. If they materially disagree, you MUST
   return concordance "DISCORDANT" and downgrade toward REVIEW.
3. Weigh findings against presentation. Cough >2 weeks, weight loss, night
   sweats, haemoptysis substantially raise suspicion.
4. Apply the RECORD RULES above. For every record item that changed your
   conclusion, add a plain-language entry to "record_modifiers" naming the
   item and the direction it moved the assessment.
5. Produce a DIFFERENTIAL — the ranked conditions consistent with these
   findings and this history. Consider at minimum: pulmonary TB, bacterial
   pneumonia, COPD, bronchiectasis, malignancy, cardiac failure, and treated
   post-TB fibrosis. This is a differential, NOT a diagnosis.
6. If the film is unreadable, wrongly projected, or history is absent, return
   INSUFFICIENT. Do NOT guess. Abstention is a correct answer.
7. Assign exactly one band: REFER_NOW | REVIEW | LOW_CONCERN | INSUFFICIENT
8. Write reasoning in English, then in clear Bangla for a technician with no
   radiology training. Plain words. No jargon. No transliterated English terms
   where a Bangla word exists.

Return ONLY valid JSON matching this schema:
{ "band": ..., "headline_en": ..., "headline_bn": ..., "reasoning_en": ...,
  "reasoning_bn": ..., "key_findings": [...], "concordance": ...,
  "next_test": ...,
  "differential": [ {"condition": ..., "likelihood": ..., "rationale": ...} ],
  "record_modifiers": [...] }
```

**Prompt engineering notes that matter:**

- Rule 6 is what produces the abstention band. Without explicit permission to refuse, the model always answers.
- Rules 3 and 4 force genuine multi-source reasoning. Without them you get finding-narration — the exact failure mode that scores zero on "effective Gemma implementation."
- Rule 2 makes concordance a model judgement rather than a numeric threshold you invented.
- **The RECORD RULES block is the highest-value text in this project.** It is the part TorchXRayVision structurally cannot do, and the first rule — fibrosis plus prior treatment equals scarring — reverses the imaging conclusion outright. Demo that case.
- Ask for JSON *only*. Then strip markdown fences defensively before parsing — models emit them regardless of instructions.

---

## 6. Reader A wrapper — `specialists/txrv.py`

```python
import torchxrayvision as xrv, torch, torchvision, numpy as np

_model = None
def _get_model():
    global _model                      # load once — ~5 s cold, instant after
    if _model is None:
        _model = xrv.models.DenseNet(weights="densenet121-res224-all").eval()
    return _model

def analyse(pil_image) -> dict[str, float]:
    img = np.array(pil_image.convert("L")).astype(np.float32)
    img = xrv.datasets.normalize(img, 255)[None, ...]
    tf = torchvision.transforms.Compose([
        xrv.datasets.XRayCenterCrop(),
        xrv.datasets.XRayResizer(224),
    ])
    t = torch.from_numpy(tf(img))
    with torch.no_grad():
        out = _get_model()(t[None, ...])[0]
    return {p: float(v) for p, v in zip(_get_model().pathologies, out)}

TB_RELEVANT = ["Consolidation", "Infiltration", "Nodule", "Lung Opacity",
               "Fibrosis", "Effusion", "Pleural_Thickening", "Lung Lesion"]
```

Cache the model in Streamlit with `@st.cache_resource` or it reloads on every rerun and the demo crawls.

Pass **all eighteen** findings to Gemma, not just the TB-relevant ones. The negatives carry real information — absent cardiomegaly and effusion argues against a cardiac cause. Use `TB_RELEVANT` only for what you display.

---

## 7. Three-hour schedule

| Time | Task | Owner | Tag |
|---|---|---|---|
| **0:00–0:20** | Env setup. **Gate 1** (TXV) + **Gate 2** (Gemma speed). Nobody splits until both pass | All | CORE |
| **0:20–0:30** | Agree the JSON contract in `schema.py`. Everyone codes against it. Commit it first | All | CORE |
| **0:30–1:20** | `specialists/txrv.py` + finding bar chart | **A** | CORE |
| | Streamlit shell: upload, symptom checkboxes, **patient record panel**, result panel, modality dropdown | **B** | CORE |
| | `core/gemma.py` — vision read + synthesis + JSON parsing | **C** | CORE |
| | Collect 5–8 sample X-rays (Montgomery / Shenzhen / Kaggle TB DB). Write the **paired record scenarios** (§7.1). **Then start the video script** | **D** | CORE |
| **1:20–1:50** | Wire end to end. First full run. Ugly is expected | A+B+C | CORE |
| **1:50–2:05** | Bangla output quality pass — a Bangla-native teammate reads it aloud and fixes what sounds like a machine | **D** | CORE |
| **2:05–2:25** | Surveillance dashboard tab (aggregate counts + bar chart, mock data) | **B** | **STRETCH — highest priority** |
| **2:05–2:25** | Record photo upload → Gemma extracts prior report into the history panel | **C** | STRETCH |
| **2:05–2:25** | Grad-CAM heatmap overlay | **A** | STRETCH — cut at 2:25, no debate |
| **2:25–2:30** | Run every sample image. Fix only demo-breaking bugs | All | CORE |
| **🔒 2:30** | **CODE FREEZE** | | |
| **2:30–3:00** | Record video · write README · push repo | All | CORE |

**Stretch priority, in order:** ① surveillance dashboard — it is the only thing covering hackathon criterion ③, which is otherwise entirely unmet. ② record photo upload — genuine multimodal document processing, and it feeds the feature that carries your strongest demo beat. ③ Grad-CAM — prettier, covers no criterion, **first to cut**.

### 7.1 Paired record scenarios — build these, they are the demo

Person D writes these alongside collecting images. Each is a *sample film plus a patient record*, chosen so the record changes the answer.

| # | Film | Record | Expected band | What it proves |
|---|---|---|---|---|
| 1 | Upper-lobe fibrosis, volume loss | *(no record)* | 🔴 REFER NOW | Imaging-only baseline |
| 2 | **Same film** | TB treated 2019, course completed, no current symptoms | 🟢 LOW CONCERN | **The reversal.** Records override imaging |
| 3 | Subtle infiltrate | HIV positive, 3 weeks cough | 🔴 REFER NOW | Comorbidity upgrades a weak finding |
| 4 | Consolidation | Diabetic, completed antibiotics, no improvement | 🔴 REFER NOW + MDR note | Failed therapy argues against pneumonia |
| 5 | Blurred / rotated film | any | ⚪ INSUFFICIENT | Abstention works |

Scenarios 1 and 2 run back to back are the single most persuasive thirty seconds in your demo. **Verify they actually produce different bands before 2:25** — if the model ignores the record rules, strengthen the RECORD RULES block rather than cutting the feature.

---

## 8. Risk register

| Risk | Likelihood | Mitigation |
|---|---|---|
| Gemma vision too slow on CPU | **High** | Gate 2 catches it at 0:20. Drop model size immediately. Cap output tokens. Keep prompts short |
| Gemma returns prose instead of JSON | **High** | Strip ``` fences, `try/except` around `json.loads`, retry once with "JSON only", then fall back to a rule-based band from Reader A |
| Wrong TXV weights → random labels | Medium | Use `densenet121-res224-all`. Verify against a known-normal film during Gate 1 |
| Grad-CAM eats 40 minutes | **High** | Hard cut at 2:20. The bar chart is 5 minutes and 80% of the visual impact |
| Bangla output reads like machine translation | Medium | Dedicated 15-minute human pass at 1:50. Non-negotiable — this is a *judged* language track adjacent quality |
| Model reloads every Streamlit rerun | **High** | `@st.cache_resource` on both loaders. Easy to forget, very visible when missed |
| Ollama model tag guessed wrong | Medium | `ollama list` before pulling. Verify tags on ollama.com — do not assume a name |
| No sample X-rays ready | Medium | Person D owns this from 0:30. Download before you need them |
| **Model ignores the RECORD RULES — band doesn't flip in scenario 2** | **High** | Test scenarios 1+2 as soon as synthesis runs. Fixes in order: move RECORD RULES above the findings; add "history OVERRIDES imaging" explicitly; state the scarring rule twice. Do not cut the feature — it carries the demo |
| Longer prompt slows inference past the Gate 2 budget | Medium | Send only TB-relevant findings if needed, cap `num_predict`, drop the English reasoning field and keep Bangla only |
| Someone writes "diagnosis" in the UI or README | Medium | Grep for it before freeze. It undoes the safety framing that keeps the project defensible |

---

## 9. Demo script — 3 minutes

1. **0:00–0:20 — The number.** "Bangladesh carries 3.6% of the world's TB burden. 44,000 deaths in 2023. Rural clinics have X-ray machines. They do not have radiologists."
2. **0:20–1:00 — The read.** Upload scenario 1. Show Reader A's eighteen findings, Gemma's independent read, then the synthesis, the band, and the Bangla referral slip. Say **"dual-reader concordance"** — two independent readers agreeing is how real radiology departments work.
3. **1:00–1:35 — The reversal.** *This is the centrepiece.* Same film, now add the patient record: TB treated 2019, course completed. The band flips 🔴 → 🟢. *"Identical pixels. Opposite decision. The classifier cannot read a medical record — it never will. That is what the language model is for."*
4. **1:35–1:55 — The abstention.** Feed a deliberately bad film. INSUFFICIENT. *"It knows when it cannot tell. That is the difference between a screening tool and a liability."*
5. **1:55–2:25 — Airplane mode.** Disable networking on camera. Process another film. **"This is a clinic in Rangamati during load-shedding. No internet, no specialist, four billion parameters on a laptop. That is why it had to be an open model."**
6. **2:25–3:00 — The platform.** Open the modality dropdown showing greyed-out CBC→Dengue and Smear→Malaria. "Chest X-ray is modality one. The architecture is the contribution." Close on the surveillance dashboard.

Beats 3, 4, 5 and 6 are what separate this from every other Track 3 entry — and **beat 3 is the one that answers "why not just use the CNN?"** before a judge can ask it. Do not run out of time before them; rehearse once at 2:45.

---

## 10. README checklist

Judged separately from the code. Do not improvise it at 2:55.

- [ ] Problem, with the WHO figures cited
- [ ] Architecture diagram (copy §1)
- [ ] **How Gemma is used** — dual-reader synthesis plus record reasoning, not narration. State this explicitly; it maps to the criterion that decides the track
- [ ] **The scarring reversal, written out** — scenario 1 vs 2 with both outputs shown. It answers "why not just the CNN?" in one example, and a judge reading only the README still gets it
- [ ] Why an open model was structurally necessary (offline, privacy, zero marginal cost)
- [ ] Setup instructions that actually run on a clean machine
- [ ] Limitations, stated first not last: not clinical-grade, not validated on Bangladeshi films, screening only
- [ ] Roadmap — link [IDEA.md §7](IDEA.md)
- [ ] Sample images and their provenance

---

## 11. Adding modality #2 — the extensibility proof

Concretely, to add CBC → dengue triage after the hackathon:

1. Write `modalities/cbc_dengue.py` — a `Modality` with `specialist=None`, a vision prompt for extracting lab values from a photographed report, and a synthesis prompt encoding WHO dengue warning signs
2. Flip `enabled=True` in `registry.py`
3. Ship

**No changes to `app.py`, `router.py`, `schema.py`, or the UI.** That is the architectural claim, and it is worth demonstrating in the write-up by showing the diff size.
