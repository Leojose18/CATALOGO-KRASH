# Catálogo Digital — Krash Depot

Catálogo digital interactivo conectado a la lista oficial de precios en Google Drive (`PRECIOS_ACTUALIZADOS_KRASH.csv`), con búsqueda automática de imágenes siguiendo el orden de prioridad: **1) [https://www.krash-depot.com/](https://www.krash-depot.com/)**, **2) Carpetas de Google Drive (`CATALOGO FICHAS` e `IMAGENES CATALOGO`)**, **3) [https://www.amazon.com/](https://www.amazon.com/)** y **4) Internet (última opción)**.

## Fuentes de Datos

- **Lista de precios (CSV):** [PRECIOS_ACTUALIZADOS_KRASH.csv](https://drive.google.com/file/d/1nxitwE3crrP7XPcf4qvWBzlCPawWOunb/view)
- **Prioridad 1 — Tienda oficial web:** [https://www.krash-depot.com/](https://www.krash-depot.com/)
- **Prioridad 2 — Carpetas de imágenes (Google Drive):** [CATALOGO FICHAS](https://drive.google.com/drive/folders/1LeZ4u9NxIk5S_D5TlALZ3NUVqTuZZ4La) e [IMAGENES CATALOGO](https://drive.google.com/drive/folders/1-hbGzlGZu6WQ5Q6oNLKIrjBTSwocF-DG)
- **Prioridad 3 — Amazon.com:** [https://www.amazon.com/](https://www.amazon.com/) (`data/amazon_images.json`)
- **Prioridad 4 — Internet (última opción):** `data/internet_images.json`

## Funcionalidades

- Búsqueda instantánea por **modelo**, **descripción** o **código** (atajo `/`).
- Navegación por **categorías** con contadores en vivo.
- Filtros rápidos: **Solo disponibles (Stock > 0)**, **Solo con imagen**, **Fuente de imagen** (`krash-depot.com` / Google Drive / Amazon.com / Internet / Sin imagen) y ordenamiento por precio, descripción o modelo.
- **Vista en cuadrícula** y **vista en lista**.
- **Modal de detalle** con galería de imágenes, copiado rápido de modelo y enlace directo a la ficha en `krash-depot.com` cuando aplica.
- **Armador de Cotización ("Mi Cotización")** con cálculo de total estimado, copia de texto formateado y envío directo por **WhatsApp**.

## Cómo actualizar el catálogo

Ejecuta el script de sincronización (requiere `gdrive` autenticado y Python 3 + Pillow):

```bash
python3 scripts/sync_catalog.py
```

El script:
1. Descarga la última versión de `PRECIOS_ACTUALIZADOS_KRASH.csv` desde Google Drive.
2. Busca primero imágenes válidas en `https://www.krash-depot.com/` a través de su sitemap y fichas.
3. Para artículos sin imagen en `krash-depot.com`, indexa `CATALOGO FICHAS` e `IMAGENES CATALOGO` en Google Drive y optimiza a `.webp` en `assets/products/`.
4. Para artículos aún sin imagen, consulta `https://www.amazon.com/` (`data/amazon_images.json`) y, como última opción, Internet (`data/internet_images.json`).
5. Audita con `scripts/audit_images.py` y regenera `data/catalog.json`.

## Proceso de Control y Auditoría de Imágenes

Para evitar fotos cruzadas, modelos mal emparejados, marcas/colores incompatibles o archivos rotos, el catálogo cuenta con un **proceso automático de 4 capas**:

1. **Emparejamiento estricto y prohibición absoluta de fotos con precios** en `scripts/sync_catalog.py`, `scripts/sync_drive_images_ci.py`, `scripts/cache_web_images.py`, `scripts/sync_internet_images_ci.py` y `scripts/update_prices_ci.py`:
   - **Nunca se seleccionan fotos con precios ni flyers promocionales**: se bloquean tanto por nombre/ruta/URL (`Promo`, `Cashea`, `Crediscore`, `Cuotas`, `Hist`, `Feed`, `Oferta`, `Descuento`, `$`) como por inspección visual **OCR (`tesseract-ocr`)** sobre cada imagen principal y de galería (incluyendo detección de texto blanco invertido sobre etiquetas de precio rojas/amarillas).
   - En Google Drive se exigen tokens alfanuméricos completos (letras + dígitos) y se valida coherencia de carpeta/marca (por ejemplo, `CATALOGO FICHAS` solo aplica a artículos Sankey y cada subcarpeta exige coincidencia de tipo de producto).
   - En `krash-depot.com` se exige coincidencia exacta por segmentos del slug y se excluyen registros internos (`STOCK POR RECIBIR`) y banners promocionales compartidos entre categorías.
   - En CI nunca se heredan fotos por códigos de barras genéricos ni se sobrescriben productos limpiados o verificados manualmente.
2. **Registro oficial de control (`data/image_overrides.json`)**:
   - `verified_overrides`: fotos verificadas manualmente con máxima prioridad (nunca serán sobrescritas por sincronizaciones automáticas).
   - `blocked_codes` / `blocked_drive_ids`: artículos o archivos bloqueados para impedir que una colisión conocida reaparezca.
   - `allowed_exceptions`: excepciones válidas documentadas (ej. variantes de color/bundle o typos conocidos del ERP).
3. **Auditor automático (`scripts/audit_images.py`)**:
   - Se ejecuta automáticamente dentro de `sync_catalog.py` y `update_prices_ci.py` antes de escribir `data/catalog.json`.
   - También puede correrse manualmente en cualquier momento:
     ```bash
     # Verificación estricta de imágenes + categorías (falla con código 1 si detecta errores)
     python3 scripts/audit_images.py --strict --check-cat

     # Limpieza automática de conflictos detectados y reaplicación de overrides verificados
     python3 scripts/audit_images.py --fix
     ```
4. **Compuertas obligatorias en GitHub Actions**:
   - `.github/workflows/auto-sync-catalog.yml`: ejecuta `python3 scripts/audit_images.py --strict --check-cat` antes de publicar cada actualización cada 5 minutos. Si aparece algún error de imagen, **bloquea la publicación**.
   - `.github/workflows/validate-catalog.yml`: valida automáticamente cada `push` a `main` y cada `pull_request`.

### Cómo corregir una imagen incorrecta en 3 pasos
1. Si existe la foto correcta HD, guárdala optimizada en `assets/products/inet_<CODIGO>.webp`, regístrala en `data/image_overrides.json` bajo `verified_overrides` (y en `data/internet_images.json` si proviene de Internet).
2. Si aún no existe foto correcta, agrega el código en `data/image_overrides.json` bajo `blocked_codes` con el motivo.
3. Ejecuta `python3 scripts/audit_images.py --fix` seguido de `python3 scripts/audit_images.py --strict --check-cat` para verificar **0 errores** antes de publicar.

## Sincronización Diaria de Imágenes

El workflow `.github/workflows/daily-sync-drive-images.yml` se ejecuta **todos los días a las 6:00 AM hora Venezuela (10:00 UTC)** (y también puede lanzarse manualmente desde la pestaña **Actions** en GitHub) respetando el orden estricto de prioridad:
1. **`https://www.krash-depot.com/`** (`scripts/sync_web_images_ci.py`) — Prioridad 1
2. **Carpetas de Google Drive** (`CATALOGO FICHAS` e `IMAGENES CATALOGO`, `scripts/sync_drive_images_ci.py`) — Prioridad 2
3. **`https://www.amazon.com/`** (`scripts/fetch_amazon_images.py` + `data/amazon_images.json`) — Prioridad 3
4. **Internet general** (`data/internet_images.json`) — Última opción (Prioridad 4)

*(Los overrides verificados manualmente en `data/image_overrides.json` siempre se preservan por encima de cualquier automatización para evitar regresiones.)*

### Configuración de credenciales de Google Drive en GitHub (una sola vez)
Agrega en el repositorio (**Settings → Secrets and variables → Actions**) **una** de estas opciones:

- **Opción A — OAuth2 (recomendada si `CATALOGO FICHAS` es compartida por terceros):**
  - `GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET` y `GDRIVE_REFRESH_TOKEN` (con alcance `https://www.googleapis.com/auth/drive.readonly`).
- **Opción B — Cuenta de Servicio (Service Account):**
  - `GDRIVE_SERVICE_ACCOUNT_JSON` (JSON completo de la cuenta de servicio de Google Cloud con Drive API habilitada) y compartir las carpetas de Drive con el correo de la cuenta de servicio en modo *Lector*.
- **Opción C — API Key (si las carpetas se comparten como públicas con enlace):**
  - `GDRIVE_API_KEY`.

### Configuración de búsqueda automática en Amazon.com (Prioridad 3)

Como Amazon.com bloquea el scraping HTML directo desde servidores en la nube (`HTTP 503`), la búsqueda automática utiliza únicamente **APIs oficiales**. Para activarla en GitHub Actions, agrega en **Settings → Secrets and variables → Actions** una de estas dos opciones:
- **Amazon Product Advertising API 5.0 (PA-API 5.0):** `AMAZON_ACCESS_KEY`, `AMAZON_SECRET_KEY` y `AMAZON_PARTNER_TAG`.
- **Google Custom Search JSON API restringida a `amazon.com`:** `GOOGLE_CSE_CX` (ID de buscador programable en Google Programmable Search) y `GOOGLE_CSE_API_KEY` (o activa *Custom Search API* en la misma `GDRIVE_API_KEY` existente).




