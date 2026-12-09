# Resumen Técnico y Respaldo Integral — Catálogo Digital Krash Depot

**Fecha de respaldo:** 2026-12-09  
**Repositorio oficial:** `https://github.com/Leojose18/CATALOGO-KRASH` (rama `main`)  
**URL pública (GitHub Pages):** `https://catalogo.krash-depot.com`  
**Etiqueta de respaldo Git:** `backup-2026-12-09` (sucesora de `backup-2026-12-08`)  
**Estado de integridad verificado:** 9,819 artículos · 4,604 en stock · 2,304 imágenes verificadas · **0 errores de imagen** · **0 discrepancias de categorización**

---

## 1. Arquitectura General y Flujo de Datos

El catálogo es una aplicación web estática 100% sin servidor (HTML5 + CSS3 + Vanilla JS) publicada en GitHub Pages (`CNAME: catalogo.krash-depot.com`), alimentada automáticamente por dos flujos de GitHub Actions y protegida por una compuerta de auditoría estricta.

```mermaid
flowchart TD
    CSV["Google Drive: PRECIOS_ACTUALIZADOS_KRASH.csv (ERP)"] -->|"Cada 5 min (auto-sync-catalog.yml)"| UP["scripts/update_prices_ci.py"]
    CAT["scripts/categorizer.py (12 categorías + sublíneas)"] --> UP
    OV["data/image_overrides.json (Prioridad 0: overrides y bloqueos)"] --> UP
    OV --> SW
    OV --> SD
    OV --> FA

    subgraph DAILY["Sincronización Diaria de Imágenes (6:00 AM VET · daily-sync-drive-images.yml)"]
        SW["1. krash-depot.com (scripts/sync_web_images_ci.py)"]
        SD["2. Google Drive: CATALOGO FICHAS e IMAGENES CATALOGO (scripts/sync_drive_images_ci.py)"]
        FA["3. Amazon.com API oficial (scripts/fetch_amazon_images.py)"]
        IN["4. Internet verificadas (data/internet_images.json)"]
        SW --> SD --> FA --> IN
    end

    UP --> AUD["Guardián: scripts/audit_images.py --strict --check-cat"]
    IN --> AUD
    PROMO["data/promociones.json (51 promos activas)"] --> UP
    AUD -->|"0 errores (obligatorio)"| JSON["data/catalog.json + assets/products/*.webp"]
    JSON --> PAGES["GitHub Pages: catalogo.krash-depot.com (index.html + app.js + styles.css)"]
```

---

## 2. Estado Actual de Métricas (Snapshot 2026-12-09)

| Métrica | Valor |
| :--- | ---: |
| Total de artículos en `data/catalog.json` | **9,819** |
| Artículos disponibles (`stock > 0`) | **4,604** |
| Total de artículos con imagen verificada | **2,304** |
| Artículos en stock con imagen verificada | **1,731** |
| — Prioridad 1: `krash-depot.com` (`src: "web"`) | **997** |
| — Prioridad 2: Google Drive (`src: "drive"`) | **719** |
| — Prioridad 3: `amazon.com` (`src: "amazon"`) | **0** *(listo para activar API)* |
| — Prioridad 4: Internet verificadas (`src: "internet"`) | **588** |
| Promociones activas (`data/promociones.json`) | **51** |
| Archivos de imagen locales en `assets/products/` | **1,631** (`.webp`) |
| Errores detectados por `audit_images.py --strict --check-cat` | **0** |
| Tamaño total del proyecto sin `.git` ni `.cache` | **~49 MB** |

---

## 3. Inventario Completo de Archivos del Proyecto

