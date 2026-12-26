# Nirnoy — Design System

> **Hackathon document, kept as written.** Some routes and components described here were not built. See [Architecture](ARCHITECTURE.md) for the system as built.

**Scope: today's 3-hour build only.** Roadmap design lives in [IDEA.md](IDEA.md). Build sequence in [IMPLEMENTATION.md](IMPLEMENTATION.md).

Everything here is tagged **[v1]** (build it) or **[cut]** (specified so nobody re-invents it later, but not today).

---

## 0. Environment & time

> ### ✅ Node.js v24.18.0 installed — `C:\Program Files\nodejs\`
> npm 11.16.0. Present in the machine PATH. **If `node` reports "not found", your shell is stale** — open a new terminal, or refresh in-session:
> ```powershell
> $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
> ```

### Honest time assessment

Streamlit would have given you a working UI in 20 minutes. A custom SvelteKit frontend plus FastAPI plus SQLite is **~90 minutes minimum**, and it competes directly with the ML work for the same three hours.

You chose it for differentiation, which is a legitimate trade — every other team ships React or Streamlit. But it needs a stop-loss:

> **🚨 Fallback trigger: if the SvelteKit shell is not rendering a real result from the backend by T+1:30, stop and port the UI to Streamlit.**
>
> Streamlit with working inference beats a beautiful shell with nothing behind it. Agree this trigger with the team *now*, out loud, so nobody has to argue for it under pressure at minute 90.

---

## 1. Principles

**Boring is the point.** This is a clinical tool used by a technician screening forty patients before lunch. Every second spent decoding the interface is a second not spent on the patient. Clarity beats personality, always.

**Never make the user wait without telling them why.** Inference takes 20–40 seconds on CPU. That is a long time to stare at nothing. §8 turns that wait into the most informative screen in the app.

**No color-only meaning.** A triage band is always colour **plus** an icon **plus** a text label. Non-negotiable — 8% of men have some colour vision deficiency, and this is a medical decision.

**Bilingual from the ground up, not translated at the end.** Every string ships in both languages from the first commit. Retrofitting Bangla into an English-shaped UI produces cramped layouts and awkward line breaks. See §6.

### Banned — the anti-slop list

Explicitly forbidden. If it appears, remove it:

| ❌ Banned | Why |
|---|---|
| Gradient blobs, mesh backgrounds, glassmorphism | Decoration that costs render time and says nothing |
| Emoji as UI decoration | Fine in *this* document; never in the product. Use real icons |
| "✨ AI-Powered", "Revolutionary", "Next-Gen" | Say what it does. "Chest X-ray screening" |
| Animated gradient borders, glow effects, pulsing | Motion without meaning |
| Skeleton shimmer on sub-1-second operations | Manufactured latency theatre |
| Fake progress bars that animate on a timer | Lying to the user about work not being done |
| Generic stock medical illustrations | Filler |
| Rounded-everything, drop shadows on flat elements | Depth that encodes nothing |
| A dashboard that shows "Total Screenings: 3" on demo data | An empty state, honestly labelled, is more credible |
| The word **"diagnosis"** anywhere | The safety framing is load-bearing. Grep for it before freeze |

**One test for every visual decision:** *does this help a tired technician make a faster, safer decision?* If not, delete it.

---

## 2. Stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | **SvelteKit**, `adapter-static` | Compiles away — no virtual DOM, ~10× smaller bundle than React. Fast on the cheap Android hardware a clinic actually owns |
| Styling | **Plain CSS + custom properties** | No Tailwind, no component library. ~10 components does not justify a framework, and custom properties make light/dark a one-line swap |
| i18n | **~20-line custom store** | Not `svelte-i18n`. Setup cost exceeds the benefit at this size |
| Backend | **FastAPI** | Already required for PyTorch and Ollama. Serves the built frontend too |
| Database | **SQLite** | One file. Backs up to a USB stick. No server process |
| Charts | **Hand-rolled SVG** | Two chart types. A charting library is a bigger download than the app |
| Public | **GitHub Pages** — showcase only | See §12 |

