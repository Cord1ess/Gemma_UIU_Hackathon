# Nirnoy (নির্ণয়)
### Point-of-Care Diagnostic Triage for Rural Bangladesh — Powered by Gemma

> **Hackathon document, kept as written.** This is the original concept. Only the chest X-ray pathway was built. See [Architecture](ARCHITECTURE.md) for the system as built.

**Track 3 — GenAI for Good** · Build with Gemma @Bangladesh Hybrid Hackathon '26
*Name: "নির্ণয়" — determination, diagnosis. Alternates: Drishti (দৃষ্টি, sight), Chhaya (ছায়া, shadow — what TB leaves on a lung).*

---

## 1. Vision

Bangladesh carries **3.6% of the world's tuberculosis burden**. Incidence has barely moved in a decade — 221 per 100,000, against 225 in 2015 — and **44,000 people died of TB in 2023**. The WHO names the single largest obstacle plainly: **missing cases**, people who are never screened at all.

The bottleneck is not equipment. Upazila health complexes and rural diagnostic centres across Bangladesh have working X-ray machines. What they do not have is a radiologist. A chest film taken in Kurigram may wait days for interpretation, be read by a general practitioner with no thoracic training, or never be read carefully at all.

Meanwhile confirmatory testing — sputum microscopy and GeneXpert — is expensive and rationed. Someone must decide who gets tested. Today that decision is made by whoever is standing there.

**Nirnoy places a radiological second reader inside that clinic.**

It does not diagnose tuberculosis; bacteriological confirmation does. It performs the job the WHO actually assigns to chest radiography in a high-burden setting — **triage**: deciding, quickly and defensibly, which patients warrant the confirmatory test the system cannot afford to give everyone.

It runs on an ordinary laptop, in Bangla, without an internet connection.

---

## 2. Why Gemma, specifically

This is not a project that happens to use an open model. It is a project that **only works** with one.

| Requirement | Why a hosted frontier API fails |
|---|---|
| Works during load-shedding and network outages | An API call in the diagnostic path means no diagnosis when the line is down |
| Patient chest films never leave the clinic | Uploading identifiable medical imagery to a third-party endpoint is a privacy and consent problem, not a latency one |
| Zero marginal cost per screening | A per-token bill scales linearly with the patients you screen — exactly backwards for a public-health screening tool |
| Deployable on hardware a rural clinic owns | 4B parameters on a used laptop, not a GPU cluster |

Gemma is 30 MB of classifier plus a few gigabytes of weights sitting on a hard drive in Rangpur. That is the entire argument.

And a second argument, distinct from the first. The obvious objection to any system like this is *"a CNN already does the imaging — what is the language model for?"* The answer is Section 3.5: **a classifier cannot read a medical record.** Patient history, prior treatment, comorbidity, and failed prior therapy are text, they routinely reverse the imaging conclusion, and no amount of training on chest films will ever let a DenseNet use them. Remove Gemma from this system and you do not lose the prose — you lose the patient.

---

## 3. How TB is identified

### 3.1 The clinical reality we are modelling

Chest X-ray does not confirm tuberculosis. It **raises suspicion**. TB is confirmed bacteriologically — sputum smear microscopy, or GeneXpert MTB/RIF. WHO's guidance positions chest radiography as a **triage test**: high sensitivity, moderate specificity, used to decide who proceeds to the expensive confirmatory step.

Our system is built to that guidance rather than around it. We are not competing with a laboratory. We are deciding who gets sent to one.

### 3.2 Radiological signature of pulmonary TB

The findings that raise TB suspicion on a plain film:

- Upper-lobe predominant **consolidation** or **infiltration**
- **Cavitation** within consolidated regions
- **Nodules**, particularly clustered or miliary
- **Fibrosis** and volume loss (post-primary / healed disease)
- **Pleural effusion**
- **Pleural thickening**

None of these is TB-specific in isolation. Their **pattern**, **distribution**, and **combination with clinical history** is what constitutes suspicion. That distinction is the intellectual core of this project.

### 3.3 Dual-reader architecture

The film is read twice, independently, by two different kinds of model.

