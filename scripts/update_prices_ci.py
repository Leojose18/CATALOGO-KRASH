#!/usr/bin/env python3
"""
Actualizador rápido de precios y stock para GitHub Actions (cada 5 minutos).

- Descarga PRECIOS_ACTUALIZADOS_KRASH.csv directamente desde el enlace público de Google Drive.
- Conserva todas las imágenes ya resueltas según la prioridad oficial:
    0. Overrides verificados (data/image_overrides.json)
    1. krash-depot.com (se consulta PRIMERO para artículos nuevos sin foto)
    2. Carpetas de Google Drive (sincronizadas diariamente por daily-sync-drive-images.yml)
    3. https://www.amazon.com/ (data/amazon_images.json + API oficial)
    4. Internet general (data/internet_images.json — última opción)
- Solo sobrescribe data/catalog.json si hubo cambios reales en artículos, precios, stock o imágenes.
"""

import csv
import io
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from audit_images import (
    audit_catalog,
    load_image_overrides,
    recompute_stats,
    validate_web_match,
)
from categorizer import classify_product, classify_subcategory

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
CATALOG_JSON = DATA_DIR / "catalog.json"

CSV_FILE_ID = "1nxitwE3crrP7XPcf4qvWBzlCPawWOunb"
CSV_PUBLIC_URL = f"https://drive.google.com/uc?export=download&id={CSV_FILE_ID}"
DRIVE_IMAGES_FOLDER_ID = "1LeZ4u9NxIk5S_D5TlALZ3NUVqTuZZ4La"
KRASH_SITEMAP_URL = "https://www.krash-depot.com/sitemap.xml"


def norm(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (text or "").upper())


def parse_float(val: str) -> float:
    s = (val or "0").strip().replace("$", "").replace(" ", "")
    if not s:
        return 0.0
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return round(float(s), 2)
    except ValueError:
        return 0.0


def detect_csv_delimiter(first_line: str) -> str:
    candidates = (";", ",", "\t")
    best = max(candidates, key=lambda d: first_line.count(d))
    if first_line.count(best) == 0:
        raise RuntimeError(f"No se detectó separador CSV válido en cabecera: {first_line[:120]!r}")
    return best


def download_csv() -> list[dict]:
    req = urllib.request.Request(
        CSV_PUBLIC_URL,
        headers={"User-Agent": "Mozilla/5.0 (compatible; KrashCatalogAutoSync/1.0)"},
    )
    raw = urllib.request.urlopen(req, timeout=30).read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")

    first_line = text.splitlines()[0] if text else ""
    if "CODIGO" not in first_line.upper():
        raise RuntimeError(f"Respuesta inesperada al descargar CSV (primera línea: {first_line[:120]!r})")

    delim = detect_csv_delimiter(first_line)
    reader = csv.DictReader(io.StringIO(text), delimiter=delim)
    if reader.fieldnames:
        reader.fieldnames = [(f or "").strip().upper() for f in reader.fieldnames]
    return list(reader)


def fetch_krash_sitemap_index() -> tuple[dict, list]:
    try:
        req = urllib.request.Request(
            KRASH_SITEMAP_URL,
            headers={"User-Agent": "Mozilla/5.0 (compatible; KrashCatalogAutoSync/1.0)"},
        )
        xml = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="replace")
        urls = re.findall(r"<loc>(https://www\.krash-depot\.com/products/[^<]+)</loc>", xml)
        by_last = {}
        slugs = []
        for u in urls:
            slug = u.rsplit("/", 1)[-1]
            nslug = norm(slug)
            last_seg = norm(slug.rsplit("-", 1)[-1])
            slugs.append((u, nslug))
            if len(last_seg) >= 4 and last_seg not in by_last:
                by_last[last_seg] = u
        return by_last, slugs
    except Exception as exc:
        print(f"[WARN] No se pudo consultar sitemap de krash-depot.com: {exc}", file=sys.stderr)
        return {}, []