### 3.1 Frontend (Aplicación Web)
| Archivo | Rol y lógica principal |
| :--- | :--- |
| `index.html` | Estructura semántica, vista inicial de iconos de categorías, sidebar de categorías, barra de filtros (`krash-depot.com` / Drive / Amazon / Internet / Sin imagen), grilla/lista, modal de detalle y drawer de cotización. Cache-busting `?v=20261209d`. |
| `styles.css` | Sistema visual corporativo Krash Depot 2026 (responsive móvil/tablet/desktop, barra fija móvil de categorías, badges por fuente incluyendo `.badge-amazon`, skeletons de carga, modal y drawer). |
| `app.js` | Motor del catálogo (~2,293 líneas): carga automática cada 5 min (`AUTO_REFRESH_MS`), búsqueda instantánea con 40+ grupos de sinónimos y sugerencias, filtros/ordenamiento, paginación (`PAGE_SIZE = 48`), navegación móvil con botón Atrás (History API), modal con galería y carrito de cotización con expiración automática a 20 min + limpieza al enviar a WhatsApp. |
| `CNAME` | Dominio personalizado de GitHub Pages: `catalogo.krash-depot.com`. |
| `.nojekyll` | Desactiva procesamiento Jekyll en GitHub Pages para servir archivos tal cual. |

### 3.2 Datos y Configuración (`data/`)
| Archivo | Descripción |
| :--- | :--- |
| `data/catalog.json` | Base compacta publicada (~1.9 MB) con `meta` (timestamp, fuentes, estadísticas, categorías) y array `products` (`c`, `d`, `m`, `p`, `s`, `cat`, `sub`, opcional `promo`, `img`, `src`, `gal`, `url`). |
| `data/image_overrides.json` | Registro oficial de control de integridad: `verified_overrides` (ej. `TELTELOPP235` Samsung 25W, `TELTELOPP316` Redmi 17 Negro), `blocked_codes`, `blocked_drive_ids` y `allowed_exceptions`. |
| `data/amazon_images.json` | Caché verificada de imágenes obtenidas desde `https://www.amazon.com/` (`asin`, `model`, `image_url`, `page_url`, `title`). |
| `data/internet_images.json` | Caché verificada de imágenes HD descargadas de Internet (Prioridad 4 — última opción). |
| `data/promociones.json` | Campaña promocional activa (`MEJOR PRECIO DICIEMBRE 2026`, 51 modelos con precio especial). |

### 3.3 Scripts de Automatización y Auditoría (`scripts/`)
| Script | Responsabilidad |
| :--- | :--- |
| `scripts/categorizer.py` | Clasificador semántico oficial en 12 categorías (`Línea blanca`, `Video`, `Audio`, `Tecnología`, `Telefonía`, `Hogar y Decoración`, `Bodegón`, `Cocinas`, `Ferretería`, `Línea Hogar`, `Papelería y Oficina`, `Viaje y Recreación`) + sublíneas + excepciones explícitas (`BLAFAHFRIG002` en `Línea Hogar`, `COCACCGAS014` en `Tecnología`, neveras espejo Sankey en `Línea blanca`). |
| `scripts/sync_web_images_ci.py` | **Prioridad 1 (`krash-depot.com`):** consulta `sitemap.xml`, empareja por SKU/modelo con índice rápido O(1), valida con `validate_web_match`, extrae `og:image` frontales y galería sin sobrescribir fotos existentes si la página web no tiene imagen. |
| `scripts/sync_drive_images_ci.py` | **Prioridad 2 (Google Drive):** indexa `CATALOGO FICHAS` (`1LeZ4u9NxIk5S_D5TlALZ3NUVqTuZZ4La`) e `IMAGENES CATALOGO` (`1-hbGzlGZu6WQ5Q6oNLKIrjBTSwocF-DG`), soporta Service Account / OAuth2 / `GDRIVE_API_KEY` / CLI `gdrive`. Nunca sobrescribe fotos `web` (`krash-depot.com`) ni `verified_overrides`; protege fotos 2026 de `CATALOGO FICHAS` cuando solo `IMAGENES CATALOGO` está accesible. |
| `scripts/fetch_amazon_images.py` | **Prioridad 3 (`https://www.amazon.com/`):** consulta únicamente APIs oficiales autorizadas (Amazon PA-API 5.0 con firma AWS SigV4 o Google Custom Search JSON API con `siteSearch=amazon.com`), valida marca/color/modelo con `validate_amazon_match` y guarda WebP HD (`1000×1000`) en `assets/products/amz_<CODIGO>.webp`. Nunca sobrescribe `web`, `drive` ni `amazon`. |
| `scripts/update_prices_ci.py` | Sincronizador rápido cada 5 minutos: descarga `PRECIOS_ACTUALIZADOS_KRASH.csv` desde Drive, actualiza precios/stock/promociones, aplica categorizador, resuelve artículos nuevos o sin foto en orden estricto (`krash-depot.com` → `amazon.com` → Internet local), ejecuta `audit_images.py` y solo escribe si hubo cambios reales. |
| `scripts/sync_catalog.py` | Sincronizador local completo de extremo a extremo (CSV + `krash-depot.com` + Drive + Amazon + Internet + auditoría). |
| `scripts/audit_images.py` | Guardián automático de 4 capas (`--strict`, `--fix`, `--check-cat`): bloquea registros placeholder (`STOCK POR RECIBIR`), códigos bloqueados, archivos faltantes/corruptos, vistas no frontales, incompatibilidad de marca/color/carpeta/slug y cruces de imagen entre categorías distintas. |
| `scripts/build_standalone.py` | Generador opcional de versión 100% autocontenida en un solo `.html` offline con CSS, JS, logos e imágenes locales incrustadas en base64 WebP. |

