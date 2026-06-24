#!/usr/bin/env python3
"""Copy Grafana overview capture to the repo demo screenshot (PNG)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "source"
IMG_FULL = SRC / "overview-full.png"
OUT = ROOT / "ceph-cluster-overview-demo.png"


def build() -> Path:
    if not IMG_FULL.exists():
        raise SystemExit(
            f"Missing {IMG_FULL}. Add a full dashboard capture as overview-full.png"
        )
    img = Image.open(IMG_FULL)
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGB")
    img.save(OUT, format="PNG", optimize=True)
    return OUT


if __name__ == "__main__":
    out = build()
    print(f"Wrote {out} ({out.stat().st_size // 1024} KiB)")
