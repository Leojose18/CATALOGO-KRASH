#!/usr/bin/env python3
"""
Sincronizador del Catálogo Digital Krash Depot.

Orden oficial de prioridad de imágenes:
  0. Overrides verificados manualmente (data/image_overrides.json)
  1. https://www.krash-depot.com/ (sitemap oficial y fichas del producto)
  2. Carpetas de Google Drive (CATALOGO FICHAS e IMAGENES CATALOGO, optimizadas a WebP)
  3. https://www.amazon.com/ (data/amazon_images.json)
  4. Internet general (data/internet_images.json — última opción)

Flujo:
  1. Descarga PRECIOS_ACTUALIZADOS_KRASH.csv desde Google Drive.
  2. Busca primero imágenes válidas en krash-depot.com.
  3. Para artículos sin imagen en krash-depot.com, busca en Drive y optimiza a WebP.
  4. Para artículos aún sin imagen, busca en Amazon.com y como última opción en Internet.
  5. Audita con scripts/audit_images.py y genera data/catalog.json listo para la web.
"""

import argparse
import csv
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

from audit_images import (
    audit_catalog,
    load_image_overrides,
    recompute_stats,
    validate_amazon_match,
    validate_drive_match,
    validate_web_match,
)
from categorizer import classify_product, classify_subcategory

Image.MAX_IMAGE_PIXELS = None

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
PRODUCTS_IMG_DIR = REPO_ROOT / "assets" / "products"
CACHE_DIR = REPO_ROOT / ".cache"

CSV_FILE_ID = "1nxitwE3crrP7XPcf4qvWBzlCPawWOunb"
DRIVE_IMAGES_FOLDER_ID = "1LeZ4u9NxIk5S_D5TlALZ3NUVqTuZZ4La"
DRIVE_IMAGES_FOLDERS = [
    ("CATALOGO FICHAS", "1LeZ4u9NxIk5S_D5TlALZ3NUVqTuZZ4La"),
    ("IMAGENES CATALOGO", "1-hbGzlGZu6WQ5Q6oNLKIrjBTSwocF-DG"),
]
KRASH_SITEMAP_URL = "https://www.krash-depot.com/sitemap.xml"


def norm(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (text or "").upper())


def gdrive_ls(folder_id: str) -> list:
    out = subprocess.check_output(
        ["gdrive", "readonly", "ls", folder_id, "--json"],
        text=True,
    )
    return json.loads(out)