NON_FRONT_IMAGE_RE = re.compile(
    r"(?:^|[^a-z0-9])(back|rear|side|lateral|trasera|trasero|atras|profile|perfil|espalda|ports|puertos|dimensions|dimensiones)(?:$|[^a-z0-9])",
    re.I,
)
FRONT_IMAGE_RE = re.compile(
    r"(?:^|[^a-z0-9])(front|frente|frontal|principal|main|hero)(?:$|[^a-z0-9])",
    re.I,
)


def is_non_front_image(text: str) -> bool:
    return bool(NON_FRONT_IMAGE_RE.search(text or ""))


def front_image_priority(text: str) -> int:
    s = text or ""
    if is_non_front_image(s):
        return 2
    if FRONT_IMAGE_RE.search(s):
        return 0
    return 1


GENERIC_WEB_BANNER_RE = re.compile(r"(?:somos-krash-depot|envio-gratis|logo)", re.I)


def scrape_og_images(url: str) -> list[str]:
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        html = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", errors="replace")
        imgs = []
        seen = set()
        for m in re.finditer(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', html, re.I):
            for chunk in m.group(1).split("|"):
                u = re.sub(r"^(?:%20|\s)+|(?:%20|\s)+$", "", chunk.strip())
                if u.startswith("http") and u not in seen and not GENERIC_WEB_BANNER_RE.search(u) and not is_non_front_image(u):
                    seen.add(u)
                    imgs.append(u)
        imgs.sort(key=front_image_priority)
        return imgs
    except Exception:
        return []


def main() -> int:
    prev_data = {}
    prev_products = []
    if CATALOG_JSON.exists():
        prev_data = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
        prev_products = prev_data.get("products", [])

    # Preservar imágenes ya resueltas por código (y respaldo por modelo solo para códigos realmente nuevos)
    overrides = load_image_overrides()
    verified_overrides = overrides.get("verified_overrides", {})
    blocked_codes = overrides.get("blocked_codes", {})

    prev_codes = {p["c"] for p in prev_products}
    img_by_code = {}
    img_by_model = {}
    for p in prev_products:
        if p.get("img"):
            meta = {k: p[k] for k in ("img", "src", "gal", "url") if k in p}
            img_by_code[p["c"]] = meta
            nm = norm(p.get("m", ""))
            # No reutilizar por modelo si es un código de barras genérico o muy corto
            if nm and len(nm) >= 5 and not re.fullmatch(r"\d{8,14}", nm) and nm not in img_by_model:
                img_by_model[nm] = meta

    rows = download_csv()
    print(f"CSV descargado: {len(rows)} filas.")
    all_codes = {norm(r.get("CODIGO") or "") for r in rows if (r.get("CODIGO") or "").strip()}

    # Identificar artículos nuevos o sin imagen previa para consultar krash-depot.com
    parsed = []
    for r in rows:
        codigo = (r.get("CODIGO") or "").strip()
        desc = re.sub(r"\s+", " ", (r.get("DESCRIPCION") or "").strip())
        modelo = (r.get("MODELO") or "").strip()
        precio = parse_float(r.get("PRECIO", "0"))
        stock = parse_float(r.get("STOCK", "0"))
        if not codigo and not desc:
            continue

        nmod = norm(modelo)
        is_placeholder = "STOCK POR RECIBIR" in desc.upper()
        override_entry = verified_overrides.get(codigo)
        is_blocked = codigo in blocked_codes and not override_entry

        if override_entry:
            existing_img = {k: override_entry[k] for k in ("img", "src", "url") if override_entry.get(k)}
        elif is_placeholder or is_blocked:
            existing_img = None
        elif codigo in prev_codes:
            existing_img = img_by_code.get(codigo)
        else:
            existing_img = img_by_code.get(codigo) or (img_by_model.get(nmod) if nmod else None)

        cat = classify_product(codigo, desc)
        parsed.append({
            "c": codigo,
            "d": desc,
            "m": modelo,
            "p": precio,
            "s": stock,
            "cat": cat,
            "sub": classify_subcategory(cat, codigo, desc),
            "nmod": nmod,
            "img_meta": existing_img,
            "is_blocked": is_blocked or is_placeholder,
        })

    # Prioridad 1: consultar krash-depot.com PRIMERO para artículos nuevos o sin imagen
    unresolved_items = [
        item
        for item in parsed
        if not item["img_meta"] and not item["is_blocked"]
    ]
    web_resolved = {}
    if unresolved_items:
        by_last, slugs = fetch_krash_sitemap_index()
        by_seg = {}
        by_joined = {}
        for cand_u, _nslug in slugs:
            raw_slug = cand_u.rsplit("/", 1)[-1]
            segs = [norm(s) for s in raw_slug.split("-") if s]
            for s in segs:
                if len(s) >= 5 and s not in by_seg:
                    by_seg[s] = cand_u
            for i in range(len(segs)):
                joined = ""
                for j in range(i, min(len(segs), i + 4)):
                    joined += segs[j]
                    if len(joined) >= 5 and joined not in by_joined:
                        by_joined[joined] = cand_u

        from audit_images import build_model_index
        model_to_codes = build_model_index(parsed)
        matched_by_code = {}
        for item in unresolved_items:
            ncode = norm(item["c"])
            nmod = item["nmod"]
            u = by_last.get(ncode) or (by_last.get(nmod) if nmod else None)
            if not u and ncode in by_seg:
                u = by_seg[ncode]
            if not u and nmod and len(nmod) >= 5:
                u = by_seg.get(nmod) or by_joined.get(nmod)
            if u:
                ok, _ = validate_web_match(
                    item["c"], item["d"], item["m"], u, all_codes, overrides, model_to_codes=model_to_codes
                )
                if ok:
                    matched_by_code[item["c"]] = u

        if matched_by_code:
            print(f"Consultando {len(matched_by_code)} productos nuevos en krash-depot.com (Prioridad 1)...")
            unique_urls = sorted(set(matched_by_code.values()))
            url_imgs = {}
            with ThreadPoolExecutor(max_workers=10) as ex:
                futs = {ex.submit(scrape_og_images, u): u for u in unique_urls}
                for fut in as_completed(futs):
                    u = futs[fut]
                    imgs = fut.result()
                    if imgs:
                        url_imgs[u] = imgs
            for code, u in matched_by_code.items():
                if u in url_imgs:
                    imgs = url_imgs[u]
                    entry = {"img": imgs[0], "src": "web", "url": u}
                    if len(imgs) > 1:
                        entry["gal"] = imgs[1:5]
                    web_resolved[code] = entry

    # Prioridad 3 (después de krash-depot.com y Drive diario): revisar caché y API oficial de Amazon.com
    amazon_file = DATA_DIR / "amazon_images.json"
    amazon_catalog = json.loads(amazon_file.read_text(encoding="utf-8")) if amazon_file.exists() else {}
    amazon_updated = False
    amazon_resolved = {}

    from fetch_amazon_images import AmazonImageSearcher, download_and_optimize_amazon_image
    from audit_images import validate_amazon_match

    amz_searcher = AmazonImageSearcher()
    amz_queries = 0
    for item in parsed:
        code = item["c"]
        if item["img_meta"] or code in web_resolved or item["is_blocked"] or item["s"] <= 0:
            continue
        cached = amazon_catalog.get(code)
        if cached and cached.get("image_url"):
            ok, _ = validate_amazon_match(
                code, item["d"], item["m"],
                cached.get("title", ""), cached.get("page_url", ""), cached.get("image_url", ""),
                overrides,
            )
            if ok:
                rel = download_and_optimize_amazon_image(code, cached["image_url"])
                if rel:
                    entry = {"img": rel, "src": "amazon"}
                    if cached.get("page_url"):
                        entry["url"] = cached["page_url"]
                    amazon_resolved[code] = entry
                    continue

        if amz_searcher.is_configured and amz_queries < 15:
            amz_queries += 1
            for cand in amz_searcher.search(item["d"], item["m"]):
                ok, _ = validate_amazon_match(
                    code, item["d"], item["m"],
                    cand.get("title", ""), cand.get("page_url", ""), cand.get("image_url", ""),
                    overrides,
                )
                if not ok:
                    continue
                rel = download_and_optimize_amazon_image(code, cand["image_url"])
                if rel:
                    amazon_catalog[code] = {
                        "model": item["m"],
                        "asin": cand.get("asin", ""),
                        "image_url": cand["image_url"],
                        "page_url": cand.get("page_url", ""),
                        "title": cand.get("title", ""),
                    }
                    amazon_updated = True
                    entry = {"img": rel, "src": "amazon"}
                    if cand.get("page_url"):
                        entry["url"] = cand["page_url"]
                    amazon_resolved[code] = entry
                    break

    if amazon_updated:
        amazon_file.write_text(json.dumps(amazon_catalog, indent=2, ensure_ascii=False), encoding="utf-8")

    # Cargar promociones activas desde data/promociones.json
    promo_map = {}
    promo_file = DATA_DIR / "promociones.json"
    if promo_file.exists():
        promo_data = json.loads(promo_file.read_text(encoding="utf-8"))
        for m_key, m_price in (promo_data.get("items") or {}).items():
            nk = norm(m_key)
            if nk:
                promo_map[nk] = round(float(m_price), 2)

    inet_file = DATA_DIR / "internet_images.json"
    inet_catalog = json.loads(inet_file.read_text(encoding="utf-8")) if inet_file.exists() else {}

    products = []
    cat_counts = {}

    for item in parsed:
        code = item["c"]
        meta = item["img_meta"] or web_resolved.get(code) or amazon_resolved.get(code)
        # Prioridad 4 (última opción): imagen local verificada de Internet si ya existe en assets/products/
        if not meta and not item["is_blocked"] and code in inet_catalog:
            safe_code = re.sub(r"[^A-Za-z0-9_-]", "_", code)
            rel_inet = f"assets/products/inet_{safe_code}.webp"
            if (REPO_ROOT / rel_inet).exists():
                meta = {"img": rel_inet, "src": "internet"}
                if inet_catalog[code].get("page_url"):
                    meta["url"] = inet_catalog[code]["page_url"]

        entry = {
            "c": code,
            "d": item["d"],
            "m": item["m"],
            "p": item["p"],
            "s": item["s"],
            "cat": item["cat"],
            "sub": item["sub"],
        }
        if item["nmod"] and item["nmod"] in promo_map:
            entry["promo"] = promo_map[item["nmod"]]
        if meta and meta.get("img"):
            entry.update(meta)

        cat_counts[item["cat"]] = cat_counts.get(item["cat"], 0) + 1
        products.append(entry)

    # Auditoría automática pre-publicación (limpia cualquier conflicto detectado)
    audit_issues = audit_catalog(
        products,
        inet_catalog=inet_catalog,
        overrides=overrides,
        check_files=True,
        amazon_catalog=amazon_catalog,
    )
    if audit_issues:
        print(f"[GUARDIAN] Limpiando {len(audit_issues)} conflictos de imagen detectados antes de publicar...")
        bad_codes = {it["code"] for it in audit_issues}
        for p in products:
            if p["c"] in bad_codes and p["c"] not in verified_overrides:
                for k in ("img", "src", "gal", "url"):
                    p.pop(k, None)

    products.sort(key=lambda x: (0 if x["s"] > 0 else 1, 0 if x.get("img") else 1, x["d"]))
    stats = recompute_stats(products)

    # Verificar si hubo cambios reales respecto al catálogo actual
    if products == prev_products:
        print("Sin cambios en precios, stock ni artículos. No se requiere actualizar.")
        return 0

    catalog = {
        "meta": {
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "csvSource": f"https://drive.google.com/file/d/{CSV_FILE_ID}/view",
            "driveFolderSource": f"https://drive.google.com/drive/folders/{DRIVE_IMAGES_FOLDER_ID}",
            "webFallback": "https://www.krash-depot.com/",
            "stats": stats,
            "categories": sorted(cat_counts.keys()),
        },
        "products": products,
    }

    CATALOG_JSON.write_text(json.dumps(catalog, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Catálogo actualizado:", json.dumps(stats, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
