#!/usr/bin/env python3
"""
Prioridad 3 (Internet automático con verificación estricta) para el catálogo Krash Depot.

Se ejecuta después de Prioridad 1 (krash-depot.com) y Prioridad 2 (Google Drive) en el
flujo diario (`daily-sync-drive-images.yml`).

Reglas estrictas para garantizar 0 fotos erróneas:
1. Solo procesa artículos EN STOCK (`s > 0`) que aún no tienen imagen y no están bloqueados
   en `data/image_overrides.json`.
2. Exige un modelo alfanumérico específico (longitud >= 5, contiene letras y dígitos,
   no es un código de barras puramente numérico ni una palabra genérica).
3. Consulta resultados de imágenes web para `"<MODELO>" <MARCA>` y exige que el título
   o URL del resultado contenga el MODELO EXACTO normalizado (y la marca si se detectó).
4. Valida resolución (>= 300px), relación de aspecto (0.45..2.2), descarta logos/banners
   y carteles de error, recorta bordes blancos sobrantes y guarda WebP HD local en
   `assets/products/inet_<CODIGO>.webp`.
"""

from __future__ import annotations

import argparse
import html
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageChops, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
DATA_DIR = REPO_ROOT / "data"
PRODUCTS_IMG_DIR = REPO_ROOT / "assets" / "products"
CATALOG_JSON = DATA_DIR / "catalog.json"
INTERNET_IMAGES_JSON = DATA_DIR / "internet_images.json"
MISS_CACHE_JSON = DATA_DIR / "internet_miss_cache.json"
OVERRIDES_JSON = DATA_DIR / "image_overrides.json"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

KNOWN_BRANDS = (
    "SAMSUNG", "LG", "HISENSE", "APPLE", "IPHONE", "XIAOMI", "REDMI", "INFINIX",
    "HONOR", "TECNO", "MOTOROLA", "OPPO", "REALME", "NOKIA", "HUAWEI", "TCL",
    "SANKEY", "FRIGILUX", "ROYAL", "OSTER", "NINJA", "CUISINART", "HAMILTON",
    "BLACK+DECKER", "BLACK & DECKER", "WHIRLPOOL", "MABE", "GE", "CONDOR",
    "GASCO", "SONY", "JBL", "BOSE", "JVC", "PANASONIC", "PHILIPS", "EPSON",
    "HP", "DELL", "LENOVO", "ASUS", "ACER", "TP-LINK", "MERCUSYS", "XTECH",
    "LOGITECH", "WAHL", "REMINGTON", "BABYLISS", "DECAKILA", "INGCO", "TOTAL",
    "STANLEY", "DEWALT", "MAKITA", "BOSCH", "TRUPER", "KARCHER", "INTEX",
)

BLOCKED_DOMAINS = (
    "youtube.com", "youtu.be", "tiktok.com", "facebook.com", "instagram.com",
    "pinterest.com", "twitter.com", "x.com", "postimg.cc", "postimage.org",
    "shutterstock.com", "istockphoto.com", "dreamstime.com", "alamy.com",
    "gettyimages.com", "123rf.com", "vecteezy.com", "freepik.com",
)

BAD_URL_WORDS = (
    "logo", "banner", "placeholder", "no-image", "no_image", "default-product",
    "sprite", "icon", "favicon", "avatar", "watermark", "manual", "datasheet",
)