### 3.4 Flujos de GitHub Actions (`.github/workflows/`)
| Workflow | Disparador | Función |
| :--- | :--- | :--- |
| `auto-sync-catalog.yml` | Cron `*/5 * * * *` (cada 5 min) + manual | Ejecuta `update_prices_ci.py` → `audit_images.py --strict --check-cat` → commit & push automático si hubo cambios. Grupo de concurrencia `catalog-auto-sync`. |
| `daily-sync-drive-images.yml` | Cron `0 10 * * *` (6:00 AM VET diario) + manual | Ejecuta en orden estricto: 1) `sync_web_images_ci.py` (`krash-depot.com`) → 2) `sync_drive_images_ci.py` (Drive) → 3) `fetch_amazon_images.py --limit 60 --skip-if-unconfigured` (`amazon.com`) → 4) `audit_images.py --strict --check-cat` → commit & push. Comparte concurrencia `catalog-auto-sync`. |
| `validate-catalog.yml` | `push` a `main` y `pull_request` | Valida sintaxis Python (`py_compile`), sintaxis JS (`node --check app.js`) y auditoría estricta (`audit_images.py --strict --check-cat`). |

### 3.5 Recursos Visuales (`assets/`)
- `assets/brand/`: Logos oficiales Krash Depot 2026 (`Logo_Krash_2026.png`, `Logo_Krash_2026_web.png`, `Logo_Krash_2026_badge_rojo.png`, `Logo_Krash_2026_favicon.png`).
- `assets/categories/`: 13 iconos WebP de categorías para la vista principal (`promociones`, `linea_blanca`, `video`, `audio`, `tecnologia`, `telefonia`, `hogar_decoracion`, `bodegon`, `cocinas`, `ferreteria`, `linea_hogar`, `papeleria_oficina`, `viaje_recreacion`).
- `assets/products/`: 1,631 imágenes de producto optimizadas en `.webp` (Drive `<file_id>.webp`, Internet `inet_<CODIGO>.webp`, Amazon `amz_<CODIGO>.webp`).

---

## 4. Lógica de Negocio y Reglas Clave Implementadas

### 4.1 Orden Estricto de Prioridad de Imágenes
1. **Prioridad 0 (Control manual):** `data/image_overrides.json` (`verified_overrides`). Nunca se sobrescribe automáticamente.
2. **Prioridad 1:** `https://www.krash-depot.com/` (`src = "web"`). Tienda oficial con foto principal y galería de hasta 5 imágenes.
3. **Prioridad 2:** Carpetas de Google Drive (`src = "drive"`):
   - `CATALOGO FICHAS` (`1LeZ4u9NxIk5S_D5TlALZ3NUVqTuZZ4La`, propiedad de terceros / Sankey).
   - `IMAGENES CATALOGO` (`1-hbGzlGZu6WQ5Q6oNLKIrjBTSwocF-DG`, pública de solo lectura, propiedad de Krash Depot).
4. **Prioridad 3:** `https://www.amazon.com/` (`src = "amazon"`), mediante APIs oficiales autorizadas (PA-API 5.0 o Google Custom Search restringido a `amazon.com`).
5. **Prioridad 4 (Última opción):** Internet general verificada (`data/internet_images.json`, `src = "internet"`).

