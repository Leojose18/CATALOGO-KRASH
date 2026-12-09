#!/usr/bin/env python3
"""
Sincronizador prioritario de imágenes desde https://www.krash-depot.com/ (Prioridad 1).

Orden oficial de prioridad de imágenes del Catálogo Digital Krash Depot:
  0. Overrides verificados manualmente (data/image_overrides.json)
  1. krash-depot.com (este módulo)
  2. Carpetas de Google Drive (CATALOGO FICHAS e IMAGENES CATALOGO)
  3. https://www.amazon.com/ (scripts/fetch_amazon_images.py + data/amazon_images.json)
  4. Internet general (data/internet_images.json)

Consulta el sitemap oficial de krash-depot.com, valida cada coincidencia con el
guardián (audit_images.validate_web_match), extrae og:image frontal (y galería) y
actualiza data/catalog.json sin borrar fotos existentes si una página web aún no
tiene imagen publicada.
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from audit_images import (
    AMAZON_IMAGES_JSON,
    CATALOG_JSON,
    INTERNET_IMAGES_JSON,
    audit_catalog,
    build_model_index,
    is_placeholder_product,
    load_image_overrides,
    recompute_stats,
    validate_web_match,
)
from sync_catalog import (
    fetch_krash_sitemap,
    norm,
    scrape_krash_product_images,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = REPO_ROOT / ".cache"


def build_sitemap_lookup(urls: list[str]) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    site_by_last: dict[str, str] = {}
    site_by_seg: dict[str, str] = {}
    site_by_joined: dict[str, str] = {}
    for u in urls:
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
    return site_by_last, site_by_seg, site_by_joined


def match_krash_url(
    codigo: str,
    modelo: str,
    site_by_last: dict[str, str],
    site_by_seg: dict[str, str],
    site_by_joined: dict[str, str],
) -> str | None:
    ncode = norm(codigo)
    nmod = norm(modelo)
    url = site_by_last.get(ncode) or (site_by_last.get(nmod) if nmod else None)
    if not url and ncode in site_by_seg:
        url = site_by_seg[ncode]
    if not url and nmod and len(nmod) >= 5:
        url = site_by_seg.get(nmod) or site_by_joined.get(nmod)
    return url


def main() -> int:
    parser = argparse.ArgumentParser(description="Sincroniza imágenes prioritarias desde krash-depot.com (Prioridad 1)")
    parser.add_argument("--workers", type=int, default=12, help="Hilos paralelos para consultar páginas")
    parser.add_argument("--use-cache", action="store_true", help="Reutiliza caché local del sitemap y páginas")
    parser.add_argument("--refresh-existing", action="store_true", help="Reconsulta incluso productos que ya tienen foto de krash-depot.com")
    parser.add_argument("--dry-run", action="store_true", help="Muestra candidatos sin modificar data/catalog.json")
    args = parser.parse_args()

    if not CATALOG_JSON.exists():
        print(f"[ERROR] No existe {CATALOG_JSON}", file=sys.stderr)
        return 1

    data = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    products = data.get("products", [])
    overrides = load_image_overrides()
    verified_overrides = overrides.get("verified_overrides", {})
    blocked_codes = overrides.get("blocked_codes", {})
    all_codes = {norm(p.get("c", "")) for p in products if p.get("c")}
    model_to_codes = build_model_index(products)

    try:
        sitemap_urls = fetch_krash_sitemap(use_cache=args.use_cache)
    except Exception as exc:
        print(f"[WARN] No se pudo consultar sitemap de krash-depot.com: {exc}", file=sys.stderr)
        return 0

    site_by_last, site_by_seg, site_by_joined = build_sitemap_lookup(sitemap_urls)

    candidates: list[tuple[dict, str]] = []
    rejected = 0

    for p in products:
        code = p.get("c", "")
        desc = p.get("d", "")
        modelo = p.get("m", "")
        if code in verified_overrides or code in blocked_codes or is_placeholder_product(desc):
            continue

        web_url = match_krash_url(code, modelo, site_by_last, site_by_seg, site_by_joined)
        if not web_url:
            continue

        ok, _ = validate_web_match(
            code, desc, modelo, web_url, all_codes, overrides, model_to_codes=model_to_codes
        )
        if not ok:
            rejected += 1
            continue

        # Si ya tiene foto válida de krash-depot.com con la misma URL, no hace falta reconsultar
        if (
            not args.refresh_existing
            and p.get("src") == "web"
            and p.get("img")
            and p.get("url") == web_url
        ):
            continue

        candidates.append((p, web_url))

    print(
        f"Candidatos krash-depot.com nuevos/promovibles: {len(candidates)} "
        f"(rechazados por guardián: {rejected})",
        flush=True,
    )
    if not candidates:
        print("Todas las imágenes de krash-depot.com ya están sincronizadas. Sin cambios.", flush=True)
        return 0

    if args.dry_run:
        for p, u in candidates[:25]:
            print(f"  [DRY-RUN] {p['c']} ({p.get('src', 'none')}) | {p['d'][:45]} -> {u}")
        return 0

    web_cache_file = CACHE_DIR / "krash_web_images.json"
    web_img_cache: dict[str, list[str]] = {}
    if args.use_cache and web_cache_file.exists():
        web_img_cache = json.loads(web_cache_file.read_text(encoding="utf-8"))

    unique_urls = sorted({u for _, u in candidates if u not in web_img_cache})
    if unique_urls:
        print(f"Consultando {len(unique_urls)} páginas en krash-depot.com...", flush=True)
        done = 0
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(scrape_krash_product_images, u): u for u in unique_urls}
            for fut in as_completed(futs):
                u = futs[fut]
                web_img_cache[u] = fut.result()
                done += 1
                if done % 50 == 0 or done == len(unique_urls):
                    print(f"  krash-depot.com consultadas: {done}/{len(unique_urls)}", flush=True)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        web_cache_file.write_text(json.dumps(web_img_cache, indent=2), encoding="utf-8")

    updated = 0
    promoted_from: dict[str, int] = {}
    for p, web_url in candidates:
        imgs = web_img_cache.get(web_url) or []
        if not imgs:
            # Si la página en krash-depot.com no devolvió foto utilizable, conservar imagen actual
            continue
        prev_src = p.get("src", "none") if p.get("img") else "none"
        new_gal = imgs[1:5]
        changed = (
            p.get("img") != imgs[0]
            or p.get("src") != "web"
            or p.get("url") != web_url
            or p.get("gal", []) != new_gal
        )
        if not changed:
            continue
        p["img"] = imgs[0]
        p["src"] = "web"
        p["url"] = web_url
        if new_gal:
            p["gal"] = new_gal
        else:
            p.pop("gal", None)
        updated += 1
        promoted_from[prev_src] = promoted_from.get(prev_src, 0) + 1

    if updated == 0:
        print("Ninguna página nueva de krash-depot.com devolvió cambios de imagen.")
        return 0

    inet_catalog = (
        json.loads(INTERNET_IMAGES_JSON.read_text(encoding="utf-8"))
        if INTERNET_IMAGES_JSON.exists()
        else {}
    )
    amazon_catalog = (
        json.loads(AMAZON_IMAGES_JSON.read_text(encoding="utf-8"))
        if AMAZON_IMAGES_JSON.exists()
        else {}
    )
    issues = audit_catalog(
        products,
        inet_catalog=inet_catalog,
        overrides=overrides,
        check_files=True,
        amazon_catalog=amazon_catalog,
    )
    if issues:
        print(f"[GUARDIAN] Limpiando {len(issues)} conflictos detectados tras sincronizar krash-depot.com...")
        bad_codes = {it["code"] for it in issues}
        for p in products:
            if p["c"] in bad_codes and p["c"] not in verified_overrides:
                for k in ("img", "src", "gal", "url"):
                    p.pop(k, None)

    products.sort(key=lambda x: (0 if x["s"] > 0 else 1, 0 if x.get("img") else 1, x["d"]))
    data["meta"]["stats"] = recompute_stats(products)
    data["meta"]["generatedAt"] = datetime.now(timezone.utc).isoformat()
    CATALOG_JSON.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"Sincronización krash-depot.com completada: {updated} artículos actualizados ({promoted_from}).")
    print("Estadísticas:", json.dumps(data["meta"]["stats"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