**Zero runtime frontend dependencies.** Every dependency is a thing that can break at minute 100.

---

## 3. Design tokens

Values are taken **unchanged** from the pre-validated reference palette on its own surfaces (`#fcfcfb` light / `#1a1a19` dark), so its documented colourblind-separation and contrast results apply as written.

> ⚠️ **If anyone changes a hex, re-run the validator** (`scripts/validate_palette.js`) against both surfaces. Do not eyeball colourblind safety.

```css
:root {
  color-scheme: light;

  /* surfaces */
  --page:        #f9f9f7;
  --surface:     #fcfcfb;
  --surface-2:   #f0efec;

  /* ink */
  --ink:         #0b0b0b;
  --ink-2:       #52514e;
  --ink-muted:   #898781;

  /* lines */
  --border:      rgba(11,11,11,0.10);
  --grid:        #e1e0d9;
  --axis:        #c3c2b7;

  /* interactive */
  --accent:      #2a78d6;
  --accent-ink:  #ffffff;

  /* status — fixed, never themed */
  --good:        #0ca30c;
  --warning:     #fab219;
  --serious:     #ec835a;
  --critical:    #d03b3b;

  /* triage bands */
  --band-refer:  var(--critical);
  --band-review: var(--warning);
  --band-low:    var(--good);
  --band-insuf:  var(--ink-muted);

  /* spacing — 4px base */
  --s1: 4px;  --s2: 8px;  --s3: 12px;
  --s4: 16px; --s5: 24px; --s6: 32px; --s7: 48px;

  /* radius */
  --r-sm: 4px; --r-md: 8px;

  /* type */
  --font-latin: system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-bn: "Noto Sans Bengali", "Hind Siliguri", "SolaimanLipi", var(--font-latin);
}

@media (prefers-color-scheme: dark) {
  :root:where(:not([data-theme="light"])) {
    color-scheme: dark;
    --page: #0d0d0d;  --surface: #1a1a19;  --surface-2: #262625;
    --ink: #ffffff;   --ink-2: #c3c2b7;    --ink-muted: #898781;
    --border: rgba(255,255,255,0.10);
    --grid: #2c2c2a;  --axis: #383835;
    --accent: #3987e5;
  }
}

:root[data-theme="dark"] {
  color-scheme: dark;
  --page: #0d0d0d;  --surface: #1a1a19;  --surface-2: #262625;
  --ink: #ffffff;   --ink-2: #c3c2b7;    --ink-muted: #898781;
  --border: rgba(255,255,255,0.10);
  --grid: #2c2c2a;  --axis: #383835;
  --accent: #3987e5;
}
```

**Status colours stay fixed across themes** — deliberate, so a band never changes identity between light and dark.

### 3.1 Validator results — measured, not assumed

Run against both surfaces with `scripts/validate_palette.js`. **Re-run this if any hex changes.**

**Triage bands** — `#d03b3b, #fab219, #0ca30c, #898781`

| Check | Light | Dark |
|---|---|---|
| CVD separation | ✅ ΔE **10.7** (worst adjacent, deutan) | ✅ ΔE **10.7** |
| Normal-vision floor | ✅ ΔE **20.2** | ✅ ΔE **20.2** |
| Contrast vs surface | ⚠️ `#fab219` at **1.79:1** | ✅ all ≥ 3:1 |
| Lightness band | ❌ `#fab219` L 0.811 | ❌ same |
| Chroma floor | ❌ `#898781` reads gray | ❌ same |

**Findings-chart emphasis pair** — `#2a78d6` / `#898781` (dark: `#3987e5`)

| Check | Light | Dark |
|---|---|---|
| CVD separation | ✅ ΔE **15.9** (protan) | ✅ ΔE **15.9** |
| Normal-vision floor | ✅ ΔE **17.8** | ✅ ΔE **17.0** |
| Contrast vs surface | ✅ both ≥ 3:1 | ✅ both ≥ 3:1 |
| Chroma floor | ❌ `#898781` reads gray | ❌ same |