def gdrive_download(file_id: str, dest: Path) -> None:
    subprocess.check_call(
        ["gdrive", "readonly", "download", file_id, "--out", str(dest)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def walk_drive_images(folder_id: str, path: str = "") -> list:
    items = gdrive_ls(folder_id)
    files = []
    subfolders = []
    for it in items:
        mime = it.get("mimeType", "")
        if mime == "application/vnd.google-apps.folder":
            subfolders.append((it["id"], f"{path}/{it['name']}" if path else it["name"]))
        elif mime.startswith("image/"):
            files.append({
                "id": it["id"],
                "name": it["name"],
                "mimeType": mime,
                "path": path,
                "modifiedTime": it.get("modifiedTime", ""),
            })
    if subfolders:
        with ThreadPoolExecutor(max_workers=8) as ex:
            for sub_files in ex.map(lambda sf: walk_drive_images(sf[0], sf[1]), subfolders):
                files.extend(sub_files)
    return files


def fetch_drive_image_index(use_cache: bool = False) -> list:
    cache_file = CACHE_DIR / "drive_images.json"
    if use_cache and cache_file.exists():
        print(f"Usando índice de Drive en caché ({cache_file})...")
        return json.loads(cache_file.read_text(encoding="utf-8"))

    all_images = []
    for label, root_id in DRIVE_IMAGES_FOLDERS:
        print(f"Indexando carpeta de imágenes en Google Drive: {label} ({root_id})...")
        root_items = gdrive_ls(root_id)
        folders = [
            x for x in root_items
            if x.get("mimeType") == "application/vnd.google-apps.folder"
            and "claude outputs" not in x.get("name", "").lower()
        ]
        # Ordenar de más reciente a más antigua para priorizar las fichas más nuevas
        folders.sort(key=lambda x: x.get("modifiedTime", ""), reverse=True)

        for folder in folders:
            imgs = walk_drive_images(folder["id"], f"{label}/{folder['name']}")
            print(f"  - {label}/{folder['name']}: {len(imgs)} imágenes")
            all_images.extend(imgs)

        # También revisar si hay imágenes sueltas en la raíz de la carpeta
        for it in root_items:
            if it.get("mimeType", "").startswith("image/"):
                all_images.append({
                    "id": it["id"],
                    "name": it["name"],
                    "mimeType": it["mimeType"],
                    "path": label,
                    "modifiedTime": it.get("modifiedTime", ""),
                })

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(all_images, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Total de imágenes indexadas en Drive (todas las carpetas): {len(all_images)}")
    return all_images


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


def build_drive_lookup(drive_images: list) -> dict:
    # Priorizar siempre imágenes de frente y evitar vistas laterales o traseras
    ordered_images = sorted(
        drive_images,
        key=lambda img: front_image_priority(img.get("name", "")),
    )
    lookup = {}
    for img in ordered_images:
        if is_non_front_image(img.get("name", "")):
            continue
        stem = os.path.splitext(img["name"])[0].strip()
        # Quitar sufijos tipo "(1)", "(2)", "foto" al final del nombre para obtener el modelo exacto
        clean_stem = re.sub(r"\s*(?:\(\d+\)|foto)$", "", stem, flags=re.I).strip()
        for candidate in (stem, clean_stem):
            n = norm(candidate)
            if n and n not in lookup:
                lookup[n] = img
        # Manejar nombres con dos modelos separados por " - " como "HMT 83BAR - 83SUB.jpg"
        if " - " in clean_stem:
            first_part = norm(clean_stem.split(" - ", 1)[0])
            if len(first_part) >= 5 and any(ch.isalpha() for ch in first_part) and any(ch.isdigit() for ch in first_part):
                if first_part not in lookup:
                    lookup[first_part] = img
        # Manejar nombres compuestos con guion bajo como "PA 10DCS514_515.jpg"
        if "_" in clean_stem:
            parts = clean_stem.split("_")
            if len(parts) == 2 and 1 <= len(parts[1]) <= 4 and len(parts[0]) > len(parts[1]):
                n2 = norm(parts[0][:-len(parts[1])] + parts[1])
                if n2 and n2 not in lookup:
                    lookup[n2] = img
            for part in parts:
                np = norm(part)
                if len(np) >= 5 and any(ch.isalpha() for ch in np) and any(ch.isdigit() for ch in np) and np not in lookup:
                    lookup[np] = img
        # Manejar nombres con múltiples modelos separados por espacio como "W-1270  W-1070 W-8070 W-7070.jpg"
        # Exigir letras Y dígitos para evitar tokens puramente numéricos como "2510" de "VC 2510.jpg"
        space_tokens = re.split(r"[\s,;]+", clean_stem)
        if len(space_tokens) >= 2:
            for tok in space_tokens:
                nt = norm(tok)
                if len(nt) >= 4 and any(ch.isalpha() for ch in nt) and any(ch.isdigit() for ch in nt) and nt not in lookup:
                    lookup[nt] = img
    return lookup


def fetch_krash_sitemap(use_cache: bool = False) -> list:
    cache_file = CACHE_DIR / "krash_sitemap_urls.json"
    if use_cache and cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    print("Consultando sitemap de https://www.krash-depot.com/ ...")
    req = urllib.request.Request(
        KRASH_SITEMAP_URL,
        headers={"User-Agent": "Mozilla/5.0 (compatible; KrashCatalogSync/1.0)"},
    )
    xml = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", errors="replace")
    urls = re.findall(r"<loc>(https://www\.krash-depot\.com/products/[^<]+)</loc>", xml)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(urls, indent=2), encoding="utf-8")
    print(f"URLs de productos en krash-depot.com: {len(urls)}")
    return urls


GENERIC_WEB_BANNER_RE = re.compile(r"(?:somos-krash-depot|envio-gratis|logo)", re.I)


def _expand_og_image_candidates(raw_content: str) -> list[str]:
    parts = []
    for chunk in (raw_content or "").split("|"):
        u = re.sub(r"^(?:%20|\s)+|(?:%20|\s)+$", "", chunk.strip())
        if u.startswith("http") and not GENERIC_WEB_BANNER_RE.search(u) and not is_non_front_image(u):
            parts.append(u)
    return parts


def scrape_krash_product_images(url: str) -> list:
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="replace")
        # Extraer og:image en orden, separando URLs concatenadas con '|' y excluyendo banners genéricos o vistas laterales/traseras
        imgs = []
        seen = set()
        for m in re.finditer(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', html, re.I):
            for u in _expand_og_image_candidates(m.group(1)):
                if u not in seen:
                    seen.add(u)
                    imgs.append(u)
        if not imgs:
            for m in re.finditer(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', html, re.I):
                for u in _expand_og_image_candidates(m.group(1)):
                    if u not in seen:
                        seen.add(u)
                        imgs.append(u)
        imgs.sort(key=front_image_priority)
        return imgs
    except Exception:
        return []


def download_and_optimize_drive_image(img_meta: dict) -> tuple[str, str | None]:
    file_id = img_meta["id"]
    out_path = PRODUCTS_IMG_DIR / f"{file_id}.webp"
    rel_path = f"assets/products/{file_id}.webp"
    if out_path.exists() and out_path.stat().st_size > 500:
        return file_id, rel_path

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".img", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        gdrive_download(file_id, tmp_path)
        with Image.open(tmp_path) as im:
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                if im.mode == "P":
                    im = im.convert("RGBA")
                bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
                im = bg
            elif im.mode != "RGB":
                im = im.convert("RGB")
            im.thumbnail((640, 640), Image.Resampling.LANCZOS)
            im.save(out_path, format="WEBP", quality=82, method=4)
        return file_id, rel_path
    except Exception as exc:
        print(f"  [WARN] Error descargando {img_meta.get('name')} ({file_id}): {exc}", file=sys.stderr)
        return file_id, None
    finally:
        if tmp_path and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def download_and_optimize_internet_image(codigo: str, image_url: str) -> tuple[str, str | None]:
    safe_code = re.sub(r"[^A-Za-z0-9_-]", "_", codigo)
    out_path = PRODUCTS_IMG_DIR / f"inet_{safe_code}.webp"
    rel_path = f"assets/products/inet_{safe_code}.webp"
    if out_path.exists() and out_path.stat().st_size > 800:
        return codigo, rel_path

    try:
        req = urllib.request.Request(
            image_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
            },
        )
        raw = urllib.request.urlopen(req, timeout=15).read()
        with Image.open(io.BytesIO(raw)) as im:
            w, h = im.size
            if w < 280 or h < 280:
                return codigo, None
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                if im.mode == "P":
                    im = im.convert("RGBA")
                bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
                im = bg
            elif im.mode != "RGB":
                im = im.convert("RGB")
            im.thumbnail((1000, 1000), Image.Resampling.LANCZOS)
            im.save(out_path, format="WEBP", quality=92, method=5)
        return codigo, rel_path
    except Exception:
        return codigo, None


def detect_csv_delimiter(first_line: str) -> str:
    candidates = (";", ",", "\t")
    best = max(candidates, key=lambda d: first_line.count(d))
    if first_line.count(best) == 0:
        raise RuntimeError(f"No se detectó separador CSV válido en cabecera: {first_line[:120]!r}")
    return best


def load_csv_products(use_cache: bool = False) -> list:
    csv_path = CACHE_DIR / "PRECIOS_ACTUALIZADOS_KRASH.csv"
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if not (use_cache and csv_path.exists()):
        print("Descargando PRECIOS_ACTUALIZADOS_KRASH.csv desde Google Drive...")
        gdrive_download(CSV_FILE_ID, csv_path)

    raw = csv_path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")

    first_line = text.splitlines()[0] if text else ""
    delim = detect_csv_delimiter(first_line)
    reader = csv.DictReader(io.StringIO(text), delimiter=delim)
    if reader.fieldnames:
        reader.fieldnames = [(f or "").strip().upper() for f in reader.fieldnames]
    return list(reader)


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


def main():
    parser = argparse.ArgumentParser(description="Sincroniza el catálogo digital Krash Depot")
    parser.add_argument("--use-cache", action="store_true", help="Reutiliza índices en caché si existen")
    parser.add_argument("--workers", type=int, default=12, help="Hilos paralelos para descargas")
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PRODUCTS_IMG_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    rows = load_csv_products(use_cache=args.use_cache)
    print(f"Artículos cargados del CSV: {len(rows)}")

    drive_images = fetch_drive_image_index(use_cache=args.use_cache)
    drive_lookup = build_drive_lookup(drive_images)

    sitemap_urls = fetch_krash_sitemap(use_cache=args.use_cache)
    site_by_last = {}
    site_by_seg = {}
    site_by_joined = {}
    for u in sitemap_urls:
        slug = u.rsplit("/", 1)[-1]
        segs = [norm(s) for s in slug.split("-") if s]
        if not segs:
            continue
        last_seg = segs[-1]
        if len(last_seg) >= 4 and last_seg not in site_by_last:
            site_by_last[last_seg] = u
        for s in segs:
            if len(s) >= 5 and s not in site_by_seg:
                site_by_seg[s] = u
        for i in range(len(segs)):
            joined = ""
            for j in range(i, min(len(segs), i + 4)):
                joined += segs[j]
                if len(joined) >= 5 and joined not in site_by_joined:
                    site_by_joined[joined] = u

    # Paso 1: Emparejar cada artículo priorizando:
    #   0. Overrides -> 1. krash-depot.com -> 2. Google Drive -> 3. Amazon.com -> 4. Internet
    overrides = load_image_overrides()
    verified_overrides = overrides.get("verified_overrides", {})
    blocked_codes = overrides.get("blocked_codes", {})
    all_codes = {norm(r.get("CODIGO") or "") for r in rows if (r.get("CODIGO") or "").strip()}
    from audit_images import build_model_index
    model_to_codes = build_model_index(rows)
    drive_by_id = {d["id"]: d for d in drive_images}

    matched_web_urls = set()
    rejected_matches = 0
    preliminary = []

    for r in rows:
        codigo = (r.get("CODIGO") or "").strip()
        desc = re.sub(r"\s+", " ", (r.get("DESCRIPCION") or "").strip())
        modelo = (r.get("MODELO") or "").strip()
        precio = parse_float(r.get("PRECIO", "0"))
        stock = parse_float(r.get("STOCK", "0"))
        if not codigo and not desc:
            continue

        category = classify_product(codigo, desc)
        nmod = norm(modelo)
        ncode = norm(codigo)
        is_placeholder = "STOCK POR RECIBIR" in desc.upper()
        override_entry = verified_overrides.get(codigo)
        is_blocked = codigo in blocked_codes and not override_entry

        # 1. Prioridad 1: krash-depot.com
        web_url = None
        if not is_placeholder and not is_blocked and not override_entry:
            web_url = site_by_last.get(ncode) or (site_by_last.get(nmod) if nmod else None)
            if not web_url and ncode in site_by_seg:
                web_url = site_by_seg[ncode]
            if not web_url and nmod and len(nmod) >= 5:
                web_url = site_by_seg.get(nmod) or site_by_joined.get(nmod)
            if web_url:
                ok, _ = validate_web_match(
                    codigo, desc, modelo, web_url, all_codes, overrides, model_to_codes=model_to_codes
                )
                if ok:
                    matched_web_urls.add(web_url)
                else:
                    web_url = None
                    rejected_matches += 1

        # 2. Prioridad 2: Google Drive (también se calcula como respaldo por si la página web no tiene og:image)
        drive_hit = None
        if not is_placeholder and not is_blocked and not override_entry:
            if nmod:
                drive_hit = drive_lookup.get(nmod)
                if not drive_hit and nmod.startswith("KIT") and len(nmod) > 7:
                    drive_hit = drive_lookup.get(nmod[3:])
            if not drive_hit and ncode:
                drive_hit = drive_lookup.get(ncode)
            if drive_hit:
                ok, _ = validate_drive_match(codigo, desc, modelo, category, drive_hit, overrides)
                if not ok:
                    drive_hit = None
                    rejected_matches += 1

        preliminary.append({
            "codigo": codigo,
            "desc": desc,
            "modelo": modelo,
            "precio": precio,
            "stock": stock,
            "category": category,
            "sub": classify_subcategory(category, codigo, desc),
            "web_url": web_url,
            "drive_hit": drive_hit,
            "override": override_entry,
            "is_blocked": is_blocked,
        })
    if rejected_matches:
        print(f"Coincidencias rechazadas por guardián de imágenes: {rejected_matches}")

    # Paso 2 (Prioridad 1): Extraer imágenes públicas de krash-depot.com (con caché local)
    web_cache_file = CACHE_DIR / "krash_web_images.json"
    web_img_cache = {}
    if web_cache_file.exists():
        web_img_cache = json.loads(web_cache_file.read_text(encoding="utf-8"))

    urls_to_fetch = [u for u in sorted(matched_web_urls) if u not in web_img_cache]
    if urls_to_fetch:
        print(f"Consultando {len(urls_to_fetch)} páginas de productos en krash-depot.com (Prioridad 1)...")
        done = 0
        with ThreadPoolExecutor(max_workers=16) as ex:
            future_map = {ex.submit(scrape_krash_product_images, u): u for u in urls_to_fetch}
            for fut in as_completed(future_map):
                u = future_map[fut]
                web_img_cache[u] = fut.result()
                done += 1
                if done % 100 == 0 or done == len(urls_to_fetch):
                    print(f"  krash-depot.com consultadas: {done}/{len(urls_to_fetch)}")
        web_cache_file.write_text(json.dumps(web_img_cache, indent=2), encoding="utf-8")
    else:
        print("Imágenes de krash-depot.com ya están en caché.")

    # Paso 3 (Prioridad 2): Descargar y optimizar a WebP solo las imágenes de Drive necesarias
    matched_drive_files = {}  # file_id -> img_meta
    for item in preliminary:
        has_web = bool(item["web_url"] and web_img_cache.get(item["web_url"]))
        if not item["override"] and not item["is_blocked"] and not has_web and item["drive_hit"]:
            matched_drive_files[item["drive_hit"]["id"]] = item["drive_hit"]

    print(f"Coincidencias en krash-depot.com (URLs únicas): {len(matched_web_urls)}")
    print(f"Coincidencias en Google Drive necesarias (archivos únicos): {len(matched_drive_files)}")

    print(f"Descargando y optimizando {len(matched_drive_files)} imágenes de Google Drive (Prioridad 2)...")
    drive_local_paths = {}
    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = [ex.submit(download_and_optimize_drive_image, meta) for meta in matched_drive_files.values()]
        for fut in as_completed(futures):
            fid, rel = fut.result()
            if rel:
                drive_local_paths[fid] = rel
            done += 1
            if done % 100 == 0 or done == len(matched_drive_files):
                print(f"  Drive imágenes procesadas: {done}/{len(matched_drive_files)}")

    # Paso 4 (Prioridad 3): Cargar imágenes verificadas de Amazon.com (data/amazon_images.json)
    amazon_file = DATA_DIR / "amazon_images.json"
    amazon_catalog = {}
    if amazon_file.exists():
        amazon_catalog = json.loads(amazon_file.read_text(encoding="utf-8"))

    from fetch_amazon_images import download_and_optimize_amazon_image

    amazon_local_paths = {}
    amazon_to_download = {}
    for item in preliminary:
        has_web = bool(item["web_url"] and web_img_cache.get(item["web_url"]))
        has_drive = bool(item["drive_hit"] and drive_local_paths.get(item["drive_hit"]["id"]))
        if not item["override"] and not item["is_blocked"] and not has_web and not has_drive:
            amz_entry = amazon_catalog.get(item["codigo"])
            if amz_entry and amz_entry.get("image_url"):
                ok, _ = validate_amazon_match(
                    item["codigo"],
                    item["desc"],
                    item["modelo"],
                    amz_entry.get("title", ""),
                    amz_entry.get("page_url", ""),
                    amz_entry.get("image_url", ""),
                    overrides,
                )
                if ok:
                    amazon_to_download[item["codigo"]] = amz_entry

    if amazon_to_download:
        print(f"Descargando y optimizando {len(amazon_to_download)} imágenes verificadas de Amazon.com (Prioridad 3)...")
        with ThreadPoolExecutor(max_workers=12) as ex:
            futs = {
                ex.submit(download_and_optimize_amazon_image, code, meta["image_url"]): code
                for code, meta in amazon_to_download.items()
            }
            for fut in as_completed(futs):
                code = futs[fut]
                rel = fut.result()
                if rel:
                    amazon_local_paths[code] = rel

    # Paso 5 (Prioridad 4 — última opción): Cargar imágenes verificadas de Internet (data/internet_images.json)
    inet_file = DATA_DIR / "internet_images.json"
    inet_catalog = {}
    if inet_file.exists():
        inet_catalog = json.loads(inet_file.read_text(encoding="utf-8"))

    inet_to_download = {}
    for item in preliminary:
        has_web = bool(item["web_url"] and web_img_cache.get(item["web_url"]))
        has_drive = bool(item["drive_hit"] and drive_local_paths.get(item["drive_hit"]["id"]))
        if (
            not item["override"]
            and not item["is_blocked"]
            and not has_web
            and not has_drive
            and item["codigo"] not in amazon_local_paths
        ):
            entry = inet_catalog.get(item["codigo"])
            if entry and entry.get("image_url"):
                inet_to_download[item["codigo"]] = entry

    inet_local_paths = {}
    if inet_to_download:
        print(f"Descargando y optimizando {len(inet_to_download)} imágenes verificadas de Internet (Prioridad 4)...")
        done = 0
        with ThreadPoolExecutor(max_workers=16) as ex:
            futures = [
                ex.submit(download_and_optimize_internet_image, code, meta["image_url"])
                for code, meta in inet_to_download.items()
            ]
            for fut in as_completed(futures):
                code, rel = fut.result()
                if rel:
                    inet_local_paths[code] = rel
                done += 1
                if done % 50 == 0 or done == len(inet_to_download):
                    print(f"  Internet imágenes procesadas: {done}/{len(inet_to_download)}")
        print(f"  Internet imágenes descargadas con éxito: {len(inet_local_paths)}/{len(inet_to_download)}")

    # Cargar promociones activas desde data/promociones.json
    promo_map = {}
    promo_file = DATA_DIR / "promociones.json"
    if promo_file.exists():
        promo_data = json.loads(promo_file.read_text(encoding="utf-8"))
        for m_key, m_price in (promo_data.get("items") or {}).items():
            nk = norm(m_key)
            if nk:
                promo_map[nk] = round(float(m_price), 2)

    # Paso 6: Construir data/catalog.json compacto
    # Orden estricto: Override -> 1. krash-depot.com -> 2. Google Drive -> 3. Amazon.com -> 4. Internet
    products = []
    cat_counts = {}

    for item in preliminary:
        img = ""
        gallery = []
        src = "none"
        web_link = ""

        web_imgs = web_img_cache.get(item["web_url"], []) if item["web_url"] else []
        drive_rel = drive_local_paths.get(item["drive_hit"]["id"]) if item["drive_hit"] else None

        if item["override"]:
            img = item["override"].get("img", "")
            src = item["override"].get("src", "internet") if img else "none"
            web_link = item["override"].get("url", "")
        elif web_imgs:
            img = web_imgs[0]
            gallery = web_imgs[1:5]
            src = "web"
            web_link = item["web_url"]
        elif drive_rel:
            img = drive_rel
            src = "drive"
        elif item["codigo"] in amazon_local_paths:
            img = amazon_local_paths[item["codigo"]]
            src = "amazon"
            web_link = amazon_to_download[item["codigo"]].get("page_url", "")
        elif item["codigo"] in inet_local_paths:
            img = inet_local_paths[item["codigo"]]
            src = "internet"
            web_link = inet_to_download[item["codigo"]].get("page_url", "")

        cat_counts[item["category"]] = cat_counts.get(item["category"], 0) + 1

        entry = {
            "c": item["codigo"],
            "d": item["desc"],
            "m": item["modelo"],
            "p": item["precio"],
            "s": item["stock"],
            "cat": item["category"],
            "sub": item["sub"],
        }
        nmod = norm(item["modelo"])
        if nmod and nmod in promo_map:
            entry["promo"] = promo_map[nmod]
        if img:
            entry["img"] = img
            entry["src"] = src
        if gallery:
            entry["gal"] = gallery
        if web_link:
            entry["url"] = web_link
        products.append(entry)

    # Paso 5: Auditoría automática pre-publicación (limpia cualquier conflicto residual)
    audit_issues = audit_catalog(
        products,
        inet_catalog=inet_catalog,
        drive_by_id=drive_by_id,
        overrides=overrides,
        check_files=True,
        amazon_catalog=amazon_catalog,
    )
    if audit_issues:
        print(f"[GUARDIAN] Limpiando {len(audit_issues)} conflictos detectados antes de publicar...")
        bad_codes = {it["code"] for it in audit_issues}
        for p in products:
            if p["c"] in bad_codes and p["c"] not in verified_overrides:
                for k in ("img", "src", "gal", "url"):
                    p.pop(k, None)

    # Ordenar por defecto: con stock y foto primero, luego por descripción
    products.sort(key=lambda x: (0 if x["s"] > 0 else 1, 0 if x.get("img") else 1, x["d"]))
    stats = recompute_stats(products)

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

    out_json = DATA_DIR / "catalog.json"
    out_json.write_text(json.dumps(catalog, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    size_mb = out_json.stat().st_size / (1024 * 1024)
    print("\n=== RESUMEN FINAL ===")
    print(json.dumps(stats, indent=2))
    print(f"Archivo generado: {out_json} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
