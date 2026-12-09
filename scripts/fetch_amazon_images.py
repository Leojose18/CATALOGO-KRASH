#!/usr/bin/env python3
"""
Buscador oficial de imágenes de productos en https://www.amazon.com/ para el Catálogo Digital Krash Depot (Prioridad 3).

Orden oficial de prioridad del catálogo:
  0. Overrides verificados manualmente (data/image_overrides.json)
  1. krash-depot.com (tienda oficial)
  2. Google Drive (CATALOGO FICHAS e IMAGENES CATALOGO)
  3. Amazon.com (este módulo + caché data/amazon_images.json)
  4. Internet general (data/internet_images.json — última opción)

Nota técnica:
  Amazon.com bloquea scraping HTML directo desde servidores en la nube (HTTP 503 / anti-bot).
  Por eso este módulo utiliza únicamente APIs oficiales autorizadas (en orden de prioridad):
    A) Amazon Product Advertising API 5.0 (PA-API 5.0):
       - AMAZON_ACCESS_KEY
       - AMAZON_SECRET_KEY
       - AMAZON_PARTNER_TAG
    B) Google Custom Search JSON API restringida a siteSearch=amazon.com:
       - GOOGLE_CSE_CX (ID del buscador programable)
       - GOOGLE_CSE_API_KEY (o reutiliza GDRIVE_API_KEY si Custom Search API está activada)

Cada coincidencia candidata pasa por audit_images.validate_amazon_match() (marca, color,
modelo y resolución HD >= 280x280) antes de guardarse en assets/products/amz_<CODIGO>.webp
y registrarse en data/amazon_images.json.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

from audit_images import (
    AMAZON_IMAGES_JSON,
    CATALOG_JSON,
    INTERNET_IMAGES_JSON,
    audit_catalog,
    is_placeholder_product,
    load_image_overrides,
    recompute_stats,
    validate_amazon_match,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
PRODUCTS_IMG_DIR = REPO_ROOT / "assets" / "products"


def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _sign_paapi5(
    access_key: str,
    secret_key: str,
    payload: str,
    host: str = "webservices.amazon.com",
    region: str = "us-east-1",
    target: str = "com.amazon.paapi5.v1.ProductAdvertisingAPIv1.SearchItems",
    uri: str = "/paapi5/searchitems",
) -> dict[str, str]:
    now = datetime.now(timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")
    service = "ProductAdvertisingAPI"

    headers = {
        "content-encoding": "amz-1.0",
        "content-type": "application/json; charset=utf-8",
        "host": host,
        "x-amz-date": amz_date,
        "x-amz-target": target,
    }
    signed_headers = ";".join(sorted(headers.keys()))
    canonical_headers = "".join(f"{k}:{headers[k]}\n" for k in sorted(headers.keys()))
    payload_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    canonical_request = "\n".join([
        "POST",
        uri,
        "",
        canonical_headers,
        signed_headers,
        payload_hash,
    ])

    credential_scope = f"{date_stamp}/{region}/{service}/aws4_request"
    string_to_sign = "\n".join([
        "AWS4-HMAC-SHA256",
        amz_date,
        credential_scope,
        hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
    ])

    k_date = _hmac_sha256(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _hmac_sha256(k_date, region)
    k_service = _hmac_sha256(k_region, service)
    k_signing = _hmac_sha256(k_service, "aws4_request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    authorization = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    return {
        "Content-Encoding": "amz-1.0",
        "Content-Type": "application/json; charset=utf-8",
        "Host": host,
        "X-Amz-Date": amz_date,
        "X-Amz-Target": target,
        "Authorization": authorization,
        "User-Agent": "KrashCatalogAmazonSync/1.0",
    }


def build_search_query(desc: str, modelo: str) -> str:
    clean_desc = re.sub(r"[^\w\s./-]", " ", (desc or "")).strip()
    clean_desc = re.sub(r"\s+", " ", clean_desc)
    words = clean_desc.split()[:8]
    base = " ".join(words)
    clean_mod = (modelo or "").strip()
    if clean_mod and not re.fullmatch(r"\d{8,14}", re.sub(r"[^0-9]", "", clean_mod)):
        if clean_mod.upper() not in base.upper():
            return f"{clean_mod} {base}".strip()
    return base


class AmazonImageSearcher:
    """Buscador de imágenes en amazon.com usando APIs oficiales (PA-API 5.0 o Google CSE)."""

    def __init__(self) -> None:
        self.mode: str = ""
        self.access_key = (os.environ.get("AMAZON_ACCESS_KEY") or "").strip()
        self.secret_key = (os.environ.get("AMAZON_SECRET_KEY") or "").strip()
        self.partner_tag = (os.environ.get("AMAZON_PARTNER_TAG") or "").strip()
        self.cse_cx = (os.environ.get("GOOGLE_CSE_CX") or "").strip()
        self.cse_key = (
            (os.environ.get("GOOGLE_CSE_API_KEY") or "").strip()
            or (os.environ.get("GDRIVE_API_KEY") or "").strip()
        )

        if self.access_key and self.secret_key and self.partner_tag:
            self.mode = "paapi5"
        elif self.cse_cx and self.cse_key:
            self.mode = "google_cse_amazon"

    @property
    def is_configured(self) -> bool:
        return bool(self.mode)

    def search(self, desc: str, modelo: str) -> list[dict]:
        query = build_search_query(desc, modelo)
        if not query:
            return []
        if self.mode == "paapi5":
            return self._search_paapi5(query)
        if self.mode == "google_cse_amazon":
            return self._search_google_cse(query)
        return []

    def _search_paapi5(self, query: str) -> list[dict]:
        body = json.dumps({
            "Keywords": query,
            "SearchIndex": "All",
            "ItemCount": 5,
            "PartnerTag": self.partner_tag,
            "PartnerType": "Associates",
            "Marketplace": "www.amazon.com",
            "Resources": [
                "Images.Primary.Large",
                "ItemInfo.Title",
            ],
        })
        headers = _sign_paapi5(self.access_key, self.secret_key, body)
        req = urllib.request.Request(
            "https://webservices.amazon.com/paapi5/searchitems",
            data=body.encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            print(f"  [WARN] PA-API 5.0 error para {query!r}: {exc}", file=sys.stderr)
            return []

        results = []
        for item in (data.get("SearchResult") or {}).get("Items") or []:
            asin = item.get("ASIN", "")
            title = ((item.get("ItemInfo") or {}).get("Title") or {}).get("DisplayValue", "")
            img_url = (((item.get("Images") or {}).get("Primary") or {}).get("Large") or {}).get("URL", "")
            page_url = item.get("DetailPageURL") or (f"https://www.amazon.com/dp/{asin}" if asin else "")
            if img_url and title:
                results.append({
                    "asin": asin,
                    "title": title,
                    "image_url": img_url,
                    "page_url": page_url,
                })
        return results

    def _search_google_cse(self, query: str) -> list[dict]:
        params = urllib.parse.urlencode({
            "key": self.cse_key,
            "cx": self.cse_cx,
            "q": query,
            "siteSearch": "amazon.com",
            "siteSearchFilter": "i",
            "num": 5,
        })
        url = f"https://www.googleapis.com/customsearch/v1?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "KrashCatalogAmazonSync/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            print(f"  [WARN] Google CSE (amazon.com) error para {query!r}: {exc}", file=sys.stderr)
            return []

        results = []
        for item in data.get("items") or []:
            page_url = item.get("link", "")
            if "amazon.com" not in page_url.lower():
                continue
            title = item.get("title", "")
            pagemap = item.get("pagemap") or {}
            img_url = ""
            for key in ("cse_image", "metatags"):
                arr = pagemap.get(key) or []
                if not arr:
                    continue
                if key == "cse_image" and arr[0].get("src"):
                    img_url = arr[0]["src"]
                    break
                if key == "metatags" and arr[0].get("og:image"):
                    img_url = arr[0]["og:image"]
                    break
            if img_url and title:
                asin_match = re.search(r"/(?:dp|gp/product)/([A-Z0-9]{10})", page_url, re.I)
                results.append({
                    "asin": asin_match.group(1).upper() if asin_match else "",
                    "title": title,
                    "image_url": img_url,
                    "page_url": page_url,
                })
        return results


def download_and_optimize_amazon_image(codigo: str, image_url: str) -> str | None:
    safe_code = re.sub(r"[^A-Za-z0-9_-]", "_", codigo)
    out_path = PRODUCTS_IMG_DIR / f"amz_{safe_code}.webp"
    rel_path = f"assets/products/amz_{safe_code}.webp"
    if out_path.exists() and out_path.stat().st_size > 800:
        return rel_path

    if Image is None:
        print("  [WARN] Pillow no está instalado; no se puede optimizar la imagen de Amazon.", file=sys.stderr)
        return None

    try:
        req = urllib.request.Request(
            image_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
            },
        )
        raw = urllib.request.urlopen(req, timeout=20).read()
        with Image.open(io.BytesIO(raw)) as im:
            w, h = im.size
            if w < 280 or h < 280:
                return None
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                if im.mode == "P":
                    im = im.convert("RGBA")
                bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
                im = bg
            elif im.mode != "RGB":
                im = im.convert("RGB")
            im.thumbnail((1000, 1000), Image.Resampling.LANCZOS)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            im.save(out_path, format="WEBP", quality=92, method=5)
        return rel_path
    except Exception:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Busca imágenes verificadas en Amazon.com (Prioridad 3: después de krash-depot.com y Drive, antes de Internet)")
    parser.add_argument("--limit", type=int, default=40, help="Máximo de productos a consultar por ejecución")
    parser.add_argument("--include-internet", action="store_true", help="También buscar en Amazon para productos que solo tienen foto de Internet (última opción)")
    parser.add_argument("--skip-if-unconfigured", action="store_true", help="Salir con código 0 si aún no hay API key de Amazon/CSE configurada")
    args = parser.parse_args()

    if not CATALOG_JSON.exists():
        print(f"[ERROR] No existe {CATALOG_JSON}", file=sys.stderr)
        return 1

    searcher = AmazonImageSearcher()
    if not searcher.is_configured:
        msg = (
            "[INFO] Búsqueda automática en Amazon.com omitida: aún no hay credenciales API configuradas.\n"
            "Configura en GitHub Secrets una de estas opciones oficiales:\n"
            "  A) Amazon PA-API 5.0: AMAZON_ACCESS_KEY + AMAZON_SECRET_KEY + AMAZON_PARTNER_TAG\n"
            "  B) Google Custom Search (amazon.com): GOOGLE_CSE_CX (+ GOOGLE_CSE_API_KEY o GDRIVE_API_KEY)"
        )
        if args.skip_if_unconfigured:
            print(msg)
            return 0
        print(msg, file=sys.stderr)
        return 1

    print(f"Búsqueda en Amazon.com activa mediante: {searcher.mode}")
    data = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    products = data.get("products", [])
    overrides = load_image_overrides()
    verified_overrides = overrides.get("verified_overrides", {})
    blocked_codes = overrides.get("blocked_codes", {})

    amazon_catalog = (
        json.loads(AMAZON_IMAGES_JSON.read_text(encoding="utf-8"))
        if AMAZON_IMAGES_JSON.exists()
        else {}
    )
    inet_catalog = (
        json.loads(INTERNET_IMAGES_JSON.read_text(encoding="utf-8"))
        if INTERNET_IMAGES_JSON.exists()
        else {}
    )

    # Priorizar productos con stock sin foto de krash-depot.com (1), Google Drive (2) ni Amazon (3)
    targets = []
    for p in products:
        code = p.get("c", "")
        if p.get("s", 0) <= 0:
            continue
        if code in verified_overrides or code in blocked_codes or is_placeholder_product(p.get("d", "")):
            continue
        src = p.get("src", "none") if p.get("img") else "none"
        if src in ("web", "drive", "amazon"):
            continue
        if not args.include_internet and src == "internet":
            continue
        targets.append(p)

    print(f"Artículos en stock candidatos para Amazon.com: {len(targets)} (límite por corrida: {args.limit})")
    found_count = 0
    queried = 0

    for p in targets[: args.limit]:
        code = p["c"]
        desc = p["d"]
        modelo = p.get("m", "")

        # Reutilizar caché existente en data/amazon_images.json si ya fue verificado
        cached = amazon_catalog.get(code)
        if cached and cached.get("image_url"):
            ok, _ = validate_amazon_match(
                code, desc, modelo,
                cached.get("title", ""), cached.get("page_url", ""), cached.get("image_url", ""),
                overrides,
            )
            if ok:
                rel = download_and_optimize_amazon_image(code, cached["image_url"])
                if rel:
                    p["img"] = rel
                    p["src"] = "amazon"
                    if cached.get("page_url"):
                        p["url"] = cached["page_url"]
                    p.pop("gal", None)
                    found_count += 1
                    continue

        queried += 1
        candidates = searcher.search(desc, modelo)
        for cand in candidates:
            ok, _ = validate_amazon_match(
                code, desc, modelo,
                cand.get("title", ""), cand.get("page_url", ""), cand.get("image_url", ""),
                overrides,
            )
            if not ok:
                continue
            rel = download_and_optimize_amazon_image(code, cand["image_url"])
            if rel:
                amazon_catalog[code] = {
                    "model": modelo,
                    "asin": cand.get("asin", ""),
                    "image_url": cand["image_url"],
                    "page_url": cand.get("page_url", ""),
                    "title": cand.get("title", ""),
                }
                p["img"] = rel
                p["src"] = "amazon"
                if cand.get("page_url"):
                    p["url"] = cand["page_url"]
                p.pop("gal", None)
                found_count += 1
                break

        # Respetar límite de tasa de PA-API 5.0 (1 req/seg)
        if searcher.mode == "paapi5":
            time.sleep(1.05)

    print(f"Consultados en Amazon.com: {queried} | Imágenes verificadas encontradas: {found_count}")
    if found_count == 0:
        return 0

    # Auditoría estricta pre-publicación
    issues = audit_catalog(
        products,
        inet_catalog=inet_catalog,
        overrides=overrides,
        check_files=True,
        amazon_catalog=amazon_catalog,
    )
    if issues:
        print(f"[GUARDIAN] Limpiando {len(issues)} conflictos detectados tras búsqueda Amazon...")
        bad_codes = {it["code"] for it in issues}
        for p in products:
            if p["c"] in bad_codes and p["c"] not in verified_overrides:
                for k in ("img", "src", "gal", "url"):
                    p.pop(k, None)
                amazon_catalog.pop(p["c"], None)

    products.sort(key=lambda x: (0 if x["s"] > 0 else 1, 0 if x.get("img") else 1, x["d"]))
    data["meta"]["stats"] = recompute_stats(products)
    data["meta"]["generatedAt"] = datetime.now(timezone.utc).isoformat()

    AMAZON_IMAGES_JSON.write_text(json.dumps(amazon_catalog, indent=2, ensure_ascii=False), encoding="utf-8")
    CATALOG_JSON.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Catálogo actualizado con imágenes de Amazon.com:", json.dumps(data["meta"]["stats"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
