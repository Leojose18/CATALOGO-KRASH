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
