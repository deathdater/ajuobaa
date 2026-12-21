#!/usr/bin/env python3
"""Generate Ajuobaa macOS app-icon-1024.png, Ajuobaa.iconset/*, and Ajuobaa.icns."""

from __future__ import annotations

import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

ICONSET_SPECS: tuple[tuple[str, int], ...] = (
    ("icon_16x16.png", 16),
    ("icon_16x16@2x.png", 32),
    ("icon_32x32.png", 32),
    ("icon_32x32@2x.png", 64),
    ("icon_128x128.png", 128),
    ("icon_128x128@2x.png", 256),
    ("icon_256x256.png", 256),
    ("icon_256x256@2x.png", 512),
    ("icon_512x512.png", 512),
    ("icon_512x512@2x.png", 1024),
)


def _apply_macos_squircle_alpha(img: Image.Image) -> Image.Image:
    """Apply a smooth anti-aliased superellipse mask removing dark outer corners outside the macOS squircle."""
    size = 1024
    rgba = img.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    arr = np.array(rgba, dtype=np.uint8)

    # Detect outer margin where the artwork squircle sits (~4.8% inset on 1024px artwork)
    coords = np.linspace(-1.0, 1.0, size)
    xx, yy = np.meshgrid(coords, coords)
    radius = 0.902
    exponent = 4.5  # Continuous-curvature Apple-style squircle superellipse
    dist = (np.abs(xx / radius) ** exponent + np.abs(yy / radius) ** exponent) ** (1.0 / exponent)

    # Smooth 2.5-pixel anti-aliased edge feather without inner luminance speckling
    feather = 2.5 / (size * 0.5)
    alpha_float = np.clip((1.0 - dist) / feather + 0.5, 0.0, 1.0)

    arr[:, :, 3] = (alpha_float * 255.0).astype(np.uint8)
    return Image.fromarray(arr)


def build_icons(repo_root: Path, source_image_path: Path | None = None) -> Path:
    icons_dir = repo_root / "assets" / "branding" / "icons"
    iconset_dir = icons_dir / "macos" / "Ajuobaa.iconset"
    iconset_dir.mkdir(parents=True, exist_ok=True)

    candidates = [
        source_image_path,
        repo_root / "Animated A Pencil Logo Icon.png",
        icons_dir / "app-icon-1024.png",
    ]
    src = next((p for p in candidates if p is not None and p.exists()), None)
    if src is None:
        raise FileNotFoundError("Master Ajuobaa icon artwork PNG not found.")

    with Image.open(src) as raw_img:
        master_1024 = _apply_macos_squircle_alpha(raw_img)

    out_1024 = icons_dir / "app-icon-1024.png"
    master_1024.save(out_1024, format="PNG")

    for filename, px in ICONSET_SPECS:
        resized = (
            master_1024
            if px == 1024
            else master_1024.resize((px, px), Image.Resampling.LANCZOS)
        )
        resized.save(iconset_dir / filename, format="PNG")

    icns_path = icons_dir / "macos" / "Ajuobaa.icns"
    iconutil = Path("/usr/bin/iconutil")
    if iconutil.exists():
        subprocess.run(
            [str(iconutil), "-c", "icns", str(iconset_dir), "-o", str(icns_path)],
            check=True,
        )

    _ = math.pi
    return icns_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    icns = build_icons(root)
    print(f"Generated macOS iconset and ICNS: {icns} ({icns.stat().st_size} bytes)")
