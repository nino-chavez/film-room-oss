"""Device selection for extractor stages (portability audit item 13).

Prefer Apple mps, fall back to cpu — the exp1b_detect.pick_device contract,
hoisted so production extractors stop pinning a device the host may not
have. FILMROOM_DEVICE forces an explicit device (same env-override precedent
as FILMROOM_DB), which is also the only way to exercise the cpu path on an
M-series machine.
"""
import os


def pick_device() -> str:
    forced = os.environ.get("FILMROOM_DEVICE")
    if forced:
        return forced
    try:
        import torch
        if torch.backends.mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"