**Reading the failures honestly — two are scope mismatches, one is real:**

- **Lightness band / chroma floor are categorical checks**, and the validator says so in its own footer: *"scope: categorical palettes only."* Our bands are the **reserved status palette**, which is exempt by construction — status colours are chosen to mean good/bad, not to be told apart as identities. And `#898781` reading gray is the *intended* meaning: INSUFFICIENT is the absence of an assessment, and the muted findings bars mean "not TB-relevant." Gray is the message. **Not defects.**
- **The 1.79:1 contrast WARN on `--warning` in light mode is real**, and it is not dismissable. The relief rule applies. §7 fixes it structurally rather than waving it through.
- **What actually matters passes in both modes.** Colourblind separation clears the ≥8 target with room (10.7 for the bands, 15.9 for the chart), and normal-vision separation clears the ≥15 floor. Those are the checks that decide whether a technician with deuteranopia can read the screen.

---

## 4. Theming — light & dark

Declare dark values under **both** scopes as above. The media query follows the OS; the `data-theme` attribute follows the user's toggle and must win in both directions. The `:not()` guard lets an explicit light choice beat OS-dark; `:where()` keeps specificity low enough that the toggle wins.

```js
// src/lib/theme.js
const KEY = 'nirnoy-theme';
export function initTheme() {
  const saved = localStorage.getItem(KEY);
  if (saved) document.documentElement.dataset.theme = saved;
}
export function setTheme(t) {           // 'light' | 'dark' | 'system'
  if (t === 'system') {
    delete document.documentElement.dataset.theme;
    localStorage.removeItem(KEY);
  } else {
    document.documentElement.dataset.theme = t;
    localStorage.setItem(KEY, t);
  }
}
```

Call `initTheme()` in `app.html` **before** first paint, inline, or you get a white flash on a dark-themed device — which, in a dim clinic room at night, is genuinely unpleasant.

Toggle cycles **System → Light → Dark**. System is the default and the first option; most users should never touch it.

---

## 5. Responsive

**Mobile-first, one breakpoint.** Two breakpoints double your testing surface for no benefit at this size.

```css
/* base: 320px+ — single column */
@media (min-width: 768px) { /* two-column: form | result */ }
```

| Range | Layout |
|---|---|
| **320–767px** | Single column. Sticky action bar at the bottom. Result panel pushes below the form |
| **768px+** | Two columns — input left (40%), result right (60%). Result is sticky on scroll |

**Rules:**
- Touch targets **≥ 44px**. Clinic staff may be wearing gloves, on a cheap resistive touchscreen
- No horizontal page scroll ever. Wide content (findings table, patient list) scrolls inside its own `overflow-x: auto` container
- Images `max-width: 100%`
- The X-ray preview is capped at `60vh` so the result is never pushed off screen
- Test at **360×640** — that is the real device, not an iPhone

---

## 6. Bilingual system

### 6.1 Implementation

```js
// src/lib/i18n.js
import { writable, derived } from 'svelte/store';
import en from './locales/en.json';
import bn from './locales/bn.json';

const dict = { en, bn };
export const lang = writable(localStorage.getItem('nirnoy-lang') || 'bn');
lang.subscribe(v => {
  localStorage.setItem('nirnoy-lang', v);
  document.documentElement.lang = v;          // screen readers need this
});
export const t = derived(lang, $l => key => dict[$l][key] ?? dict.en[key] ?? key);
```

Usage: `{$t('band.refer_now')}`. Falls back to English, then to the raw key — **a missing string shows the key, never a blank**. Blank labels in a medical UI are worse than untranslated ones.

**Bangla is the default.** The user is a Bangladeshi clinic technician. English is the fallback, not the baseline.

### 6.2 Typography — the part people get wrong

Bangla is not Latin text in a different font. It needs different metrics:

```css
:root[lang="bn"] {
  --font-body: var(--font-bn);
  --lh-body: 1.75;      /* vs 1.5 for Latin */
  --size-adjust: 1.06;  /* Bangla needs ~6% more optical size */
}
```

