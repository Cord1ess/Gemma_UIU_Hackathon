"""Sanity-check Reader A against the real sample films.

Not a clinical evaluation — just confirms the model produces plausible,
differentiated output rather than the same numbers for every image.
"""
import time
from pathlib import Path

from PIL import Image

from specialists import txrv

SAMPLES = Path(__file__).resolve().parent.parent / "assets" / "samples"

for p in sorted(SAMPLES.glob("*.png")):
    t = time.time()
    out = txrv.analyse(Image.open(p))
    top = sorted(out.items(), key=lambda x: -x[1])[:3]
    tops = "  ".join(f"{k}={v:.2f}" for k, v in top)
    print(f"{p.name:16s} {time.time() - t:5.2f}s  {tops}")