**Reader A — TorchXRayVision.** A DenseNet-121 trained on 80,000+ chest radiographs returns eighteen radiological findings with probabilities: Consolidation, Infiltration, Nodule, Mass, Lung Opacity, Lung Lesion, Effusion, Fibrosis, Pleural Thickening, Atelectasis, Pneumonia, Edema, Emphysema, Cardiomegaly, Enlarged Cardiomediastinum, Pneumothorax, Hernia, Fracture.

**Reader B — Gemma vision.** The same image, read independently, described in clinical language, without sight of Reader A's output.

> **Neither reader outputs "tuberculosis."** TorchXRayVision has no TB label — by design, it reports *findings*, not diagnoses. That gap between measurement and meaning is where our system's actual work happens.

### 3.4 Clinical synthesis — Gemma's role

Gemma then acts as the reasoning layer, receiving four inputs:

1. The eighteen probabilistic findings from Reader A
2. Its own independent visual read
3. Patient clinical history — cough duration, fever, night sweats, weight loss, haemoptysis, known TB contact, HIV status
4. Bangladeshi TB epidemiology as prior context

and reasoning across them to an actionable decision.

A probability of 0.71 for upper-lobe opacity is meaningless to a clinic technician.

> *"Upper-lobe consolidation with nodularity, in a patient reporting three weeks of productive cough and weight loss, in a country with 221 per 100,000 incidence — this patient needs a sputum GeneXpert today."*

is an instruction someone can act on. **That transformation is the product.**

### 3.5 Clinical records as the third reader

**This is the capability that no classifier can replicate.**

TorchXRayVision maps pixels to eighteen labels. It is architecturally incapable of reading a medical record, and always will be. Gemma is not. The moment patient history enters the reasoning, the model stops being an interpreter of another model's output and becomes the only component that can see the whole patient.

The clearest demonstration:

> A film shows upper-lobe fibrosis with volume loss. Reader A flags it — Fibrosis 0.68, Lung Opacity 0.54. On imaging alone, this is **REFER NOW**.
>
> The record says: TB treated 2019, six-month course completed, sputum-negative at discharge.
>
> Nirnoy returns **LOW CONCERN** — *post-treatment scarring, not active disease.*

Identical pixels. Opposite decision. The record is the difference, and only a reasoning model can use it.

Records are integrated as **risk modifiers** applied to the imaging findings, not as a separate score:

| Record finding | Effect on triage |
|---|---|
| **Prior TB treatment** | Fibrosis reinterpreted as scarring → *downgrade*. But if symptoms are active, relapse risk raises **MDR-TB** suspicion → route to GeneXpert with rifampicin-resistance testing |
| **Diabetes mellitus** | Approximately triples TB risk; Bangladesh carries a large and rising diabetic population → *upgrade* |
| **HIV positive** | Major risk multiplier, and causes atypical presentations that are easily missed on a plain film → *upgrade even on subtle findings* |
| **Antibiotic course completed without improvement** | Argues against bacterial pneumonia → *upgrade toward TB* |
| **Household TB contact** | Direct documented exposure → *upgrade* |
| **Smoking history, age > 60** | Widens the differential toward malignancy → route to *REVIEW* rather than REFER |

The system returns a **differential**, not a diagnosis — the ranked set of conditions consistent with the findings and history, with the recommended test that would distinguish between them. Pulmonary TB, bacterial pneumonia, COPD, bronchiectasis, malignancy, cardiac failure, and treated post-TB fibrosis are all consistent with overlapping radiological patterns. Narrowing that set is clinical reasoning; it is exactly what a rural clinic has no access to, and exactly what a language model can supply.

### 3.6 Concordance as a visible signal

Where the two readers agree, confidence is marked HIGH. Where they diverge, the case is explicitly **flagged for human review** rather than silently resolved.

This mirrors double-reading practice in real radiology departments, and it means the system's uncertainty is surfaced rather than hidden behind a single confident number.

---

## 4. Output

### 4.1 Bands, not scores

The system returns a band. Never a number.

Numeric precision would be dishonest — no system can justify why a patient is 73 rather than 68, and false precision in a clinical tool is a defect, not a feature.

