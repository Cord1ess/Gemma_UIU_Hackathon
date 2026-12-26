<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.webp">
  <img src="docs/images/banner-light.webp" alt="Nirnoy: reads a chest X-ray together with the patient's history, and decides who needs a TB test first" width="100%">
</picture>

<br><br>

**Tuberculosis screening support for rural clinics in Bangladesh, built on Google's Gemma.**<br>
A chest X-ray and a short patient history go in. A clear next step comes out, in Bangla or English.

![Gemma](https://img.shields.io/badge/Gemma_4-vision_and_reasoning-2a78d6?style=flat-square&logo=googlegemini&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-DenseNet--121-1d1d1f?style=flat-square&logo=pytorch&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Python_3.12-1d1d1f?style=flat-square&logo=fastapi&logoColor=white)
![SvelteKit](https://img.shields.io/badge/SvelteKit-Svelte_5-1d1d1f?style=flat-square&logo=svelte&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-one_file-1d1d1f?style=flat-square&logo=sqlite&logoColor=white)
![Status: complete](https://img.shields.io/badge/status-complete-16a34a?style=flat-square)

[Demo](#demo) &nbsp;·&nbsp;
[Same film, different answer](#same-film-different-answer) &nbsp;·&nbsp;
[How it works](#how-it-works) &nbsp;·&nbsp;
[Validation](#validation) &nbsp;·&nbsp;
[Run it](#run-it) &nbsp;·&nbsp;
[Docs](docs/README.md)

</div>

---

Many rural clinics in Bangladesh have an X-ray machine but no radiologist, and the test that
confirms TB is rationed. Someone still has to decide who gets tested. **Nirnoy** (নির্ণয়,
"determination") helps with that decision.

It was built in July 2026 for the **Build with Gemma @Bangladesh Hybrid Hackathon '26**, in the
*GenAI for Good* track. The project is complete and kept here as an archive.

> [!IMPORTANT]
> Nirnoy is a hackathon prototype for screening support. It does not diagnose, it has not been
> clinically validated, and only a laboratory test can confirm tuberculosis.

## Demo

<div align="center">

<a href="https://www.youtube.com/watch?v=y_9XFZe_YXc">
  <img src="docs/images/demo-video.jpg" alt="Presenting Nirnoy while it analyses a chest X-ray, with the interface in Bangla" width="860">
</a>

**[▶ Watch the final pitch on YouTube](https://www.youtube.com/watch?v=y_9XFZe_YXc)**

</div>

## What it does

- **Reads the film twice.** A radiology model and Gemma look at it separately, and disagreement is shown, not hidden.
- **Weighs the patient's history.** Past TB treatment, diabetes, HIV or a TB patient at home can change the outcome.
- **Gives an action, not a score.** Four levels, each marked by a colour, a shape and words.
- **Explains itself.** It lists the findings, the history that mattered and the other possible causes.
- **Works in Bangla first.** English is one tap away, and the referral slip prints clearly in black and white.
- **Always answers.** If Gemma can't be reached, simple rules take over and the screen says so.

| Level | Meaning | Next step |
|---|---|---|
| 🔺 **Refer now** | The pattern suggests TB | Sputum GeneXpert test today |
| 🟡 **Review** | Something is abnormal, but not clearly TB | A clinician looks at it |
| 🟢 **Low concern** | Nothing significant, or explained by history | Routine care |
| ➖ **Insufficient** | The film can't be read, or too little is known | Repeat the X-ray or complete the history |

<div align="center">
<br>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/screening-dark.webp">
  <img src="docs/images/screening-light.webp" alt="The screening page: patient details and X-ray on the left, live progress and the result on the right" width="900">
</picture>
<br>
<sub>The screening page. Each step reports its progress live.</sub>
</div>

> [!NOTE]
> The screenshots on this page were taken with Gemma switched off, so they show the rule-based mode
> and its yellow notice. The demo video shows the app running with Gemma. All patients are made up.

## Same film, different answer

An image model sees only the image. These two results come from the **same X-ray** with the same 18
scores. The only difference is one line of history.

<table>
  <tr>
    <th width="50%">No history given</th>
    <th width="50%">Treated for TB before, full course completed</th>
  </tr>
  <tr>
    <td valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/images/record-none-dark.webp">
        <img src="docs/images/record-none-light.webp" alt="Result without history: Refer now">
      </picture>
    </td>
    <td valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/images/record-treated-dark.webp">
        <img src="docs/images/record-treated-light.webp" alt="Result with completed TB treatment: Low concern">
      </picture>
    </td>
  </tr>
</table>

Healed TB leaves scars that can look like active disease. Without the history, this patient would be
sent for a scarce test. The results above come from the rule-based mode; Gemma is given the same
scarring rule and weighs it against its own reading of the film.

## More screens

<table>
  <tr>
    <th width="50%">Bangla interface</th>
    <th width="50%">Printed referral slip</th>
  </tr>
  <tr>
    <td valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/images/bangla-dark.webp">
        <img src="docs/images/bangla-light.webp" alt="A result shown in Bangla">
      </picture>
    </td>
    <td valign="top"><img src="docs/images/referral-slip.webp" alt="The printed slip with the result, next step, reasons and a signature line"></td>
  </tr>
</table>

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/surveillance-dark.webp">
  <img src="docs/images/surveillance-light.webp" alt="Surveillance page: screenings by level and referrals by union" width="900">
</picture>
<br>
<sub>The surveillance page shows where referrals are clustering. This is demo data from the sample films.</sub>
</div>

## How it works

```mermaid
flowchart LR
    X["Chest X-ray"] --> A["<b>Reader A</b><br>DenseNet-121<br>18 findings"]
    X --> B["<b>Reader B</b><br>Gemma vision<br>describes the film"]
    H["Symptoms and<br>patient history"] --> G
    A --> G["<b>Gemma</b><br>weighs all three"]
    B --> G
    G --> R["Level, reasons<br>and next step"]
    A -.-> F["Rule-based fallback"]
    H -.-> F
    F -. "if Gemma fails" .-> R
    R --> S["Screen, printed slip,<br>anonymous statistics"]
```

1. **Reader A** scores the film for 18 findings such as consolidation, nodules and effusion. It has no "tuberculosis" label, so it reports what it sees and nothing more.
2. **Reader B** is Gemma looking at the same film. It never sees Reader A's scores.
3. **Gemma combines** both readings with the symptoms and history, then writes the result in both languages.
4. **Every field is checked** before it reaches the screen, so a malformed reply can't produce a blank or misleading page.

The [architecture guide](docs/ARCHITECTURE.md) covers the result format, fallback rules, API and settings.

### Built with

| Part | Technology |
|---|---|
| Interface | SvelteKit and Svelte 5, plain CSS, light and dark themes |
| Server | Python 3.12, FastAPI, live progress over streamed JSON |
| Reader A | [TorchXRayVision](https://github.com/mlmed/torchxrayvision) `densenet121-res224-all` on PyTorch |
| Gemma | Google AI Studio, OpenRouter, or local models through Ollama |
| Storage | SQLite, with a clinic reference and no field for names |

## Validation

Only Reader A was measured, on the 28 sample films in this repository. The results are mixed, and
they show why the image model isn't trusted alone.

| Test | Result |
|---|---|
| **Films with known findings** (8, Indiana collection) | Effusion scored 0.97 and nodule 0.89 on matching films. The two normal films peaked at 0.27 and 0.23 |
| **TB and normal films** (10 each) | **No separation.** The TB group averaged 0.375 and the normal group 0.426, the wrong way round |

The two groups in the second test come from different sources with different image formats and
brightness, so the comparison mostly reflects that difference. Both tests can be repeated with
[`check_samples.py`](backend/check_samples.py) and [`check_labelled.py`](backend/check_labelled.py).
The [notebook](notebooks/nirnoy-gemma-tb-triage.ipynb) walks through the whole pipeline step by step.

## Run it

You need [Node.js](https://nodejs.org) 20 or later, Python 3.12 with [uv](https://docs.astral.sh/uv/),
and a free [Google AI Studio key](https://aistudio.google.com/apikey). The commands are for PowerShell.

**1. Server**

```powershell
cd backend
uv venv --python 3.12
uv pip install -r requirements.txt     # includes PyTorch, a large download
copy .env.example .env                 # then add your key to .env
.\.venv\Scripts\python.exe -m uvicorn main:app --port 8000
```

**2. Interface**, in a second terminal

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173> and try a film from [`assets/samples`](assets/samples). After the first
setup, `start-backend.ps1` and `start-frontend.ps1` start both parts.

<details>
<summary><b>Run without internet, using Ollama</b></summary>
<br>

```powershell
ollama pull hf.co/unsloth/medgemma-4b-it-GGUF:Q4_K_M   # reads the film
ollama pull gemma3:4b                                  # reasoning and Bangla
```

In `backend/.env`, comment out the Google provider and model lines, then uncomment the three Ollama
lines at the bottom. Reader A downloads its weights on first use, so run one screening while online.

</details>

<details>
<summary><b>What is where</b></summary>
<br>

```
backend/            the server
  main.py             API and screening pipeline
  gemma.py            Gemma through Google, OpenRouter or Ollama
  prompts.py          instructions given to Gemma
  fallback.py         rule-based result when Gemma is unavailable
  db.py               SQLite storage
  specialists/        Reader A
  check_*.py          the two validation scripts
frontend/src/       the interface
  routes/             screening, patients, surveillance
  lib/components/     result panel, chart, progress, printed slip
  lib/locales/        Bangla and English text
notebooks/          the pipeline as a runnable notebook
assets/samples/     28 sample films
docs/               architecture, original plans, images
```

</details>

## Known limits

- It has not been tested on films from Bangladesh or reviewed by a radiologist.
- Gemma's own accuracy was not measured. Its answers can be wrong or vary between runs.
- With the default setup, films are sent to Google's API. They stay on the computer only with Ollama.
- The patient's age is saved but never sent to Gemma, so its instruction about patients over 60 has no effect.
- The printed slip doesn't show when a result came from the fallback rules. The screen does.
- The Patients page always shows an empty list because of a bug in how it loads. Records are still saved and appear in the surveillance page.

## Documentation

[Architecture](docs/ARCHITECTURE.md) &nbsp;·&nbsp;
[Original idea and sources](docs/IDEA.md) &nbsp;·&nbsp;
[Hackathon build plan](docs/IMPLEMENTATION.md) &nbsp;·&nbsp;
[Design system](docs/DESIGN.md)
