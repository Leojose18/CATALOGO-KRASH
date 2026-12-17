#!/usr/bin/env python3
"""
Sincronizador diario automático de imágenes desde Google Drive para GitHub Actions (Prioridad 2).

Orden oficial de prioridad de imágenes del Catálogo Digital Krash Depot:
  0. Overrides verificados manualmente (data/image_overrides.json)
  1. krash-depot.com (NO se sobrescribe nunca por Drive)
  2. Google Drive: CATALOGO FICHAS (1LeZ4u9NxIk5S_D5TlALZ3NUVqTuZZ4La) e IMAGENES CATALOGO (1-hbGzlGZu6WQ5Q6oNLKIrjBTSwocF-DG)
  3. Internet general (data/internet_images.json)

Soporta automáticamente múltiples modos de autenticación (en orden de prioridad):
  1. GDRIVE_SERVICE_ACCOUNT_JSON (Cuenta de servicio de Google Cloud — recomendado)
  2. GDRIVE_CLIENT_ID + GDRIVE_CLIENT_SECRET + GDRIVE_REFRESH_TOKEN (OAuth2 — ideal para carpetas compartidas por terceros)
  3. GDRIVE_API_KEY (API Key de Google Drive — para carpetas públicas con enlace)
  4. CLI local `gdrive` (para pruebas locales)

Aplica el guardián de integridad (scripts/audit_images.py) y respeta data/image_overrides.json
antes de descargar imágenes nuevas en assets/products/ y actualizar data/catalog.json.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

from audit_images import (
    audit_catalog,
    clean_catalog_issues,
    detect_price_in_image,
    is_placeholder_product,
    is_price_or_promo_flyer_name,
    load_image_overrides,
    recompute_stats,
    validate_drive_match,
)
from sync_catalog import (
    DRIVE_IMAGES_FOLDERS,
    build_drive_lookup,
    norm,
)

Image.MAX_IMAGE_PIXELS = None

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
PRODUCTS_IMG_DIR = REPO_ROOT / "assets" / "products"
CACHE_DIR = REPO_ROOT / ".cache"
CATALOG_JSON = DATA_DIR / "catalog.json"
INTERNET_IMAGES_JSON = DATA_DIR / "internet_images.json"
DRIVE_API_BASE = "https://www.googleapis.com/drive/v3"


class DriveClient:
    """Cliente liviano de Google Drive (API v3 con Service Account / OAuth / API Key o CLI local)."""

    def __init__(self) -> None:
        self.mode: str = ""
        self.access_token: str | None = None
        self.api_key: str | None = None
        self._init_auth()

    def _init_auth(self) -> None:
        sa_json = (os.environ.get("GDRIVE_SERVICE_ACCOUNT_JSON") or "").strip()
        if sa_json:
            try:
                from google.oauth2 import service_account
                from google.auth.transport.requests import Request
            except ImportError as exc:
                raise RuntimeError("Falta instalar 'google-auth' y 'requests' para usar GDRIVE_SERVICE_ACCOUNT_JSON.") from exc
            info = json.loads(sa_json)
            creds = service_account.Credentials.from_service_account_info(
                info,
                scopes=["https://www.googleapis.com/auth/drive.readonly"],
            )
            creds.refresh(Request())
            self.access_token = creds.token
            self.mode = "service_account"
            return

        cid = (os.environ.get("GDRIVE_CLIENT_ID") or "").strip()
        csec = (os.environ.get("GDRIVE_CLIENT_SECRET") or "").strip()
        rtok = (os.environ.get("GDRIVE_REFRESH_TOKEN") or "").strip()
        if cid and csec and rtok:
            body = urllib.parse.urlencode({
                "client_id": cid,
                "client_secret": csec,
                "refresh_token": rtok,
                "grant_type": "refresh_token",
            }).encode("utf-8")
            req = urllib.request.Request("https://oauth2.googleapis.com/token", data=body, method="POST")
            with urllib.request.urlopen(req, timeout=20) as resp:
                tok_data = json.loads(resp.read().decode("utf-8"))
            self.access_token = tok_data["access_token"]
            self.mode = "oauth_refresh_token"
            return

        api_key = (os.environ.get("GDRIVE_API_KEY") or "").strip()
        if api_key:
            self.api_key = api_key
            self.mode = "api_key"
            return

        if shutil.which("gdrive"):
            self.mode = "gdrive_cli"
            return

        raise RuntimeError(
            "No se encontraron credenciales de Google Drive.\n"
            "Configura en GitHub (Settings -> Secrets and variables -> Actions) alguna de estas opciones:\n"
            "  1) GDRIVE_SERVICE_ACCOUNT_JSON (recomendado: JSON de cuenta de servicio compartida en Drive)\n"
            "  2) GDRIVE_CLIENT_ID + GDRIVE_CLIENT_SECRET + GDRIVE_REFRESH_TOKEN (OAuth2)\n"
            "  3) GDRIVE_API_KEY (si ambas carpetas tienen acceso público de lectura)"
        )

    def _api_get_json(self, path: str, params: dict) -> dict:
        q = dict(params)
        if self.api_key:
            q["key"] = self.api_key
        url = f"{DRIVE_API_BASE}{path}?{urllib.parse.urlencode(q)}"
        headers = {"User-Agent": "KrashCatalogDailySync/1.0"}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def list_folder(self, folder_id: str) -> list[dict]:
        if self.mode == "gdrive_cli":
            out = subprocess.check_output(
                ["gdrive", "readonly", "ls", folder_id, "--json"],
                text=True,
            )
            return json.loads(out)

        items: list[dict] = []
        page_token: str | None = None
        while True:
            params = {
                "q": f"'{folder_id}' in parents and trashed = false",
                "fields": "nextPageToken,files(id,name,mimeType,modifiedTime)",
                "pageSize": 1000,
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true",
            }
            if page_token:
                params["pageToken"] = page_token
            data = self._api_get_json("/files", params)
            items.extend(data.get("files", []))
            page_token = data.get("nextPageToken")
            if not page_token:
                break
        return items

    def download_bytes(self, file_id: str) -> bytes:
        if self.mode == "gdrive_cli":
            tmp_path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".img", delete=False) as tmp:
                    tmp_path = Path(tmp.name)
                subprocess.check_call(
                    ["gdrive", "readonly", "download", file_id, "--out", str(tmp_path)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return tmp_path.read_bytes()
            finally:
                if tmp_path and tmp_path.exists():
                    try:
                        tmp_path.unlink()
                    except OSError:
                        pass

        params = {"alt": "media", "supportsAllDrives": "true"}
        if self.api_key:
            params["key"] = self.api_key
        url = f"{DRIVE_API_BASE}/files/{file_id}?{urllib.parse.urlencode(params)}"
        headers = {"User-Agent": "KrashCatalogDailySync/1.0"}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=45) as resp:
            return resp.read()


def walk_drive_images(client: DriveClient, folder_id: str, path: str = "") -> list[dict]:
    items = client.list_folder(folder_id)
    files: list[dict] = []
    subfolders: list[tuple[str, str]] = []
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
        with ThreadPoolExecutor(max_workers=6) as ex:
            for sub_files in ex.map(lambda sf: walk_drive_images(client, sf[0], sf[1]), subfolders):
                files.extend(sub_files)
    return files


def index_all_drive_folders(client: DriveClient) -> tuple[list[dict], set[str]]:
    all_images: list[dict] = []
    accessible_labels: set[str] = set()
    for label, root_id in DRIVE_IMAGES_FOLDERS:
        print(f"Indexando carpeta de Google Drive: {label} ({root_id})...")
        try:
            root_items = client.list_folder(root_id)
        except Exception as exc:
            print(f"  [WARN] No se pudo acceder a {label} ({root_id}): {exc}", file=sys.stderr)
            continue

        if not root_items:
            print(f"  [WARN] {label} ({root_id}) no devolvió elementos (carpeta privada o vacía con modo {client.mode}).")
            continue

        accessible_labels.add(label)
        folders = [
            x for x in root_items
            if x.get("mimeType") == "application/vnd.google-apps.folder"
            and "claude outputs" not in x.get("name", "").lower()
        ]
        # Priorizar carpetas más recientes (ej. CATALOGO FICHAS más nuevo primero)
        folders.sort(key=lambda x: x.get("modifiedTime", ""), reverse=True)

        for folder in folders:
            imgs = walk_drive_images(client, folder["id"], f"{label}/{folder['name']}")
            print(f"  - {label}/{folder['name']}: {len(imgs)} imágenes")
            all_images.extend(imgs)

        for it in root_items:
            if it.get("mimeType", "").startswith("image/"):
                all_images.append({
                    "id": it["id"],
                    "name": it["name"],
                    "mimeType": it["mimeType"],
                    "path": label,
                    "modifiedTime": it.get("modifiedTime", ""),
                })

    if not accessible_labels:
        raise RuntimeError("No se pudo acceder a ninguna de las carpetas de Google Drive configuradas.")

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    (CACHE_DIR / "drive_images.json").write_text(
        json.dumps(all_images, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Total de imágenes indexadas en Drive: {len(all_images)} (carpetas accesibles: {sorted(accessible_labels)})")
    return all_images, accessible_labels


def download_and_optimize(client: DriveClient, img_meta: dict) -> tuple[str, str | None]:
    file_id = img_meta["id"]
    dname = img_meta.get("name", "")
    dpath = img_meta.get("path", "")
    if is_price_or_promo_flyer_name(dname) or is_price_or_promo_flyer_name(dpath):
        return file_id, None

    out_path = PRODUCTS_IMG_DIR / f"{file_id}.webp"
    rel_path = f"assets/products/{file_id}.webp"
    is_ficha = "CATALOGO FICHAS" in dpath.upper()
    if out_path.exists() and out_path.stat().st_size > 500:
        if detect_price_in_image(out_path, force_ocr=False, is_sankey_ficha=is_ficha):
            out_path.unlink(missing_ok=True)
            return file_id, None
        return file_id, rel_path

    try:
        raw = client.download_bytes(file_id)
        with Image.open(io.BytesIO(raw)) as im:
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                if im.mode == "P":
                    im = im.convert("RGBA")
                bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
                im = bg
            elif im.mode != "RGB":
                im = im.convert("RGB")
            im.thumbnail((640, 640), Image.Resampling.LANCZOS)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            im.save(out_path, format="WEBP", quality=82, method=4)
        # Regla estricta: NUNCA conservar imágenes con precios o flyers promocionales
        if detect_price_in_image(out_path, force_ocr=not is_ficha, is_sankey_ficha=is_ficha):
            out_path.unlink(missing_ok=True)
            print(f"  [SKIP-PRECIO] Descartada foto con precio/promoción: {dpath}/{dname} ({file_id})")
            return file_id, None
        return file_id, rel_path
    except Exception as exc:
        print(f"  [WARN] Error descargando {img_meta.get('name')} ({file_id}): {exc}", file=sys.stderr)
        return file_id, None


def main() -> int:
    parser = argparse.ArgumentParser(description="Sincronización diaria de imágenes desde Google Drive")
    parser.add_argument("--workers", type=int, default=8, help="Hilos paralelos para descargas")
    parser.add_argument("--dry-run", action="store_true", help="No guarda cambios en disco")
    args = parser.parse_args()

    if not CATALOG_JSON.exists():
        print(f"[ERROR] No existe {CATALOG_JSON}", file=sys.stderr)
        return 1

    client = DriveClient()
    print(f"Autenticación de Google Drive activa: {client.mode}")

    drive_images, accessible_labels = index_all_drive_folders(client)
    fichas_accessible = "CATALOGO FICHAS" in accessible_labels
    drive_lookup = build_drive_lookup(drive_images)
    drive_by_id = {d["id"]: d for d in drive_images}

    data = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    products = data.get("products", [])
    overrides = load_image_overrides()
    verified_overrides = overrides.get("verified_overrides", {})
    blocked_codes = overrides.get("blocked_codes", {})
    inet_catalog = (
        json.loads(INTERNET_IMAGES_JSON.read_text(encoding="utf-8"))
        if INTERNET_IMAGES_JSON.exists()
        else {}
    )

    candidates: list[tuple[dict, dict]] = []
    files_to_download: dict[str, dict] = {}
    rejected_count = 0

    for p in products:
        code = p.get("c", "")
        desc = p.get("d", "")
        modelo = p.get("m", "")
        category = p.get("cat", "")

        if code in verified_overrides or code in blocked_codes or is_placeholder_product(desc):
            continue

        cur_img = p.get("img", "")
        cur_src = p.get("src", "none") if cur_img else "none"

        # Prioridad 1: krash-depot.com siempre gana sobre Google Drive (Prioridad 2).
        if cur_src == "web":
            continue

        # Si el producto ya tiene una foto válida de Drive en disco y CATALOGO FICHAS no estuvo accesible,
        # no sobrescribirla con copias más antiguas de IMAGENES CATALOGO.
        has_valid_drive_img = (
            cur_src == "drive"
            and cur_img.startswith("assets/")
            and (REPO_ROOT / cur_img).exists()
        )
        if has_valid_drive_img and not fichas_accessible:
            continue

        nmod = norm(modelo)
        ncode = norm(code)
        drive_hit = None
        if nmod:
            drive_hit = drive_lookup.get(nmod)
            if not drive_hit and nmod.startswith("KIT") and len(nmod) > 7:
                drive_hit = drive_lookup.get(nmod[3:])
        if not drive_hit and ncode:
            drive_hit = drive_lookup.get(ncode)

        if not drive_hit:
            continue

        ok, _ = validate_drive_match(code, desc, modelo, category, drive_hit, overrides)
        if not ok:
            rejected_count += 1
            continue

        target_rel = f"assets/products/{drive_hit['id']}.webp"
        # Aplicar si el artículo no tenía foto, si venía de Internet (prioridad menor), o si hay ficha más reciente en Drive
        if cur_img != target_rel or cur_src != "drive":
            candidates.append((p, drive_hit))
            files_to_download[drive_hit["id"]] = drive_hit

    print(f"Candidatos Drive nuevos/actualizados: {len(candidates)} (rechazados por guardián: {rejected_count})")

    if not candidates:
        print("Todas las imágenes de Google Drive ya están sincronizadas. Sin cambios.")
        return 0

    if args.dry_run:
        for p, hit in candidates[:25]:
            print(f"  [DRY-RUN] {p['c']} | {p['d']} -> {hit['path']}/{hit['name']}")
        return 0

    # Descargar y optimizar a WebP solo las imágenes nuevas
    downloaded: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(download_and_optimize, client, meta) for meta in files_to_download.values()]
        for fut in as_completed(futs):
            fid, rel = fut.result()
            if rel:
                downloaded[fid] = rel

    updated_count = 0
    for p, hit in candidates:
        rel = downloaded.get(hit["id"])
        if not rel:
            continue
        p["img"] = rel
        p["src"] = "drive"
        p.pop("gal", None)
        p.pop("url", None)
        updated_count += 1

    # Auditoría estricta pre-publicación (con índice completo de Drive)
    issues = audit_catalog(
        products,
        inet_catalog=inet_catalog,
        drive_by_id=drive_by_id,
        overrides=overrides,
        check_files=True,
    )
    if issues:
        print(f"[GUARDIAN] Limpiando {len(issues)} conflictos detectados antes de guardar...")
        clean_catalog_issues(products, issues, verified_overrides)

    products.sort(key=lambda x: (0 if x["s"] > 0 else 1, 0 if x.get("img") else 1, x["d"]))
    data["meta"]["stats"] = recompute_stats(products)
    data["meta"]["generatedAt"] = datetime.now(timezone.utc).isoformat()

    CATALOG_JSON.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Sincronización diaria de Drive completada: {updated_count} imágenes actualizadas.")
    print("Estadísticas:", json.dumps(data["meta"]["stats"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