| Band | Meaning | Action |
|---|---|---|
| 🔴 **REFER NOW** | TB-suggestive pattern | Sputum GeneXpert today; respiratory precautions pending result |
| 🟡 **REVIEW** | Abnormal, not TB-specific | Clinician review; consider pneumonia, COPD, cardiac causes |
| 🟢 **LOW CONCERN** | No significant findings | Routine care; re-screen if symptoms persist beyond 2 weeks |
| ⚪ **INSUFFICIENT** | Unreadable film, wrong projection, missing history | Repeat the X-ray — do not proceed |

**The abstention band is not padding.** A screening tool that cannot say *"I can't read this"* is a tool that quietly produces confident nonsense on a badly exposed film. It is the single clearest signal that this was built by people who thought about deployment.

### 4.2 Bangla clinical handoff

Output is generated in Bangla as a **printable referral slip** carrying:

- The radiological finding, in plain language
- The reasoning behind the triage decision
- The recommended next test, named explicitly
- Where to obtain it

The patient leaves holding a document they can read, a receiving facility can act on, and that survives the walk between institutions — in a health system where records do not travel electronically.

---

## 5. Community surveillance

Every screening contributes an **anonymous** record: location, date, triage band. No identifying data, ever.

Aggregated, this produces something no individual clinic currently possesses — a live view of where TB is clustering across an upazila. A local health officer can see that four REFER-band screens came from one union in eleven days and direct outreach there, rather than waiting for the annual national report.

This directly addresses the **"missing cases"** problem WHO identifies as Bangladesh's central TB obstacle: not just finding cases faster, but finding *where to look*.

---

## 6. Hackathon criteria — explicit mapping

**① Automate a complex task requiring significant manual human effort**

Radiological interpretation, the synthesis of imaging against patient history, and the triage decision that follows. The brief names *"medical triage"* and *"document processing"* as examples; this is both. A radiologist's read is the manual step, and in rural Bangladesh it is a step that frequently does not happen at all.
→ *Sections 3.3, 3.4, 3.5*

**② Bridge a communication gap**

Three gaps simultaneously:
- **Access to expert knowledge** — a specialist read reaches a clinic with no specialist
- **Language** — radiological English becomes clinical Bangla
- **Literacy** — colour-banded outcomes and plain language replace jargon, so a technician with no radiology training and a patient with limited literacy can both act

→ *Sections 4.1, 4.2*

**③ Provide data-driven insights for a community, institution, or local government**

Aggregate screening data becomes upazila-level TB hotspot detection for local health authorities.
→ *Section 5*

---

## 7. The platform beyond X-ray

Chest X-ray is **modality #1**, not the product. The architecture treats a diagnostic modality as a plug-in: an input type, an optional specialist model, a finding schema, a synthesis prompt, and a referral pathway. Adding a modality is a configuration change, not a rewrite.

The roadmap below is ordered by Bangladesh disease burden weighed against data availability.

### Phase 2 — Reuses the document-vision path

**📄 CBC report → dengue severity triage**
Bangladesh recorded **102,562 dengue cases and 412 deaths in 2025**, following 101,214 in 2024 and the catastrophic 321,179 cases of 2023. Transmission is now effectively year-round.

Lab reports in Bangladesh are printed on paper, in inconsistent local templates, mixed Bangla and English. A photograph of a CBC report is extracted to structured values — platelets, haematocrit, WBC — and, critically, **tracked across visits**. The clinically decisive signal is the *trajectory*: platelets falling while haematocrit rises is the plasma-leakage pattern that precedes dengue shock. A single snapshot hides it; three photographed reports in an envelope reveal it. Triaged against WHO warning-sign criteria.

*Data: a published hematological dataset of 1,523 confirmed dengue patients from a Bangladeshi hospital (Feb–Sep 2024).*

**💊 Prescription digitisation**
Handwritten Bangladeshi prescriptions to structured medication lists — dose, frequency, duration — with interaction and duplication checks. Directly addresses medication error in a system where prescriptions are handwritten and patients often cannot read them.

### Phase 3 — Adds microscopy

**🔬 Sputum smear → acid-fast bacilli detection**
**This closes the TB loop.** X-ray triages, sputum confirms. Owning both halves takes Nirnoy from a screening aid to a complete rural TB pathway — and means a clinic with a microscope needs no external laboratory for a presumptive answer.

