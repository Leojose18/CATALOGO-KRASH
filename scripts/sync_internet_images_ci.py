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

from audit_images import (
    detect_color_conflict,
    detect_price_in_image,
    extract_brands,
    is_placeholder_product,
    is_price_or_promo_flyer_name,
)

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
    "HOTWAV", "MICCELL", "1HORA", "EXCELINE", "SPECTRUM", "GARLUX",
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


def detect_brand(desc: str, model: str = "") -> str:
    up = (desc or "").upper()
    for b in KNOWN_BRANDS:
        if re.search(rf"\b{re.escape(b)}\b", up):
            return b
    m_up = (model or "").upper().strip()
    if re.fullmatch(r"GAR\d{2,4}[A-Z]?", m_up):
        return "1HORA"
    if re.fullmatch(r"VQ[A-Z]?\d{2,4}[A-Z]?", m_up):
        return "MICCELL"
    if m_up.startswith("OST") and len(m_up) >= 7:
        return "OSTER"
    return ""


# Prioridad 3A: páginas oficiales de la marca (consultadas SIEMPRE primero)
OFFICIAL_BRAND_STORES: dict[str, list[tuple[str, str]]] = {
    "OSTER": [("vtex", "https://www.osterlatinamerica.com")],
    "HOTWAV": [("shopify", "https://www.hotwav.com")],
    "HISENSE": [
        ("wp", "https://www.hisensecac.com"),
        ("wp", "https://hisense.com.co"),
    ],
    "SAMSUNG": [("samsung", "https://searchapi.samsung.com")],
    "FRIGILUX": [("shopify", "https://frigilux.com")],
    "CONDOR": [("wp", "https://condor.com.ve")],
    "XTECH": [("wp", "https://www.xtechamericas.com")],
    "WAHL": [("shopify", "https://wahlusa.com")],
    "1HORA": [("wp", "https://tienda1hora.com.mx")],
    "MICCELL": [("wp", "https://miccellusa.com")],
    "ROYAL": [("wc_store", "https://nourzl.com/wp")],
}

# Prioridad 3B: otras páginas verificadas (solo si no se encontró en la página oficial de la marca)
SHOPIFY_STORES = (
    "https://www.multimax.net",
    "https://rodelag.com",
    "https://selectopa.com",
    "https://superaudio.net",
    "https://titan.com.pa",
    "https://elpuntazotiendas.com",
)

VTEX_STORES = (
    "https://www.damascovzla.com",
)

WC_STORES = (
    "https://nourzl.com/wp",
)


def _query_vtex(base: str, q: str, tier: str, timeout: int) -> list[dict]:
    out: list[dict] = []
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
                            out.append({"image_url": img_url, "page_url": link, "title": title, "tier": tier})
    except Exception:
        pass
    return out


def _query_shopify(base: str, q: str, tier: str, timeout: int) -> list[dict]:
    out: list[dict] = []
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
                out.append({"image_url": img_url, "page_url": page_url, "title": title, "tier": tier})
    except Exception:
        pass
    return out


def _query_wp(base: str, q: str, tier: str, timeout: int) -> list[dict]:
    out: list[dict] = []
    url = f"{base}/wp-json/wp/v2/product?search={q}&_embed=1&per_page=4"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        if isinstance(data, list):
            for item in data[:4]:
                title = html.unescape((item.get("title") or {}).get("rendered") or "")
                link = item.get("link") or ""
                media = ((item.get("_embedded") or {}).get("wp:featuredmedia") or [{}])[0]
                img_url = media.get("source_url") or ""
                if img_url.startswith("http"):
                    out.append({"image_url": img_url, "page_url": link, "title": title, "tier": tier})
    except Exception:
        pass
    return out


def _query_wc_store(base: str, q: str, tier: str, timeout: int) -> list[dict]:
    out: list[dict] = []
    url = f"{base}/wp-json/wc/store/v1/products?search={q}&per_page=4"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        if isinstance(data, list):
            for item in data[:4]:
                name = html.unescape(item.get("name") or "").strip()
                sku = (item.get("sku") or "").strip()
                title = f"{name} {sku}".strip() if sku and sku.lower() not in name.lower() else name
                link = item.get("permalink") or ""
                imgs = item.get("images") or []
                img_url = (imgs[0].get("src") or "") if imgs else ""
                if img_url.startswith("http"):
                    out.append({"image_url": img_url, "page_url": link, "title": title, "tier": tier})
    except Exception:
        pass
    return out


