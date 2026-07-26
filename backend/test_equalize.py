"""Does histogram equalisation rescue Reader A on the domain-shifted set?

Compares the raw pipeline against equalised input on the labelled Normal/TB
folders. If separation improves materially, equalisation goes into txrv.analyse.
If not, we report the domain shift honestly and demo on Indiana-style films.
"""
from pathlib import Path

import numpy as np
import torch
import torchvision
import torchxrayvision as xrv
from PIL import Image
from skimage import exposure

SAMPLES = Path(__file__).resolve().parent.parent / "assets" / "samples"

TB_SUGGESTIVE = [
    "Consolidation", "Infiltration", "Nodule", "Lung Opacity",
    "Fibrosis", "Effusion", "Pleural_Thickening", "Lung Lesion",
]

_model = xrv.models.DenseNet(weights="densenet121-res224-all").eval()
_tf = torchvision.transforms.Compose(
    [xrv.datasets.XRayCenterCrop(), xrv.datasets.XRayResizer(224)]
)


def score(path: Path, mode: str) -> float:
    a = np.array(Image.open(path).convert("L")).astype(np.float32)
    if mode == "equalize":
        a = exposure.equalize_hist(a) * 255.0
    elif mode == "clahe":
        a = exposure.equalize_adapthist(a / 255.0, clip_limit=0.02) * 255.0
    a = xrv.datasets.normalize(a, 255)[None, ...]
    t = torch.from_numpy(_tf(a))
    with torch.no_grad():
        out = _model(t[None, ...])[0]
    s = {p: float(v) for p, v in zip(_model.pathologies, out)}
    vals = [s.get(k, 0.0) for k in TB_SUGGESTIVE]
    return max(vals) * 0.6 + (sum(vals) / len(vals)) * 0.4


def group(folder: str, mode: str):
    d = SAMPLES / folder
    files = sorted(p for p in d.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
    return [score(p, mode) for p in files]


for mode in ("raw", "equalize", "clahe"):
    n, t = group("Normal", mode), group("TB", mode)
    mn, mt = sum(n) / len(n), sum(t) / len(t)
    best, bt = 0, 0
    for i in range(1, 100):
        th = i / 100
        acc = (sum(1 for v in n if v < th) + sum(1 for v in t if v >= th)) / (len(n) + len(t))
        if acc > best:
            best, bt = acc, th
    print(f"{mode:9s} Normal={mn:.3f}  TB={mt:.3f}  sep={mt - mn:+.3f}  best={best:.0%} @ {bt:.2f}")
