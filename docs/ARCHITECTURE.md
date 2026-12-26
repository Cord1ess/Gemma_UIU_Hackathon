# Architecture

How Nirnoy works as built. The other documents in this folder were written before or during the
hackathon; where they differ from this page, this page matches the code.

## One screening, start to finish

`POST /api/screen` takes the film, the symptoms, the patient record and the patient details, and
streams its progress back as newline-delimited JSON.

| Stage | What happens | Code |
|---|---|---|
| `received` | The image is opened. If it can't be read, the result is `INSUFFICIENT` | [`main.py`](../backend/main.py) |
| `readerA` | DenseNet-121 scores the film for 18 radiological findings | [`specialists/txrv.py`](../backend/specialists/txrv.py) |
| `readerB` | Gemma describes the same film without seeing Reader A's scores | [`gemma.py`](../backend/gemma.py) |
| `record` | Symptoms and history are turned into text for the prompt. Age and sex are not included | [`main.py`](../backend/main.py) |
| `synthesis` | Gemma combines all three into one JSON result, with one retry | [`prompts.py`](../backend/prompts.py) |

Each stage sends an event when it starts and ends. The last line of the stream is the result:

```json
{"stage": "readerA", "state": "active", "ms": 0}
{"stage": "readerA", "state": "done", "ms": 1840.2}
{"result": {"band": "REFER_NOW", "concordance": "HIGH", "...": "..."}}
```

## The result

| Field | Meaning |
|---|---|
| `band` | `REFER_NOW`, `REVIEW`, `LOW_CONCERN` or `INSUFFICIENT` |
| `concordance` | Whether the two readers agree: `HIGH`, `MODERATE`, `DISCORDANT` or `N/A` |
| `headline_en`, `headline_bn` | One-line summary. Not requested from Gemma, so usually empty; the interface doesn't use it |
| `reasoning_en`, `reasoning_bn` | Why this band was chosen |
| `key_findings` | The findings that mattered |
| `record_modifiers` | The history items that moved the decision, and in which direction |
| `differential` | Possible causes, each `LIKELY`, `POSSIBLE` or `UNLIKELY`, with a reason |
| `next_test` | The recommended next step |
| `specialist_raw` | All 18 Reader A scores |
| `gemma_visual_read` | Reader B's description of the film |
| `degraded`, `degraded_reason` | Set when the rule-based fallback produced the result |

Gemma's reply is free-form, so every field is checked before it is sent. An unknown band becomes
`INSUFFICIENT`, and missing text gets a safe default.

## Rule-based fallback

If Gemma is unreachable or returns something unusable, [`fallback.py`](../backend/fallback.py)
chooses the band from the highest TB-suggestive score (the *peak*) and the record. The first rule
that matches wins:

| Condition | Band |
|---|---|
| No findings available | `INSUFFICIENT` |
| TB treatment completed, no symptoms, peak below 0.75 | `LOW_CONCERN` |
| Peak at least 0.60 | `REFER_NOW` |
| Peak at least 0.45, with a risk factor or two symptoms | `REFER_NOW` |
| Peak at least 0.40, or any risk factor or symptom | `REVIEW` |
| Anything else | `LOW_CONCERN` |

Risk factors are diabetes, HIV, a TB patient in the household, and antibiotics that did not help.

## API

| Route | Returns |
|---|---|
| `POST /api/screen` | The stream described above. Multipart form: `image`, `symptoms`, `record`, `patient` |
| `GET /api/patients` | Every saved patient with their latest band and number of screenings |
| `GET /api/stats` | Total screenings, count per band, and referrals per union (top 8) |
| `GET /api/health` | Provider, models, and whether Gemma and Reader A are available |

## Configuration

Set these in `backend/.env`. [`.env.example`](../backend/.env.example) is the recommended setup.

| Variable | Purpose | If unset |
|---|---|---|
| `NIRNOY_PROVIDER` | `google`, `openrouter` or `ollama` | `google` |
| `NIRNOY_API_KEY` | Key for Google or OpenRouter | none |
| `NIRNOY_SYNTH_API_KEY` | Separate key for the synthesis step | the main key |
| `NIRNOY_VISION_MODEL` | Model for Reader B | depends on the provider |
| `NIRNOY_SYNTH_MODEL` | Model for the synthesis | depends on the provider |
| `NIRNOY_MAX_TOKENS` | Output limit | `1200` |
| `NIRNOY_TEMPERATURE` | Sampling temperature | `0.2` |
| `NIRNOY_TIMEOUT` | Seconds before a request is given up | `180` |
| `OLLAMA_HOST` | Address of the Ollama server | `http://127.0.0.1:11434` |

Gemma 4 reasons before it answers. Below about 4,000 output tokens it can be cut off before it
writes the JSON, and the fallback takes over. `.env.example` sets 6,000 for that reason.

## Storage

One SQLite file, `backend/nirnoy.db`, created on first start and ignored by Git.

- `patients`: clinic reference, age, sex and union. There is no name field.
- `screenings`: band, reader agreement, next test, symptoms, record, findings, differential and
  reasoning. The film itself is not stored.
