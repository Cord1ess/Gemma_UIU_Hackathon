"""Gate 1 — verify TorchXRayVision loads, preprocesses, and returns 18 labels.

Synthetic input validates the CODE PATH only. Clinical sanity needs real films.
"""
import time

import numpy as np
from PIL import Image

from specialists import txrv

print("available():", txrv.available())

rng = np.random.default_rng(0)
arr = rng.normal(120, 40, (512, 512)).clip(0, 255).astype(np.uint8)
img = Image.fromarray(arr, mode="L")

t = time.time()
out = txrv.analyse(img)
print(f"inference: {time.time() - t:.2f}s")
print("labels returned:", len(out))
for k, v in sorted(out.items(), key=lambda x: -x[1])[:6]:
    print(f"  {k:28s} {v:.3f}")
