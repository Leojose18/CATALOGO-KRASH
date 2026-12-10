(() => {
  "use strict";

  const PAGE_SIZE = 48;
  const AUTO_REFRESH_MS = 5 * 60 * 1000;
  const QUOTE_STORAGE_KEY = "krash_catalog_quote_v1";
  const QUOTE_EXPIRES_KEY = "krash_catalog_quote_expires_v1";
  const QUOTE_TTL_MS = 20 * 60 * 1000; // 20 minutos

  const CATEGORY_ORDER = [
    "Línea blanca",
    "Video",
    "Audio",
    "Tecnología",
    "Línea Menor",
    "Telefonía",
    "Hogar y Decoración",
    "Bodegón",
    "Cocinas",
    "Ferretería",
    "Papelería y Oficina",
    "Viaje y Recreación",
  ];

  const CATEGORY_ICONS = {
    "Todas": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.2"/><rect x="14" y="3" width="7" height="7" rx="1.2"/><rect x="3" y="14" width="7" height="7" rx="1.2"/><rect x="14" y="14" width="7" height="7" rx="1.2"/></svg>',
    "Promociones": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.59 13.41 13.42 20.58a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/><line x1="7" y1="7" x2="7.01" y2="7"/></svg>',
    "Línea blanca": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2"/><line x1="4" y1="7" x2="20" y2="7"/><circle cx="12" cy="14" r="4"/><circle cx="12" cy="14" r="1.5"/></svg>',
    "Video": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="14" rx="2"/><polyline points="17 2 12 6 7 2"/></svg>',
    "Audio": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>',
    "Tecnología": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/></svg>',
    "Línea Menor": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M17 8h1a4 4 0 1 1 0 8h-1"/><path d="M3 8h14v9a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V8z"/><line x1="6" y1="2" x2="6" y2="4"/><line x1="10" y1="2" x2="10" y2="4"/><line x1="14" y1="2" x2="14" y2="4"/></svg>',
    "Telefonía": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="2" width="12" height="20" rx="2.5"/><line x1="11" y1="18" x2="13" y2="18"/></svg>',
    "Hogar y Decoración": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M20 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v3"/><path d="M2 11a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-5z"/><path d="M6 18v2M18 18v2"/></svg>',
    "Bodegón": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M8 22h8"/><path d="M12 15v7"/><path d="M7 2h10l-1 7a4 4 0 0 1-8 0L7 2z"/></svg>',
    "Cocinas": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="3" y1="8" x2="21" y2="8"/><rect x="7" y="11" width="10" height="7" rx="1"/><circle cx="7" cy="5.5" r="0.8"/><circle cx="11" cy="5.5" r="0.8"/><circle cx="17" cy="5.5" r="0.8"/></svg>',
    "Ferretería": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>',
    "Papelería y Oficina": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>',
    "Viaje y Recreación": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="7" width="12" height="14" rx="2"/><path d="M9 7V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v3"/><path d="M9 21v1M15 21v1"/></svg>',
    "default": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg>',
  };

  const SYNONYM_GROUPS = [
    ["aire", "aires", "a/a", "aa", "split", "acondicionado", "climatizador"],
    ["nevera", "neveras", "refrigerador", "refrigeradora", "heladera", "frigorifico"],
    ["congelador", "congeladores", "freezer", "frezzer", "friser", "cava"],
    ["tv", "televisor", "televisores", "tele", "smart", "led", "qled", "oled", "pantalla"],
    ["bocina", "bocinas", "corneta", "cornetas", "parlante", "parlantes", "altavoz", "speaker", "bafle"],
    ["audifono", "audifonos", "auricular", "auriculares", "cascos", "earbuds", "airpods", "headset", "manoslibres"],
    ["celular", "celulares", "telefono", "telefonos", "smartphone", "movil", "tlf", "iphone"],
    ["cargador", "cargadores", "taco", "cubo", "adaptador"],
    ["forro", "forros", "estuche", "funda", "case"],
    ["bateria", "baterias", "pila", "pilas", "powerbank"],
    ["licuadora", "licuadoras", "batidora", "procesador", "picatodo", "blender"],
    ["freidora", "freidoras", "airfryer", "friyer", "fryer"],
    ["cafetera", "cafeteras", "espresso", "expresso", "capuchino", "tetera", "hervidor"],
    ["ventilador", "ventiladores", "abanico", "abanicos", "circulador"],
    ["plancha", "planchas", "vaporizador", "alisador", "alisadora"],
    ["lavadora", "lavadoras", "lavasecadora", "secadora"],
    ["cocina", "cocinas", "estufa", "estufas", "tope", "hornilla", "quemador"],
    ["horno", "hornos", "microondas", "microonda", "tostador", "tostadora"],
    ["olla", "ollas", "caldero", "sarten", "sartenes", "paila", "cacerola", "budare"],
    ["base", "bases", "soporte", "soportes", "rack", "brazo"],
    ["camara", "camaras", "seguridad", "vigilancia", "tapo", "cctv"],
    ["laptop", "laptops", "portatil", "notebook", "computadora", "computador", "pc"],
    ["impresora", "impresoras", "multifuncional", "escaner", "printer"],
    ["mouse", "raton", "teclado"],
    ["sabana", "sabanas", "edredon", "cobija", "frazada", "manta", "colcha", "cubrecama", "duvet"],
    ["almohada", "almohadas", "cojin", "cojines", "almohadon"],
    ["colchon", "colchones", "cama", "camas"],
    ["sofa", "mueble", "muebles", "poltrona", "sillon", "butaca", "silla", "sillas", "banco"],
    ["taladro", "rotomartillo", "destornillador", "atornillador", "esmeril", "amoladora"],
    ["hidrojet", "hidrolavadora"],
    ["barbera", "afeitadora", "rasuradora", "cortadora", "recortadora", "trimmer"],
    ["maleta", "maletas", "valija", "morral", "mochila", "bolso", "bolsos"],
    ["bicicleta", "bicicletas", "bici"],
    ["pendrive", "memoria", "microsd", "usb", "ssd", "disco"],
    ["cerveza", "birra", "coronita", "zulia", "polar"],
    ["whisky", "whiskey", "ron", "licor", "ginebra", "vodka", "vino"],
    ["reloj", "smartwatch", "watch"],
    ["termo", "botella", "vaso", "taza", "jarra", "copa"],
    ["fregadero", "lavaplatos", "grifo", "griferia"],
    ["bombillo", "bombillos", "foco", "lampara", "lamparas", "reflector"],
    ["bluetooth", "bluetoth", "blutooh", "blutooth", "blutut", "bt"],
    ["inalambrico", "inalambrica", "wireless", "wifi"],
    ["protector", "regulador", "supresor", "regleta"],
  ];

  const SYNONYM_MAP = new Map();
  for (const group of SYNONYM_GROUPS) {
    for (const w of group) {
      if (!SYNONYM_MAP.has(w)) SYNONYM_MAP.set(w, new Set());
      for (const other of group) {
        if (other !== w) SYNONYM_MAP.get(w).add(other);
      }
    }
  }

  const CATEGORY_IMAGES = {
    "Promociones": "assets/categories/promociones.webp",
    "Línea blanca": "assets/categories/linea_blanca.webp",
    "Video": "assets/categories/video.webp",
    "Audio": "assets/categories/audio.webp",
    "Tecnología": "assets/categories/tecnologia.webp",
    "Línea Menor": "assets/categories/linea_hogar.webp",
    "Telefonía": "assets/categories/telefonia.webp",
    "Hogar y Decoración": "assets/categories/hogar_decoracion.webp",
    "Bodegón": "assets/categories/bodegon.webp",
    "Cocinas": "assets/categories/cocinas.webp",
    "Ferretería": "assets/categories/ferreteria.webp",
    "Papelería y Oficina": "assets/categories/papeleria_oficina.webp",
    "Viaje y Recreación": "assets/categories/viaje_recreacion.webp",
  };

  const state = {
    meta: null,
    products: [],
    filtered: [],
    page: 1,
    query: "",
    viewMode: "home",
    category: "Todas",
    subcategory: "Todas",
    expandedCategory: null,
    inStockOnly: true,
    withImageOnly: false,
    imageSource: "all",
    sort: "featured",
    view: "grid",
    quote: loadQuote(),
    activeProduct: null,
    lastGeneratedAt: null,
    sugIndex: -1,
    sugOpen: false,
  };

  // Referencias DOM
  const els = {
    brandHome: document.getElementById("brand-home"),
    lastUpdated: document.getElementById("last-updated-label"),
    searchInput: document.getElementById("search-input"),
    searchClear: document.getElementById("search-clear"),
    searchSuggestions: document.getElementById("search-suggestions"),
    homeView: document.getElementById("home-categories-view"),
    homeGrid: document.getElementById("home-categories-grid"),
    catalogLayout: document.getElementById("catalog-layout"),
    mobileStickyCats: document.getElementById("mobile-sticky-cats"),
    sidebar: document.getElementById("category-sidebar"),
    sidebarBackdrop: document.getElementById("sidebar-backdrop"),
    sidebarCloseBtn: document.getElementById("sidebar-close-btn"),
    mobileCatsBtn: document.getElementById("mobile-cats-btn"),
    mobileCatStrip: document.getElementById("mobile-cat-strip"),
    categoriesList: document.getElementById("categories-list"),
    subcategoriesBar: document.getElementById("subcategories-bar"),
    resultsSummary: document.getElementById("results-summary"),
    filtersToggleBtn: document.getElementById("filters-toggle-btn"),
    filtersPanel: document.getElementById("filters-panel"),
    filtersActiveBadge: document.getElementById("filters-active-badge"),
    shareViewBtn: document.getElementById("share-view-btn"),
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
    visitCounterValue: document.getElementById("visit-counter-value"),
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
    modalSubcategory: document.getElementById("modal-subcategory"),
    modalSource: document.getElementById("modal-source"),
    modalAddQuote: document.getElementById("modal-add-quote"),
    modalShareBtn: document.getElementById("modal-share-btn"),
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
    // Visor de ampliación (lupa)
    imageLightbox: document.getElementById("image-lightbox"),
    lightboxTitle: document.getElementById("lightbox-title"),
    lightboxStage: document.getElementById("lightbox-stage"),
    lightboxImg: document.getElementById("lightbox-img"),
    lightboxZoomIn: document.getElementById("lightbox-zoom-in"),
    lightboxZoomOut: document.getElementById("lightbox-zoom-out"),
    lightboxZoomReset: document.getElementById("lightbox-zoom-reset"),
    lightboxZoomPct: document.getElementById("lightbox-zoom-pct"),
    lightboxClose: document.getElementById("lightbox-close"),
    // Toast
    toast: document.getElementById("toast"),
  };

  let toastTimer = null;
  let searchDebounce = null;
  let quoteExpirationTimer = null;
  let quoteCountdownInterval = null;
  let isRestoringHistory = false;
  let navIndex = 0;
  let sidebarChangedSelection = false;
  const productByCode = new Map();
  let vocabList = [];           // [{ word, count, ph }]
  const vocabByPhonetic = new Map();

  function getQuoteExpiresAt() {
    try {
      const val = Number(localStorage.getItem(QUOTE_EXPIRES_KEY));
      return Number.isFinite(val) && val > 0 ? val : 0;
    } catch {
      return 0;
    }
  }

  function setQuoteExpiresAt(ts) {
    try {
      if (ts && ts > 0) {
        localStorage.setItem(QUOTE_EXPIRES_KEY, String(ts));
      } else {
        localStorage.removeItem(QUOTE_EXPIRES_KEY);
      }
    } catch {
      // Ignorar si almacenamiento no está disponible
    }
  }

  function hasQuoteItems() {
    return Object.keys(state.quote || {}).length > 0;
  }

  function loadQuote() {
    try {
      const raw = localStorage.getItem(QUOTE_STORAGE_KEY);
      if (!raw) {
        setQuoteExpiresAt(0);
        return {};
      }
      const parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== "object" || Object.keys(parsed).length === 0) {
        localStorage.removeItem(QUOTE_STORAGE_KEY);
        setQuoteExpiresAt(0);
        return {};
      }
      const expiresAt = getQuoteExpiresAt();
      if (expiresAt > 0 && Date.now() >= expiresAt) {
        localStorage.removeItem(QUOTE_STORAGE_KEY);
        setQuoteExpiresAt(0);
        return {};
      }
      if (!expiresAt) {
        setQuoteExpiresAt(Date.now() + QUOTE_TTL_MS);
      }
      return parsed;
    } catch {
      return {};
    }
  }

  function saveQuote(touchExpiry = true) {
    try {
      if (hasQuoteItems()) {
        localStorage.setItem(QUOTE_STORAGE_KEY, JSON.stringify(state.quote));
        if (touchExpiry || !getQuoteExpiresAt()) {
          setQuoteExpiresAt(Date.now() + QUOTE_TTL_MS);
        }
        scheduleQuoteExpiration();
      } else {
        localStorage.removeItem(QUOTE_STORAGE_KEY);
        setQuoteExpiresAt(0);
        clearQuoteTimers();
      }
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

  function tokenizeText(str) {
    return normalizeSearch(str)
      .replace(/[^a-z0-9/]+/g, " ")
      .trim()
      .split(/\s+/)
      .filter((w) => w.length >= 2);
  }

  // Normalización fonética en español para tolerar errores comunes (v/b, s/c/z, h muda, y/ll, k/qu, letras repetidas)
  function phoneticEs(word) {
    let w = normalizeSearch(word).replace(/[^a-z0-9]/g, "");
    if (!w) return "";
    w = w
      .replace(/ph/g, "f")
      .replace(/qu/g, "k")
      .replace(/c([ei])/g, "s$1")
      .replace(/z/g, "s")
      .replace(/v/g, "b")
      .replace(/ll/g, "y")
      .replace(/k/g, "c")
      .replace(/h/g, "")
      .replace(/(.)\1+/g, "$1");
    return w;
  }

  // Distancia de Damerau-Levenshtein acotada (maneja omisiones, inserciones, sustituciones y transposiciones)
  function damerauDist(a, b, maxDist) {
    const al = a.length;
    const bl = b.length;
    if (Math.abs(al - bl) > maxDist) return maxDist + 1;
    if (a === b) return 0;

    const dp = Array.from({ length: al + 1 }, () => new Array(bl + 1).fill(0));
    for (let i = 0; i <= al; i++) dp[i][0] = i;
    for (let j = 0; j <= bl; j++) dp[0][j] = j;

    for (let i = 1; i <= al; i++) {
      let rowMin = maxDist + 1;
      for (let j = 1; j <= bl; j++) {
        const cost = a[i - 1] === b[j - 1] ? 0 : 1;
        let val = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost);
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
          val = Math.min(val, dp[i - 2][j - 2] + 1);
        }
        dp[i][j] = val;
        if (val < rowMin) rowMin = val;
      }
      if (rowMin > maxDist) return maxDist + 1;
    }
    return dp[al][bl];
  }

  let vocabSet = new Set();

  function buildVocabulary(products) {
    const freq = new Map();
    for (const p of products) {
      const seen = new Set(p._tokens);
      for (const t of seen) {
        if (t.length >= 3 && !/^\d+$/.test(t)) {
          freq.set(t, (freq.get(t) || 0) + (p.s > 0 ? 2 : 1));
        }
      }
    }
    vocabSet = new Set(freq.keys());
    vocabByPhonetic.clear();
    vocabList = Array.from(freq.entries())
      .map(([word, count]) => {
        const ph = phoneticEs(word);
        if (ph.length >= 3) {
          if (!vocabByPhonetic.has(ph)) vocabByPhonetic.set(ph, []);
          vocabByPhonetic.get(ph).push(word);
        }
        return { word, count, ph };
      })
      .sort((a, b) => b.count - a.count);
  }

  // Expande cada palabra de la búsqueda con sinónimos + corrección ortográfica/fonética
  function expandTerm(rawTerm) {
    const term = normalizeSearch(rawTerm).replace(/[^a-z0-9/]/g, "");
    const exact = new Set([term]);
    const synonyms = new Set();
    const fuzzy = new Set();
    let bestCorrection = null;

    // 1. Sinónimos directos
    if (SYNONYM_MAP.has(term)) {
      for (const s of SYNONYM_MAP.get(term)) synonyms.add(s);
    }
    // Singular/plural simple (quitar/agregar 's' o 'es')
    const stem = term.endsWith("es") && term.length > 4 ? term.slice(0, -2) : term.endsWith("s") && term.length > 3 ? term.slice(0, -1) : term;
    if (stem !== term) {
      exact.add(stem);
      if (SYNONYM_MAP.has(stem)) {
        for (const s of SYNONYM_MAP.get(stem)) synonyms.add(s);
      }
    }

    // Si la palabra ya existe exactamente en el vocabulario del catálogo o en sinónimos
    // (ej. "ninja", "cama", "cava", "horno"), NO expandir por similitud difusa para evitar
    // falsos positivos como "ninja" -> "niña" (bicicletas de niña) o "cama" -> "cava".
    const isKnownWord =
      vocabSet.has(term) ||
      vocabSet.has(stem) ||
      SYNONYM_MAP.has(term) ||
      SYNONYM_MAP.has(stem);

    if (!isKnownWord) {
      // 2. Coincidencia fonética (ej: nebera -> nevera, blutut -> bluetooth, microhondas -> microondas)
      const ph = phoneticEs(term);
      if (ph.length >= 3 && vocabByPhonetic.has(ph)) {
        for (const w of vocabByPhonetic.get(ph)) {
          if (w !== term) {
            fuzzy.add(w);
            if (!bestCorrection) bestCorrection = w;
            if (SYNONYM_MAP.has(w)) {
              for (const s of SYNONYM_MAP.get(w)) synonyms.add(s);
            }
          }
        }
      }

      // 3. Tolerancia ortográfica (Damerau-Levenshtein) contra el vocabulario real del catálogo
      if (term.length >= 4 && !/\d/.test(term)) {
        const maxD = term.length >= 6 ? 2 : 1;
        let checked = 0;
        for (let i = 0; i < vocabList.length && checked < 1600; i++) {
          const v = vocabList[i];
          if (Math.abs(v.word.length - term.length) > maxD) continue;
          checked++;
          const d = damerauDist(term, v.word, maxD);
          if (d > 0 && d <= maxD) {
            fuzzy.add(v.word);
            if (!bestCorrection || d === 1) {
              bestCorrection = v.word;
            }
            if (SYNONYM_MAP.has(v.word)) {
              for (const s of SYNONYM_MAP.get(v.word)) synonyms.add(s);
            }
            if (fuzzy.size >= 8) break;
          }
        }
      }
    }

    return { term, exact, synonyms, fuzzy, bestCorrection };
  }

  function scoreProductForQuery(p, expandedTerms, fullQueryNorm) {
    let totalScore = 0;

    // Bonus por coincidencia de modelo o frase exacta en descripción/marca
    if (fullQueryNorm.length >= 3) {
      if (p._modelNorm && p._modelNorm === fullQueryNorm) {
        totalScore += 140;
      } else if (p._modelNorm && p._modelNorm.includes(fullQueryNorm)) {
        totalScore += 85;
      }
      if (p._descNorm.includes(fullQueryNorm)) {
        totalScore += 80;
      }
    }

    for (let i = 0; i < expandedTerms.length; i++) {
      const et = expandedTerms[i];
      let termScore = 0;

      // 1. Coincidencia exacta o subcadena directa en descripción, marca o modelo
      for (const ex of et.exact) {
        if (p._search.includes(ex)) {
          termScore = Math.max(termScore, p._descNorm.includes(ex) ? 55 : 45);
          break;
        }
      }

      // 2. Coincidencia por sinónimo
      if (termScore === 0 && et.synonyms.size > 0) {
        for (const syn of et.synonyms) {
          if (p._search.includes(syn)) {
            termScore = Math.max(termScore, 30);
            break;
          }
        }
      }

      // 3. Coincidencia difusa / ortográfica
      if (termScore === 0 && et.fuzzy.size > 0) {
        for (const fz of et.fuzzy) {
          if (p._search.includes(fz)) {
            termScore = Math.max(termScore, 20);
            break;
          }
        }
      }

      if (termScore === 0) return 0; // Todos los términos deben coincidir (exacto, sinónimo o fuzzy)
      totalScore += termScore;
    }

    if (p.s > 0) totalScore += 8;
    if (p.img) totalScore += 6;
    return totalScore;
  }

  function formatPrice(val) {
    if (!val || val <= 0) return "Consultar";
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      minimumFractionDigits: 2,
    }).format(val);
  }

  function hasPromo(p) {
    return Boolean(p && typeof p.promo === "number" && p.promo > 0);
  }

  function getEffectivePrice(p) {
    return hasPromo(p) ? p.promo : (p?.p || 0);
  }

  function getPromoBadgeText(p) {
    return hasPromo(p) ? "PROMO" : "";
  }

  function formatStockShort(stock) {
    const qty = Math.floor(stock || 0);
    if (qty <= 0) return "Agotado";
    return qty > 10 ? "Disp. (+10)" : `Disp. (${qty})`;
  }

  function formatStockModal(stock) {
    const qty = Math.floor(stock || 0);
    if (qty <= 0) return "Agotado";
    return qty > 10 ? "Disp. (+10)" : `${qty} unid. en stock`;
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
        const descNorm = normalizeSearch(p.d || "");
        const modelNorm = normalizeSearch(p.m || "");
        const searchBlob = normalizeSearch(`${p.d} ${p.m || ""} ${p.cat} ${p.sub || ""}`);
        const enriched = {
          ...p,
          _descNorm: descNorm,
          _modelNorm: modelNorm,
          _search: searchBlob,
          _tokens: tokenizeText(`${p.d} ${p.cat} ${p.sub || ""}`),
          _src: p.src || "none",
        };
        productByCode.set(p.c, enriched);
        return enriched;
      });
      buildVocabulary(state.products);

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

  async function registerPageVisit() {
    if (!els.visitCounterValue) return;
    const CACHE_KEY = "krash_visit_count_cache";
    const API_URL = "https://abacus.jasoncameron.dev/hit/catalogo-krash-depot/visitas";
    try {
      const resp = await fetch(API_URL, { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      if (typeof data?.value === "number" && Number.isFinite(data.value)) {
        els.visitCounterValue.textContent = data.value.toLocaleString("es-VE");
        try { localStorage.setItem(CACHE_KEY, String(data.value)); } catch {}
        return;
      }
    } catch {
      // Fallback silencioso si la red bloquea el contador externo
    }
    try {
      const cached = Number(localStorage.getItem(CACHE_KEY));
      if (Number.isFinite(cached) && cached > 0) {
        els.visitCounterValue.textContent = cached.toLocaleString("es-VE");
      }
    } catch {}
  }

  async function init() {
    bindEvents();
    registerPageVisit();
    const initialUrlSnap = parseUrlToNavSnapshot();
    initHistoryNavigation(initialUrlSnap);
    updateQuoteBadge();
    scheduleQuoteExpiration();
    await loadCatalogData(false);

    if (initialUrlSnap) {
      const resolvedSnap = resolveUrlCategories(initialUrlSnap);
      applyNavSnapshot(resolvedSnap);
      replaceNavState(resolvedSnap);
    } else if (window.history.state?.krashNav && (window.history.state.viewMode === "catalog" || window.history.state.overlay)) {
      applyNavSnapshot(window.history.state);
    }

    // Actualización automática cada 5 minutos
    setInterval(() => {
      checkQuoteExpiration(true);
      if (document.visibilityState === "visible") {
        loadCatalogData(true);
      }
    }, AUTO_REFRESH_MS);

    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible") {
        checkQuoteExpiration(true);
        loadCatalogData(true);
      }
    });

    window.addEventListener("focus", () => {
      checkQuoteExpiration(true);
    });

    window.addEventListener("pageshow", () => {
      checkQuoteExpiration(true);
    });

    window.addEventListener("storage", (e) => {
      if (e.key === QUOTE_STORAGE_KEY || e.key === QUOTE_EXPIRES_KEY) {
        state.quote = loadQuote();
        syncQuoteUI();
        scheduleQuoteExpiration();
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
        `${stats.withWebImage.toLocaleString("es-VE")} krash-depot.com + ` +
        `${stats.withDriveImage.toLocaleString("es-VE")} Drive${inetPart}`;
    }
  }

  function setViewMode(mode) {
    state.viewMode = mode === "catalog" ? "catalog" : "home";
    const isHome = state.viewMode === "home";
    els.homeView?.classList.toggle("hidden", !isHome);
    els.catalogLayout?.classList.toggle("hidden", isHome);
    els.mobileStickyCats?.classList.toggle("hidden", isHome);
  }

  function syncBodyOverflow() {
    const anyOverlayOpen =
      !els.modal.classList.contains("hidden") ||
      !els.quoteDrawer.classList.contains("hidden") ||
      Boolean(els.sidebar?.classList.contains("open")) ||
      Boolean(els.imageLightbox && !els.imageLightbox.classList.contains("hidden"));
    document.body.style.overflow = anyOverlayOpen ? "hidden" : "";
  }

  function getActiveOverlayName() {
    if (!els.modal.classList.contains("hidden")) return "modal";
    if (!els.quoteDrawer.classList.contains("hidden")) return "quote";
    if (els.sidebar?.classList.contains("open")) return "sidebar";
    return null;
  }

  function createNavSnapshot(overrides = {}) {
    const overlay = "overlay" in overrides ? overrides.overlay : getActiveOverlayName();
    return {
      krashNav: true,
      navIndex,
      viewMode: state.viewMode,
      category: state.category,
      subcategory: state.subcategory,
      expandedCategory: state.expandedCategory,
      query: state.query,
      page: state.page,
      inStockOnly: state.inStockOnly,
      withImageOnly: state.withImageOnly,
      imageSource: state.imageSource,
      sort: state.sort,
      overlay,
      modalCode: overlay === "modal" ? (overrides.modalCode ?? state.activeProduct?.c ?? null) : null,
      scrollY: 0,
      ...overrides,
    };
  }

  function buildShareUrl(snap = null) {
    const s = snap || createNavSnapshot();
    const base = `${window.location.origin}${window.location.pathname}`;
    if (s.viewMode !== "catalog") {
      return base;
    }
    const params = new URLSearchParams();
    if (s.category && s.category !== "Todas") params.set("cat", s.category);
    if (s.subcategory && s.subcategory !== "Todas") params.set("sub", s.subcategory);
    if (s.query && s.query.trim()) params.set("q", s.query.trim());
    if (s.inStockOnly === false) params.set("stock", "0");
    if (s.withImageOnly) params.set("img", "1");
    if (s.imageSource && s.imageSource !== "all") params.set("src", s.imageSource);
    if (s.sort && s.sort !== "featured") params.set("sort", s.sort);
    if (Number(s.page) > 1) params.set("page", String(Number(s.page)));
    if (!params.toString()) {
      params.set("cat", "Todas");
    }
    return `${base}?${params.toString()}`;
  }

  function parseUrlToNavSnapshot() {
    try {
      const params = new URLSearchParams(window.location.search);
      const hasAny =
        params.has("item") ||
        params.has("cat") ||
        params.has("sub") ||
        params.has("q") ||
        params.has("stock") ||
        params.has("img") ||
        params.has("src") ||
        params.has("sort") ||
        params.has("page");
      if (!hasAny) return null;

      const itemCode = (params.get("item") || "").trim();
      const cat = (params.get("cat") || "Todas").trim() || "Todas";
      const sub = (params.get("sub") || "Todas").trim() || "Todas";
      const query = (params.get("q") || "").trim();
      const inStockOnly = params.get("stock") === "0" ? false : true;
      const withImageOnly = params.get("img") === "1";
      const rawSrc = (params.get("src") || "all").trim();
      const validSources = new Set(["all", "web", "drive", "internet", "none"]);
      const imageSource = validSources.has(rawSrc) ? rawSrc : "all";
      const rawSort = (params.get("sort") || "featured").trim();
      const validSorts = new Set(["featured", "price-asc", "price-desc", "name-asc", "model-asc"]);
      const sort = validSorts.has(rawSort) ? rawSort : "featured";
      const parsedPage = parseInt(params.get("page") || "1", 10);
      const page = Number.isFinite(parsedPage) && parsedPage >= 1 ? parsedPage : 1;

      return {
        krashNav: true,
        navIndex: 0,
        viewMode: "catalog",
        category: cat,
        subcategory: cat === "Todas" ? "Todas" : sub,
        expandedCategory: cat !== "Todas" ? cat : null,
        query,
        page,
        inStockOnly,
        withImageOnly,
        imageSource,
        sort,
        overlay: itemCode ? "modal" : null,
        modalCode: itemCode || null,
        scrollY: 0,
      };
    } catch {
      return null;
    }
  }

  function resolveUrlCategories(snap) {
    if (!snap) return snap;
    if (snap.modalCode) {
      const targetProd = state.products.find((p) => p.c === snap.modalCode);
      if (targetProd) {
        return {
          ...snap,
          viewMode: "catalog",
          category: snap.category && snap.category !== "Todas" ? snap.category : targetProd.cat,
          subcategory: snap.subcategory && snap.subcategory !== "Todas" ? snap.subcategory : (targetProd.sub || "Todas"),
          expandedCategory: snap.category && snap.category !== "Todas" ? snap.category : targetProd.cat,
          inStockOnly: targetProd.s > 0 ? snap.inStockOnly : false,
          overlay: "modal",
          modalCode: targetProd.c,
        };
      }
      return { ...snap, overlay: null, modalCode: null };
    }
    const knownCats = ["Todas", "Promociones", ...CATEGORY_ORDER, ...(state.meta?.categories || [])];
    let normTarget = normalizeSearch(snap.category || "");
    if (normTarget === "linea hogar") normTarget = "linea menor";
    const matchedCat = knownCats.find((c) => normalizeSearch(c) === normTarget) || "Todas";
    let matchedSub = "Todas";
    if (matchedCat !== "Todas" && snap.subcategory && snap.subcategory !== "Todas") {
      const normSub = normalizeSearch(snap.subcategory);
      const subCandidates = new Set();
      for (const p of state.products) {
        if (matchedCat === "Promociones") {
          if (hasPromo(p)) subCandidates.add(p.cat);
        } else if (p.cat === matchedCat && p.sub) {
          subCandidates.add(p.sub);
        }
      }
      for (const cand of subCandidates) {
        if (normalizeSearch(cand) === normSub) {
          matchedSub = cand;
          break;
        }
      }
    }
    return {
      ...snap,
      category: matchedCat,
      subcategory: matchedSub,
      expandedCategory: matchedCat !== "Todas" ? matchedCat : null,
    };
  }

  function getHistoryUrlArg(snap) {
    if (window.location.protocol === "file:") return undefined;
    try {
      const full = buildShareUrl(snap);
      const parsed = new URL(full);
      return `${parsed.pathname}${parsed.search}`;
    } catch {
      return undefined;
    }
  }

  function saveCurrentScrollInHistory() {
    try {
      const cur = window.history.state;
      if (cur && cur.krashNav) {
        window.history.replaceState({ ...cur, scrollY: window.scrollY || 0 }, "");
      }
    } catch {
      // Ignorar si History API no está disponible
    }
  }

  function pushNavState(overrides = {}) {
    if (isRestoringHistory) return;
    saveCurrentScrollInHistory();
    navIndex += 1;
    const snap = createNavSnapshot({ navIndex, scrollY: 0, ...overrides });
    try {
      const urlArg = getHistoryUrlArg(snap);
      if (urlArg !== undefined) {
        window.history.pushState(snap, "", urlArg);
      } else {
        window.history.pushState(snap, "");
      }
    } catch {
      // Ignorar si History API no está disponible
    }
  }

  function replaceNavState(overrides = {}) {
    if (isRestoringHistory) return;
    const snap = createNavSnapshot({ navIndex, scrollY: window.scrollY || 0, ...overrides });
    try {
      const urlArg = getHistoryUrlArg(snap);
      if (urlArg !== undefined) {
        window.history.replaceState(snap, "", urlArg);
      } else {
        window.history.replaceState(snap, "");
      }
    } catch {
      // Ignorar si History API no está disponible
    }
  }

  function applyNavSnapshot(snap) {
    if (!snap || !snap.krashNav) return;
    isRestoringHistory = true;
    try {
      navIndex = typeof snap.navIndex === "number" ? snap.navIndex : 0;
      sidebarChangedSelection = false;
      closeSearchSuggestions();

      const prevViewMode = state.viewMode;
      const prevCategory = state.category;
      const prevSubcategory = state.subcategory;
      const prevExpanded = state.expandedCategory;
      const prevQuery = state.query;
      const prevPage = state.page;
      const prevInStock = state.inStockOnly;
      const prevWithImg = state.withImageOnly;
      const prevSource = state.imageSource;
      const prevSort = state.sort;

      const nextViewMode = snap.viewMode === "catalog" ? "catalog" : "home";
      const nextCategory = snap.category || "Todas";
      const nextSubcategory = snap.subcategory || "Todas";
      const nextExpanded = snap.expandedCategory ?? null;
      const nextQuery = snap.query || "";
      const nextPage = Number(snap.page) >= 1 ? Number(snap.page) : 1;
      const nextInStock = typeof snap.inStockOnly === "boolean" ? snap.inStockOnly : true;
      const nextWithImg = typeof snap.withImageOnly === "boolean" ? snap.withImageOnly : false;
      const nextSource = snap.imageSource || "all";
      const nextSort = snap.sort || "featured";

      const viewChanged = prevViewMode !== nextViewMode;
      const catalogFilterChanged =
        prevCategory !== nextCategory ||
        prevSubcategory !== nextSubcategory ||
        prevExpanded !== nextExpanded ||
        prevQuery !== nextQuery ||
        prevInStock !== nextInStock ||
        prevWithImg !== nextWithImg ||
        prevSource !== nextSource ||
        prevSort !== nextSort;
      const pageChanged = prevPage !== nextPage;

      state.category = nextCategory;
      state.subcategory = nextSubcategory;
      state.expandedCategory = nextExpanded;
      state.query = nextQuery;
      state.page = nextPage;
      state.inStockOnly = nextInStock;
      state.withImageOnly = nextWithImg;
      state.imageSource = nextSource;
      state.sort = nextSort;

      if (els.searchInput && els.searchInput.value !== state.query) {
        els.searchInput.value = state.query;
      }
      els.searchClear?.classList.toggle("hidden", !state.query);
      if (els.filterInStock) els.filterInStock.checked = state.inStockOnly;
      if (els.filterWithImg) els.filterWithImg.checked = state.withImageOnly;
      if (els.filterSource) els.filterSource.value = state.imageSource;
      if (els.sortSelect) els.sortSelect.value = state.sort;
      updateFiltersBadge();

      if (viewChanged) {
        setViewMode(nextViewMode);
      }
      if (catalogFilterChanged) {
        renderCategories();
        applyFilters(false);
      } else if (pageChanged) {
        renderCatalog();
      } else {
        updateShareButton();
      }

      const targetOverlay = snap.overlay || null;
      if (targetOverlay === "modal" && snap.modalCode && productByCode.has(snap.modalCode)) {
        closeQuoteDrawerUI();
        closeMobileSidebarUI();
        openModalUI(snap.modalCode);
      } else if (targetOverlay === "quote") {
        closeModalUI();
        closeMobileSidebarUI();
        openQuoteDrawerUI();
      } else if (targetOverlay === "sidebar") {
        closeModalUI();
        closeQuoteDrawerUI();
        openMobileSidebarUI();
      } else {
        closeModalUI();
        closeQuoteDrawerUI();
        closeMobileSidebarUI();
      }

      if ((viewChanged || catalogFilterChanged || pageChanged) && !targetOverlay) {
        const targetY = typeof snap.scrollY === "number" ? snap.scrollY : 0;
        window.scrollTo({ top: targetY, behavior: "auto" });
      }
    } finally {
      isRestoringHistory = false;
    }
  }

  function initHistoryNavigation(initialUrlSnap = null) {
    if (initialUrlSnap) {
      navIndex = 0;
      replaceNavState(initialUrlSnap);
    } else if (!window.history.state?.krashNav) {
      navIndex = 0;
      replaceNavState({ navIndex: 0, viewMode: "home", overlay: null, modalCode: null, scrollY: 0 });
    } else {
      navIndex = typeof window.history.state.navIndex === "number" ? window.history.state.navIndex : 0;
    }

    window.addEventListener("popstate", (e) => {
      if (e.state && e.state.krashNav) {
        applyNavSnapshot(e.state);
      } else if (navIndex > 0) {
        applyNavSnapshot({
          krashNav: true,
          navIndex: 0,
          viewMode: "home",
          category: "Todas",
          subcategory: "Todas",
          expandedCategory: null,
          query: "",
          page: 1,
          inStockOnly: true,
          withImageOnly: false,
          imageSource: "all",
          sort: "featured",
          overlay: null,
          modalCode: null,
          scrollY: 0,
        });
      }
    });
  }

  function renderHomeCategories(homeItems) {
    if (!els.homeGrid) return;
    els.homeGrid.innerHTML = homeItems
      .map(([cat]) => {
        const imgSrc = CATEGORY_IMAGES[cat] || "";
        const media = imgSrc
          ? `<img src="${escapeHtml(imgSrc)}" alt="${escapeHtml(cat)}" loading="eager" decoding="async" />`
          : `<span class="sidebar-cat-icon" style="width:64px;height:64px;">${CATEGORY_ICONS[cat] || CATEGORY_ICONS.default}</span>`;
        return `
          <button type="button" class="home-cat-card" data-home-category="${escapeHtml(cat)}" aria-label="Ver categoría ${escapeHtml(cat)}">
            <span class="home-cat-frame">${media}</span>
            <span class="home-cat-title">${escapeHtml(cat)}</span>
          </button>
        `;
      })
      .join("");
  }

  function renderCategories() {
    const counts = new Map();
    const subCountsByCat = new Map();
    const promoSubCounts = new Map();
    let promoCount = 0;
    const base = state.inStockOnly
      ? state.products.filter((p) => p.s > 0)
      : state.products;

    for (const p of base) {
      counts.set(p.cat, (counts.get(p.cat) || 0) + 1);
      if (p.sub) {
        if (!subCountsByCat.has(p.cat)) subCountsByCat.set(p.cat, new Map());
        const sm = subCountsByCat.get(p.cat);
        sm.set(p.sub, (sm.get(p.sub) || 0) + 1);
      }
      if (hasPromo(p)) {
        promoCount++;
        promoSubCounts.set(p.cat, (promoSubCounts.get(p.cat) || 0) + 1);
      }
    }

    if (promoCount > 0) {
      counts.set("Promociones", promoCount);
      subCountsByCat.set("Promociones", promoSubCounts);
    }

    const sortedCats = Array.from(counts.entries())
      .filter(([cat]) => cat !== "Promociones")
      .sort((a, b) => {
        const ia = CATEGORY_ORDER.indexOf(a[0]);
        const ib = CATEGORY_ORDER.indexOf(b[0]);
        if (ia !== -1 && ib !== -1) return ia - ib;
        if (ia !== -1) return -1;
        if (ib !== -1) return 1;
        return b[1] - a[1];
      });
    const homeItems = promoCount > 0
      ? [["Promociones", promoCount], ...sortedCats]
      : sortedCats;
    renderHomeCategories(homeItems);

    const items = [["Todas", base.length], ...homeItems];

    els.categoriesList.innerHTML = items
      .map(([cat, count]) => {
        const active = state.category === cat ? " active" : "";
        const label = cat === "Todas" ? "Todos los productos" : cat;
        const icon = CATEGORY_ICONS[cat] || CATEGORY_ICONS.default;
        const subs = cat !== "Todas" && subCountsByCat.has(cat)
          ? Array.from(subCountsByCat.get(cat).entries()).sort((a, b) => b[1] - a[1])
          : [];
        const hasSubs = subs.length > 1;
        const isExpanded = hasSubs && state.expandedCategory === cat;
        const expandedCls = isExpanded ? " expanded" : "";

        let subHtml = "";
        if (isExpanded) {
          const subItems = [["Todas", count], ...subs];
          subHtml = `<div class="sidebar-sub-list">${subItems
            .map(([subName, subCnt]) => {
              const subAct = state.subcategory === subName ? " active" : "";
              const subLabel =
                subName === "Todas"
                  ? cat === "Promociones"
                    ? "Todas las promociones"
                    : "Todas las sublíneas"
                  : subName;
              return `
                <button type="button" class="sidebar-sub-item${subAct}" data-subcategory="${escapeHtml(subName)}">
                  <span>${escapeHtml(subLabel)}</span>
                  <span class="sidebar-sub-count">${subCnt.toLocaleString("es-VE")}</span>
                </button>
              `;
            })
            .join("")}</div>`;
        }

        const chevronHtml = hasSubs
          ? `<svg class="sidebar-cat-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="9 18 15 12 9 6"/></svg>`
          : "";

        return `
          <button type="button" class="sidebar-cat-item${active}${expandedCls}" data-category="${escapeHtml(cat)}" aria-expanded="${isExpanded ? "true" : "false"}">
            <span class="sidebar-cat-icon" aria-hidden="true">${icon}</span>
            <span class="sidebar-cat-label">${escapeHtml(label)}</span>
            <span class="sidebar-cat-count">${count.toLocaleString("es-VE")}</span>
            ${chevronHtml}
          </button>
          ${subHtml}
        `;
      })
      .join("");

    // Barra horizontal de sublíneas sobre la grilla (visible mientras la categoría esté desplegada)
    if (els.subcategoriesBar) {
      if (state.category !== "Todas" && state.expandedCategory === state.category && subCountsByCat.has(state.category)) {
        const subs = Array.from(subCountsByCat.get(state.category).entries()).sort((a, b) => b[1] - a[1]);
        if (subs.length > 1) {
          const totalInCat = counts.get(state.category) || 0;
          const pills = [["Todas", totalInCat], ...subs];
          els.subcategoriesBar.innerHTML = pills
            .map(([subName, subCnt]) => {
              const act = state.subcategory === subName ? " active" : "";
              const lbl = subName === "Todas" ? "Todas" : subName;
              return `
                <button type="button" class="sub-pill${act}" data-subcategory="${escapeHtml(subName)}">
                  <span>${escapeHtml(lbl)}</span>
                  <span class="sub-pill-count">${subCnt.toLocaleString("es-VE")}</span>
                </button>
              `;
            })
            .join("");
          els.subcategoriesBar.classList.remove("hidden");
          const activeSubPill = els.subcategoriesBar.querySelector(".sub-pill.active");
          if (activeSubPill && typeof activeSubPill.scrollIntoView === "function") {
            activeSubPill.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
          }
        } else {
          els.subcategoriesBar.classList.add("hidden");
        }
      } else {
        els.subcategoriesBar.classList.add("hidden");
      }
    }

    if (els.mobileCatStrip) {
      els.mobileCatStrip.innerHTML = items
        .map(([cat, count]) => {
          const active = state.category === cat ? " active" : "";
          const label = cat === "Todas" ? "Todos" : cat;
          return `
            <button type="button" class="mobile-cat-pill${active}" data-category="${escapeHtml(cat)}">
              <span>${escapeHtml(label)}</span>
              <span style="opacity:0.7;font-size:0.7rem;">${count.toLocaleString("es-VE")}</span>
            </button>
          `;
        })
        .join("");
      const activeMobile = els.mobileCatStrip.querySelector(".mobile-cat-pill.active");
      if (activeMobile) {
        activeMobile.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
      }
    }
  }

  function openMobileSidebarUI() {
    if (!els.sidebar) return;
    els.sidebar.classList.add("open");
    els.sidebarBackdrop?.classList.remove("hidden");
    syncBodyOverflow();
  }

  function closeMobileSidebarUI() {
    if (!els.sidebar) return;
    els.sidebar.classList.remove("open");
    els.sidebarBackdrop?.classList.add("hidden");
    syncBodyOverflow();
  }

  function openMobileSidebar() {
    if (!els.sidebar || els.sidebar.classList.contains("open")) return;
    sidebarChangedSelection = false;
    openMobileSidebarUI();
    pushNavState({ overlay: "sidebar", modalCode: null });
  }

  function closeMobileSidebar() {
    if (!els.sidebar || !els.sidebar.classList.contains("open")) return;
    if (
      !isRestoringHistory &&
      window.history.state?.krashNav &&
      window.history.state.overlay === "sidebar"
    ) {
      if (sidebarChangedSelection) {
        sidebarChangedSelection = false;
        closeMobileSidebarUI();
        replaceNavState({ overlay: null, modalCode: null });
        return;
      }
      if (window.history.state.navIndex > 0 && window.history.length > 1) {
        window.history.back();
        return;
      }
    }
    sidebarChangedSelection = false;
    closeMobileSidebarUI();
  }

  function applyFilters(resetPage = true) {
    const rawTerms = normalizeSearch(state.query).trim().split(/\s+/).filter(Boolean);
    const expandedTerms = rawTerms.map(expandTerm);
    const fullQueryNorm = normalizeSearch(state.query).trim();

    let scoredList = [];
    for (let i = 0; i < state.products.length; i++) {
      const p = state.products[i];
      if (state.inStockOnly && !(p.s > 0)) continue;
      if (state.withImageOnly && !p.img) continue;
      if (state.category === "Promociones") {
        if (!hasPromo(p)) continue;
        if (state.subcategory !== "Todas" && p.cat !== state.subcategory) continue;
      } else {
        if (state.category !== "Todas" && p.cat !== state.category) continue;
        if (state.subcategory !== "Todas" && p.sub !== state.subcategory) continue;
      }
      if (state.imageSource !== "all" && p._src !== state.imageSource) continue;

      if (expandedTerms.length > 0) {
        const sc = scoreProductForQuery(p, expandedTerms, fullQueryNorm);
        if (sc <= 0) continue;
        scoredList.push({ p, sc });
      } else {
        scoredList.push({ p, sc: 0 });
      }
    }

    // Ordenamiento
    switch (state.sort) {
      case "price-asc":
        scoredList.sort((a, b) => (getEffectivePrice(a.p) || 9999999) - (getEffectivePrice(b.p) || 9999999));
        break;
      case "price-desc":
        scoredList.sort((a, b) => (getEffectivePrice(b.p) || 0) - (getEffectivePrice(a.p) || 0));
        break;
      case "name-asc":
        scoredList.sort((a, b) => a.p.d.localeCompare(b.p.d, "es"));
        break;
      case "model-asc":
        scoredList.sort((a, b) => (a.p.m || "").localeCompare(b.p.m || "", "es"));
        break;
      case "featured":
      default:
        if (expandedTerms.length > 0) {
          scoredList.sort((a, b) => {
            if (b.sc !== a.sc) return b.sc - a.sc;
            return a.p.d.localeCompare(b.p.d, "es");
          });
        } else {
          scoredList.sort((a, b) => {
            const catA = CATEGORY_ORDER.indexOf(a.p.cat);
            const catB = CATEGORY_ORDER.indexOf(b.p.cat);
            const idxA = catA === -1 ? 999 : catA;
            const idxB = catB === -1 ? 999 : catB;
            if (idxA !== idxB) return idxA - idxB;
            const imgDiff = (b.p.img ? 1 : 0) - (a.p.img ? 1 : 0);
            if (imgDiff !== 0) return imgDiff;
            return a.p.d.localeCompare(b.p.d, "es");
          });
        }
        break;
    }

    state.filtered = scoredList.map((x) => x.p);
    if (resetPage) state.page = 1;
    renderCatalog();
  }

  /* ========================================================================
     Autocompletado Predictivo + Sinónimos + Corrección Ortográfica
     ======================================================================== */

  function highlightMatch(text, terms) {
    let safe = escapeHtml(text || "");
    if (!terms || terms.length === 0) return safe;
    const cleanTerms = terms
      .filter((t) => t.length >= 2)
      .map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    if (cleanTerms.length === 0) return safe;
    const re = new RegExp(`(${cleanTerms.join("|")})`, "gi");
    return safe.replace(re, "<mark>$1</mark>");
  }

  function closeSearchSuggestions() {
    state.sugOpen = false;
    state.sugIndex = -1;
    els.searchSuggestions.classList.add("hidden");
    els.searchInput.setAttribute("aria-expanded", "false");
  }

  function renderSearchSuggestions(rawQuery) {
    const q = (rawQuery || "").trim();
    if (q.length < 2 || state.products.length === 0) {
      closeSearchSuggestions();
      return;
    }

    const rawTerms = normalizeSearch(q).split(/\s+/).filter(Boolean);
    const lastTerm = rawTerms[rawTerms.length - 1] || "";
    const prefixTerms = rawTerms.slice(0, -1).join(" ");
    const expanded = rawTerms.map(expandTerm);
    const fullQueryNorm = normalizeSearch(q);

    // 1. Sugerencias de autocompletado de palabras (prefijo + corrección ortográfica + sinónimos)
    const chipMap = new Map(); // value -> { label, hint }

    // Autocompletar palabra actual por prefijo desde vocabulario real
    if (lastTerm.length >= 2) {
      for (let i = 0; i < vocabList.length && chipMap.size < 5; i++) {
        const w = vocabList[i].word;
        if (w.startsWith(lastTerm) && w !== lastTerm) {
          const full = prefixTerms ? `${prefixTerms} ${w}` : w;
          chipMap.set(full, { label: full, hint: "" });
        }
      }
    }

    // Corrección ortográfica si la última palabra tuvo typo
    const lastExp = expanded[expanded.length - 1];
    if (lastExp?.bestCorrection && lastExp.bestCorrection !== lastTerm) {
      const corrected = prefixTerms ? `${prefixTerms} ${lastExp.bestCorrection}` : lastExp.bestCorrection;
      if (!chipMap.has(corrected)) {
        chipMap.set(corrected, { label: corrected, hint: "" });
      }
    }

    // Relacionados silenciosos (sin mostrar la etiqueta "sinónimo")
    if (lastExp?.synonyms?.size > 0) {
      let addedSyn = 0;
      for (const syn of lastExp.synonyms) {
        if (addedSyn >= 2 || chipMap.size >= 6) break;
        if (vocabList.some((v) => v.word === syn)) {
          const full = prefixTerms ? `${prefixTerms} ${syn}` : syn;
          if (!chipMap.has(full)) {
            chipMap.set(full, { label: full, hint: "" });
            addedSyn++;
          }
        }
      }
    }

    // 2. Top 6 productos coincidentes (priorizando disponibles + con foto + mayor relevancia)
    const matches = [];
    for (let i = 0; i < state.products.length; i++) {
      const p = state.products[i];
      if (state.inStockOnly && !(p.s > 0)) continue;
      const sc = scoreProductForQuery(p, expanded, fullQueryNorm);
      if (sc > 0) matches.push({ p, sc });
    }
    matches.sort((a, b) => b.sc - a.sc);
    const topProducts = matches.slice(0, 6);

    if (chipMap.size === 0 && topProducts.length === 0) {
      closeSearchSuggestions();
      return;
    }

    // Recopilar términos para resaltar en títulos
    const highlightTerms = [];
    for (const et of expanded) {
      highlightTerms.push(et.term);
      if (et.bestCorrection) highlightTerms.push(et.bestCorrection);
      for (const s of et.synonyms) highlightTerms.push(s);
    }

    let html = "";

    if (chipMap.size > 0) {
      html += `<div class="sug-section-label">Sugerencias</div><div class="sug-chips-row">`;
      for (const [val, info] of chipMap.entries()) {
        const hintHtml = info.hint ? `<span class="sug-chip-hint">(${info.hint})</span>` : "";
        html += `<button type="button" class="sug-chip" data-sug-action="fill" data-sug-value="${escapeHtml(val)}">${escapeHtml(info.label)} ${hintHtml}</button>`;
      }
      html += `</div>`;
    }

    if (topProducts.length > 0) {
      html += `<div class="sug-section-label">Productos sugeridos</div><div class="sug-list">`;
      for (const { p } of topProducts) {
        const thumb = p.img
          ? `<img src="${escapeHtml(getCardImageUrl(p.img))}" alt="" loading="lazy" />`
          : `<span class="sug-thumb-empty">SIN FOTO</span>`;
        const stockText = formatStockShort(p.s);
        const sugPriceHtml = hasPromo(p)
          ? `${p.p > 0 ? `<div class="sug-price-old">${formatPrice(p.p)}</div>` : ""}<div class="sug-price">${formatPrice(p.promo)}</div>`
          : `<div class="sug-price">${formatPrice(p.p)}</div>`;
        html += `
          <button type="button" class="sug-item" role="option" data-sug-action="open" data-code="${escapeHtml(p.c)}">
            <span class="sug-thumb">${thumb}</span>
            <span class="sug-info">
              <span class="sug-title">${highlightMatch(p.d, highlightTerms)}</span>
              <span class="sug-meta">
                <span class="sug-model">${escapeHtml(p.m || p.c)}</span>
                <span>${escapeHtml(p.cat)}</span>
              </span>
            </span>
            <span class="sug-right">
              ${sugPriceHtml}
              <div class="sug-stock${p.s > 0 ? "" : " out"}">${stockText}</div>
            </span>
          </button>
        `;
      }
      html += `</div>`;
      html += `<button type="button" class="sug-footer" data-sug-action="search-all">Ver todos los resultados (${matches.length.toLocaleString("es-VE")}) para «${escapeHtml(q)}»</button>`;
    }

    els.searchSuggestions.innerHTML = html;
    els.searchSuggestions.classList.remove("hidden");
    els.searchInput.setAttribute("aria-expanded", "true");
    state.sugOpen = true;
    state.sugIndex = -1;
  }

  function updateSugHighlight() {
    const items = els.searchSuggestions.querySelectorAll(".sug-item, .sug-footer");
    items.forEach((el, idx) => {
      el.classList.toggle("active", idx === state.sugIndex);
      if (idx === state.sugIndex) el.scrollIntoView({ block: "nearest" });
    });
  }

  function setFiltersPanelOpen(open) {
    if (!els.filtersPanel || !els.filtersToggleBtn) return;
    els.filtersPanel.classList.toggle("hidden", !open);
    els.filtersToggleBtn.setAttribute("aria-expanded", open ? "true" : "false");
  }

  function updateFiltersBadge() {
    if (!els.filtersToggleBtn || !els.filtersActiveBadge) return;
    let count = 0;
    if (!state.inStockOnly) count += 1;
    if (state.withImageOnly) count += 1;
    if (state.imageSource && state.imageSource !== "all") count += 1;
    els.filtersToggleBtn.classList.toggle("has-active", count > 0);
    els.filtersActiveBadge.textContent = String(count);
    els.filtersActiveBadge.classList.toggle("hidden", count === 0);
  }

  function hasShareableSelection() {
    if (state.viewMode !== "catalog") return false;
    return (
      (state.category && state.category !== "Todas") ||
      (state.subcategory && state.subcategory !== "Todas") ||
      Boolean(state.query && state.query.trim()) ||
      !state.inStockOnly ||
      state.withImageOnly ||
      (state.imageSource && state.imageSource !== "all") ||
      (state.sort && state.sort !== "featured")
    );
  }

  function updateShareButton() {
    if (!els.shareViewBtn) return;
    els.shareViewBtn.classList.toggle("hidden", !hasShareableSelection());
  }

  function buildShareLabel() {
    const parts = [];
    if (state.category && state.category !== "Todas") parts.push(state.category);
    if (state.subcategory && state.subcategory !== "Todas") parts.push(state.subcategory);
    if (state.query && state.query.trim()) parts.push(`"${state.query.trim()}"`);
    if (state.withImageOnly) parts.push("Con imagen");
    if (!state.inStockOnly) parts.push("Todos (incl. sin stock)");
    if (state.imageSource && state.imageSource !== "all") {
      const srcNames = { web: "krash-depot.com", drive: "Google Drive", internet: "Internet", none: "Sin imagen" };
      parts.push(srcNames[state.imageSource] || state.imageSource);
    }
    const label = parts.length ? parts.join(" · ") : "Catálogo Krash Depot";
    const total = state.filtered.length.toLocaleString("es-VE");
    return `${label} (${total} artículos) — Catálogo Digital Krash Depot`;
  }

  async function shareCurrentSelection() {
    const url = buildShareUrl();
    const title = buildShareLabel();
    const text = `Mira esta selección en el Catálogo Digital Krash Depot: ${title}`;

    if (typeof navigator.share === "function") {
      try {
        await navigator.share({ title, text, url });
        return;
      } catch (err) {
        if (err && err.name === "AbortError") {
          return;
        }
      }
    }
    await copyToClipboard(url, "Enlace de esta selección copiado");
  }

  function buildProductShareUrl(p) {
    const base = window.location.origin && window.location.origin !== "null"
      ? `${window.location.origin}${window.location.pathname}`
      : "https://catalogo.krash-depot.com/";
    const params = new URLSearchParams();
    params.set("item", p.c);
    return `${base}?${params.toString()}`;
  }

  async function shareProduct(p) {
    if (!p) return;
    const url = buildProductShareUrl(p);
    const priceText = formatPrice(getEffectivePrice(p));
    const modelPart = p.m ? ` (${p.m})` : "";
    const title = `${p.d} — Krash Depot`;
    const text = `${p.d}${modelPart} · ${priceText} — Catálogo Digital Krash Depot`;

    if (typeof navigator.share === "function") {
      try {
        await navigator.share({ title, text, url });
        return;
      } catch (err) {
        if (err && err.name === "AbortError") {
          return;
        }
      }
    }
    await copyToClipboard(url, "Enlace del artículo copiado");
  }

  function renderCatalog() {
    updateFiltersBadge();
    updateShareButton();
    const total = state.filtered.length;
    const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    if (state.page > totalPages) state.page = totalPages;

    const start = (state.page - 1) * PAGE_SIZE;
    const end = Math.min(start + PAGE_SIZE, total);
    const slice = state.filtered.slice(start, end);

    if (total === 0) {
      els.resultsSummary.innerHTML = `<strong>0</strong> <span class="results-unit-full">artículos</span><span class="results-unit-short">art.</span>`;
      els.catalogGrid.innerHTML = "";
      els.emptyState.classList.remove("hidden");
      els.pagination.classList.add("hidden");
      return;
    }

    els.emptyState.classList.add("hidden");
    els.resultsSummary.innerHTML =
      `<span class="results-range">Mostrando <strong>${start + 1}–${end}</strong> de </span><strong>${total.toLocaleString("es-VE")}</strong> <span class="results-unit-full">artículos</span><span class="results-unit-short">art.</span>`;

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
    const promo = hasPromo(p);
    const promoBadge = promo
      ? `<span class="badge badge-promo">${getPromoBadgeText(p)}</span>`
      : "";
    const srcBadge =
      p._src === "drive"
        ? `<span class="badge badge-drive">Drive</span>`
        : p._src === "web"
        ? `<span class="badge badge-web">Web</span>`
        : p._src === "internet"
        ? `<span class="badge badge-internet">Internet</span>`
        : "";

    const stockBadge =
      p.s > 0
        ? `<span class="badge badge-stock-ok">${formatStockShort(p.s)}</span>`
        : `<span class="badge badge-stock-out">Agotado</span>`;

    const mediaHtml = p.img
      ? `<img src="${escapeHtml(getCardImageUrl(p.img))}" alt="${escapeHtml(p.d)}" loading="lazy" decoding="async" data-fallback-model="${escapeHtml(p.m)}" />`
      : fallbackSvgMarkup(p.m);

    const priceHtml = promo
      ? `<div class="price-stack">${p.p > 0 ? `<span class="price-old">${formatPrice(p.p)}</span>` : ""}<span class="price-promo">${formatPrice(p.promo)}</span></div>`
      : p.p > 0
      ? `<span class="card-price">${formatPrice(p.p)}</span>`
      : `<span class="card-price-na">Consultar</span>`;

    return `
      <article class="product-card" data-code="${escapeHtml(p.c)}">
        <div class="card-media" data-action="open-modal" data-code="${escapeHtml(p.c)}">
          <div class="card-badges">
            <div class="card-badges-left">${promoBadge}${srcBadge}</div>
            ${stockBadge}
          </div>
          ${mediaHtml}
        </div>
        <div class="card-body">
          <div class="list-info">
            <div class="card-cat">${escapeHtml(p.cat)}${p.sub ? ` · ${escapeHtml(p.sub)}` : ""}</div>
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
            <div class="card-footer-actions">
              <button type="button" class="card-quote-btn${inQuote ? " in-quote" : ""}" data-action="add-quote" data-code="${escapeHtml(p.c)}">
                ${inQuote ? `En lista (${qty})` : "+ Cotizar"}
              </button>
              <button type="button" class="card-share-btn" data-action="share-product" data-code="${escapeHtml(p.c)}" aria-label="Compartir ${escapeHtml(p.d)}" title="Compartir este artículo">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <circle cx="18" cy="5" r="3"></circle>
                  <circle cx="6" cy="12" r="3"></circle>
                  <circle cx="18" cy="19" r="3"></circle>
                  <line x1="8.59" y1="13.51" x2="15.42" y2="17.49"></line>
                  <line x1="15.41" y1="6.51" x2="8.59" y2="10.49"></line>
                </svg>
              </button>
            </div>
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

  function openModalUI(code) {
    const p = productByCode.get(code);
    if (!p) return false;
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
      p._src === "web"
        ? "krash-depot.com (Tienda Oficial)"
        : p._src === "drive"
        ? "Google Drive (Catálogo Fichas)"
        : p._src === "internet"
        ? "Internet (Modelo + Marca verificados)"
        : "Sin imagen registrada";

    els.modalBadges.innerHTML = `
      ${hasPromo(p) ? `<span class="badge badge-promo">${getPromoBadgeText(p)}</span>` : ""}
      ${p._src === "web" ? `<span class="badge badge-web">Imagen krash-depot.com</span>` : ""}
      ${p._src === "drive" ? `<span class="badge badge-drive">Imagen Google Drive</span>` : ""}
      ${p._src === "internet" ? `<span class="badge badge-internet">Imagen Internet</span>` : ""}
      ${p.s > 0 ? `<span class="badge badge-stock-ok">Disponible</span>` : `<span class="badge badge-stock-out">Sin stock</span>`}
    `;

    els.modalTitle.textContent = p.d;
    if (hasPromo(p)) {
      els.modalPrice.innerHTML = `${p.p > 0 ? `<span class="modal-price-old">${formatPrice(p.p)}</span>` : ""}<span>${formatPrice(p.promo)}</span>`;
    } else {
      els.modalPrice.textContent = formatPrice(p.p);
    }
    els.modalStock.textContent = formatStockModal(p.s);
    els.modalModel.textContent = p.m || "—";
    els.modalCode.textContent = p.c || "—";
    els.modalCategory.textContent = p.cat || "—";
    if (els.modalSubcategory) {
      els.modalSubcategory.textContent = p.sub || "—";
    }
    els.modalSource.textContent = srcLabel;

    updateModalQuoteButton();
    els.modal.classList.remove("hidden");
    syncBodyOverflow();
    return true;
  }

  function openModal(code) {
    const wasOpen = !els.modal.classList.contains("hidden");
    if (!openModalUI(code)) return;
    if (wasOpen && window.history.state?.krashNav && window.history.state.overlay === "modal") {
      replaceNavState({ overlay: "modal", modalCode: code });
    } else {
      pushNavState({ overlay: "modal", modalCode: code });
    }
  }

  function setModalImage(url, alt, model) {
    if (!url) {
      els.modalImgStage.innerHTML = fallbackSvgMarkup(model);
      return;
    }
    els.modalImgStage.innerHTML = `
      <img src="${escapeHtml(url)}" alt="${escapeHtml(alt)}" title="Haz clic para ampliar" />
      <button type="button" class="modal-zoom-btn" aria-label="Ampliar imagen" title="Ampliar imagen">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="11" cy="11" r="7"></circle>
          <path d="m21 21-4.35-4.35"></path>
          <path d="M11 8v6"></path>
          <path d="M8 11h6"></path>
        </svg>
        <span>Ampliar</span>
      </button>
    `;
    const img = els.modalImgStage.querySelector("img");
    const zoomBtn = els.modalImgStage.querySelector(".modal-zoom-btn");
    const openZoom = (e) => {
      e.stopPropagation();
      openImageLightbox(url, alt);
    };
    if (img) {
      img.addEventListener("click", openZoom);
      img.addEventListener("error", () => {
        els.modalImgStage.innerHTML = fallbackSvgMarkup(model);
      }, { once: true });
    }
    if (zoomBtn) {
      zoomBtn.addEventListener("click", openZoom);
    }
  }

  // ===========================================================================
  // Visor de ampliación / lupa de imagen (Lightbox)
  // ===========================================================================
  const lightboxState = {
    scale: 1,
    x: 0,
    y: 0,
    minScale: 1,
    maxScale: 4,
    dragging: false,
    moved: false,
    startX: 0,
    startY: 0,
    originX: 0,
    originY: 0,
    pinching: false,
    pinchStartDist: 0,
    pinchStartScale: 1,
  };

  function applyLightboxTransform() {
    if (!els.lightboxImg) return;
    if (lightboxState.scale <= 1) {
      lightboxState.scale = 1;
      lightboxState.x = 0;
      lightboxState.y = 0;
    }
    els.lightboxImg.style.transform = `translate(${lightboxState.x}px, ${lightboxState.y}px) scale(${lightboxState.scale})`;
    els.lightboxImg.classList.toggle("is-zoomed", lightboxState.scale > 1);
    if (els.lightboxZoomPct) {
      els.lightboxZoomPct.textContent = `${Math.round(lightboxState.scale * 100)}%`;
    }
    if (els.lightboxZoomOut) {
      els.lightboxZoomOut.disabled = lightboxState.scale <= lightboxState.minScale;
    }
    if (els.lightboxZoomIn) {
      els.lightboxZoomIn.disabled = lightboxState.scale >= lightboxState.maxScale;
    }
  }

  function setLightboxZoom(nextScale) {
    const clamped = Math.min(lightboxState.maxScale, Math.max(lightboxState.minScale, Math.round(nextScale * 100) / 100));
    lightboxState.scale = clamped;
    if (clamped <= 1) {
      lightboxState.x = 0;
      lightboxState.y = 0;
    }
    applyLightboxTransform();
  }

  function openImageLightbox(url, title) {
    if (!els.imageLightbox || !els.lightboxImg || !url) return;
    lightboxState.scale = 1;
    lightboxState.x = 0;
    lightboxState.y = 0;
    lightboxState.dragging = false;
    lightboxState.moved = false;
    lightboxState.pinching = false;
    els.lightboxImg.src = url;
    els.lightboxImg.alt = title || "Imagen ampliada";
    if (els.lightboxTitle) {
      els.lightboxTitle.textContent = title || "";
    }
    applyLightboxTransform();
    els.imageLightbox.classList.remove("hidden");
    syncBodyOverflow();
  }

  function closeImageLightbox() {
    if (!els.imageLightbox || els.imageLightbox.classList.contains("hidden")) return;
    els.imageLightbox.classList.add("hidden");
    lightboxState.dragging = false;
    lightboxState.pinching = false;
    if (els.lightboxImg) {
      els.lightboxImg.classList.remove("is-dragging");
    }
    syncBodyOverflow();
  }

  function setupImageLightbox() {
    if (!els.imageLightbox || !els.lightboxStage || !els.lightboxImg) return;

    els.lightboxClose?.addEventListener("click", closeImageLightbox);
    els.lightboxZoomIn?.addEventListener("click", () => setLightboxZoom(lightboxState.scale + 0.5));
    els.lightboxZoomOut?.addEventListener("click", () => setLightboxZoom(lightboxState.scale - 0.5));
    els.lightboxZoomReset?.addEventListener("click", () => setLightboxZoom(1));

    // Cerrar al hacer clic fuera de la imagen cuando no está ampliada
    els.lightboxStage.addEventListener("click", (e) => {
      if (e.target === els.lightboxStage && lightboxState.scale <= 1) {
        closeImageLightbox();
      }
    });

    // Zoom con rueda del mouse
    els.lightboxStage.addEventListener("wheel", (e) => {
      e.preventDefault();
      const delta = e.deltaY < 0 ? 0.25 : -0.25;
      setLightboxZoom(lightboxState.scale + delta);
    }, { passive: false });

    // Clic simple en la imagen: alternar entre 100% y 220% (si no hubo arrastre)
    els.lightboxImg.addEventListener("click", (e) => {
      e.stopPropagation();
      if (lightboxState.moved) {
        lightboxState.moved = false;
        return;
      }
      setLightboxZoom(lightboxState.scale > 1.05 ? 1 : 2.2);
    });

    // Arrastre con mouse para mover la imagen ampliada
    els.lightboxImg.addEventListener("mousedown", (e) => {
      if (e.button !== 0 || lightboxState.scale <= 1) return;
      e.preventDefault();
      lightboxState.dragging = true;
      lightboxState.moved = false;
      lightboxState.startX = e.clientX;
      lightboxState.startY = e.clientY;
      lightboxState.originX = lightboxState.x;
      lightboxState.originY = lightboxState.y;
      els.lightboxImg.classList.add("is-dragging");
    });

    window.addEventListener("mousemove", (e) => {
      if (!lightboxState.dragging) return;
      const dx = e.clientX - lightboxState.startX;
      const dy = e.clientY - lightboxState.startY;
      if (Math.abs(dx) > 3 || Math.abs(dy) > 3) lightboxState.moved = true;
      lightboxState.x = lightboxState.originX + dx;
      lightboxState.y = lightboxState.originY + dy;
      applyLightboxTransform();
    });

    window.addEventListener("mouseup", () => {
      if (!lightboxState.dragging) return;
      lightboxState.dragging = false;
      els.lightboxImg.classList.remove("is-dragging");
    });

    // Gestos táctiles en móvil: arrastrar (1 dedo) y pellizcar para zoom (2 dedos)
    const getTouchDist = (t1, t2) => Math.hypot(t2.clientX - t1.clientX, t2.clientY - t1.clientY);

    els.lightboxStage.addEventListener("touchstart", (e) => {
      if (e.touches.length === 2) {
        e.preventDefault();
        lightboxState.pinching = true;
        lightboxState.dragging = false;
        lightboxState.pinchStartDist = getTouchDist(e.touches[0], e.touches[1]);
        lightboxState.pinchStartScale = lightboxState.scale;
      } else if (e.touches.length === 1 && lightboxState.scale > 1) {
        lightboxState.dragging = true;
        lightboxState.moved = false;
        lightboxState.startX = e.touches[0].clientX;
        lightboxState.startY = e.touches[0].clientY;
        lightboxState.originX = lightboxState.x;
        lightboxState.originY = lightboxState.y;
      }
    }, { passive: false });

    els.lightboxStage.addEventListener("touchmove", (e) => {
      if (lightboxState.pinching && e.touches.length === 2) {
        e.preventDefault();
        const dist = getTouchDist(e.touches[0], e.touches[1]);
        if (lightboxState.pinchStartDist > 0) {
          setLightboxZoom(lightboxState.pinchStartScale * (dist / lightboxState.pinchStartDist));
        }
      } else if (lightboxState.dragging && e.touches.length === 1 && lightboxState.scale > 1) {
        e.preventDefault();
        const dx = e.touches[0].clientX - lightboxState.startX;
        const dy = e.touches[0].clientY - lightboxState.startY;
        if (Math.abs(dx) > 3 || Math.abs(dy) > 3) lightboxState.moved = true;
        lightboxState.x = lightboxState.originX + dx;
        lightboxState.y = lightboxState.originY + dy;
        applyLightboxTransform();
      }
    }, { passive: false });

    els.lightboxStage.addEventListener("touchend", (e) => {
      if (e.touches.length < 2) {
        lightboxState.pinching = false;
      }
      if (e.touches.length === 0) {
        lightboxState.dragging = false;
      }
    });
  }

  function closeModalUI() {
    closeImageLightbox();
    els.modal.classList.add("hidden");
    state.activeProduct = null;
    syncBodyOverflow();
  }

  function closeModal() {
    if (els.modal.classList.contains("hidden")) return;
    if (
      !isRestoringHistory &&
      window.history.state?.krashNav &&
      window.history.state.overlay === "modal" &&
      window.history.state.navIndex > 0 &&
      window.history.length > 1
    ) {
      window.history.back();
      return;
    }
    closeModalUI();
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

  function clearQuoteTimers() {
    if (quoteExpirationTimer) {
      clearTimeout(quoteExpirationTimer);
      quoteExpirationTimer = null;
    }
    if (quoteCountdownInterval) {
      clearInterval(quoteCountdownInterval);
      quoteCountdownInterval = null;
    }
  }

  function syncQuoteCardButtons() {
    if (!els.catalogGrid) return;
    els.catalogGrid.querySelectorAll('button[data-action="add-quote"][data-code]').forEach((cardBtn) => {
      const code = cardBtn.getAttribute("data-code");
      const qty = code ? state.quote[code] || 0 : 0;
      if (qty > 0) {
        cardBtn.classList.add("in-quote");
        cardBtn.textContent = `En lista (${qty})`;
      } else {
        cardBtn.classList.remove("in-quote");
        cardBtn.textContent = "+ Cotizar";
      }
    });
  }

  function syncQuoteUI() {
    updateQuoteBadge();
    renderQuoteDrawer();
    updateModalQuoteButton();
    syncQuoteCardButtons();
  }

  function clearQuote({ toastMessage = "" } = {}) {
    state.quote = {};
    saveQuote(false);
    syncQuoteUI();
    if (toastMessage) {
      showToast(toastMessage);
    }
  }

  function scheduleQuoteExpiration() {
    if (quoteExpirationTimer) {
      clearTimeout(quoteExpirationTimer);
      quoteExpirationTimer = null;
    }
    if (!hasQuoteItems()) return;

    let expiresAt = getQuoteExpiresAt();
    if (!expiresAt) {
      expiresAt = Date.now() + QUOTE_TTL_MS;
      setQuoteExpiresAt(expiresAt);
    }

    const remaining = expiresAt - Date.now();
    if (remaining <= 0) {
      checkQuoteExpiration(true);
      return;
    }

    quoteExpirationTimer = setTimeout(() => {
      checkQuoteExpiration(true);
    }, remaining + 50);
  }

  function checkQuoteExpiration(showExpiredToast = true) {
    if (!hasQuoteItems()) {
      clearQuoteTimers();
      return false;
    }
    const expiresAt = getQuoteExpiresAt();
    if (expiresAt > 0 && Date.now() >= expiresAt) {
      clearQuote({
        toastMessage: showExpiredToast
          ? "La cotización se limpió automáticamente tras 20 min"
          : "",
      });
      return true;
    }
    scheduleQuoteExpiration();
    return false;
  }

  function addToQuote(code, delta = 1) {
    checkQuoteExpiration(false);
    const current = state.quote[code] || 0;
    const next = current + delta;
    if (next <= 0) {
      delete state.quote[code];
    } else {
      state.quote[code] = next;
    }
    saveQuote(true);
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

  function formatQuoteRemainingLabel() {
    const expiresAt = getQuoteExpiresAt();
    if (!expiresAt) return "";
    const remainingMs = Math.max(0, expiresAt - Date.now());
    const minsLeft = Math.ceil(remainingMs / 60000);
    if (minsLeft <= 1) return " · Se limpia en <1 min";
    return ` · Se limpia en ${minsLeft} min`;
  }

  function renderQuoteDrawer() {
    const entries = Object.entries(state.quote)
      .map(([code, qty]) => ({ product: productByCode.get(code), qty }))
      .filter((x) => x.product);

    const totalUnits = entries.reduce((acc, x) => acc + x.qty, 0);
    const totalAmount = entries.reduce((acc, x) => acc + getEffectivePrice(x.product) * x.qty, 0);

    const baseSubtitle = `${totalUnits} ${totalUnits === 1 ? "artículo seleccionado" : "artículos seleccionados"}`;
    els.quoteSubtitle.textContent = totalUnits > 0 ? `${baseSubtitle}${formatQuoteRemainingLabel()}` : baseSubtitle;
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
        const unitPrice = getEffectivePrice(p);
        const oldPriceSpan = hasPromo(p) && p.p > 0
          ? `<span class="quote-price-old">${formatPrice(p.p)}</span>`
          : "";
        return `
          <div class="quote-item">
            <div class="quote-item-thumb">${thumb}</div>
            <div class="quote-item-info">
              <p class="quote-item-title">${escapeHtml(p.d)}</p>
              <div class="quote-item-meta">${escapeHtml(p.m || p.c)}</div>
              <div class="quote-item-price">${oldPriceSpan}${formatPrice(unitPrice)} × ${qty}</div>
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
      const unitPrice = getEffectivePrice(p);
      const sub = unitPrice * qty;
      total += sub;
      const promoNote = hasPromo(p) ? " (PROMO)" : "";
      lines.push(`${idx + 1}. ${p.d}${promoNote}`);
      lines.push(`   Modelo: ${p.m || p.c} | Cant: ${qty} | Unit: ${formatPrice(unitPrice)} | Sub: ${formatPrice(sub)}`);
    });
    lines.push("");
    lines.push(`*Total estimado: ${formatPrice(total)}*`);
    return lines.join("\n");
  }

  function openQuoteDrawerUI() {
    checkQuoteExpiration(false);
    renderQuoteDrawer();
    els.quoteDrawer.classList.remove("hidden");
    syncBodyOverflow();
    if (quoteCountdownInterval) clearInterval(quoteCountdownInterval);
    quoteCountdownInterval = setInterval(() => {
      if (els.quoteDrawer.classList.contains("hidden")) {
        clearInterval(quoteCountdownInterval);
        quoteCountdownInterval = null;
        return;
      }
      if (!checkQuoteExpiration(true) && hasQuoteItems()) {
        renderQuoteDrawer();
      }
    }, 15000);
  }

  function closeQuoteDrawerUI() {
    els.quoteDrawer.classList.add("hidden");
    if (quoteCountdownInterval) {
      clearInterval(quoteCountdownInterval);
      quoteCountdownInterval = null;
    }
    syncBodyOverflow();
  }

  function openQuoteDrawer() {
    if (!els.quoteDrawer.classList.contains("hidden")) return;
    openQuoteDrawerUI();
    pushNavState({ overlay: "quote", modalCode: null });
  }

  function closeQuoteDrawer() {
    if (els.quoteDrawer.classList.contains("hidden")) return;
    if (
      !isRestoringHistory &&
      window.history.state?.krashNav &&
      window.history.state.overlay === "quote" &&
      window.history.state.navIndex > 0 &&
      window.history.length > 1
    ) {
      window.history.back();
      return;
    }
    closeQuoteDrawerUI();
  }

  /* ========================================================================
     Eventos
     ======================================================================== */

  function bindEvents() {
    // Clic en el logo de Krash Depot: regresar a la página principal de categorías sin filtros
    els.brandHome?.addEventListener("click", (e) => {
      e.preventDefault();
      const wasHome = state.viewMode === "home";
      const hadOverlay = Boolean(getActiveOverlayName());

      state.query = "";
      state.category = "Todas";
      state.subcategory = "Todas";
      state.expandedCategory = null;
      state.inStockOnly = true;
      state.withImageOnly = false;
      state.imageSource = "all";
      state.sort = "featured";

      els.searchInput.value = "";
      els.searchClear.classList.add("hidden");
      els.filterInStock.checked = true;
      els.filterWithImg.checked = false;
      els.filterSource.value = "all";
      els.sortSelect.value = "featured";

      closeSearchSuggestions();
      sidebarChangedSelection = false;
      closeMobileSidebarUI();
      closeModalUI();
      closeQuoteDrawerUI();

      setViewMode("home");
      renderCategories();
      applyFilters(true);

      if (hadOverlay && window.history.state?.krashNav && window.history.state.overlay) {
        replaceNavState({ viewMode: "home", overlay: null, modalCode: null });
      } else if (!wasHome) {
        pushNavState({ viewMode: "home", overlay: null, modalCode: null });
      } else {
        replaceNavState({ viewMode: "home", overlay: null, modalCode: null });
      }

      window.scrollTo({ top: 0, behavior: "smooth" });
    });

    function clearSearchForCategoryNav() {
      clearTimeout(searchDebounce);
      const hadQuery = Boolean(state.query.trim() || (els.searchInput && els.searchInput.value.trim()));
      state.query = "";
      if (els.searchInput) els.searchInput.value = "";
      els.searchClear?.classList.add("hidden");
      closeSearchSuggestions();
      return hadQuery;
    }

    // Clic en una categoría de la página principal: entrar al catálogo filtrado
    els.homeGrid?.addEventListener("click", (e) => {
      const card = e.target.closest(".home-cat-card");
      if (!card) return;
      clearSearchForCategoryNav();
      const clickedCat = card.getAttribute("data-home-category") || "Todas";
      state.category = clickedCat;
      state.subcategory = "Todas";
      state.expandedCategory = clickedCat;
      setViewMode("catalog");
      renderCategories();
      applyFilters(true);
      pushNavState({ viewMode: "catalog", overlay: null, modalCode: null });
      window.scrollTo({ top: 0, behavior: "smooth" });
    });

    // Búsqueda predictiva con autocompletado y debounce suave
    els.searchInput.addEventListener("input", () => {
      const val = els.searchInput.value;
      els.searchClear.classList.toggle("hidden", !val);
      clearTimeout(searchDebounce);
      searchDebounce = setTimeout(() => {
        const prevQuery = state.query;
        const prevCat = state.category;
        const prevSub = state.subcategory;
        const wasHome = state.viewMode === "home";
        state.query = val;
        if (val.trim().length > 0) {
          if (state.category !== "Todas" || state.subcategory !== "Todas" || state.expandedCategory) {
            state.category = "Todas";
            state.subcategory = "Todas";
            state.expandedCategory = null;
            renderCategories();
          }
          if (wasHome) {
            setViewMode("catalog");
          }
        }
        renderSearchSuggestions(val);
        applyFilters(true);
        const catCleared = prevCat !== state.category || prevSub !== state.subcategory;
        if (val.trim().length > 0 && (wasHome || prevQuery.trim().length === 0 || catCleared)) {
          pushNavState({ viewMode: state.viewMode, overlay: null, modalCode: null });
        } else {
          replaceNavState();
        }
      }, 110);
    });

    els.searchInput.addEventListener("focus", () => {
      if (els.searchInput.value.trim().length >= 2) {
        renderSearchSuggestions(els.searchInput.value);
      }
    });

    function commitGlobalSearch() {
      clearTimeout(searchDebounce);
      const rawVal = els.searchInput.value;
      const trimmed = rawVal.trim();
      const prevCat = state.category;
      const prevSub = state.subcategory;
      const prevQuery = state.query;
      const wasHome = state.viewMode === "home";

      state.query = rawVal;
      els.searchClear.classList.toggle("hidden", !rawVal);

      if (trimmed.length > 0) {
        state.category = "Todas";
        state.subcategory = "Todas";
        state.expandedCategory = null;
        if (wasHome) {
          setViewMode("catalog");
        }
        renderCategories();
      }

      applyFilters(true);
      closeSearchSuggestions();

      const changed = wasHome || prevCat !== state.category || prevSub !== state.subcategory || prevQuery.trim() !== trimmed;
      if (trimmed.length > 0 && changed) {
        pushNavState({ viewMode: state.viewMode, overlay: null, modalCode: null });
      } else {
        replaceNavState();
      }
      els.searchInput.blur();
      window.scrollTo({ top: 0, behavior: "smooth" });
    }

    const searchForm = document.getElementById("search-form");
    searchForm?.addEventListener("submit", (e) => {
      e.preventDefault();
      commitGlobalSearch();
    });

    els.searchInput.addEventListener("search", () => {
      if (els.searchInput.value.trim().length > 0) {
        commitGlobalSearch();
      }
    });

    els.searchInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.keyCode === 13 || e.which === 13) {
        e.preventDefault();
        if (state.sugOpen && state.sugIndex >= 0) {
          const items = els.searchSuggestions.querySelectorAll(".sug-item, .sug-footer");
          if (items[state.sugIndex]) {
            items[state.sugIndex].click();
            return;
          }
        }
        commitGlobalSearch();
        return;
      }
      if (!state.sugOpen) {
        return;
      }
      const items = els.searchSuggestions.querySelectorAll(".sug-item, .sug-footer");
      if (e.key === "Tab") {
        const firstChip = els.searchSuggestions.querySelector(".sug-chip");
        if (firstChip) {
          e.preventDefault();
          firstChip.click();
        }
      } else if (e.key === "ArrowDown") {
        e.preventDefault();
        state.sugIndex = (state.sugIndex + 1) % Math.max(1, items.length);
        updateSugHighlight();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        state.sugIndex = state.sugIndex <= 0 ? items.length - 1 : state.sugIndex - 1;
        updateSugHighlight();
      } else if (e.key === "Escape") {
        closeSearchSuggestions();
      }
    });

    els.searchSuggestions.addEventListener("mousedown", (e) => {
      // Evitar que el blur del input cierre el panel antes del click
      e.preventDefault();
    });

    els.searchSuggestions.addEventListener("click", (e) => {
      const chip = e.target.closest('[data-sug-action="fill"]');
      if (chip) {
        const val = chip.getAttribute("data-sug-value") || "";
        const prevQuery = state.query;
        const wasHome = state.viewMode === "home";
        els.searchInput.value = val;
        els.searchClear.classList.remove("hidden");
        state.query = val;
        if (val.trim().length > 0) {
          state.category = "Todas";
          state.subcategory = "Todas";
          state.expandedCategory = null;
          renderCategories();
        }
        if (wasHome) setViewMode("catalog");
        applyFilters(true);
        renderSearchSuggestions(val);
        if (wasHome || prevQuery.trim().length === 0) {
          pushNavState({ viewMode: "catalog", overlay: null, modalCode: null });
        } else {
          replaceNavState();
        }
        els.searchInput.focus();
        return;
      }
      const openBtn = e.target.closest('[data-sug-action="open"]');
      if (openBtn) {
        const code = openBtn.getAttribute("data-code");
        closeSearchSuggestions();
        openModal(code);
        return;
      }
      const allBtn = e.target.closest('[data-sug-action="search-all"]');
      if (allBtn) {
        commitGlobalSearch();
      }
    });

    document.addEventListener("click", (e) => {
      if (state.sugOpen && !e.target.closest(".search-wrap")) {
        closeSearchSuggestions();
      }
    });

    els.searchClear.addEventListener("click", () => {
      els.searchInput.value = "";
      els.searchClear.classList.add("hidden");
      state.query = "";
      closeSearchSuggestions();
      applyFilters(true);
      replaceNavState();
      els.searchInput.focus();
    });

    // Atajo "/" para buscar y Escape para cerrar modales
    document.addEventListener("keydown", (e) => {
      if (e.key === "/" && document.activeElement !== els.searchInput) {
        e.preventDefault();
        els.searchInput.focus();
      } else if (e.key === "Escape") {
        if (els.imageLightbox && !els.imageLightbox.classList.contains("hidden")) closeImageLightbox();
        else if (!els.modal.classList.contains("hidden")) closeModal();
        else if (!els.quoteDrawer.classList.contains("hidden")) closeQuoteDrawer();
        else if (els.sidebar?.classList.contains("open")) closeMobileSidebar();
      }
    });

    // Barra lateral móvil
    els.mobileCatsBtn?.addEventListener("click", openMobileSidebar);
    els.sidebarCloseBtn?.addEventListener("click", closeMobileSidebar);
    els.sidebarBackdrop?.addEventListener("click", closeMobileSidebar);

    // Categorías y sublíneas en barra lateral
    els.categoriesList.addEventListener("click", (e) => {
      const subBtn = e.target.closest(".sidebar-sub-item");
      if (subBtn) {
        const hadQuery = clearSearchForCategoryNav();
        const prevSub = state.subcategory;
        const nextSub = subBtn.getAttribute("data-subcategory") || "Todas";
        const sidebarWasOpen = Boolean(els.sidebar?.classList.contains("open"));
        state.subcategory = nextSub;
        renderCategories();
        applyFilters(true);
        sidebarChangedSelection = false;
        closeMobileSidebarUI();
        if (sidebarWasOpen && window.history.state?.krashNav && window.history.state.overlay === "sidebar") {
          replaceNavState({ overlay: null, modalCode: null });
        } else if (prevSub !== nextSub || hadQuery) {
          pushNavState({ overlay: null, modalCode: null });
        }
        window.scrollTo({ top: 0, behavior: "smooth" });
        return;
      }
      const btn = e.target.closest(".sidebar-cat-item");
      if (!btn) return;
      const hadQuery = clearSearchForCategoryNav();
      const prevCat = state.category;
      const prevSub = state.subcategory;
      const sidebarWasOpen = Boolean(els.sidebar?.classList.contains("open"));
      const clickedCat = btn.getAttribute("data-category") || "Todas";
      let closedSidebar = false;

      if (clickedCat === "Todas") {
        state.category = "Todas";
        state.subcategory = "Todas";
        state.expandedCategory = null;
        sidebarChangedSelection = false;
        closeMobileSidebarUI();
        closedSidebar = true;
      } else if (state.category === clickedCat && state.expandedCategory === clickedCat) {
        // Segundo clic sobre la misma categoría: ocultar las subcategorías
        state.expandedCategory = null;
      } else {
        // Primer clic (o categoría distinta): mostrar todo lo de la categoría y desplegar subcategorías
        state.category = clickedCat;
        state.subcategory = "Todas";
        state.expandedCategory = clickedCat;
      }
      renderCategories();
      applyFilters(true);

      const selectionChanged = prevCat !== state.category || prevSub !== state.subcategory || hadQuery;
      if (sidebarWasOpen && window.history.state?.krashNav && window.history.state.overlay === "sidebar") {
        if (closedSidebar) {
          replaceNavState({ overlay: null, modalCode: null });
        } else {
          if (selectionChanged) sidebarChangedSelection = true;
          replaceNavState({ overlay: "sidebar", modalCode: null });
        }
      } else if (selectionChanged) {
        pushNavState({ overlay: null, modalCode: null });
      } else {
        replaceNavState();
      }
      window.scrollTo({ top: 0, behavior: "smooth" });
    });

    // Barra horizontal de sublíneas sobre la grilla
    els.subcategoriesBar?.addEventListener("click", (e) => {
      const btn = e.target.closest(".sub-pill");
      if (!btn) return;
      const hadQuery = clearSearchForCategoryNav();
      const prevSub = state.subcategory;
      const nextSub = btn.getAttribute("data-subcategory") || "Todas";
      state.subcategory = nextSub;
      renderCategories();
      applyFilters(true);
      if (prevSub !== nextSub || hadQuery) {
        pushNavState({ overlay: null, modalCode: null });
      }
    });

    // Categorías rápidas en barra fija móvil
    els.mobileCatStrip?.addEventListener("click", (e) => {
      const btn = e.target.closest(".mobile-cat-pill");
      if (!btn) return;
      const hadQuery = clearSearchForCategoryNav();
      const prevCat = state.category;
      const prevSub = state.subcategory;
      const clickedCat = btn.getAttribute("data-category") || "Todas";
      if (clickedCat === "Todas") {
        state.category = "Todas";
        state.subcategory = "Todas";
        state.expandedCategory = null;
      } else if (state.category === clickedCat && state.expandedCategory === clickedCat) {
        state.expandedCategory = null;
      } else {
        state.category = clickedCat;
        state.subcategory = "Todas";
        state.expandedCategory = clickedCat;
      }
      renderCategories();
      applyFilters(true);
      if (prevCat !== state.category || prevSub !== state.subcategory || hadQuery) {
        pushNavState({ overlay: null, modalCode: null });
      } else {
        replaceNavState();
      }
      window.scrollTo({ top: 0, behavior: "smooth" });
    });

    // Botón desplegable de filtros secundarios
    els.filtersToggleBtn?.addEventListener("click", () => {
      const isOpen = els.filtersToggleBtn.getAttribute("aria-expanded") === "true";
      setFiltersPanelOpen(!isOpen);
    });

    // Compartir enlace específico de la categoría o filtro activo
    els.shareViewBtn?.addEventListener("click", () => {
      shareCurrentSelection();
    });

    // Filtros
    els.filterInStock.addEventListener("change", () => {
      state.inStockOnly = els.filterInStock.checked;
      updateFiltersBadge();
      renderCategories();
      applyFilters(true);
      replaceNavState();
    });

    els.filterWithImg.addEventListener("change", () => {
      state.withImageOnly = els.filterWithImg.checked;
      updateFiltersBadge();
      applyFilters(true);
      replaceNavState();
    });

    els.filterSource.addEventListener("change", () => {
      state.imageSource = els.filterSource.value;
      updateFiltersBadge();
      applyFilters(true);
      replaceNavState();
    });

    els.sortSelect.addEventListener("change", () => {
      state.sort = els.sortSelect.value;
      applyFilters(true);
      replaceNavState();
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
      state.subcategory = "Todas";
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
      pushNavState({ overlay: null, modalCode: null });
    });

    // Delegación en la grilla
    els.catalogGrid.addEventListener("click", (e) => {
      const shareBtn = e.target.closest('[data-action="share-product"]');
      if (shareBtn) {
        e.stopPropagation();
        const code = shareBtn.getAttribute("data-code");
        const prod = state.products.find((p) => p.c === code);
        if (prod) shareProduct(prod);
        return;
      }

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
      if (!Number.isNaN(nextPage) && nextPage !== state.page) {
        state.page = nextPage;
        renderCatalog();
        pushNavState({ overlay: null, modalCode: null });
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
    els.modalShareBtn?.addEventListener("click", () => {
      if (state.activeProduct) {
        shareProduct(state.activeProduct);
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
      if (checkQuoteExpiration(true)) return;
      const txt = buildQuoteText();
      if (!txt) return showToast("Tu cotización está vacía");
      copyToClipboard(txt, "Cotización copiada al portapapeles");
    });
    els.quoteWhatsappBtn.addEventListener("click", () => {
      if (checkQuoteExpiration(true)) return;
      const txt = buildQuoteText();
      if (!txt) return showToast("Tu cotización está vacía");
      window.open(`https://wa.me/584146103460?text=${encodeURIComponent(txt)}`, "_blank", "noopener,noreferrer");
      clearQuote({ toastMessage: "Cotización enviada por WhatsApp" });
      closeQuoteDrawer();
    });
    els.quoteClearBtn.addEventListener("click", () => {
      clearQuote({ toastMessage: "Cotización vaciada" });
    });

    setupImageLightbox();
  }

  document.addEventListener("DOMContentLoaded", init);
})();
