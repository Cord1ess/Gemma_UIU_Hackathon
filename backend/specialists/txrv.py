"""Reader A — TorchXRayVision DenseNet-121.

Preprocessing is NOT optional: normalise to [-1024, 1024], centre-crop, resize to
224. Skip it and the model returns plausible-looking garbage.

Weights MUST be densenet121-res224-all — every other weight set has untrained
labels that predict randomly.
"""

import numpy as np

_model = None

TB_RELEVANT = [
    "Consolidation",
    "Infiltration",
    "Nodule",
    "Lung Opacity",
    "Fibrosis",
    "Effusion",
    "Pleural_Thickening",
    "Lung Lesion",
]


def available() -> bool:
    try:
        import torchxrayvision  # noqa: F401
        return True
    except Exception:
        return False


def _get_model():
    global _model
    if _model is None:
        import torchxrayvision as xrv
        _model = xrv.models.DenseNet(weights="densenet121-res224-all").eval()
    return _model


def analyse(pil_image) -> dict[str, float]:
    """Return all 18 pathology probabilities. Pass ALL of them to Gemma —
    the negatives carry information (absent cardiomegaly argues against a
    cardiac cause). TB_RELEVANT is only for what the UI highlights."""
    import torch
    import torchvision
    import torchxrayvision as xrv

    img = np.array(pil_image.convert("L")).astype(np.float32)
    img = xrv.datasets.normalize(img, 255)          # -> [-1024, 1024]
    img = img[None, ...]                            # add channel dim

    tf = torchvision.transforms.Compose([
        xrv.datasets.XRayCenterCrop(),
        xrv.datasets.XRayResizer(224),
    ])
    tensor = torch.from_numpy(tf(img))

    model = _get_model()
    with torch.no_grad():
        out = model(tensor[None, ...])[0]

    return {p: round(float(v), 4) for p, v in zip(model.pathologies, out)}