- **Line height 1.75, not 1.5.** The মাত্রা (matra, the headline stroke) plus stacked conjuncts make Bangla taller. At 1.5 the lines collide and it reads as cramped
- **~6% larger optical size** at the same nominal px for equivalent legibility
- **Never letter-space Bangla.** It breaks conjunct ligatures outright
- **Bundle the font locally** — `static/fonts/`. Offline-first means no Google Fonts CDN, and a missing Bangla font renders as tofu boxes
- Set `lang="bn"` on `<html>` so screen readers select the right voice

### 6.3 Numerals — a safety decision

| Content | Numerals | Why |
|---|---|---|
| Clinical values, dates, patient IDs, doses | **Western** (0-9) | A technician copying a platelet count onto a paper form must not mis-key. Transcription safety outweighs consistency |
| Prose, counts in sentences | **Bangla** (০-৯) | Reads naturally |

Non-obvious, defensible, and worth one line in your write-up — it demonstrates you thought about the actual user rather than applying translation uniformly.

### 6.4 Layout consequences

Bangla strings run **20–40% longer** than English. Therefore:

- **No fixed-width buttons or labels.** Ever
- Test every screen in Bangla *first*. English will always fit if Bangla does
- The band badge is the one exception — reserve space for the longest string in both languages so the layout does not shift on language toggle

---

## 7. Components — the complete inventory

Ten components. If you find yourself building an eleventh, ask whether it is really needed.

| Component | Purpose | Tag |
|---|---|---|
| `AppShell` | Header, nav, language + theme toggles | v1 |
| `Button` | Primary / secondary / ghost | v1 |
| `Field` | Label + input/select/checkbox, bilingual | v1 |
| `Card` | Surface container, hairline border | v1 |
| `BandBadge` | **Icon + colour + label.** The most important component | v1 |
| `PipelineStatus` | Live stage feedback — see §8 | v1 |
| `FindingsChart` | Horizontal bars, 18 findings | v1 |
| `ResultPanel` | Band, reasoning, differential, record modifiers | v1 |
| `PatientTable` | List with search | v1 |
| `EmptyState` | Honest "nothing here yet" | v1 |

### BandBadge spec

**Not a solid colour block.** A tinted surface with the status colour carried by a left rule and the icon — text stays in `--ink`.

```
┃▓▓ ▲  এখনই রেফার করুন            ┃   ← 4px rule + icon in band colour
┃▓▓    REFER NOW                  ┃   ← text in --ink, on a 10% tint
```

```css
.band {
  display: flex; align-items: center; gap: var(--s3);
  padding: var(--s3) var(--s4);
  border-radius: var(--r-md);
  border-left: 4px solid var(--band-color);
  background: color-mix(in oklab, var(--band-color) 10%, var(--surface));
  color: var(--ink);                    /* never the band colour */
}
.band__icon { color: var(--band-color); flex: none; }
```

**This is what resolves the 1.79:1 warning in §3.1.** `--warning` as a large filled block against a near-white surface is a faint, low-contrast slab. As a 4px rule plus an icon it is a *small saturated mark*, which is exactly where saturated colour belongs — and the label it sits beside is `--ink` at full contrast. The band is legible because of the text and the shape; the colour is confirmation, never the carrier.

| Band | Colour | Icon shape |
|---|---|---|
| REFER NOW | `--critical` | filled triangle ▲ |
| REVIEW | `--warning` | filled circle ● |
| LOW CONCERN | `--good` | outline circle ○ |
| INSUFFICIENT | `--ink-muted` | dash — |

**Icons differ in shape, not just colour.** A greyscale printout of the referral slip must still be readable — and it will be printed, on a mono laser printer, in a clinic. Test this: screenshot the badge, desaturate it, and check all four are still distinguishable.

---

## 8. Feedback — the pipeline status

**This is the most important interaction in the app, and it doubles as your architecture demo.**