**🦟 Blood smear → malaria parasite detection**
Endemic in the Chittagong Hill Tracts. Manual field-counting by a technician is slow and shows high inter-reader variance. The NIH thin blood smear cell dataset is publicly available and well characterised.

### Phase 4 — Bangladesh-specific burdens

**🖐️ Skin lesion → arsenicosis screening**
Roughly **20 million Bangladeshis** are exposed to arsenic-contaminated groundwater — one of the largest mass poisonings in recorded history. Arsenical keratosis and pigmentation changes are visually diagnosable and systematically under-screened. This is a problem essentially unique to Bangladesh and West Bengal, which makes it exactly the kind of thing a locally-built tool should own.

**👁️ Fundus photograph → diabetic retinopathy**
Diabetes prevalence in Bangladesh is rising steeply, and diabetic retinopathy is a leading preventable cause of blindness. Screening requires an ophthalmologist who is not present. APTOS and related datasets are public.

**🔍 VIA / cervical cytology → cervical cancer screening**
Among the leading cancer killers of Bangladeshi women, and screening coverage is low.

### Phase 5 — Platform

**📊 Multi-modal patient timeline**
Once several modalities exist, the patient record becomes cross-modal — an X-ray, three CBCs, and a prescription reasoned over together. Comorbidity is where diagnosis actually gets difficult, and it is where a reasoning model rather than a classifier becomes indispensable.

**🏥 DGHS integration**
Anonymous aggregate surveillance feeding national disease reporting infrastructure.

---

## 8. Design principles

**Built for the person actually holding the device.** The operator is a clinic technician or community health worker, not a physician. Primary screen: one upload control, one result band. Probabilities, model reasoning, and concordance detail live behind an expandable panel for the clinician who wants them.

**Offline by construction, not as a fallback.** The DenseNet classifier is ~30 MB. Gemma runs locally on CPU. There is no inference API in the critical path.

**Honest about what it is.** Every screen carries the same line: *screening support, not diagnosis*. Google states plainly that MedGemma is not clinical-grade; we say so ourselves rather than waiting to be asked.

**Designed against the real constraint.** Not connectivity, not devices — **attention**. A technician screening forty patients before lunch will not read a paragraph. They will read a colour and a next action. Everything else is secondary.

---

## 9. Explicitly out of scope

Stated plainly, because scope discipline is itself a signal:

- **No external diagnostic API** — an API call in the diagnostic path falsifies the offline claim that justifies using an open model at all
- **No mapping or specialist-availability integration** — integration work with no bearing on the model's contribution
- **No patient database or authentication** — session-scoped only; real deployment needs DGHS integration, which is a procurement question
- **No numeric risk score** — false precision is a defect
- **No fine-tuning in v1** — MedGemma is already medically pre-trained; LoRA is a Phase 2 accuracy improvement, not a v1 requirement

---

## 10. Sources

- [WHO Global TB Report 2025 — factsheet](https://cdn.who.int/media/docs/default-source/global-tuberculosis-report-2025/global-tb-report-2025_factsheet.pdf)
- [TB incidence in Bangladesh — The Daily Star](https://www.thedailystar.net/news/bangladesh/news/tuberculosis-incidence-bangladesh-whos-2025-targets-remain-far-cry-3855961)
- [Evaluating five AI products for TB screening in a high-burden setting (Dhaka)](https://arxiv.org/pdf/2006.05509)
- [TorchXRayVision: a library of chest X-ray datasets and models](https://arxiv.org/pdf/2111.00595)
- [MedGemma model card — Health AI Developer Foundations](https://developers.google.com/health-ai-developer-foundations/medgemma/model-card)
- [Year-round dengue transmission in Bangladesh, 2025 — BEACON](https://beaconbio.org/en/report/?reportid=7d281772-eac6-4dd4-a6b6-547d88f0f228&eventid=f6578d2b-0872-4bb1-913b-9d586512e00f&pathogens=aa42339f-3d30-4cff-9bde-b44485124479)
- [A comprehensive hematological dataset for dengue incidence in Bangladesh — Data in Brief](https://www.sciencedirect.com/science/article/pii/S2352340925003944)