def _query_samsung(q: str, tier: str, timeout: int) -> list[dict]:
    out: list[dict] = []
    url = (
        "https://searchapi.samsung.com/v6/front/b2c/product/finder/global"
        f"?type=01000000&siteCode=latin&start=0&num=4&searchvalue={q}"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        for prod in ((data.get("response") or {}).get("resultData") or {}).get("productList") or []:
            for m in (prod.get("modelList") or [])[:2]:
                title = f"{m.get('displayName', '')} {m.get('modelCode', '')}".strip()
                img_url = m.get("thumbUrl") or ""
                if img_url.startswith("//"):
                    img_url = "https:" + img_url
                pdp = m.get("pdpUrl") or ""
                page_url = f"https://www.samsung.com{pdp}" if pdp.startswith("/") else pdp
                if img_url.startswith("http"):
                    out.append({"image_url": img_url, "page_url": page_url, "title": title, "tier": tier})
    except Exception:
        pass
    return out


def _clean_query_model(model: str, brand: str) -> str:
    m = (model or "").strip()
    b = (brand or "").upper()
    if b == "OSTER" and m.upper().startswith("OST") and len(m) >= 7:
        return m[3:]
    return m


def search_retail_images(model: str, brand: str = "", timeout: int = 10) -> list[dict]:
    """
    Prioridad 3:
      3A) Busca PRIMERO en las páginas oficiales de la marca (`brand`).
      3B) Luego en otras páginas de retail verificadas (VTEX/Shopify/WooCommerce).
    """
    q_model = _clean_query_model(model, brand)
    q = urllib.parse.quote_plus(q_model)
    results: list[dict] = []
    queried_wc: set[str] = set()

    # 3A) Páginas oficiales de la marca
    for kind, base in OFFICIAL_BRAND_STORES.get((brand or "").upper(), []):
        if kind == "vtex":
            results.extend(_query_vtex(base, q, "official", timeout))
        elif kind == "shopify":
            results.extend(_query_shopify(base, q, "official", timeout))
        elif kind == "wp":
            results.extend(_query_wp(base, q, "official", timeout))
        elif kind == "wc_store":
            queried_wc.add(base)
            results.extend(_query_wc_store(base, q, "official", timeout))
        elif kind == "samsung":
            results.extend(_query_samsung(q, "official", timeout))

    # 3B) Otras páginas verificadas
    for base in VTEX_STORES:
        results.extend(_query_vtex(base, q, "retail", timeout))
    for base in SHOPIFY_STORES:
        results.extend(_query_shopify(base, q, "retail", timeout))
    for base in WC_STORES:
        if base not in queried_wc:
            results.extend(_query_wc_store(base, q, "retail", timeout))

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
    # Regla estricta: NUNCA guardar fotos con precios o flyers promocionales
    if detect_price_in_image(dest, force_ocr=True):
        dest.unlink(missing_ok=True)
        return False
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
    manual_overrides = overrides.get("verified_overrides", {}) or overrides.get("overrides", {})

    now_ts = time.time()
    cooldown_sec = max(0.0, args.cooldown_hours * 3600.0)

    candidates = []
    for p in catalog.get("products", []):
        code = p.get("c", "")
        desc = p.get("d", "")
        if p.get("s", 0) <= 0 or p.get("img"):
            continue
        if code in blocked_codes or code in manual_overrides or is_placeholder_product(desc):
            continue
        model = (p.get("m") or "").strip()
        if not is_specific_model(model):
            continue
        brand = detect_brand(desc, model)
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
        desc = p.get("d", "")
        p_brands = extract_brands(desc)
        nmod = norm_alnum(_clean_query_model(model, brand))
        nbrand = norm_alnum(brand)
        try:
            hits = search_retail_images(model, brand)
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
            if any(bad in img_url.lower() for bad in BAD_URL_WORDS) or is_price_or_promo_flyer_name(img_url):
                continue
            haystack = norm_alnum(f"{title} {page_url} {img_url}")
            # Verificación estricta: debe contener el modelo EXACTO y la marca
            if nmod not in haystack or nbrand not in haystack:
                continue
            # Verificación de marca y color compatible con audit_images.py
            t_brands = extract_brands(f"{title} {page_url}")
            if p_brands and t_brands and not (p_brands & t_brands):
                continue
            if detect_color_conflict(desc, title):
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
            tier_tag = "3A-OFICIAL" if chosen.get("tier") == "official" else "3B-WEB"
            print(f"  [OK {tier_tag}] {code:16s} | {model:16s} | {brand:10s} -> {chosen['image_url'][:75]}")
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