Inference takes 20–40 seconds on CPU. A spinner for 40 seconds reads as broken. Instead, show the actual pipeline as it runs:

```
┌─────────────────────────────────────────────────┐
│  ✓  Image received                       0.1s   │
│  ✓  Reader A — radiological findings     1.8s   │
│  ●  Reader B — Gemma reading the film   14s…    │  ← active, live counter
│  ○  Applying patient record                     │
│  ○  Clinical synthesis                          │
└─────────────────────────────────────────────────┘
```

**Rules:**

- Every stage names **what is happening**, not "Loading…"
- Completed stages show **actual elapsed time**. Real numbers, never estimates
- The active stage counts up live. Users tolerate a long wait they can see progressing
- **No fake progress bars.** A bar that animates on a timer while nothing happens is lying
- Failed stage → ✕ with a specific, actionable message: *"Ollama not responding — is it running?"* Not "An error occurred"
- **The pipeline stays visible after completion.** It becomes provenance: this result came from these steps, in this order, in this much time
- No skeleton shimmer anywhere. Operations are either instant or narrated

**Two-for-one:** a judge watching the demo sees the dual-reader architecture execute, live, without you explaining it. The UX solution and the architecture explanation are the same screen.

### Other feedback states

| State | Treatment |
|---|---|
| Backend unreachable | Persistent banner: "Cannot reach the analysis engine. Is the backend running?" + retry button. Bilingual |
| Bad upload | Inline under the field, specific: "This file is 24 MB. Maximum is 10 MB" |
| Saved to database | Brief inline confirmation with the patient ID. No toast that vanishes before it is read |
| Empty patient list | `EmptyState`: "No screenings recorded yet." Not a fake chart |

---

## 9. Screens

### 9.1 `/` — New screening **[v1 — CORE]**

```
┌─── 768px+ ──────────────────────────────────────────────┐
│ Nirnoy              [বাংলা|EN]  [◐ theme]  New | Patients│
├──────────────────────────┬──────────────────────────────┤
│ PATIENT                  │  ┌────────────────────────┐  │
│  ○ New   ○ Existing      │  │ ▲ এখনই রেফার করুন      │  │
│  Age [__]  Sex [___]     │  │   REFER NOW            │  │
│                          │  └────────────────────────┘  │
│ CHEST X-RAY              │                              │
│  ┌────────────────────┐  │  Reader agreement: HIGH      │
│  │   [drop or tap]    │  │                              │
│  └────────────────────┘  │  FINDINGS                    │
│                          │  ▇▇▇▇▇▇▇▇  Consolidation 0.71│
│ SYMPTOMS                 │  ▇▇▇▇▇▇    Infiltration  0.62│
│  ☐ Cough > 2 weeks       │  ▇▇▇       Nodule        0.44│
│  ☐ Fever   ☐ Weight loss │  [show all 18] [table]       │
│  ☐ Night sweats          │                              │
│  ☐ Coughing blood        │  WHY                         │
│                          │  Upper-lobe consolidation…   │
│ PATIENT RECORD           │                              │
│  ☐ Previous TB treatment │  RECORD FACTORS              │
│  ☐ Diabetes  ☐ HIV+      │  • Diabetes → raised risk    │
│  ☐ Household TB contact  │                              │
│  ☐ Antibiotics, no       │  DIFFERENTIAL                │
│     improvement          │  LIKELY    Pulmonary TB      │
│  ☐ Smoker                │  POSSIBLE  Bacterial pneu.   │
│                          │  UNLIKELY  Cardiac failure   │
│  [ Run screening ]       │                              │
│                          │  NEXT: Sputum GeneXpert      │
│                          │  [ Print slip ] [ Save ]     │
└──────────────────────────┴──────────────────────────────┘
      screening support · not a diagnosis
```

Below 768px this stacks to one column, with `[Run screening]` in a sticky bottom bar.

### 9.2 `/patients` — Patient list & history **[v1 — CORE]**