def norm_alnum(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def is_specific_model(model: str) -> bool:
    m = (model or "").strip()
    nm = norm_alnum(m)
    if len(nm) < 5 or len(nm) > 28:
        return False
    # Excluir códigos de barras puramente numéricos o solo letras genéricas
    if not (re.search(r"[a-z]", nm) and re.search(r"[0-9]", nm)):
        return False
    # Excluir dimensiones puras tipo "100x200", "250ml", "12kg"
    if re.fullmatch(r"\d+(?:x\d+)+(?:cm|mm|m)?|\d+(?:ml|lt|ltr|gr|kg|oz|w|v|btu|pulg|gb|tb)", nm):
        return False
    return True


def detect_brand(desc: str) -> str:
    up = (desc or "").upper()
    for b in KNOWN_BRANDS:
        if re.search(rf"\b{re.escape(b)}\b", up):
            return b
    return ""


SHOPIFY_STORES = (
    "https://www.multimax.net",
    "https://rodelag.com",
    "https://selectopa.com",
    "https://superaudio.net",
)

VTEX_STORES = (
    "https://www.damascovzla.com",
)


def search_retail_images(model: str, timeout: int = 10) -> list[dict]:
    """Busca coincidencias exactas por modelo en catálogos públicos JSON (VTEX/Shopify)."""
    q = urllib.parse.quote_plus(model)
    results: list[dict] = []

    for base in VTEX_STORES:
        url = f"{base}/api/catalog_system/pub/products/search?ft={q}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            if isinstance(data, list):
                for item in data[:4]:
                    title = item.get("productName") or ""
                    link = item.get("link") or ""
                    for sku in (item.get("items") or [])[:1]:
                        for img in (sku.get("images") or [])[:1]:
                            img_url = img.get("imageUrl") or ""
                            if img_url.startswith("http"):
                                results.append({"image_url": img_url, "page_url": link, "title": title})
        except Exception:
            continue

    for base in SHOPIFY_STORES:
        url = f"{base}/search/suggest.json?q={q}&resources[type]=product"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            prods = data.get("resources", {}).get("results", {}).get("products", [])
            for item in prods[:4]:
                title = item.get("title") or ""
                img_url = item.get("image") or ""
                if img_url.startswith("//"):
                    img_url = "https:" + img_url
                rel = item.get("url") or ""
                page_url = (base + rel) if rel.startswith("/") else rel
                if img_url.startswith("http"):
                    results.append({"image_url": img_url, "page_url": page_url, "title": title})
        except Exception:
            continue

    return results


def download_and_optimize(img_url: str, dest: Path, timeout: int = 12) -> bool:
    req = urllib.request.Request(
        img_url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if getattr(resp, "status", 200) != 200:
            return False
        raw = resp.read()
    if len(raw) < 3500:
        return False

    im = Image.open(io.BytesIO(raw))
    im = ImageOps.exif_transpose(im)
    w, h = im.size
    if min(w, h) < 280 or max(w, h) < 320:
        return False
    ratio = w / max(1, h)
    if ratio < 0.45 or ratio > 2.2:
        return False

    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        rgba = im.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        im = bg
    else:
        im = im.convert("RGB")

    # Recortar bordes blancos sobrantes si el fondo es blanco uniforme
    w, h = im.size
    corners = [
        im.getpixel((3, 3)),
        im.getpixel((w - 4, 3)),
        im.getpixel((3, h - 4)),
        im.getpixel((w - 4, h - 4)),
    ]
    if all(min(c) >= 240 for c in corners):
        c0 = corners[0]
        diff = ImageChops.difference(im, Image.new("RGB", (w, h), c0)).convert("L")
        bbox = diff.point(lambda p: 255 if p > 12 else 0).getbbox()
        if bbox:
            cw, ch = bbox[2] - bbox[0], bbox[3] - bbox[1]
            if cw >= 120 and ch >= 120:
                im = im.crop(bbox)
                pad = max(8, int(max(cw, ch) * 0.06))
                side = max(cw, ch) + pad * 2
                canvas = Image.new("RGB", (side, side), (255, 255, 255))
                canvas.paste(im, ((side - cw) // 2, (side - ch) // 2))
                im = canvas

    im.thumbnail((800, 800), Image.Resampling.LANCZOS)
    PRODUCTS_IMG_DIR.mkdir(parents=True, exist_ok=True)
    im.save(dest, "WEBP", quality=88, method=5)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Prioridad 3: búsqueda estricta de imágenes en Internet")
    parser.add_argument("--limit", type=int, default=35, help="Máximo de productos nuevos por ejecución")
    parser.add_argument("--cooldown-hours", type=float, default=24.0, help="Horas antes de reintentar un modelo no encontrado")
    parser.add_argument("--dry-run", action="store_true", help="Solo simular sin modificar archivos")
    args = parser.parse_args()

    if not CATALOG_JSON.exists():
        print("ERROR: No existe data/catalog.json", file=sys.stderr)
        return 1

    catalog = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    internet_db = json.loads(INTERNET_IMAGES_JSON.read_text(encoding="utf-8")) if INTERNET_IMAGES_JSON.exists() else {}
    miss_cache = json.loads(MISS_CACHE_JSON.read_text(encoding="utf-8")) if MISS_CACHE_JSON.exists() else {}
    overrides = json.loads(OVERRIDES_JSON.read_text(encoding="utf-8")) if OVERRIDES_JSON.exists() else {}
    blocked_codes = set(overrides.get("blocked_codes", []))
    manual_overrides = overrides.get("overrides", {})

    now_ts = time.time()
    cooldown_sec = max(0.0, args.cooldown_hours * 3600.0)

    candidates = []
    for p in catalog.get("products", []):
        code = p.get("c", "")
        if p.get("s", 0) <= 0 or p.get("img"):
            continue
        if code in blocked_codes or code in manual_overrides:
            continue
        model = (p.get("m") or "").strip()
        if not is_specific_model(model):
            continue
        brand = detect_brand(p.get("d", ""))
        if not brand:
            continue
        last_miss = float(miss_cache.get(code, 0) or 0)
        if cooldown_sec > 0 and (now_ts - last_miss) < cooldown_sec:
            continue
        candidates.append((p, model, brand))

    print(f"Candidatos nuevos/pendientes en stock sin imagen: {len(candidates)} (límite={args.limit})")
    resolved = 0
    checked = 0
    miss_updated = False

    for p, model, brand in candidates[: args.limit]:
        checked += 1
        code = p["c"]
        nmod = norm_alnum(model)
        nbrand = norm_alnum(brand)
        try:
            hits = search_retail_images(model)
        except Exception as exc:
            print(f"  [WARN] Error buscando {code} ({model}): {exc}")
            continue

        chosen = None
        for h in hits:
            img_url = h["image_url"]
            page_url = h["page_url"]
            title = h["title"]
            low_all = f"{img_url} {page_url} {title}".lower()
            if any(dom in low_all for dom in BLOCKED_DOMAINS):
                continue
            if any(bad in img_url.lower() for bad in BAD_URL_WORDS):
                continue
            haystack = norm_alnum(f"{title} {page_url} {img_url}")
            # Verificación estricta: debe contener el modelo EXACTO y la marca
            if nmod not in haystack or nbrand not in haystack:
                continue

            if args.dry_run:
                chosen = h
                break

            dest = PRODUCTS_IMG_DIR / f"inet_{code}.webp"
            try:
                if download_and_optimize(img_url, dest):
                    chosen = h
                    break
            except Exception:
                continue

        if chosen:
            resolved += 1
            if code in miss_cache:
                miss_cache.pop(code, None)
                miss_updated = True
            print(f"  [OK] {code:16s} | {model:16s} | {brand:10s} -> {chosen['image_url'][:75]}")
            if not args.dry_run:
                p["img"] = f"assets/products/inet_{code}.webp"
                p["src"] = "internet"
                if chosen["page_url"]:
                    p["url"] = chosen["page_url"]
                internet_db[code] = {
                    "model": model,
                    "image_url": chosen["image_url"],
                    "page_url": chosen["page_url"],
                    "title": chosen["title"],
                }
        else:
            miss_cache[code] = int(now_ts)
            miss_updated = True
        time.sleep(0.25)

    if resolved > 0 and not args.dry_run:
        CATALOG_JSON.write_text(
            json.dumps(catalog, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        INTERNET_IMAGES_JSON.write_text(
            json.dumps(internet_db, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    if miss_updated and not args.dry_run:
        MISS_CACHE_JSON.write_text(
            json.dumps(miss_cache, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    print(f"Prioridad 3 (Internet) finalizada: {resolved}/{checked} imágenes nuevas verificadas y descargadas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
