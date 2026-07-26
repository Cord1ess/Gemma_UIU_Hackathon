"""Reader A against the labelled Normal/ and TB/ sets.

TorchXRayVision has NO tuberculosis label — that is by design. It reports
findings. So we score a TB-suggestive composite (the findings that raise TB
suspicion) and check it separates the two groups. This is the evidence for
"Reader A is a useful instrument", not a clinical validation.
"""
from pathlib import Path

from PIL import Image

from specialists import txrv

SAMPLES = Path(__file__).resolve().parent.parent / "assets" / "samples"

# Findings that raise TB suspicion on a plain film.
TB_SUGGESTIVE = [
    "Consolidation", "Infiltration", "Nodule", "Lung Opacity",
    "Fibrosis", "Effusion", "Pleural_Thickening", "Lung Lesion",
]


def composite(scores: dict) -> float:
    vals = [scores.get(k, 0.0) for k in TB_SUGGESTIVE]
    return max(vals) * 0.6 + (sum(vals) / len(vals)) * 0.4


def run(folder: str):
    d = SAMPLES / folder
    files = sorted([p for p in d.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg")])
    out = []
    print(f"\n=== {folder}  ({len(files)} files) ===")
    for p in files:
        s = txrv.analyse(Image.open(p))
        c = composite(s)
        out.append(c)
        top = sorted(s.items(), key=lambda x: -x[1])[:3]
        tops = " ".join(f"{k}={v:.2f}" for k, v in top)
        print(f"  {p.name:28s} composite={c:.3f}   {tops}")
    return out


normal = run("Normal")
tb = run("TB")

if normal and tb:
    mn, mt = sum(normal) / len(normal), sum(tb) / len(tb)
    print(f"\nmean composite  Normal={mn:.3f}   TB={mt:.3f}   separation={mt - mn:+.3f}")
    # Threshold that best splits the two groups, for reference only.
    best, bt = 0, 0
    for i in range(1, 100):
        th = i / 100
        acc = (sum(1 for v in normal if v < th) + sum(1 for v in tb if v >= th)) / (
            len(normal) + len(tb)
        )
        if acc > best:
            best, bt = acc, th
    print(f"best split at {bt:.2f} -> {best:.0%} on this tiny sample (indicative only)")