Searchable table: ID · age/sex · last screening date · last band (BandBadge) · screening count. Row click opens a chronological history of that patient's screenings. Scrolls inside its own container on mobile.

### 9.3 `/dashboard` — Surveillance **[v1 — STRETCH, highest priority]**

Covers hackathon criterion ③. **Build this before Grad-CAM.** Spec in §10.2.

### 9.4 Print — Referral slip **[v1 — CORE]**

A `@media print` stylesheet, not a separate page. Bangla primary, English secondary, band as **shape + text** (no colour dependency), patient ID, date, findings, recommended test, and the "screening support, not a diagnosis" line. One A5 page.

---

## 10. Data visualisation

### 10.1 Findings chart

**Form:** horizontal bars — 18 named categories, magnitude, long labels. Vertical bars would force rotated labels.

**Colour:** one series, therefore **one colour**. TB-relevant findings in `--accent`; the rest in `--ink-muted`. This is the *emphasis* pattern (highlight the relevant, recede the rest), which is legitimate — unlike a value-ramp across nominal categories, which would double-encode bar length as hue and is an anti-pattern.

Validated at **ΔE 15.9 CVD / 17.8 normal-vision** separation in both modes (§3.1) — comfortably clear of the floors. The muted bars *should* read gray; that is the emphasis working, not a palette defect.

**Marks:**
- Thin bars, **4px rounded data-end**, square end anchored to the baseline
- **2px surface gap** between adjacent bars — a gap, never a border
- Hairline grid, solid not dashed, one shade off the surface
- Axis 0 → 1.0
- **Direct-label the top 3 only.** A number on every bar is chaos
- Default view = top 6 sorted descending; `[show all 18]` expands
- Hover tooltip on every bar: full name + value
- **`[table]` toggle** — the WCAG-clean twin. Tooltips enhance, they never gate

Single series → **no legend**. The title names it.

### 10.2 Surveillance dashboard

Three elements. Nothing more.

**① Stat tiles** — total screenings, REFER count, this week's change. A single number is a stat tile, never a one-bar chart. Proportional figures, not `tabular-nums`.

**② Screenings by band, by week** — stacked bars. Series = the four bands, using **status colours**, each with its icon in the legend. Legend always present (≥2 series). 2px surface gap between stacked segments.

**③ REFER count by union** — horizontal bars, single colour (`--critical`), sorted descending, top 8 only. This is the actual public-health payload: *where is TB clustering?*

**Filters** — one row above all three, scoping every chart at once. Never per-chart filters.

**Never a dual-axis chart.** Two measures of different scale → two charts.

**Every chart has a table view.** Not optional.

**Empty state is honest.** On demo data with three screenings, show the empty state or label the data as sample. A dashboard reading "Total: 3" is worse than no dashboard.

---

## 11. Accessibility

| Requirement | Implementation |
|---|---|
| No colour-only meaning | BandBadge = colour + icon shape + text. Always |
| Colourblind separation | **Measured, not assumed** — bands ΔE 10.7, chart pair ΔE 15.9, both modes (§3.1) |
| Contrast | Ink and accent clear 4.5:1. `--warning` at 1.79:1 on light is handled structurally by the tinted-badge pattern in §7 — the colour is a 4px rule and an icon, never a large fill, and the label is `--ink` |
| Touch targets | ≥ 44px. Gloves, cheap touchscreens |
| Focus | Visible 2px `--accent` ring. Never `outline: none` |
| Screen readers | `lang` attribute switches with the language store |
| Keyboard | Full flow reachable by keyboard; focus shows what hover shows |
| Motion | Respect `prefers-reduced-motion`. There is almost no motion anyway |
| Print | Greyscale-safe — shapes carry band meaning |

---

## 12. Backend contract

### API

```
POST /api/screen        multipart: image, record(json), symptoms(json)
                        → TriageResult
GET  /api/patients      → [{id, age, sex, last_band, last_seen, count}]
GET  /api/patients/{id} → {patient, screenings[]}
POST /api/patients      → {id}
GET  /api/stats         → {totals, by_band_week[], by_union[]}
GET  /api/health        → {ollama: bool, txrv: bool}
```

