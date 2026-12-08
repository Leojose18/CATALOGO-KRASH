(() => {
  "use strict";

  const PAGE_SIZE = 48;
  const AUTO_REFRESH_MS = 5 * 60 * 1000;
  const QUOTE_STORAGE_KEY = "krash_catalog_quote_v1";

  const CATEGORY_ORDER = [
    "Línea Blanca",
    "Video y TV",
    "Audio y Sonido",
    "Computación",
    "Gaming",
    "Telefonía y Accesorios",
    "Lencería y Decoración",
    "Muebles",
    "Bodegón",
    "Cocina",
    "Ferretería",
    "Hogar y Electrodomésticos",
    "Automotriz",
    "Nacionales y Varios",
    "Empaques y Suministros",
    "Consumibles",
    "Activos y Otros",
    "Otros",
  ];

  const CATEGORY_ICONS = {
    "Todas": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.2"/><rect x="14" y="3" width="7" height="7" rx="1.2"/><rect x="3" y="14" width="7" height="7" rx="1.2"/><rect x="14" y="14" width="7" height="7" rx="1.2"/></svg>',
    "Línea Blanca": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2"/><line x1="4" y1="7" x2="20" y2="7"/><circle cx="12" cy="14" r="4"/><circle cx="12" cy="14" r="1.5"/></svg>',
    "Video y TV": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="14" rx="2"/><polyline points="17 2 12 6 7 2"/></svg>',
    "Audio y Sonido": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>',
    "Computación": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/></svg>',
    "Gaming": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="12" rx="4"/><path d="M6 12h4M8 10v4"/><circle cx="15.5" cy="11" r="1"/><circle cx="17.5" cy="13" r="1"/></svg>',
    "Telefonía y Accesorios": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="2" width="12" height="20" rx="2.5"/><line x1="11" y1="18" x2="13" y2="18"/></svg>',
    "Lencería y Decoración": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11V7a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v4"/><path d="M2 11h20v6a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-6z"/><path d="M6 19v2M18 19v2"/></svg>',
    "Muebles": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M20 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v3"/><path d="M2 11a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-5z"/><path d="M6 18v2M18 18v2"/></svg>',
    "Bodegón": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M8 22h8"/><path d="M12 15v7"/><path d="M7 2h10l-1 7a4 4 0 0 1-8 0L7 2z"/></svg>',
    "Cocina": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="3" y1="8" x2="21" y2="8"/><rect x="7" y="11" width="10" height="7" rx="1"/><circle cx="7" cy="5.5" r="0.8"/><circle cx="11" cy="5.5" r="0.8"/><circle cx="17" cy="5.5" r="0.8"/></svg>',
    "Ferretería": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>',
    "Hogar y Electrodomésticos": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M17 8h1a4 4 0 1 1 0 8h-1"/><path d="M3 8h14v9a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V8z"/><line x1="6" y1="2" x2="6" y2="4"/><line x1="10" y1="2" x2="10" y2="4"/><line x1="14" y1="2" x2="14" y2="4"/></svg>',
    "Automotriz": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M5 17H3v-5l2-5h14l2 5v5h-2"/><circle cx="7.5" cy="17.5" r="2.5"/><circle cx="16.5" cy="17.5" r="2.5"/><line x1="10" y1="17" x2="14" y2="17"/></svg>',
    "default": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg>',
  };

  const state = {
    meta: null,
    products: [],
    filtered: [],
    page: 1,
    query: "",
    category: "Todas",
    inStockOnly: true,
    withImageOnly: false,
    imageSource: "all",
    sort: "featured",
    view: "grid",
    quote: loadQuote(),
    activeProduct: null,
    lastGeneratedAt: null,
  };

  // Referencias DOM
  const els = {
    lastUpdated: document.getElementById("last-updated-label"),
    searchInput: document.getElementById("search-input"),
    searchClear: document.getElementById("search-clear"),
    sidebar: document.getElementById("category-sidebar"),
    sidebarBackdrop: document.getElementById("sidebar-backdrop"),
    sidebarCloseBtn: document.getElementById("sidebar-close-btn"),
    mobileCatsBtn: document.getElementById("mobile-cats-btn"),
    categoriesList: document.getElementById("categories-list"),
    resultsSummary: document.getElementById("results-summary"),
    filterInStock: document.getElementById("filter-instock"),
    filterWithImg: document.getElementById("filter-with-img"),
    filterSource: document.getElementById("filter-source"),
    sortSelect: document.getElementById("sort-select"),
    viewGridBtn: document.getElementById("view-grid-btn"),
    viewListBtn: document.getElementById("view-list-btn"),
    loadingState: document.getElementById("loading-state"),
    emptyState: document.getElementById("empty-state"),
    resetFiltersBtn: document.getElementById("reset-filters-btn"),
    catalogGrid: document.getElementById("catalog-grid"),
    pagination: document.getElementById("pagination"),
    footerStats: document.getElementById("footer-stats"),
    // Modal
    modal: document.getElementById("product-modal"),
    modalCloseBtn: document.getElementById("modal-close-btn"),
    modalImgStage: document.getElementById("modal-img-stage"),
    modalThumbs: document.getElementById("modal-thumbs"),
    modalBadges: document.getElementById("modal-badges"),
    modalTitle: document.getElementById("modal-title"),
    modalPrice: document.getElementById("modal-price"),
    modalStock: document.getElementById("modal-stock"),
    modalModel: document.getElementById("modal-model"),
    copyModelBtn: document.getElementById("copy-model-btn"),
    modalCode: document.getElementById("modal-code"),
    modalCategory: document.getElementById("modal-category"),
    modalSource: document.getElementById("modal-source"),
    modalAddQuote: document.getElementById("modal-add-quote"),
    modalWebLink: document.getElementById("modal-web-link"),
    // Drawer cotización
    quoteOpenBtn: document.getElementById("quote-open-btn"),
    quoteCount: document.getElementById("quote-count"),
    quoteDrawer: document.getElementById("quote-drawer"),
    quoteCloseBtn: document.getElementById("quote-close-btn"),
    quoteSubtitle: document.getElementById("quote-subtitle"),
    quoteItems: document.getElementById("quote-items"),
    quoteTotal: document.getElementById("quote-total"),
    quoteCopyBtn: document.getElementById("quote-copy-btn"),
    quoteWhatsappBtn: document.getElementById("quote-whatsapp-btn"),
    quoteClearBtn: document.getElementById("quote-clear-btn"),
    // Toast
    toast: document.getElementById("toast"),
  };

  let toastTimer = null;
  let searchDebounce = null;
  const productByCode = new Map();

  function loadQuote() {
    try {
      const raw = localStorage.getItem(QUOTE_STORAGE_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch {
      return {};
    }
  }

  function saveQuote() {
    try {
      localStorage.setItem(QUOTE_STORAGE_KEY, JSON.stringify(state.quote));
    } catch {
      // Ignorar si almacenamiento no está disponible
    }
  }

  function normalizeSearch(str) {
    return (str || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function formatPrice(val) {
    if (!val || val <= 0) return "Consultar";
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      minimumFractionDigits: 2,
    }).format(val);
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(message) {
    els.toast.textContent = message;
    els.toast.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      els.toast.classList.add("hidden");
    }, 2400);
  }

  function copyToClipboard(text, label = "Copiado") {
    if (!text) return;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(() => showToast(label));
    } else {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
      showToast(label);
    }
  }

  function getCardImageUrl(url) {
    if (!url) return "";
    // Optimizar tamaño para tarjetas en cuadrícula si proviene de lh3.googleusercontent.com
    if (url.includes("lh3.googleusercontent.com/") && url.endsWith("=w1000")) {
      return url.replace("=w1000", "=w520");
    }
    return url;
  }

  function fallbackSvgMarkup(model) {
    return `
      <div class="card-no-img">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <rect x="3" y="3" width="18" height="18" rx="2"></rect>
          <circle cx="8.5" cy="8.5" r="1.5"></circle>
          <path d="m21 15-5-5L5 21"></path>
        </svg>
        <span class="card-no-img-model">${escapeHtml(model || "SIN MODELO")}</span>
        <span class="card-no-img-label">Imagen no disponible</span>
      </div>
    `;
  }

  async function loadCatalogData(isAutoRefresh = false) {
    try {
      const url = `data/catalog.json?t=${Date.now()}`;
      const res = await fetch(url, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      const newGenAt = data.meta?.generatedAt || null;

      if (isAutoRefresh && newGenAt && newGenAt === state.lastGeneratedAt) {
        return;
      }

      state.meta = data.meta || {};
      state.lastGeneratedAt = newGenAt;
      productByCode.clear();
      state.products = (data.products || []).map((p) => {
        const enriched = {
          ...p,
          _search: normalizeSearch(`${p.m} ${p.d} ${p.c} ${p.cat}`),
          _src: p.src || "none",
        };
        productByCode.set(p.c, enriched);
        return enriched;
      });

      renderMeta();
      renderCategories();
      applyFilters(!isAutoRefresh);
      if (isAutoRefresh) {
        renderQuoteDrawer();
        showToast("Catálogo actualizado con los últimos precios");
      }
      els.loadingState.classList.add("hidden");
    } catch (err) {
      if (!isAutoRefresh) {
        els.loadingState.classList.add("hidden");
        els.resultsSummary.textContent = "Error al cargar data/catalog.json";
        els.emptyState.classList.remove("hidden");
      }
      console.error("Error cargando catálogo:", err);
    }
  }

  async function init() {
    bindEvents();
    updateQuoteBadge();
    await loadCatalogData(false);

    // Actualización automática cada 5 minutos
    setInterval(() => {
      if (document.visibilityState === "visible") {
        loadCatalogData(true);
      }
    }, AUTO_REFRESH_MS);

    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible") {
        loadCatalogData(true);
      }
    });
  }

  function renderMeta() {
    const stats = state.meta?.stats;
    if (state.meta?.generatedAt) {
      const dt = new Date(state.meta.generatedAt);
      const formatted = new Intl.DateTimeFormat("es-VE", {
        day: "2-digit",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
      }).format(dt);
      els.lastUpdated.textContent = `Actualizado ${formatted} · Auto 5 min`;
    } else {
      els.lastUpdated.textContent = "Actualización automática cada 5 min";
    }

    if (stats) {
      const inetPart = stats.withInternetImage
        ? ` + ${stats.withInternetImage.toLocaleString("es-VE")} Internet`
        : "";
      els.footerStats.textContent =
        `${stats.total.toLocaleString("es-VE")} artículos en lista · ` +
        `${stats.inStock.toLocaleString("es-VE")} disponibles · ` +
        `${stats.withDriveImage.toLocaleString("es-VE")} Drive + ` +
        `${stats.withWebImage.toLocaleString("es-VE")} krash-depot.com${inetPart}`;
    }
  }

  function renderCategories() {
    const counts = new Map();
    const base = state.inStockOnly
      ? state.products.filter((p) => p.s > 0)
      : state.products;

    for (const p of base) {
      counts.set(p.cat, (counts.get(p.cat) || 0) + 1);
    }

    const sortedCats = Array.from(counts.entries()).sort((a, b) => {
      const ia = CATEGORY_ORDER.indexOf(a[0]);
      const ib = CATEGORY_ORDER.indexOf(b[0]);
      if (ia !== -1 && ib !== -1) return ia - ib;
      if (ia !== -1) return -1;
      if (ib !== -1) return 1;
      return b[1] - a[1];
    });
    const items = [["Todas", base.length], ...sortedCats];

    els.categoriesList.innerHTML = items
      .map(([cat, count]) => {
        const active = state.category === cat ? " active" : "";
        const label = cat === "Todas" ? "Todos los productos" : cat;
        const icon = CATEGORY_ICONS[cat] || CATEGORY_ICONS.default;
        return `
          <button type="button" class="sidebar-cat-item${active}" data-category="${escapeHtml(cat)}">
            <span class="sidebar-cat-icon" aria-hidden="true">${icon}</span>
            <span class="sidebar-cat-label">${escapeHtml(label)}</span>
            <span class="sidebar-cat-count">${count.toLocaleString("es-VE")}</span>
          </button>
        `;
      })
      .join("");
  }

  function openMobileSidebar() {
    if (!els.sidebar) return;
    els.sidebar.classList.add("open");
    els.sidebarBackdrop?.classList.remove("hidden");
    document.body.style.overflow = "hidden";
  }

  function closeMobileSidebar() {
    if (!els.sidebar) return;
    els.sidebar.classList.remove("open");
    els.sidebarBackdrop?.classList.add("hidden");
    if (els.modal.classList.contains("hidden") && els.quoteDrawer.classList.contains("hidden")) {
      document.body.style.overflow = "";
    }
  }

  function applyFilters(resetPage = true) {
    const qTerms = normalizeSearch(state.query).trim().split(/\s+/).filter(Boolean);

    let list = state.products.filter((p) => {
      if (state.inStockOnly && !(p.s > 0)) return false;
      if (state.withImageOnly && !p.img) return false;
      if (state.category !== "Todas" && p.cat !== state.category) return false;
      if (state.imageSource !== "all" && p._src !== state.imageSource) return false;
      if (qTerms.length > 0) {
        for (let i = 0; i < qTerms.length; i++) {
          if (!p._search.includes(qTerms[i])) return false;
        }
      }
      return true;
    });

    // Ordenamiento
    switch (state.sort) {
      case "price-asc":
        list.sort((a, b) => (a.p || 9999999) - (b.p || 9999999));
        break;
      case "price-desc":
        list.sort((a, b) => (b.p || 0) - (a.p || 0));
        break;
      case "name-asc":
        list.sort((a, b) => a.d.localeCompare(b.d, "es"));
        break;
      case "model-asc":
        list.sort((a, b) => (a.m || "").localeCompare(b.m || "", "es"));
        break;
      case "featured":
      default:
        list.sort((a, b) => {
          const imgDiff = (b.img ? 1 : 0) - (a.img ? 1 : 0);
          if (imgDiff !== 0) return imgDiff;
          const stockDiff = (b.s > 0 ? 1 : 0) - (a.s > 0 ? 1 : 0);
          if (stockDiff !== 0) return stockDiff;
          return a.d.localeCompare(b.d, "es");
        });
        break;
    }

    state.filtered = list;
    if (resetPage) state.page = 1;
    renderCatalog();
  }

  function renderCatalog() {
    const total = state.filtered.length;
    const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    if (state.page > totalPages) state.page = totalPages;

    const start = (state.page - 1) * PAGE_SIZE;
    const end = Math.min(start + PAGE_SIZE, total);
    const slice = state.filtered.slice(start, end);

    if (total === 0) {
      els.resultsSummary.innerHTML = `<strong>0</strong> artículos encontrados`;
      els.catalogGrid.innerHTML = "";
      els.emptyState.classList.remove("hidden");
      els.pagination.classList.add("hidden");
      return;
    }

    els.emptyState.classList.add("hidden");
    els.resultsSummary.innerHTML =
      `Mostrando <strong>${start + 1}–${end}</strong> de <strong>${total.toLocaleString("es-VE")}</strong> artículos`;

    els.catalogGrid.classList.toggle("list-view", state.view === "list");

    const html = slice.map((p) => renderProductCard(p)).join("");
    els.catalogGrid.innerHTML = html;

    // Manejo de error si alguna imagen remota falla al cargar
    els.catalogGrid.querySelectorAll("img[data-fallback-model]").forEach((img) => {
      img.addEventListener("error", () => {
        const model = img.getAttribute("data-fallback-model") || "";
        const wrap = img.parentElement;
        if (wrap) {
          img.remove();
          wrap.insertAdjacentHTML("beforeend", fallbackSvgMarkup(model));
        }
      }, { once: true });
    });

    renderPagination(totalPages);
  }

  function renderProductCard(p) {
    const inQuote = Boolean(state.quote[p.c]);
    const qty = state.quote[p.c] || 0;
    const srcBadge =
      p._src === "drive"
        ? `<span class="badge badge-drive">Drive</span>`
        : p._src === "web"
        ? `<span class="badge badge-web">Web</span>`
        : p._src === "internet"
        ? `<span class="badge badge-internet">Internet</span>`
        : `<span></span>`;

    const stockBadge =
      p.s > 0
        ? `<span class="badge badge-stock-ok">Disp. (${Math.floor(p.s)})</span>`
        : `<span class="badge badge-stock-out">Agotado</span>`;

    const mediaHtml = p.img
      ? `<img src="${escapeHtml(getCardImageUrl(p.img))}" alt="${escapeHtml(p.d)}" loading="lazy" decoding="async" data-fallback-model="${escapeHtml(p.m)}" />`
      : fallbackSvgMarkup(p.m);

    const priceHtml =
      p.p > 0
        ? `<span class="card-price">${formatPrice(p.p)}</span>`
        : `<span class="card-price-na">Consultar</span>`;

    return `
      <article class="product-card" data-code="${escapeHtml(p.c)}">
        <div class="card-media" data-action="open-modal" data-code="${escapeHtml(p.c)}">
          <div class="card-badges">
            ${srcBadge}
            ${stockBadge}
          </div>
          ${mediaHtml}
        </div>
        <div class="card-body">
          <div class="list-info">
            <div class="card-cat">${escapeHtml(p.cat)}</div>
            <h3 class="card-title" data-action="open-modal" data-code="${escapeHtml(p.c)}" title="${escapeHtml(p.d)}">
              ${escapeHtml(p.d)}
            </h3>
            <div class="card-model-row">
              <button type="button" class="model-chip" data-action="copy-model" data-model="${escapeHtml(p.m)}" title="Clic para copiar modelo">
                <span>${escapeHtml(p.m || p.c)}</span>
              </button>
            </div>
          </div>
          <div class="card-footer">
            ${priceHtml}
            <button type="button" class="card-quote-btn${inQuote ? " in-quote" : ""}" data-action="add-quote" data-code="${escapeHtml(p.c)}">
              ${inQuote ? `En lista (${qty})` : "+ Cotizar"}
            </button>
          </div>
        </div>
      </article>
    `;
  }

  function renderPagination(totalPages) {
    if (totalPages <= 1) {
      els.pagination.classList.add("hidden");
      return;
    }
    els.pagination.classList.remove("hidden");

    const current = state.page;
    const pages = [];
    pages.push(1);
    if (current > 3) pages.push("...");
    for (let i = Math.max(2, current - 1); i <= Math.min(totalPages - 1, current + 1); i++) {
      pages.push(i);
    }
    if (current < totalPages - 2) pages.push("...");
    if (totalPages > 1) pages.push(totalPages);

    let html = `<button type="button" class="page-btn" data-page="${current - 1}" ${current === 1 ? "disabled" : ""}>Anterior</button>`;
    for (const p of pages) {
      if (p === "...") {
        html += `<span class="page-ellipsis">…</span>`;
      } else {
        html += `<button type="button" class="page-btn${p === current ? " active" : ""}" data-page="${p}">${p}</button>`;
      }
    }
    html += `<button type="button" class="page-btn" data-page="${current + 1}" ${current === totalPages ? "disabled" : ""}>Siguiente</button>`;
    els.pagination.innerHTML = html;
  }

  /* ========================================================================
     Modal de Detalle
     ======================================================================== */

  function openModal(code) {
    const p = productByCode.get(code);
    if (!p) return;
    state.activeProduct = p;

    // Imágenes (principal + galería si proviene de krash-depot.com)
    const allImgs = p.img ? [p.img, ...(p.gal || [])] : [];
    setModalImage(allImgs[0], p.d, p.m);

    if (allImgs.length > 1) {
      els.modalThumbs.classList.remove("hidden");
      els.modalThumbs.innerHTML = allImgs
        .map(
          (u, idx) => `
          <button type="button" class="modal-thumb${idx === 0 ? " active" : ""}" data-img="${escapeHtml(u)}">
            <img src="${escapeHtml(getCardImageUrl(u))}" alt="Vista ${idx + 1}" />
          </button>
        `
        )
        .join("");
    } else {
      els.modalThumbs.classList.add("hidden");
      els.modalThumbs.innerHTML = "";
    }

    const srcLabel =
      p._src === "drive"
        ? "Google Drive (Catálogo Fichas)"
        : p._src === "web"
        ? "krash-depot.com (Respaldo Web)"
        : p._src === "internet"
        ? "Internet (Modelo + Marca verificados)"
        : "Sin imagen registrada";

    els.modalBadges.innerHTML = `
      ${p._src === "drive" ? `<span class="badge badge-drive">Imagen Google Drive</span>` : ""}
      ${p._src === "web" ? `<span class="badge badge-web">Imagen krash-depot.com</span>` : ""}
      ${p._src === "internet" ? `<span class="badge badge-internet">Imagen Internet</span>` : ""}
      ${p.s > 0 ? `<span class="badge badge-stock-ok">Disponible</span>` : `<span class="badge badge-stock-out">Sin stock</span>`}
    `;

    els.modalTitle.textContent = p.d;
    els.modalPrice.textContent = formatPrice(p.p);
    els.modalStock.textContent = p.s > 0 ? `${Math.floor(p.s)} unid. en stock` : "Agotado";
    els.modalModel.textContent = p.m || "—";
    els.modalCode.textContent = p.c || "—";
    els.modalCategory.textContent = p.cat || "—";
    els.modalSource.textContent = srcLabel;

    if (p.url) {
      els.modalWebLink.href = p.url;
      els.modalWebLink.textContent =
        p._src === "web" ? "Ver en krash-depot.com ↗" : "Ver referencia en Internet ↗";
      els.modalWebLink.classList.remove("hidden");
    } else {
      els.modalWebLink.classList.add("hidden");
    }

    updateModalQuoteButton();
    els.modal.classList.remove("hidden");
    document.body.style.overflow = "hidden";
  }

  function setModalImage(url, alt, model) {
    if (!url) {
      els.modalImgStage.innerHTML = fallbackSvgMarkup(model);
      return;
    }
    els.modalImgStage.innerHTML = `<img src="${escapeHtml(url)}" alt="${escapeHtml(alt)}" />`;
    const img = els.modalImgStage.querySelector("img");
    if (img) {
      img.addEventListener("error", () => {
        els.modalImgStage.innerHTML = fallbackSvgMarkup(model);
      }, { once: true });
    }
  }

  function closeModal() {
    els.modal.classList.add("hidden");
    state.activeProduct = null;
    if (els.quoteDrawer.classList.contains("hidden")) {
      document.body.style.overflow = "";
    }
  }

  function updateModalQuoteButton() {
    if (!state.activeProduct) return;
    const qty = state.quote[state.activeProduct.c] || 0;
    els.modalAddQuote.textContent =
      qty > 0 ? `Agregar otro (en cotización: ${qty})` : "Agregar a mi cotización";
  }

  /* ========================================================================
     Cotización (Drawer)
     ======================================================================== */

  function addToQuote(code, delta = 1) {
    const current = state.quote[code] || 0;
    const next = current + delta;
    if (next <= 0) {
      delete state.quote[code];
    } else {
      state.quote[code] = next;
    }
    saveQuote();
    updateQuoteBadge();
    renderQuoteDrawer();
    updateModalQuoteButton();

    // Actualizar botón en tarjeta visible sin re-renderizar toda la grilla
    const cardBtn = els.catalogGrid.querySelector(`button[data-action="add-quote"][data-code="${CSS.escape(code)}"]`);
    if (cardBtn) {
      if (state.quote[code]) {
        cardBtn.classList.add("in-quote");
        cardBtn.textContent = `En lista (${state.quote[code]})`;
      } else {
        cardBtn.classList.remove("in-quote");
        cardBtn.textContent = "+ Cotizar";
      }
    }
  }

  function updateQuoteBadge() {
    const totalUnits = Object.values(state.quote).reduce((acc, n) => acc + n, 0);
    els.quoteCount.textContent = String(totalUnits);
  }

  function renderQuoteDrawer() {
    const entries = Object.entries(state.quote)
      .map(([code, qty]) => ({ product: productByCode.get(code), qty }))
      .filter((x) => x.product);

    const totalUnits = entries.reduce((acc, x) => acc + x.qty, 0);
    const totalAmount = entries.reduce((acc, x) => acc + (x.product.p || 0) * x.qty, 0);

    els.quoteSubtitle.textContent = `${totalUnits} ${totalUnits === 1 ? "artículo seleccionado" : "artículos seleccionados"}`;
    els.quoteTotal.textContent = formatPrice(totalAmount);

    if (entries.length === 0) {
      els.quoteItems.innerHTML = `
        <div class="quote-empty">
          Aún no has agregado artículos.<br/>
          Haz clic en <strong>+ Cotizar</strong> en cualquier producto para armar tu lista.
        </div>
      `;
      return;
    }

    els.quoteItems.innerHTML = entries
      .map(({ product: p, qty }) => {
        const thumb = p.img
          ? `<img src="${escapeHtml(getCardImageUrl(p.img))}" alt="${escapeHtml(p.d)}" />`
          : `<span style="font-size:0.65rem;color:#888;font-weight:700;">SIN FOTO</span>`;
        return `
          <div class="quote-item">
            <div class="quote-item-thumb">${thumb}</div>
            <div class="quote-item-info">
              <p class="quote-item-title">${escapeHtml(p.d)}</p>
              <div class="quote-item-meta">${escapeHtml(p.m || p.c)}</div>
              <div class="quote-item-price">${formatPrice(p.p)} × ${qty}</div>
            </div>
            <div class="qty-controls">
              <button type="button" class="qty-btn" data-qty-code="${escapeHtml(p.c)}" data-delta="-1" aria-label="Restar">−</button>
              <span class="qty-val">${qty}</span>
              <button type="button" class="qty-btn" data-qty-code="${escapeHtml(p.c)}" data-delta="1" aria-label="Sumar">+</button>
            </div>
          </div>
        `;
      })
      .join("");
  }

  function buildQuoteText() {
    const entries = Object.entries(state.quote)
      .map(([code, qty]) => ({ product: productByCode.get(code), qty }))
      .filter((x) => x.product);
    if (entries.length === 0) return "";

    let total = 0;
    const lines = ["*Cotización — Catálogo Digital Krash Depot*", ""];
    entries.forEach(({ product: p, qty }, idx) => {
      const sub = (p.p || 0) * qty;
      total += sub;
      lines.push(`${idx + 1}. ${p.d}`);
      lines.push(`   Modelo: ${p.m || p.c} | Cant: ${qty} | Unit: ${formatPrice(p.p)} | Sub: ${formatPrice(sub)}`);
    });
    lines.push("");
    lines.push(`*Total estimado: ${formatPrice(total)}*`);
    return lines.join("\n");
  }

  function openQuoteDrawer() {
    renderQuoteDrawer();
    els.quoteDrawer.classList.remove("hidden");
    document.body.style.overflow = "hidden";
  }

  function closeQuoteDrawer() {
    els.quoteDrawer.classList.add("hidden");
    if (els.modal.classList.contains("hidden")) {
      document.body.style.overflow = "";
    }
  }

  /* ========================================================================
     Eventos
     ======================================================================== */

  function bindEvents() {
    // Búsqueda con debounce suave
    els.searchInput.addEventListener("input", () => {
      const val = els.searchInput.value;
      els.searchClear.classList.toggle("hidden", !val);
      clearTimeout(searchDebounce);
      searchDebounce = setTimeout(() => {
        state.query = val;
        applyFilters(true);
      }, 140);
    });

    els.searchClear.addEventListener("click", () => {
      els.searchInput.value = "";
      els.searchClear.classList.add("hidden");
      state.query = "";
      applyFilters(true);
      els.searchInput.focus();
    });

    // Atajo "/" para buscar y Escape para cerrar modales
    document.addEventListener("keydown", (e) => {
      if (e.key === "/" && document.activeElement !== els.searchInput) {
        e.preventDefault();
        els.searchInput.focus();
      } else if (e.key === "Escape") {
        if (!els.modal.classList.contains("hidden")) closeModal();
        else if (!els.quoteDrawer.classList.contains("hidden")) closeQuoteDrawer();
        else if (els.sidebar?.classList.contains("open")) closeMobileSidebar();
      }
    });

    // Barra lateral móvil
    els.mobileCatsBtn?.addEventListener("click", openMobileSidebar);
    els.sidebarCloseBtn?.addEventListener("click", closeMobileSidebar);
    els.sidebarBackdrop?.addEventListener("click", closeMobileSidebar);

    // Categorías en barra lateral
    els.categoriesList.addEventListener("click", (e) => {
      const btn = e.target.closest(".sidebar-cat-item");
      if (!btn) return;
      state.category = btn.getAttribute("data-category") || "Todas";
      renderCategories();
      applyFilters(true);
      closeMobileSidebar();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });

    // Filtros
    els.filterInStock.addEventListener("change", () => {
      state.inStockOnly = els.filterInStock.checked;
      renderCategories();
      applyFilters(true);
    });

    els.filterWithImg.addEventListener("change", () => {
      state.withImageOnly = els.filterWithImg.checked;
      applyFilters(true);
    });

    els.filterSource.addEventListener("change", () => {
      state.imageSource = els.filterSource.value;
      applyFilters(true);
    });

    els.sortSelect.addEventListener("change", () => {
      state.sort = els.sortSelect.value;
      applyFilters(true);
    });

    // Vista Grid / Lista
    els.viewGridBtn.addEventListener("click", () => {
      state.view = "grid";
      els.viewGridBtn.classList.add("active");
      els.viewListBtn.classList.remove("active");
      renderCatalog();
    });

    els.viewListBtn.addEventListener("click", () => {
      state.view = "list";
      els.viewListBtn.classList.add("active");
      els.viewGridBtn.classList.remove("active");
      renderCatalog();
    });

    // Reset filtros
    els.resetFiltersBtn.addEventListener("click", () => {
      state.query = "";
      state.category = "Todas";
      state.inStockOnly = false;
      state.withImageOnly = false;
      state.imageSource = "all";
      state.sort = "featured";

      els.searchInput.value = "";
      els.searchClear.classList.add("hidden");
      els.filterInStock.checked = false;
      els.filterWithImg.checked = false;
      els.filterSource.value = "all";
      els.sortSelect.value = "featured";

      renderCategories();
      applyFilters(true);
    });

    // Delegación en la grilla
    els.catalogGrid.addEventListener("click", (e) => {
      const copyBtn = e.target.closest('[data-action="copy-model"]');
      if (copyBtn) {
        const mod = copyBtn.getAttribute("data-model");
        copyToClipboard(mod, `Modelo ${mod} copiado`);
        return;
      }

      const addBtn = e.target.closest('[data-action="add-quote"]');
      if (addBtn) {
        const code = addBtn.getAttribute("data-code");
        addToQuote(code, 1);
        showToast("Agregado a tu cotización");
        return;
      }

      const openTarget = e.target.closest('[data-action="open-modal"]');
      if (openTarget) {
        openModal(openTarget.getAttribute("data-code"));
      }
    });

    // Paginación
    els.pagination.addEventListener("click", (e) => {
      const btn = e.target.closest(".page-btn");
      if (!btn || btn.disabled) return;
      const nextPage = Number(btn.getAttribute("data-page"));
      if (!Number.isNaN(nextPage)) {
        state.page = nextPage;
        renderCatalog();
        window.scrollTo({ top: 0, behavior: "smooth" });
      }
    });

    // Modal
    els.modalCloseBtn.addEventListener("click", closeModal);
    els.modal.addEventListener("click", (e) => {
      if (e.target === els.modal) closeModal();
    });
    els.modalThumbs.addEventListener("click", (e) => {
      const thumb = e.target.closest(".modal-thumb");
      if (!thumb || !state.activeProduct) return;
      els.modalThumbs.querySelectorAll(".modal-thumb").forEach((t) => t.classList.remove("active"));
      thumb.classList.add("active");
      setModalImage(thumb.getAttribute("data-img"), state.activeProduct.d, state.activeProduct.m);
    });
    els.copyModelBtn.addEventListener("click", () => {
      if (state.activeProduct?.m) {
        copyToClipboard(state.activeProduct.m, `Modelo ${state.activeProduct.m} copiado`);
      }
    });
    els.modalAddQuote.addEventListener("click", () => {
      if (state.activeProduct) {
        addToQuote(state.activeProduct.c, 1);
        showToast("Agregado a tu cotización");
      }
    });

    // Drawer Cotización
    els.quoteOpenBtn.addEventListener("click", openQuoteDrawer);
    els.quoteCloseBtn.addEventListener("click", closeQuoteDrawer);
    els.quoteDrawer.addEventListener("click", (e) => {
      if (e.target === els.quoteDrawer) closeQuoteDrawer();
    });
    els.quoteItems.addEventListener("click", (e) => {
      const btn = e.target.closest(".qty-btn");
      if (!btn) return;
      const code = btn.getAttribute("data-qty-code");
      const delta = Number(btn.getAttribute("data-delta"));
      addToQuote(code, delta);
    });
    els.quoteCopyBtn.addEventListener("click", () => {
      const txt = buildQuoteText();
      if (!txt) return showToast("Tu cotización está vacía");
      copyToClipboard(txt, "Cotización copiada al portapapeles");
    });
    els.quoteWhatsappBtn.addEventListener("click", () => {
      const txt = buildQuoteText();
      if (!txt) return showToast("Tu cotización está vacía");
      window.open(`https://wa.me/?text=${encodeURIComponent(txt)}`, "_blank", "noopener,noreferrer");
    });
    els.quoteClearBtn.addEventListener("click", () => {
      state.quote = {};
      saveQuote();
      updateQuoteBadge();
      renderQuoteDrawer();
      renderCatalog();
      showToast("Cotización vaciada");
    });
  }

  document.addEventListener("DOMContentLoaded", init);
})();
