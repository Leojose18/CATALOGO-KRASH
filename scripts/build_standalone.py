#!/usr/bin/env python3
"""
Genera una versión 100% autocontenida (un solo archivo .html) del Catálogo Digital Krash Depot.
Incrusta CSS, JS, logos oficiales 2026, data/catalog.json y las imágenes de Drive optimizadas
en base64 WebP para que el archivo funcione en cualquier navegador sin servidor local.
"""

import argparse
import base64
import io
import json
from pathlib import Path
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent


def b64_file(path: Path, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def build_standalone(out_path: Path, thumb_size: int = 280, quality: int = 65) -> None:
    html = (REPO_ROOT / "index.html").read_text(encoding="utf-8")
    css = (REPO_ROOT / "styles.css").read_text(encoding="utf-8")
    js = (REPO_ROOT / "app.js").read_text(encoding="utf-8")
    catalog = json.loads((REPO_ROOT / "data" / "catalog.json").read_text(encoding="utf-8"))

    # Incrustar logos oficiales Krash Depot 2026
    logo_web = b64_file(REPO_ROOT / "assets/brand/Logo_Krash_2026_web.png", "image/png")
    logo_fav = b64_file(REPO_ROOT / "assets/brand/Logo_Krash_2026_favicon.png", "image/png")
    logo_badge = b64_file(REPO_ROOT / "assets/brand/Logo_Krash_2026_badge_rojo.png", "image/png")

    html = html.replace("assets/brand/Logo_Krash_2026_web.png", logo_web)
    html = html.replace("assets/brand/Logo_Krash_2026_favicon.png", logo_fav)
    html = html.replace("assets/brand/Logo_Krash_2026_badge_rojo.png", logo_badge)

    # Optimizar e incrustar imágenes locales de Drive como data URI WebP
    drive_b64 = {}
    for p in catalog["products"]:
        img = p.get("img", "")
        if img.startswith("assets/products/"):
            if img not in drive_b64:
                fp = REPO_ROOT / img
                if fp.exists():
                    with Image.open(fp) as im:
                        im.thumbnail((thumb_size, thumb_size), Image.Resampling.LANCZOS)
                        buf = io.BytesIO()
                        im.save(buf, format="WEBP", quality=quality, method=4)
                        drive_b64[img] = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
            if img in drive_b64:
                p["img"] = drive_b64[img]

    # Reemplazar fetch("data/catalog.json") por lectura directa de window.__CATALOG_DATA__
    js_inline = js.replace(
        'const res = await fetch("data/catalog.json");\n      if (!res.ok) throw new Error(`HTTP ${res.status}`);\n      const data = await res.json();',
        'const data = window.__CATALOG_DATA__;',
    )

    data_script = f"<script>window.__CATALOG_DATA__ = {json.dumps(catalog, ensure_ascii=False, separators=(',', ':'))};</script>"

    html = html.replace('<link rel="stylesheet" href="styles.css" />', f"<style>\n{css}\n</style>")
    html = html.replace('<script src="app.js" defer></script>', f"{data_script}\n<script>\n{js_inline}\n</script>")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(f"Generado {out_path} ({out_path.stat().st_size / (1024*1024):.2f} MB) con {len(drive_b64)} imágenes de Drive incrustadas.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(REPO_ROOT / "dist" / "catalogo_krash_depot.html"))
    parser.add_argument("--thumb-size", type=int, default=280)
    parser.add_argument("--quality", type=int, default=65)
    args = parser.parse_args()
    build_standalone(Path(args.out), args.thumb_size, args.quality)


if __name__ == "__main__":
    main()
