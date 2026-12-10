#!/usr/bin/env python3
"""
Recorta bordes blancos excesivos en imágenes locales de productos (assets/products/)
para que el producto se vea grande, centrado y nítido en las tarjetas del catálogo.

Criterio seguro:
- Ignora fichas técnicas de Google Drive (drive_*.webp).
- Solo procesa imágenes con fondo uniforme claro (RGB >= 240 en las 4 esquinas).
- Solo recorta cuando el producto ocupa menos del umbral (`--max-ratio`, default 0.72)
  tanto en ancho como en alto (es decir, hay >28% de borde blanco vacío en los 4 lados).
- Centra el producto en un lienzo cuadrado con un margen limpio del 6% usando el mismo
  color de fondo uniforme, sin perder píxeles del producto.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "data" / "catalog.json"


def trim_image_if_needed(
    img_path: Path,
    max_ratio: float = 0.72,
    pad_ratio: float = 0.06,
    dry_run: bool = False,
) -> tuple[bool, str]:
    if not img_path.exists():
        return False, "missing"
    if img_path.name.startswith("drive_"):
        return False, "skip_drive"

    with Image.open(img_path) as raw:
        im = raw.convert("RGB")

    w, h = im.size
    if w < 100 or h < 100:
        return False, "too_small"

    corners = [
        im.getpixel((2, 2)),
        im.getpixel((w - 3, 2)),
        im.getpixel((2, h - 3)),
        im.getpixel((w - 3, h - 3)),
    ]
    if not all(min(c) >= 240 for c in corners):
        return False, "not_white_bg"

    c0 = corners[0]
    if not all(sum(abs(a - b) for a, b in zip(c, c0)) < 25 for c in corners):
        return False, "non_uniform_bg"

    bg = Image.new("RGB", (w, h), c0)
    diff = ImageChops.difference(im, bg).convert("L")
    bbox = diff.point(lambda px: 255 if px > 12 else 0).getbbox()
    if not bbox:
        return False, "blank"

    cw, ch = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if cw < 40 or ch < 40:
        return False, "tiny_content"

    wr, hr = cw / w, ch / h
    if max(wr, hr) >= max_ratio:
        return False, "already_good"

    if dry_run:
        return True, f"{w}x{h} ({max(wr, hr)*100:.0f}%) -> crop {cw}x{ch}"

    cropped = im.crop(bbox)
    longest = max(cw, ch)
    pad = max(8, int(round(longest * pad_ratio)))
    side = longest + pad * 2

    canvas = Image.new("RGB", (side, side), c0)
    canvas.paste(cropped, ((side - cw) // 2, (side - ch) // 2))

    # Si el lienzo quedó muy pequeño, escalar suavemente hasta max(600, min(w, h)) sin exagerar (>1.6x)
    target_side = min(800, max(side, int(round(side * 1.4)))) if side < 420 else min(900, side)
    if target_side != side:
        canvas = canvas.resize((target_side, target_side), Image.Resampling.LANCZOS)

    canvas.save(img_path, "WEBP", quality=90, method=6)
    return True, f"{w}x{h} ({max(wr, hr)*100:.0f}%) -> {canvas.size[0]}x{canvas.size[1]} (content {cw}x{ch})"


def main() -> None:
    parser = argparse.ArgumentParser(description="Recorta bordes blancos excesivos en imágenes del catálogo")
    parser.add_argument("--max-ratio", type=float, default=0.72, help="Recortar si max(w%, h%) < umbral (default 0.72)")
    parser.add_argument("--pad-ratio", type=float, default=0.06, help="Margen limpio alrededor del producto (default 0.06)")
    parser.add_argument("--dry-run", action="store_true", help="Solo mostrar qué imágenes se recortarían")
    parser.add_argument("--all-stock", action="store_true", help="Incluir también productos sin stock")
    args = parser.parse_args()

    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    seen: set[str] = set()
    trimmed = 0
    checked = 0

    for p in catalog.get("products", []):
        if not args.all_stock and p.get("s", 0) <= 0:
            continue
        paths = []
        if p.get("img"):
            paths.append(p["img"])
        for extra in p.get("imgs", []):
            if extra not in paths:
                paths.append(extra)
        for rel in paths:
            if not rel or not rel.startswith("assets/products/") or rel in seen:
                continue
            seen.add(rel)
            checked += 1
            changed, info = trim_image_if_needed(
                ROOT / rel,
                max_ratio=args.max_ratio,
                pad_ratio=args.pad_ratio,
                dry_run=args.dry_run,
            )
            if changed:
                trimmed += 1
                if trimmed <= 25:
                    print(f"  [TRIM] {p['c']:16s} | {rel} | {info}")

    mode = "DRY-RUN" if args.dry_run else "APPLIED"
    print(f"\n[{mode}] Checked: {checked} unique local images | Trimmed: {trimmed}")


if __name__ == "__main__":
    main()
