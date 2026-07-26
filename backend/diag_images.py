"""Why do the labelled sets score as mush while the Indiana films score crisply?
Compare image properties between the two sources."""
from pathlib import Path

import numpy as np
from PIL import Image

SAMPLES = Path(__file__).resolve().parent.parent / "assets" / "samples"


def describe(p: Path):
    im = Image.open(p)
    a = np.array(im)
    return (
        f"{p.name:26s} mode={im.mode:5s} size={im.size} dtype={a.dtype} "
        f"min={a.min():4d} max={a.max():4d} mean={a.mean():6.1f}"
    )


print("--- Indiana (openi, worked well) ---")
for p in sorted(SAMPLES.glob("*.png"))[:4]:
    print(describe(p))

print("\n--- Normal/ ---")
for p in sorted((SAMPLES / "Normal").iterdir())[:4]:
    print(describe(p))

print("\n--- TB/ ---")
for p in sorted((SAMPLES / "TB").iterdir())[:4]:
    print(describe(p))
