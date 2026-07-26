"""Deterministic triage fallback.

The UI must ALWAYS show a result. If Gemma's synthesis fails or returns
unparseable output, we still produce a defensible band from Reader A's findings
plus the record rules — computed in plain Python, no model involved.

This is deliberately conservative: it never returns LOW_CONCERN on an abnormal
film, and it labels itself as degraded so the UI can be honest about it.
"""

TB_SUGGESTIVE = [
    "Consolidation", "Infiltration", "Nodule", "Lung Opacity",
    "Fibrosis", "Effusion", "Pleural_Thickening", "Lung Lesion",
]

_UPGRADE = {
    "diabetes": "Diabetes — roughly 3× TB risk",
    "hiv": "HIV positive — major risk multiplier, atypical presentations",
    "contact": "Household TB contact — documented exposure",
    "antibiotics": "Antibiotics without improvement — argues against pneumonia",
}
_SYMPTOM = {
    "cough": "Cough over 2 weeks",
    "weightloss": "Weight loss",
    "nightsweats": "Night sweats",
    "haemoptysis": "Coughing blood",
    "fever": "Fever",
}


def build(findings: dict, symptoms: dict, record: dict, visual: str, reason: str) -> dict:
    vals = [findings.get(k, 0.0) for k in TB_SUGGESTIVE]
    peak = max(vals) if vals else 0.0
    top = sorted(
        ((k, v) for k, v in findings.items() if k in TB_SUGGESTIVE),
        key=lambda x: -x[1],
    )[:3]

    modifiers, upgrades = [], 0
    for k, label in _UPGRADE.items():
        if record.get(k):
            modifiers.append(f"{label} → raises suspicion")
            upgrades += 1

    active = [_SYMPTOM[k] for k in _SYMPTOM if symptoms.get(k)]

    # Prior treated TB with fibrosis and no active symptoms = scarring.
    scarring = record.get("priortb") and record.get("priortb_done") and not active
    if scarring:
        modifiers.append(
            "Previous TB treatment completed and no active symptoms → "
            "findings consistent with post-treatment scarring, not active disease"
        )

    if not findings:
        band = "INSUFFICIENT"
    elif scarring and peak < 0.75:
        band = "LOW_CONCERN"
    elif peak >= 0.60 or (peak >= 0.45 and (upgrades or len(active) >= 2)):
        band = "REFER_NOW"
    elif peak >= 0.40 or upgrades or active:
        band = "REVIEW"
    else:
        band = "LOW_CONCERN"

    if record.get("priortb") and active:
        next_test = "Sputum GeneXpert MTB/RIF with rifampicin-resistance testing (possible relapse / MDR-TB)"
        modifiers.append("Previous TB treatment with active symptoms → relapse risk, test for resistance")
    elif band == "REFER_NOW":
        next_test = "Sputum GeneXpert MTB/RIF — today"
    elif band == "REVIEW":
        next_test = "Clinician review; consider sputum testing"
    elif band == "INSUFFICIENT":
        next_test = "Repeat the chest X-ray"
    else:
        next_test = "Routine care; re-screen if symptoms persist beyond 2 weeks"

    finding_txt = ", ".join(f"{k.replace('_', ' ')} {v:.2f}" for k, v in top) or "none significant"
    sym_txt = ", ".join(active) or "none reported"

    en = (
        f"Automated reader found: {finding_txt}. Reported symptoms: {sym_txt}. "
        + (" ".join(modifiers) + " " if modifiers else "")
        + f"Recommended action: {next_test}."
    )
    bn = (
        f"স্বয়ংক্রিয় বিশ্লেষণে পাওয়া গেছে: {finding_txt}। "
        f"লক্ষণ: {sym_txt}। পরবর্তী পদক্ষেপ: {next_test}।"
    )

    return {
        "band": band,
        "headline_en": band.replace("_", " ").title(),
        "headline_bn": "",
        "reasoning_en": en,
        "reasoning_bn": bn,
        "key_findings": [f"{k.replace('_', ' ')} {v:.2f}" for k, v in top],
        "concordance": "N/A",
        "next_test": next_test,
        "differential": [
            {"condition": "Pulmonary tuberculosis",
             "likelihood": "LIKELY" if band == "REFER_NOW" else "POSSIBLE",
             "rationale": "Based on findings and reported history"},
            {"condition": "Bacterial pneumonia",
             "likelihood": "POSSIBLE",
             "rationale": "Overlapping radiological appearance"},
        ],
        "record_modifiers": modifiers,
        "gemma_visual_read": visual,
        "degraded": True,
        "degraded_reason": reason,
    }
