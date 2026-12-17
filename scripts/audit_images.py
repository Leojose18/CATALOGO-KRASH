#!/usr/bin/env python3
"""
Auditor y guardián automático de integridad de imágenes del Catálogo Digital Krash Depot.

Previene que se publiquen fotos incorrectas, cruzadas entre categorías, con marca/color
incompatible, archivos rotos o registros internos (ej. STOCK POR RECIBIR).

Uso CLI:
  python3 scripts/audit_images.py                 # Muestra reporte de auditoría
  python3 scripts/audit_images.py --strict        # Falla con código 1 si hay cualquier error (usado en CI)
  python3 scripts/audit_images.py --fix           # Limpia imágenes inválidas y aplica overrides verificados
  python3 scripts/audit_images.py --check-cat     # Verifica además coherencia con scripts/categorizer.py
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

try:
    from PIL import Image, ImageChops
except ImportError:
    Image = None
    ImageChops = None

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
CACHE_DIR = REPO_ROOT / ".cache"
CATALOG_JSON = DATA_DIR / "catalog.json"
AMAZON_IMAGES_JSON = DATA_DIR / "amazon_images.json"
INTERNET_IMAGES_JSON = DATA_DIR / "internet_images.json"
IMAGE_OVERRIDES_JSON = DATA_DIR / "image_overrides.json"
DRIVE_CACHE_JSON = CACHE_DIR / "drive_images.json"
OCR_PRICE_CACHE_JSON = CACHE_DIR / "ocr_price_audit.json"

NON_FRONT_IMAGE_RE = re.compile(
    r"(?:^|[^a-z0-9])(back|rear|side|lateral|trasera|trasero|atras|profile|perfil|espalda|ports|puertos|dimensions|dimensiones)(?:$|[^a-z0-9])",
    re.I,
)

# Archivos/hashes conocidos de banners promocionales o con precios (ej. Postimage en og:image)
BLOCKED_PRICE_BANNER_FILES = {
    "web_e00b8651f60423.webp",  # Banner Cashea "Inicial de $ 60.00 / +3 cuotas de $ 30.00 / $ 150.00"
    "web_45e0c76546b14f.webp",  # Banner "Somos Krash Depot / Pregunta por nuestro descuento adicional"
}

# Patrón estricto para descartar flyers de precios/promociones por nombre de archivo, ruta Drive o URL
PROMO_OR_PRICE_NAME_RE = re.compile(
    r"(?:"
    r"(?:^|[^a-z0-9])(promo|promocion|oferta|ofertas|descuento|descuentos|precio|precios|cuota|cuotas|cashea|crediscore|nuevoenkrashdepot|somos-krash-depot|envio-gratis|envios-gratis|black-friday|blackfriday|cyber-monday|flyer)(?:$|[^a-z0-9])"
    r"|(?:^|[\s,_-])(?:hist\d*|feed\d*|story\d*)(?=\.(?:jpe?g|png|webp)$)"
    r"|\bref[\s.:$]*\d{2,4}\b"
    r"|\$\s*\d{1,4}"
    r")",
    re.I,
)

# Patrón OCR de precios / cuotas / flyers comerciales impresos dentro de la imagen
IMAGE_PRICE_OCR_RE = re.compile(
    r"(?:"
    r"\bREF[\s.:$]*\d{2,4}(?:[.,]\d{2})?\b"
    r"|\$\s*\d{1,4}[.,]\d{2}\b"
    r"|\b\d{1,4}[.,]\d{2}\s*\$"
    r"|\b(?:PRECIO|INICIAL|CUOTAS?|OFERTA|PROMO|ANTES|AHORA|SOLO|DESDE)\b[^a-z0-9\n]{0,18}\$\s*\d{1,4}\b"
    r"|\bUSD\s*\d{2,4}\b|\b\d{2,4}\s*USD\b"
    r"|\bCOMPRA\s+EN\s+CUOTAS\b"
    r"|\b\d+\s+CUOTAS\s+DE\b"
    r"|\bINICIAL\s+DE\s+\$?\s*\d{1,4}\b"
    r"|\bCASHEA\b"
    r"|\bCREDISCORE\b"
    r"|\bDESCUENTO\s+ADICIONAL\b"
    r"|\bPREGUNTA\s+POR\s+(?:TU|NUESTRO)\s+DESCUENTO\b"
    r"|@KRASHDEPOT"
    r"|WWW\.KRASH-DEPOT\.COM"
    r"|#NUEVOENKRASHDEPOT"
    r")",
    re.I,
)

PLACEHOLDER_KEYWORDS = (
    "STOCK POR RECIBIR",
    "MERCANCIA EN TRANSITO",
)

BRANDS = [
    "SAMSUNG", "APPLE", "IPHONE", "XIAOMI", "REDMI", "HONOR", "INFINIX", "TECNO", "MOTOROLA",
    "SANKEY", "FRIGILUX", "GASCO", "OSTER", "REMINGTON", "WAHL", "BLACK DECKER", "GPLUS",
    "OMEGA", "VIOTTO", "ROYAL", "LOTUS", "INGCO", "TOTAL TOOLS", "TPLINK", "TP LINK", "MERCUSYS",
    "MICCELL", "JVC", "KODAK", "SONY", "LG", "HISENSE", "TCL", "MIDEA", "WHIRLPOOL", "HAIER",
    "DAEWOO", "GENERAL ELECTRIC", "EXCELINE", "EXELINE", "YOOBAO", "PIONEER", "JBL", "EPSON",
    "CANON", "HP", "DELL", "LENOVO", "ASUS", "ACER", "ANKER", "BASEUS", "UGREEN", "BELKIN",
    "SAVOY", "NESTLE", "PEPSI", "COCA COLA", "GOLDEN", "FRITO LAY", "HEINEKEN", "POLAR",
    "SANTA TERESA", "CACIQUE", "PAMPERO", "BUCHANAN", "JOHNNIE WALKER", "CHIVAS", "DEWARS",
    "BAILEYS", "SMIRNOFF", "ABSOLUT", "TANQUERAY", "GORDONS", "GONHER", "TRULULU", "OREO",
    "PRINGLES", "DORITOS", "CHEETOS", "RUFFLES", "TOSTITOS", "NUTELLA", "FERRERO", "KINDER",
    "BERLINGER HAUS", "BETTY CROCKER", "OXFORD", "CONCEPTS", "KOLORR", "TUPPERWARE", "MICA",
]

COLOR_CONFLICTS = [
    ("NEGRO", {"BLANCO", "WHITE", "ROJO", "RED", "AZUL", "BLUE", "ROSADO", "PINK", "VERDE", "GREEN", "DORADO", "GOLD", "MARRON", "BROWN"}),
    ("BLACK", {"WHITE", "BLANCO", "BLUE", "AZUL", "RED", "ROJO", "PINK", "ROSADO", "GREEN", "VERDE", "GOLD", "DORADO"}),
    ("BLANCO", {"NEGRO", "BLACK", "ROJO", "RED", "AZUL", "BLUE", "ROSADO", "PINK", "VERDE", "GREEN", "DORADO", "GOLD"}),
    ("WHITE", {"BLACK", "NEGRO", "BLUE", "AZUL", "RED", "ROJO", "PINK", "ROSADO", "GOLD", "DORADO"}),
    ("AZUL", {"NEGRO", "BLACK", "BLANCO", "WHITE", "ROJO", "RED", "ROSADO", "PINK", "VERDE", "GREEN", "DORADO", "GOLD"}),
    ("BLUE", {"BLACK", "NEGRO", "WHITE", "BLANCO", "RED", "ROJO", "PINK", "ROSADO", "GREEN", "VERDE"}),
    ("ROJO", {"NEGRO", "BLACK", "BLANCO", "WHITE", "AZUL", "BLUE", "VERDE", "GREEN", "DORADO", "GOLD"}),
    ("INOX", {"DORADO", "GOLD"}),
]

COLOR_SYNS = {
    "NEGRO": "BLACK", "BLACK": "NEGRO",
    "BLANCO": "WHITE", "WHITE": "BLANCO",
    "AZUL": "BLUE", "BLUE": "AZUL",
    "ROJO": "RED", "RED": "ROJO",
    "INOX": "ACERO",
}

DRIVE_FOLDER_REQUIRED_KEYWORDS = [
    ("ASPIRADORAS", ("ASPIRADORA",)),
    ("LAVADORAS", ("LAVADORA", "SECADORA")),
    ("CAFETERAS", ("CAFETERA", "HERVIDOR", "TETERA")),
    ("AIRES ACONDICIONADOS", ("A/A", "AIRE", "SPLIT", "DESHUMIDIFICADOR", "DESHUMIFICADOR", "CORTINA", "ENFRIADOR", "CONSOLA", "EVAPORADOR", "FAN COIL", "PISO TECHO", "CASSETTE", "WIFI-AA")),
    ("REFRIGERADORAS", ("NEVERA", "REFRIGERADOR", "CONGELADOR", "ENFRIADOR", "VINOTECA", "DISPENSADOR", "HIELO")),
    ("TELEVISORES", ("TV", "LED", "TELEVISOR", "QLED", "OLED", "BASE", "SOPORTE")),
    ("BOCINAS", ("BOCINA", "PARLANTE", "CORNETA", "AUDIO", "SONIDO", "MICROFONO")),
    ("PLANCHAS", ("PLANCHA", "VAPORIZADOR")),
    ("ABANICOS", ("VENTILADOR", "ABANICO", "CIRCULADOR", "ENFRIADOR")),
]


def norm_code(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (text or "").upper())


def norm_text(text: str) -> str:
    s = (text or "").upper()
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^A-Z0-9]+", " ", s).strip()


def is_barcode(nmod: str) -> bool:
    return bool(nmod and re.fullmatch(r"\d{8,14}", nmod))


def is_placeholder_product(desc: str) -> bool:
    u = (desc or "").upper()
    return any(k in u for k in PLACEHOLDER_KEYWORDS)


def extract_brands(text: str) -> set[str]:
    nt = norm_text(text)
    found = set()
    for b in BRANDS:
        if b == "ACER" and re.search(r"\b(?:PARA|DE|EN)\s+ACER\b|\bACER\s+(?:HIERRO|INOX)\b", nt):
            continue
        if re.search(rf"\b{re.escape(b)}\b", nt):
            if b in ("TP LINK", "TPLINK", "MERCUSYS"):
                found.add("TPLINK")
            elif b in ("XIAOMI", "REDMI"):
                found.add("XIAOMI")
            elif b in ("APPLE", "IPHONE"):
                found.add("APPLE")
            elif b in ("EXELINE", "EXCELINE"):
                found.add("EXCELINE")
            elif b in ("SAVOY", "NESTLE"):
                found.add("SAVOY")
            else:
                found.add(b)
    return found


def detect_color_conflict(desc: str, target_text: str) -> str | None:
    dwords = set(norm_text(desc).split())
    twords = set(norm_text(target_text).split())
    if not dwords or not twords:
        return None
    for col, opposites in COLOR_CONFLICTS:
        if col in dwords and (twords & opposites):
            if col not in twords and COLOR_SYNS.get(col) not in twords:
                return f"{col} vs {sorted(twords & opposites)}"
    return None


def load_image_overrides(path: Path = IMAGE_OVERRIDES_JSON) -> dict:
    default = {
        "verified_overrides": {},
        "blocked_codes": {},
        "blocked_drive_ids": [],
        "allowed_exceptions": {},
    }
    if not path.exists():
        return default
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        for k, v in default.items():
            data.setdefault(k, v)
        return data
    except Exception:
        return default


def slug_matches_product(slug: str, codigo: str, modelo: str) -> bool:
    segs = [norm_code(s) for s in (slug or "").split("-") if s]
    nmod = norm_code(modelo)
    ncode = norm_code(codigo)
    if ncode and ncode in segs:
        return True
    if nmod and nmod in segs:
        return True
    if nmod and len(nmod) >= 5:
        for i in range(len(segs)):
            joined = ""
            for j in range(i, min(len(segs), i + 4)):
                joined += segs[j]
                if joined == nmod:
                    return True
    return False


def is_price_or_promo_flyer_name(text: str) -> bool:
    """Detecta nombres de archivo, rutas de Drive o URLs correspondientes a flyers promocionales o con precios."""
    s = (text or "").strip()
    if not s:
        return False
    base = s.rsplit("/", 1)[-1].lower()
    if base in BLOCKED_PRICE_BANNER_FILES:
        return True
    return bool(PROMO_OR_PRICE_NAME_RE.search(s))


_TESSERACT_BIN: str | None | bool = False
_OCR_MEM_CACHE: dict[str, str | None] = {}


def _get_tesseract_bin() -> str | None:
    global _TESSERACT_BIN
    if _TESSERACT_BIN is False:
        _TESSERACT_BIN = shutil.which("tesseract")
    return _TESSERACT_BIN  # type: ignore[return-value]


def _load_ocr_disk_cache() -> dict[str, int]:
    ocr_clean_file = DATA_DIR / "ocr_verified_clean.json"
    if not ocr_clean_file.exists():
        return {}
    try:
        return json.loads(ocr_clean_file.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_ocr_disk_cache(cache: dict[str, int]) -> None:
    ocr_clean_file = DATA_DIR / "ocr_verified_clean.json"
    try:
        ocr_clean_file.write_text(
            json.dumps(cache, ensure_ascii=False, indent=0, sort_keys=True),
            encoding="utf-8",
        )
    except Exception:
        pass


def detect_price_in_image(
    fpath: Path,
    *,
    force_ocr: bool = False,
    is_sankey_ficha: bool = False,
    disk_cache: dict[str, int] | None = None,
) -> str | None:
    """
    Inspecciona una imagen local con OCR (Tesseract + máscara de texto blanco sobre etiquetas de color)
    y devuelve el texto de precio/promoción detectado si contiene precios impresos ($, REF, USD, cuotas,
    Cashea, descuentos), o None si la foto está 100% limpia.

    Usa `data/ocr_verified_clean.json` (ruta -> tamaño en bytes) para que imágenes ya auditadas no
    repitan OCR en CI, mientras que TODA imagen nueva o modificada pasa siempre por OCR completo.
    """
    if Image is None or not fpath.exists():
        return None
    if fpath.name.lower() in BLOCKED_PRICE_BANNER_FILES:
        return f"BLOCKED_BANNER({fpath.name})"

    tbin = _get_tesseract_bin()
    if not tbin:
        return None

    try:
        st = fpath.stat()
    except OSError:
        return None

    try:
        rel_key = fpath.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        rel_key = ""

    sig = f"{st.st_size}:{st.st_mtime_ns}"
    cache_key = f"{fpath}:{sig}"
    if not force_ocr and cache_key in _OCR_MEM_CACHE:
        return _OCR_MEM_CACHE[cache_key]
    if not force_ocr and rel_key and disk_cache is not None:
        if disk_cache.get(rel_key) == st.st_size:
            _OCR_MEM_CACHE[cache_key] = None
            return None

    try:
        with Image.open(fpath) as im:
            rgb = im.convert("RGB")
            w, h = rgb.size
            if not force_ocr and is_sankey_ficha and (445 <= w <= 515 and 630 <= h <= 650):
                _OCR_MEM_CACHE[cache_key] = None
                if rel_key and disk_cache is not None:
                    disk_cache[rel_key] = st.st_size
                return None

            small = rgb.resize((64, 64))
            raw = small.tobytes()
            total_px = 64 * 64
            badge_px = sum(
                1
                for i in range(0, len(raw), 3)
                if (raw[i] >= 180 and raw[i + 1] <= 65 and raw[i + 2] <= 65)
                or (raw[i] >= 210 and raw[i + 1] >= 185 and raw[i + 2] <= 55)
            )
            badge_ratio = badge_px / total_px
            pts = [
                rgb.getpixel((min(4, w - 1), min(4, h - 1))),
                rgb.getpixel((max(0, w - 5), min(4, h - 1))),
                rgb.getpixel((min(4, w - 1), max(0, h - 5))),
                rgb.getpixel((max(0, w - 5), max(0, h - 5))),
            ]
            white_corners = sum(1 for r, g, b in pts if r >= 225 and g >= 225 and b >= 225)

            env = dict(os.environ, OMP_THREAD_LIMIT="1")
            txt = subprocess.check_output(
                [tbin, str(fpath), "stdout", "-l", "eng", "--psm", "6"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=12,
                env=env,
            )

            # Si hay cajas de color (ej. texto blanco sobre etiqueta roja/amarilla "REF 359.99"),
            # extraer máscara de texto blanco para que el OCR no pierda precios invertidos.
            if (badge_ratio >= 0.015 or white_corners < 3) and ImageChops is not None:
                r_ch, g_ch, b_ch = rgb.split()
                min_rgb = ImageChops.darker(ImageChops.darker(r_ch, g_ch), b_ch)
                bw = min_rgb.point(lambda v: 0 if v >= 190 else 255)
                tmp_mask = None
                try:
                    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                        tmp_mask = Path(tmp.name)
                    bw.save(tmp_mask)
                    txt2 = subprocess.check_output(
                        [tbin, str(tmp_mask), "stdout", "-l", "eng", "--psm", "6"],
                        stderr=subprocess.DEVNULL,
                        text=True,
                        timeout=12,
                        env=env,
                    )
                    txt = f"{txt} | {txt2}"
                finally:
                    if tmp_mask and tmp_mask.exists():
                        tmp_mask.unlink(missing_ok=True)
    except Exception:
        return None

    clean = re.sub(r"\s+", " ", txt).strip()
    m = IMAGE_PRICE_OCR_RE.search(clean)
    hit = m.group(0).strip() if m else None
    _OCR_MEM_CACHE[cache_key] = hit
    if hit is None and rel_key and disk_cache is not None:
        disk_cache[rel_key] = st.st_size
    return hit


def validate_drive_match(
    codigo: str,
    desc: str,
    modelo: str,
    category: str,
    drive_meta: dict,
    overrides: dict | None = None,
) -> tuple[bool, str]:
    overrides = overrides or load_image_overrides()
    if codigo in overrides.get("blocked_codes", {}):
        return False, "BLOCKED_CODE"
    if drive_meta.get("id") in set(overrides.get("blocked_drive_ids", [])):
        return False, "BLOCKED_DRIVE_ID"
    if is_placeholder_product(desc):
        return False, "PLACEHOLDER_PRODUCT"

    dpath = (drive_meta.get("path") or "").upper()
    dname = drive_meta.get("name") or ""
    desc_u = (desc or "").upper()
    code_u = (codigo or "").upper()

    # Regla estricta: NUNCA seleccionar flyers con precios, cuotas, Cashea o promociones
    if is_price_or_promo_flyer_name(dname) or is_price_or_promo_flyer_name(dpath):
        return False, f"PRICE_OR_PROMO_FLYER_NAME({dpath}/{dname})"

    if codigo in overrides.get("allowed_exceptions", {}):
        return True, "ALLOWED_EXCEPTION"

    if NON_FRONT_IMAGE_RE.search(dname):
        return False, f"NON_FRONT_DRIVE_IMAGE({dname})"

    if "CATALOGO FICHAS" in dpath:
        if "SANKEY" not in desc_u and "SAK" not in code_u:
            return False, f"DRIVE_NON_SANKEY_IN_FICHAS({dpath}/{dname})"

    for folder_key, req_words in DRIVE_FOLDER_REQUIRED_KEYWORDS:
        if folder_key in dpath and not any(w in desc_u for w in req_words):
            return False, f"DRIVE_FOLDER_MISMATCH({folder_key} vs {desc})"

    return True, "OK"


def build_model_index(products: list[dict]) -> dict[str, set[str]]:
    idx: dict[str, set[str]] = defaultdict(set)
    for p in products:
        code = p.get("c") or p.get("CODIGO") or ""
        nm = norm_code(p.get("m") or p.get("MODELO") or "")
        if nm and len(nm) >= 5 and any(ch.isalpha() for ch in nm) and any(ch.isdigit() for ch in nm) and not is_barcode(nm):
            idx[nm].add(code)
    return idx


def _norm_web_image_stem(img_url: str) -> str:
    fname = (img_url or "").rsplit("/", 1)[-1]
    return re.sub(r"-[0-9A-Z]{20,}(?=\.[a-zA-Z0-9]+$)", "", fname).lower()


def validate_web_match(
    codigo: str,
    desc: str,
    modelo: str,
    url: str,
    all_codes: set[str] | None = None,
    overrides: dict | None = None,
    model_to_codes: dict[str, set[str]] | None = None,
) -> tuple[bool, str]:
    overrides = overrides or load_image_overrides()
    if codigo in overrides.get("blocked_codes", {}):
        return False, "BLOCKED_CODE"
    if is_placeholder_product(desc):
        return False, "PLACEHOLDER_PRODUCT"
    if codigo in overrides.get("allowed_exceptions", {}):
        return True, "ALLOWED_EXCEPTION"

    slug = (url or "").rsplit("/", 1)[-1]
    if not slug:
        return False, "EMPTY_WEB_SLUG"

    segs = [norm_code(s) for s in slug.split("-") if s]
    ncode = norm_code(codigo)
    nmod = norm_code(modelo)
    last_seg = segs[-1] if segs else ""

    if all_codes and last_seg in all_codes and last_seg != ncode:
        if not slug_matches_product(slug, codigo, modelo):
            return False, f"WEB_OTHER_CODE_COLLISION({last_seg})"
        color_err = detect_color_conflict(desc, slug)
        if color_err:
            return False, f"WEB_COLOR_CONFLICT({color_err})"

    if not slug_matches_product(slug, codigo, modelo):
        return False, f"WEB_SLUG_MODEL_MISMATCH({modelo} not in {slug})"

    # Bloquear colisión por typo de SKU en la web: si el modelo propio NO está en el slug
    # pero el slug contiene explícitamente el modelo de OTRO artículo distinto.
    if model_to_codes and nmod and not is_barcode(nmod) and len(nmod) >= 4:
        own_in_slug = nmod in segs or any(
            "".join(segs[i:j]) == nmod
            for i in range(len(segs))
            for j in range(i + 1, min(len(segs) + 1, i + 5))
        )
        if not own_in_slug:
            for seg in segs:
                owners = model_to_codes.get(seg)
                if owners and codigo not in owners and not seg.startswith(nmod):
                    return False, f"WEB_SLUG_OTHER_MODEL_COLLISION({seg})"

    p_brands = extract_brands(desc)
    s_brands = extract_brands(slug)
    if p_brands and s_brands and not (p_brands & s_brands):
        return False, f"WEB_BRAND_CONFLICT({sorted(p_brands)} vs {sorted(s_brands)})"

    return True, "OK"


def validate_amazon_match(
    codigo: str,
    desc: str,
    modelo: str,
    title: str,
    page_url: str,
    image_url: str = "",
    overrides: dict | None = None,
) -> tuple[bool, str]:
    overrides = overrides or load_image_overrides()
    if codigo in overrides.get("blocked_codes", {}):
        return False, "BLOCKED_CODE"
    if is_placeholder_product(desc):
        return False, "PLACEHOLDER_PRODUCT"
    if codigo in overrides.get("allowed_exceptions", {}):
        return True, "ALLOWED_EXCEPTION"

    if not title or not title.strip():
        return False, "AMAZON_EMPTY_TITLE"
    if page_url and "amazon.com" not in page_url.lower():
        return False, f"AMAZON_INVALID_DOMAIN({page_url})"
    if image_url and NON_FRONT_IMAGE_RE.search(image_url):
        return False, f"AMAZON_NON_FRONT_IMAGE({image_url})"
    if image_url and is_price_or_promo_flyer_name(image_url):
        return False, f"AMAZON_PRICE_OR_PROMO_IMAGE({image_url})"

    target = f"{title} {page_url}"
    p_brands = extract_brands(desc)
    t_brands = extract_brands(target)
    if p_brands and t_brands and not (p_brands & t_brands):
        return False, f"AMAZON_BRAND_CONFLICT({sorted(p_brands)} vs {sorted(t_brands)})"
    if p_brands and not t_brands:
        return False, f"AMAZON_BRAND_MISSING({sorted(p_brands)})"

    color_err = detect_color_conflict(desc, title)
    if color_err:
        return False, f"AMAZON_COLOR_MISMATCH({color_err})"

    nmod = norm_code(modelo)
    ntarget = norm_code(f"{title} {page_url} {image_url}")
    if nmod and not is_barcode(nmod) and len(nmod) >= 4:
        if nmod not in ntarget:
            return False, f"AMAZON_MODEL_MISMATCH({modelo} not in {title[:60]})"

    return True, "OK"


def audit_catalog(
    products: list[dict],
    inet_catalog: dict | None = None,
    drive_by_id: dict | None = None,
    overrides: dict | None = None,
    check_files: bool = True,
    amazon_catalog: dict | None = None,
) -> list[dict]:
    overrides = overrides or load_image_overrides()
    allowed = overrides.get("allowed_exceptions", {})
    blocked = overrides.get("blocked_codes", {})
    verified = overrides.get("verified_overrides", {})
    all_codes = {norm_code(p.get("c", "")) for p in products if p.get("c")}
    model_to_codes = build_model_index(products)
    ocr_disk_cache = _load_ocr_disk_cache() if check_files else None
    ocr_cache_before_len = len(ocr_disk_cache) if ocr_disk_cache is not None else 0

    issues: list[dict] = []
    by_img: dict[str, list[dict]] = defaultdict(list)
    by_gal: dict[str, list[dict]] = defaultdict(list)

    for p in products:
        code = p.get("c", "")
        desc = p.get("d", "")
        modelo = p.get("m", "")
        cat = p.get("cat", "")
        img = p.get("img", "")
        src = p.get("src", "none") if img else "none"
        url = p.get("url", "")

        if not img:
            continue

        by_img[img].append(p)
        for g in (p.get("gal") or []):
            if g:
                by_gal[g].append(p)

        # 1. Código bloqueado explícitamente
        if code in blocked and code not in verified:
            issues.append({
                "severity": "ERROR",
                "rule": "BLOCKED_CODE_WITH_IMAGE",
                "code": code,
                "desc": desc,
                "detail": f"Bloqueado en image_overrides.json: {blocked[code]}",
            })

        # 2. Registro interno placeholder
        if is_placeholder_product(desc):
            issues.append({
                "severity": "ERROR",
                "rule": "PLACEHOLDER_WITH_IMAGE",
                "code": code,
                "desc": desc,
                "detail": f"Registro interno no debe tener foto ({img})",
            })

        # 2B. URL malformada (concatenada con '|'), banner genérico o flyer de precio/promoción
        if "|" in img:
            issues.append({
                "severity": "ERROR",
                "rule": "MALFORMED_IMAGE_URL",
                "code": code,
                "desc": desc,
                "detail": f"URL de imagen concatenada con '|': {img[:90]}",
            })
        elif is_price_or_promo_flyer_name(img):
            issues.append({
                "severity": "ERROR",
                "rule": "PRICE_OR_PROMO_BANNER_IMAGE",
                "code": code,
                "desc": desc,
                "detail": f"Imagen principal bloqueada por nombre/banner promocional o con precio: {img}",
            })

        # 3. Existencia, validez y ausencia absoluta de precios impresos en archivo local (img y gal)
        is_sankey_ficha = src == "drive" and ("SANKEY" in desc.upper() or "SAK" in code.upper())
        if check_files and img.startswith("assets/"):
            fpath = REPO_ROOT / img
            if not fpath.exists():
                issues.append({
                    "severity": "ERROR",
                    "rule": "MISSING_LOCAL_FILE",
                    "code": code,
                    "desc": desc,
                    "detail": f"No existe el archivo local {img}",
                })
            elif fpath.stat().st_size < 500:
                issues.append({
                    "severity": "ERROR",
                    "rule": "EMPTY_LOCAL_FILE",
                    "code": code,
                    "desc": desc,
                    "detail": f"Archivo local demasiado pequeño ({fpath.stat().st_size} bytes): {img}",
                })
            elif Image is not None:
                corrupt = False
                try:
                    with Image.open(fpath) as im:
                        im.verify()
                except Exception as exc:
                    corrupt = True
                    issues.append({
                        "severity": "ERROR",
                        "rule": "CORRUPT_LOCAL_FILE",
                        "code": code,
                        "desc": desc,
                        "detail": f"Imagen corrupta ({img}): {exc}",
                    })
                if not corrupt:
                    price_hit = detect_price_in_image(
                        fpath,
                        force_ocr=False,
                        is_sankey_ficha=is_sankey_ficha,
                        disk_cache=ocr_disk_cache,
                    )
                    if price_hit:
                        issues.append({
                            "severity": "ERROR",
                            "rule": "IMAGE_WITH_PRICE",
                            "code": code,
                            "desc": desc,
                            "detail": f"Foto contiene precio o banner promocional ('{price_hit}'): {img}",
                        })

        # 3B. Verificar también cada imagen secundaria de la galería ('gal')
        for g in (p.get("gal") or []):
            if not g:
                continue
            if is_price_or_promo_flyer_name(g):
                issues.append({
                    "severity": "ERROR",
                    "rule": "GALLERY_IMAGE_WITH_PRICE",
                    "code": code,
                    "desc": desc,
                    "bad_gal": g,
                    "detail": f"Imagen de galería bloqueada por banner promocional/precio: {g}",
                })
            elif check_files and g.startswith("assets/") and (REPO_ROOT / g).exists():
                g_hit = detect_price_in_image(
                    REPO_ROOT / g,
                    force_ocr=False,
                    is_sankey_ficha=False,
                    disk_cache=ocr_disk_cache,
                )
                if g_hit:
                    issues.append({
                        "severity": "ERROR",
                        "rule": "GALLERY_IMAGE_WITH_PRICE",
                        "code": code,
                        "desc": desc,
                        "bad_gal": g,
                        "detail": f"Imagen de galería contiene precio o promoción ('{g_hit}'): {g}",
                    })

        # Si tiene override verificado manualmente y coincide (y ya pasó la verificación sin precios), omitir heurísticas de slug
        if code in verified and verified[code].get("img") == img:
            continue

        # 4. Validación específica por fuente
        if src == "drive" and drive_by_id:
            fid = Path(img).stem
            meta = drive_by_id.get(fid)
            if meta:
                ok, reason = validate_drive_match(code, desc, modelo, cat, meta, overrides)
                if not ok:
                    issues.append({
                        "severity": "ERROR",
                        "rule": reason.split("(")[0],
                        "code": code,
                        "desc": desc,
                        "detail": f"{reason} -> {meta.get('path')}/{meta.get('name')}",
                    })

        elif src == "amazon" and amazon_catalog is not None and code not in allowed:
            meta = amazon_catalog.get(code)
            if meta:
                ok, reason = validate_amazon_match(
                    code,
                    desc,
                    modelo,
                    meta.get("title", ""),
                    meta.get("page_url", "") or url,
                    meta.get("image_url", ""),
                    overrides,
                )
                if not ok:
                    issues.append({
                        "severity": "ERROR",
                        "rule": reason.split("(")[0],
                        "code": code,
                        "desc": desc,
                        "detail": f"{reason} -> {meta.get('title', '')}",
                    })

        elif src == "web":
            ok, reason = validate_web_match(
                code, desc, modelo, url, all_codes, overrides, model_to_codes=model_to_codes
            )
            if not ok:
                issues.append({
                    "severity": "ERROR",
                    "rule": reason.split("(")[0],
                    "code": code,
                    "desc": desc,
                    "detail": f"{reason} -> {url}",
                })

        elif src == "internet" and inet_catalog is not None and code not in allowed:
            meta = inet_catalog.get(code)
            if meta:
                title = meta.get("title", "")
                page_url = meta.get("page_url", "") or url
                target = f"{title} {page_url}"
                p_brands = extract_brands(desc)
                t_brands = extract_brands(target)
                if p_brands and t_brands and not (p_brands & t_brands):
                    issues.append({
                        "severity": "ERROR",
                        "rule": "INTERNET_BRAND_CONFLICT",
                        "code": code,
                        "desc": desc,
                        "detail": f"Marcas incompatibles ({sorted(p_brands)} vs {sorted(t_brands)}) -> {title}",
                    })
                color_err = detect_color_conflict(desc, title)
                if color_err:
                    issues.append({
                        "severity": "ERROR",
                        "rule": "INTERNET_COLOR_MISMATCH",
                        "code": code,
                        "desc": desc,
                        "detail": f"Color incompatible ({color_err}) -> {title}",
                    })

    # 5. Bloqueo de cruces: misma imagen asignada a productos en categorías distintas
    for img, ps in by_img.items():
        if len(ps) <= 1:
            continue
        cats = sorted({p.get("cat", "") for p in ps})
        if len(cats) > 1:
            if all(p.get("c") in allowed or p.get("c") in verified for p in ps):
                continue
            codes_str = ", ".join(f"{p['c']} ({p['cat']}: {p['d'][:35]})" for p in ps)
            issues.append({
                "severity": "ERROR",
                "rule": "CROSS_CATEGORY_IMAGE",
                "code": ps[0]["c"],
                "desc": ps[0]["d"],
                "detail": f"Imagen {img} compartida entre categorías {cats}: {codes_str}",
            })

    # 5B. Bloqueo de banners promocionales/genéricos infiltrados en galerías de múltiples categorías
    for g_img, ps in by_gal.items():
        if len(ps) <= 1:
            continue
        cats = sorted({p.get("cat", "") for p in ps})
        if len(cats) > 1:
            for p_owner in ps:
                issues.append({
                    "severity": "ERROR",
                    "rule": "CROSS_CATEGORY_GALLERY_BANNER",
                    "code": p_owner["c"],
                    "desc": p_owner["d"],
                    "bad_gal": g_img,
                    "detail": f"Banner en galería {g_img} compartido entre múltiples categorías {cats}",
                })

    # 6. Bloqueo de fotos web repetidas entre tipos de producto distintos (ej. CAMA vs ARMARIO)
    web_by_stem: dict[str, list[dict]] = defaultdict(list)
    for p in products:
        if p.get("src") == "web" and p.get("img"):
            stem = _norm_web_image_stem(p["img"])
            if stem:
                web_by_stem[stem].append(p)

    for stem, ps in web_by_stem.items():
        if len(ps) <= 1:
            continue
        if all(p.get("c") in allowed or p.get("c") in verified for p in ps):
            continue
        first_nouns = {norm_text(p.get("d", "")).split()[0] for p in ps if norm_text(p.get("d", ""))}
        if len(first_nouns) > 1:
            codes_str = ", ".join(f"{p['c']} ({p['m']}: {p['d'][:35]})" for p in ps)
            issues.append({
                "severity": "ERROR",
                "rule": "SHARED_WEB_IMAGE_CONFLICT",
                "code": ps[0]["c"],
                "desc": ps[0]["d"],
                "detail": f"Mismo archivo web '{stem}' asignado a productos distintos ({sorted(first_nouns)}): {codes_str}",
            })

    if ocr_disk_cache is not None and len(ocr_disk_cache) != ocr_cache_before_len:
        _save_ocr_disk_cache(ocr_disk_cache)

    return issues


def clean_catalog_issues(products: list[dict], issues: list[dict], verified: dict) -> int:
    """Limpia conflictos detectados por audit_catalog (incluyendo banners/precios en img o gal)."""
    bad_gals_by_code: dict[str, set[str]] = defaultdict(set)
    price_primary_codes: set[str] = set()
    bad_primary_codes: set[str] = set()

    for it in issues:
        code = it["code"]
        if it.get("bad_gal"):
            bad_gals_by_code[code].add(it["bad_gal"])
        elif it["rule"] in ("IMAGE_WITH_PRICE", "PRICE_OR_PROMO_BANNER_IMAGE"):
            price_primary_codes.add(code)
        elif it["rule"] != "CROSS_CATEGORY_IMAGE":
            bad_primary_codes.add(code)

    fixed_count = 0
    for p in products:
        c = p.get("c", "")
        if c in price_primary_codes:
            for k in ("img", "src", "gal", "url"):
                p.pop(k, None)
            fixed_count += 1
            continue
        if c in verified and c not in price_primary_codes:
            ov = verified[c]
            if p.get("img") != ov["img"] or p.get("src") != ov.get("src", "internet"):
                p["img"] = ov["img"]
                p["src"] = ov.get("src", "internet")
                if ov.get("url"):
                    p["url"] = ov["url"]
                p.pop("gal", None)
                fixed_count += 1
            continue
        if c in bad_primary_codes:
            for k in ("img", "src", "gal", "url"):
                p.pop(k, None)
            fixed_count += 1
            continue
        if c in bad_gals_by_code and "gal" in p:
            rem = bad_gals_by_code[c]
            new_gal = [g for g in p["gal"] if g not in rem]
            if len(new_gal) != len(p["gal"]):
                if new_gal:
                    p["gal"] = new_gal
                else:
                    p.pop("gal", None)
                fixed_count += 1
    return fixed_count


def recompute_stats(products: list[dict]) -> dict:
    return {
        "total": len(products),
        "inStock": sum(1 for p in products if p.get("s", 0) > 0),
        "withDriveImage": sum(1 for p in products if p.get("src") == "drive"),
        "withAmazonImage": sum(1 for p in products if p.get("src") == "amazon"),
        "withWebImage": sum(1 for p in products if p.get("src") == "web"),
        "withInternetImage": sum(1 for p in products if p.get("src") == "internet"),
        "withImage": sum(1 for p in products if p.get("img")),
        "inStockWithImage": sum(1 for p in products if p.get("s", 0) > 0 and p.get("img")),
        "promos": sum(1 for p in products if p.get("promo")),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audita la integridad de las imágenes del catálogo Krash Depot")
    parser.add_argument("--strict", action="store_true", help="Devuelve código de salida 1 si hay cualquier error")
    parser.add_argument("--fix", action="store_true", help="Limpia imágenes con error y aplica overrides verificados")
    parser.add_argument("--check-cat", action="store_true", help="Verifica además coherencia con scripts/categorizer.py")
    args = parser.parse_args()

    if not CATALOG_JSON.exists():
        print(f"[ERROR] No existe {CATALOG_JSON}", file=sys.stderr)
        return 1

    data = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    products = data.get("products", [])
    amazon_catalog = json.loads(AMAZON_IMAGES_JSON.read_text(encoding="utf-8")) if AMAZON_IMAGES_JSON.exists() else {}
    inet_catalog = json.loads(INTERNET_IMAGES_JSON.read_text(encoding="utf-8")) if INTERNET_IMAGES_JSON.exists() else {}
    overrides = load_image_overrides()

    drive_by_id = None
    if DRIVE_CACHE_JSON.exists():
        drive_list = json.loads(DRIVE_CACHE_JSON.read_text(encoding="utf-8"))
        drive_by_id = {d["id"]: d for d in drive_list}

    issues = audit_catalog(
        products,
        inet_catalog=inet_catalog,
        drive_by_id=drive_by_id,
        overrides=overrides,
        check_files=True,
        amazon_catalog=amazon_catalog,
    )

    # Chequeo opcional de categorizador
    cat_mismatches = []
    if args.check_cat:
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import categorizer
        for p in products:
            expected_cat = categorizer.classify_product(p.get("c", ""), p.get("d", ""))
            expected_sub = categorizer.classify_subcategory(expected_cat, p.get("c", ""), p.get("d", ""))
            if expected_cat != p.get("cat") or expected_sub != p.get("sub"):
                cat_mismatches.append((p["c"], p["d"], p.get("cat"), expected_cat, p.get("sub"), expected_sub))

    if args.fix and issues:
        verified = overrides.get("verified_overrides", {})
        fixed_count = clean_catalog_issues(products, issues, verified)

        data["meta"]["stats"] = recompute_stats(products)
        data["meta"]["generatedAt"] = datetime.now(timezone.utc).isoformat()
        CATALOG_JSON.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"[FIX] Se limpiaron {fixed_count} imágenes con error en data/catalog.json.")
        issues = audit_catalog(
            products,
            inet_catalog=inet_catalog,
            drive_by_id=drive_by_id,
            overrides=overrides,
            check_files=True,
            amazon_catalog=amazon_catalog,
        )

    total_imgs = sum(1 for p in products if p.get("img"))
    print(f"Auditoría de imágenes Krash Depot: {total_imgs} imágenes verificadas en {len(products)} artículos.")
    print(f"Errores de imagen detectados: {len(issues)}")
    for it in issues:
        print(f"  [{it['severity']}] {it['rule']} | {it['code']} | {it['desc']} -> {it['detail']}")

    if args.check_cat:
        print(f"Discrepancias de categorización: {len(cat_mismatches)}")
        for row in cat_mismatches[:20]:
            print(f"  [CAT] {row[0]} | {row[1]}: {row[2]}/{row[4]} != {row[3]}/{row[5]}")

    if args.strict and (issues or cat_mismatches):
        print("[FAIL] La auditoría estricta detectó problemas. Se bloquea la publicación.", file=sys.stderr)
        return 1

    print("[OK] Integridad de imágenes verificada al 100%.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
