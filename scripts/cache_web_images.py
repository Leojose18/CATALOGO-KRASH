#!/usr/bin/env python3
"""
Descarga y optimiza localmente (WebP HD) las imágenes externas alojadas en
i.postimg.cc / postimage.org usadas por krash-depot.com, guardándolas en
assets/products/web_<hash>.webp para eliminar errores 503 de Postimage y
acelerar la carga del catálogo.

Incluye detección automática del cartel azul "postimage 503 service unavailable"
para reintentar y nunca guardar una imagen de error.
"""

import argparse
import hashlib
import io
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image, ImageOps

from audit_images import (
    BLOCKED_PRICE_BANNER_FILES,
    detect_price_in_image,
    is_price_or_promo_flyer_name,
)

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
DATA_DIR = REPO_ROOT / "data"
PRODUCTS_IMG_DIR = REPO_ROOT / "assets" / "products"
CATALOG_JSON = DATA_DIR / "catalog.json"

EXTERNAL_HOSTS_TO_CACHE = ("postimg.cc", "postimage.org", "postimages.org")
REJECTED_PRICE_BANNER = "__REJECTED_PRICE_BANNER__"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


def needs_local_cache(url: str) -> bool:
    if not url or not url.startswith("http"):
        return False
    low = url.lower()
    return any(h in low for h in EXTERNAL_HOSTS_TO_CACHE)


def local_rel_path_for_url(url: str) -> str:
    digest = hashlib.sha1(url.strip().encode("utf-8")).hexdigest()[:14]
    return f"assets/products/web_{digest}.webp"


def is_postimage_error_banner(im: Image.Image) -> bool:
    """Detecta el cartel azul 'postimage 503 service unavailable' devuelto con HTTP 200."""
    small = im.convert("RGB").resize((48, 48))
    raw = small.tobytes()
    total = 48 * 48
    # El banner 503 de Postimage es predominantemente azul (#3478f6 / #3b82f6) + texto blanco
    blue_count = sum(
        1 for i in range(0, len(raw), 3)
        if raw[i + 2] >= 195 and raw[i] <= 95 and 95 <= raw[i + 1] <= 165
    )
    return (blue_count / total) >= 0.48


def cache_remote_image_to_webp(url: str, max_retries: int = 2, timeout: int = 10) -> str | None:
    """Descarga una imagen remota, verifica que no sea banner 503 ni contenga precios y la guarda en WebP."""
    if is_price_or_promo_flyer_name(url):
        return REJECTED_PRICE_BANNER
    if not needs_local_cache(url):
        return url

    PRODUCTS_IMG_DIR.mkdir(parents=True, exist_ok=True)
    rel_path = local_rel_path_for_url(url)
    dest = REPO_ROOT / rel_path
    if dest.name.lower() in BLOCKED_PRICE_BANNER_FILES:
        dest.unlink(missing_ok=True)
        return REJECTED_PRICE_BANNER
    if dest.exists() and dest.stat().st_size > 500:
        if detect_price_in_image(dest, force_ocr=False):
            dest.unlink(missing_ok=True)
            return REJECTED_PRICE_BANNER
        return rel_path

    for attempt in range(1, max_retries + 1):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if getattr(resp, "status", 200) != 200:
                    raise RuntimeError(f"HTTP {resp.status}")
                raw = resp.read()

            if len(raw) < 400:
                raise RuntimeError(f"Respuesta muy pequeña ({len(raw)} bytes)")

            im = Image.open(io.BytesIO(raw))
            im = ImageOps.exif_transpose(im)

            if is_postimage_error_banner(im):
                raise RuntimeError("POSTIMAGE_503_BANNER")

            if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                rgba = im.convert("RGBA")
                bg = Image.new("RGB", rgba.size, (255, 255, 255))
                bg.paste(rgba, mask=rgba.split()[3])
                im = bg
            else:
                im = im.convert("RGB")

            im.thumbnail((900, 900), Image.Resampling.LANCZOS)
            im.save(dest, "WEBP", quality=84, method=4)
            # Regla estricta: NUNCA guardar fotos con precios o flyers promocionales
            if detect_price_in_image(dest, force_ocr=True):
                dest.unlink(missing_ok=True)
                return REJECTED_PRICE_BANNER
            return rel_path
        except Exception:
            if attempt < max_retries:
                time.sleep(0.8 * attempt)
            else:
                return None
    return None


def cache_image_list(urls: list[str]) -> list[str]:
    """Convierte una lista de URLs (img + gal) a rutas locales WebP, descartando fotos con precios."""
    out: list[str] = []
    for u in urls:
        if not u or is_price_or_promo_flyer_name(u):
            continue
        if needs_local_cache(u):
            local = cache_remote_image_to_webp(u)
            if local == REJECTED_PRICE_BANNER:
                continue
            if local:
                out.append(local)
            else:
                out.append(u)
        else:
            out.append(u)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Cachear localmente imágenes Postimage en WebP")
    parser.add_argument("--workers", type=int, default=8, help="Hilos de descarga concurrentes")
    parser.add_argument("--retries", type=int, default=4, help="Reintentos por imagen")
    parser.add_argument("--timeout", type=int, default=18, help="Timeout HTTP por intento (s)")
    parser.add_argument("--primary-only", action="store_true", help="Cachear solo imágenes principales (img)")
    parser.add_argument("--in-stock-only", action="store_true", help="Cachear solo productos con stock > 0")
    args = parser.parse_args()

    if not CATALOG_JSON.exists():
        print("ERROR: No existe data/catalog.json", file=sys.stderr)
        return 1

    data = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    products = data.get("products", [])

    unique_urls: set[str] = set()
    for p in products:
        if args.in_stock_only and p.get("s", 0) <= 0:
            continue
        if needs_local_cache(p.get("img", "")):
            unique_urls.add(p["img"])
        if not args.primary_only:
            for g in (p.get("gal") or []):
                if needs_local_cache(g):
                    unique_urls.add(g)

    print(
        f"URLs únicas de Postimage por cachear: {len(unique_urls)} "
        f"(workers={args.workers}, retries={args.retries}, timeout={args.timeout}s)",
        flush=True,
    )
    if not unique_urls:
        print("No hay URLs externas de Postimage pendientes.", flush=True)
        return 0

    url_map: dict[str, str] = {}
    failed: list[str] = []
    done = 0

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = {
            ex.submit(cache_remote_image_to_webp, u, args.retries, args.timeout): u
            for u in unique_urls
        }
        for fut in as_completed(futs):
            u = futs[fut]
            res = fut.result()
            done += 1
            if res and not res.startswith("http"):
                url_map[u] = res
            else:
                failed.append(u)
            if done % 50 == 0 or done == len(unique_urls):
                print(
                    f"  Progreso: {done}/{len(unique_urls)} | cacheadas={len(url_map)} | fallidas={len(failed)}",
                    flush=True,
                )

    updated_products = 0
    for p in products:
        changed = False
        img = p.get("img", "")
        if img in url_map:
            p["img"] = url_map[img]
            changed = True
        gal = p.get("gal")
        if gal:
            new_gal = [url_map.get(g, g) for g in gal]
            if new_gal != gal:
                p["gal"] = new_gal
                changed = True
        if changed:
            updated_products += 1

    CATALOG_JSON.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print(
        f"Listo: {len(url_map)}/{len(unique_urls)} imágenes cacheadas en WebP local "
        f"({updated_products} artículos actualizados, {len(failed)} fallidas).",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