`/api/health` drives the connection banner in §8. Poll it once on load — not on an interval.

### SQLite schema

```sql
CREATE TABLE patients (
  id          INTEGER PRIMARY KEY,
  clinic_ref  TEXT,                    -- clinic's own paper reference
  age         INTEGER,
  sex         TEXT,
  union_name  TEXT,                    -- for surveillance
  created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE screenings (
  id            INTEGER PRIMARY KEY,
  patient_id    INTEGER REFERENCES patients(id),
  created_at    TEXT DEFAULT (datetime('now')),
  band          TEXT NOT NULL,
  concordance   TEXT,
  next_test     TEXT,
  image_path    TEXT,
  symptoms      TEXT,                  -- json
  record        TEXT,                  -- json
  findings      TEXT,                  -- json, all 18
  differential  TEXT,                  -- json
  modifiers     TEXT,                  -- json
  reasoning_en  TEXT,
  reasoning_bn  TEXT
);
```

**No names.** Clinic reference only. If the laptop is stolen, the database holds no identifying data — a deliberate design decision, and worth one line in the write-up.

JSON blobs rather than normalised tables: this is a 3-hour build, and the shape of `differential` will change.

---

## 13. GitHub Pages — showcase

**Not the app.** A single static page at `/docs`, published from the repo.

Contents: the WHO numbers · the 3-minute video embedded · architecture diagram · **the scarring reversal side by side** (scenario 1 vs 2, the strongest single artifact you have) · screenshots · repo link · setup instructions.

Same tokens, same fonts, same bilingual toggle, same dark mode as the app. It should look like the same product, because it is.

```yaml
# .github/workflows/pages.yml — Settings → Pages → source: GitHub Actions
```

**[cut]** Deploying the SvelteKit app itself to Pages in demo mode with canned results. Good idea, not today.

---

## 14. Build order

| Time | Task | Owner |
|---|---|---|
| **0:00–0:20** | `npm create svelte` (static adapter) · tokens · theme · i18n store · AppShell | B |
| 0:20–0:35 | FastAPI skeleton + SQLite + `/api/health` returning mock data | C |
| 0:35–1:10 | Screening form (§9.1 left column) · `BandBadge` · `PipelineStatus` | B |
| 0:35–1:10 | Wire real TXV + Gemma into `/api/screen` | A+C |
| 1:10–1:30 | `ResultPanel` + `FindingsChart` · **first real end-to-end result** | B |
| **1:30** | 🚨 **Fallback checkpoint — real result on screen, or port to Streamlit** | All |
| 1:30–1:50 | `/patients` list + save flow | C |
| 1:50–2:05 | Bangla review pass — native speaker reads every string aloud | D |
| 2:05–2:25 | `/dashboard` (§10.2) — **highest-priority stretch** | B |
| 2:05–2:25 | Print stylesheet | C |
| 2:25–2:30 | Test all sample images at 360×640, both themes, both languages | All |
| **🔒 2:30** | **CODE FREEZE** | |
| 2:30–3:00 | Video · README · GitHub Pages showcase · push | All |

---

## 15. Pre-freeze checklist

- [ ] Works at **360×640**, both themes, both languages
- [ ] **Bangla checked first** — nothing clipped, nothing overflowing
- [ ] No horizontal page scroll on any screen
- [ ] Every band shows icon + colour + label
- [ ] Print preview is legible in **greyscale** — desaturate a screenshot, all four bands still distinguishable
- [ ] No fake progress bars, no skeleton shimmer
- [ ] Backend-down state shows a real message with a retry
- [ ] `grep -ri "diagnos" src/` → only the disclaimer text
- [ ] "Screening support, not a diagnosis" visible on every result
- [ ] Every chart has a table view
- [ ] No dual-axis chart anywhere
- [ ] Focus rings visible; no `outline: none`
- [ ] Bangla font loads with the network **off**
- [ ] Nothing from the §1 banned list survived
