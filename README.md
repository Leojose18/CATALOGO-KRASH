# Catálogo Digital — Krash Depot

Catálogo digital interactivo conectado a la lista oficial de precios en Google Drive (`PRECIOS_ACTUALIZADOS_KRASH.csv`), con búsqueda automática de imágenes en la carpeta de Google Drive (`CATALOGO FICHAS`) y respaldo automático en [https://www.krash-depot.com/](https://www.krash-depot.com/).

## Fuentes de Datos

- **Lista de precios (CSV):** [PRECIOS_ACTUALIZADOS_KRASH.csv](https://drive.google.com/file/d/1nxitwE3crrP7XPcf4qvWBzlCPawWOunb/view)
- **Carpeta de imágenes (Google Drive):** [Carpeta de Fichas](https://drive.google.com/drive/folders/1LeZ4u9NxIk5S_D5TlALZ3NUVqTuZZ4La)
- **Respaldo web de imágenes:** [https://www.krash-depot.com/](https://www.krash-depot.com/)

## Funcionalidades

- Búsqueda instantánea por **modelo**, **descripción** o **código** (atajo `/`).
- Navegación por **categorías** con contadores en vivo.
- Filtros rápidos: **Solo disponibles (Stock > 0)**, **Solo con imagen**, **Fuente de imagen** (Google Drive / `krash-depot.com` / Sin imagen) y ordenamiento por precio, descripción o modelo.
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
2. Indexa todas las carpetas de `CATALOGO FICHAS` en Drive priorizando las más recientes.
3. Descarga y optimiza a `.webp` las imágenes coincidentes en `assets/products/` (evitando bloqueos de permisos de Drive en el navegador).
4. Para cualquier artículo sin imagen en Drive, consulta el sitemap y fichas de `https://www.krash-depot.com/`.
5. Regenera `data/catalog.json`.

## Proceso de Control y Auditoría de Imágenes

Para evitar fotos cruzadas, modelos mal emparejados, marcas/colores incompatibles o archivos rotos, el catálogo cuenta con un **proceso automático de 4 capas**:

1. **Emparejamiento estricto (sin recortes ciegos)** en `scripts/sync_catalog.py` y `scripts/update_prices_ci.py`:
   - En Google Drive se exigen tokens alfanuméricos completos (letras + dígitos) y se valida coherencia de carpeta/marca (por ejemplo, `CATALOGO FICHAS` solo aplica a artículos Sankey y cada subcarpeta exige coincidencia de tipo de producto).
   - En `krash-depot.com` se exige coincidencia exacta por segmentos del slug y se excluyen registros internos (`STOCK POR RECIBIR`).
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

## Sincronización Diaria de Imágenes desde Google Drive

El workflow `.github/workflows/daily-sync-drive-images.yml` ejecuta `scripts/sync_drive_images_ci.py` **todos los días a las 6:00 AM hora Venezuela (10:00 UTC)** (y también puede lanzarse manualmente desde la pestaña **Actions** en GitHub) para indexar `CATALOGO FICHAS` e `IMAGENES CATALOGO`, descargar únicamente imágenes nuevas en WebP, auditarlas con `audit_images.py --strict` y publicarlas automáticamente.

### Configuración de credenciales en GitHub (una sola vez)
Como ambas carpetas de Drive son privadas, agrega en el repositorio (**Settings → Secrets and variables → Actions**) **una** de estas opciones:

- **Opción A — OAuth2 (recomendada si `CATALOGO FICHAS` es compartida por terceros):**
  - `GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET` y `GDRIVE_REFRESH_TOKEN` (con alcance `https://www.googleapis.com/auth/drive.readonly`).
- **Opción B — Cuenta de Servicio (Service Account):**
  - `GDRIVE_SERVICE_ACCOUNT_JSON` (JSON completo de la cuenta de servicio de Google Cloud con Drive API habilitada) y compartir las carpetas de Drive con el correo de la cuenta de servicio en modo *Lector*.
- **Opción C — API Key (solo si las carpetas se comparten como públicas con enlace):**
  - `GDRIVE_API_KEY`.

## Búsqueda Prioritaria de Imágenes en Amazon.com (antes de la web general)

El orden de resolución de imágenes del catálogo es:
1. **Overrides verificados manualmente** (`data/image_overrides.json`)
2. **Google Drive** (`CATALOGO FICHAS` e `IMAGENES CATALOGO`)
3. **Amazon.com** (`scripts/fetch_amazon_images.py` + `data/amazon_images.json`)
4. **`krash-depot.com`** (respaldo web)
5. **Internet general** (`data/internet_images.json`)

Como Amazon.com bloquea el scraping HTML directo desde servidores en la nube (`HTTP 503`), la búsqueda automática utiliza únicamente **APIs oficiales**. Para activarla en GitHub Actions, agrega en **Settings → Secrets and variables → Actions** una de estas dos opciones:
- **Amazon Product Advertising API 5.0 (PA-API 5.0):** `AMAZON_ACCESS_KEY`, `AMAZON_SECRET_KEY` y `AMAZON_PARTNER_TAG`.
- **Google Custom Search JSON API restringida a `amazon.com`:** `GOOGLE_CSE_CX` (ID de buscador programable en Google Programmable Search) y `GOOGLE_CSE_API_KEY` (o activa *Custom Search API* en la misma `GDRIVE_API_KEY` existente).