### 4.2 Guardián de Integridad de Imágenes (4 Capas)
- **Emparejamiento estricto:** prohibidos los recortes ciegos de modelo (como `nmod[3:]`) y los tokens puramente numéricos en Drive; en web se exige coincidencia exacta por segmentos del slug.
- **Validación semántica:** verifica marcas compatibles (con protección contra falsos positivos como `PARA ACER/HIERRO` y `BLACK & DECKER`), colores opuestos, carpeta Drive vs tipo de producto, prohibición de vistas traseras/laterales y prohibición de fotos en registros internos (`STOCK POR RECIBIR`).
- **Anti-cruce entre categorías:** bloquea cualquier imagen compartida por artículos de categorías distintas salvo excepción documentada en `allowed_exceptions`.
- **Compuerta obligatoria en CI:** cualquier error detiene la publicación antes de hacer `git push`.

### 4.3 Experiencia Móvil y Carrito de Cotización (`app.js`)
- **Botón Atrás en móvil (History API):** cada transición (Inicio → Categoría → Sublínea → Búsqueda → Paginación → Modal de producto / Drawer de cotización / Menú lateral móvil) sincroniza el estado en `window.history` preservando el scroll y regresando a la vista anterior al pulsar Atrás en el teléfono.
- **Autolimpieza de cotización (20 minutos):** persiste en `localStorage` (`krash_catalog_quote_v1` y `krash_catalog_quote_expires_v1`). Si no se envía por WhatsApp en 20 minutos, limpia automáticamente el carrito (con temporizador activo, cuenta regresiva visible en el drawer y validación al volver a la pestaña/foco/recarga). Al hacer clic en **Enviar por WhatsApp**, también se vacía el carrito y se cierra el drawer automáticamente.

---

## 5. Integraciones, Fuentes Externas y Secretos en GitHub

| Recurso / Secreto | Estado actual | Uso |
| :--- | :--- | :--- |
| CSV Maestro (`1nxitwE3crrP7XPcf4qvWBzlCPawWOunb`) | Activo (público lectura) | Precios y stock cada 5 minutos. |
| `IMAGENES CATALOGO` (`1-hbGzlGZu6WQ5Q6oNLKIrjBTSwocF-DG`) | Activo (público lectura) | Indexado diario en GitHub Actions vía `GDRIVE_API_KEY`. |
| `CATALOGO FICHAS` (`1LeZ4u9NxIk5S_D5TlALZ3NUVqTuZZ4La`) | Privado (tercero) | Indexable localmente vía `gdrive` CLI o en CI si se agregan secretos OAuth2 (`GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET`, `GDRIVE_REFRESH_TOKEN`). |
| Secreto `GDRIVE_API_KEY` | **Configurado en GitHub** | Autentica lectura diaria de carpetas públicas de Drive en CI. |
| Secretos Amazon / Google CSE (`GOOGLE_CSE_CX` o `AMAZON_*`) | Opcionales (pendientes) | Activan búsqueda automática en `amazon.com` (Prioridad 3). |

> **Seguridad:** Ninguna credencial, token o API key se almacena en el repositorio ni en los respaldos. Todos los secretos viven exclusivamente en GitHub Actions Secrets (`Settings → Secrets and variables → Actions`).

---

## 6. Procedimiento de Restauración (Disaster Recovery)

### Opción A — Restaurar desde etiqueta Git en GitHub (más rápida)
```bash
git clone https://github.com/Leojose18/CATALOGO-KRASH.git
cd CATALOGO-KRASH
git checkout backup-2026-12-09
# Para restaurar la rama main exactamente a este punto:
git checkout -B main backup-2026-12-09
git push --force-with-lease origin main
```

### Opción B — Restaurar desde el archivo ZIP en Google Drive
1. Descargar `CATALOGO-KRASH_respaldo_2026-12-09.zip` desde la carpeta **`RESPALDOS CATALOGO KRASH`** en Google Drive.
2. Descomprimir en un repositorio vacío y publicar en la rama `main` de GitHub con GitHub Pages habilitado (`Deploy from a branch: main / root`, dominio personalizado `catalogo.krash-depot.com`).
3. Reconfigurar el secreto `GDRIVE_API_KEY` en **Settings → Secrets and variables → Actions** y verificar ejecutando:
   ```bash
   python3 scripts/audit_images.py --strict --check-cat
   ```
