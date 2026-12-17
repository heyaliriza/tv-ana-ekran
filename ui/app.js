/*
 * TV ana ekranı — kumanda (yön tuşları + OK + Geri + sayı tuşları) ile gezilir.
 *
 * TV'de Android tarafı `window.TVBridge` nesnesini sağlar. Yoksa (bilgisayarda önizleme)
 * sayfa demo modunda çalışır.
 *
 *   TVBridge.launchApp(pkg)            -> true/false (yalnızca TV'de kurulu, açılabilir uygulamalar)
 *   TVBridge.listApps()                -> '[{"pkg","label"}]'
 *   TVBridge.appImage(pkg)             -> '{"banner":bool,"src":"data:image/png;base64,..."}'
 *   TVBridge.openInput(id)             -> "tv" | "hdmi1".."hdmi4" | "usb"
 *   TVBridge.listInputs()              -> '[{"device":"PlayStation 5"}, ...]' (HDMI sırasıyla)
 *   TVBridge.openSettings(target)
 *   TVBridge.previewScreensaver()
 *   TVBridge.weather(lat, lon, token)  -> sonuç window.onWeather([sıcaklık, kod, gündüz, token])
 *
 * Paket adları TCL Smart TV Pro (Android 14) üzerinde `adb shell pm list packages` ile doğrulandı.
 */
(() => {
  "use strict";

  const bridge = window.TVBridge || null;

  // ---------- Simgeler (sabit, kendi çizimimiz) ----------
  const ICONS = {
    play:    '<rect x="2.5" y="5" width="19" height="14" rx="4"/><path d="M10 9.3v5.4l4.6-2.7z" fill="currentColor"/>',
    plus:    '<rect x="3" y="5" width="18" height="13" rx="3"/><path d="M12 8.5v6M9 11.5h6M9 21h6"/>',
    video:   '<rect x="2.5" y="6" width="13" height="12" rx="2.5"/><path d="M15.5 10.5 21 7.5v9l-5.5-3z"/>',
    ball:    '<circle cx="12" cy="12" r="9"/><path d="M12 8l3.3 2.4-1.3 3.9h-4l-1.3-3.9z"/><path d="M12 3v5M15.3 10.4l4.9-1.6M14 14.3l2.9 4.1M10 14.3l-2.9 4.1M8.7 10.4 3.8 8.8"/>',
    tv:      '<rect x="3" y="5" width="18" height="12" rx="2.5"/><path d="M8 20.5h8"/>',
    music:   '<circle cx="12" cy="12" r="9.5"/><path d="M10.5 15.5v-7l5-1v6.5"/><circle cx="9" cy="15.5" r="1.5"/><circle cx="14" cy="14" r="1.5"/>',
    film:    '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M7.5 4v16M16.5 4v16M3 9h4.5M3 15h4.5M16.5 9H21M16.5 15H21"/>',
    antenna: '<rect x="3" y="7" width="18" height="12.5" rx="2.5"/><path d="M8.5 3.5 12 7l3.5-3.5"/>',
    hdmi:    '<path d="M3 8.5h18V13l-3 3H6l-3-3z"/><path d="M7.5 11.5h9"/>',
    usb:     '<path d="M12 3v15"/><circle cx="12" cy="19.5" r="1.8"/><path d="M12 14.5 7.5 12V9M12 12l4.5-2.5V7"/><rect x="6.3" y="6.8" width="2.4" height="2.4" rx=".5"/><circle cx="16.5" cy="5.8" r="1.2"/>',
    image:   '<rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="9.5" r="1.8"/><path d="m21 15.5-5-5L5.5 20"/>',
    sliders: '<path d="M4 7h9.5M18.5 7H20M4 17h3.5M12.5 17H20"/><circle cx="16" cy="7" r="2.5"/><circle cx="10" cy="17" r="2.5"/>',
    edit:    '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13 7 4 4"/>',
    add:     '<path d="M13 4H6a3 3 0 0 0-3 3v10a3 3 0 0 0 3 3h12a3 3 0 0 0 3-3v-5"/><path d="m21 15-5-5-10.5 10"/><path d="M19 2v6M16 5h6"/>',
    check:   '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    plusSm:  '<path d="M12 5v14M5 12h14"/>',
    grid:    '<rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/>',
    chevL:   '<path d="m14.5 6-6 6 6 6"/>',
    chevR:   '<path d="m9.5 6 6 6-6 6"/>',
    sun:     '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6 6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4"/>',
    moon:    '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    partly:  '<circle cx="8.5" cy="8.5" r="3"/><path d="M8.5 2.5v1.2M3.7 4.2l.9.9M2.5 8.5h1.2M13.3 4.2l-.9.9"/><path d="M9 20h9a3.4 3.4 0 0 0 .3-6.8 5 5 0 0 0-9.6 1.2A2.8 2.8 0 0 0 9 20z"/>',
    cloud:   '<path d="M7 18.5h10.5a4 4 0 0 0 .4-8 6 6 0 0 0-11.6 1.6A3.3 3.3 0 0 0 7 18.5z"/>',
    rain:    '<path d="M7 15h10.5a3.6 3.6 0 0 0 .4-7.2 5.6 5.6 0 0 0-10.8 1.4A3 3 0 0 0 7 15z"/><path d="m9 18-1 2.5M13 18l-1 2.5M17 18l-1 2.5"/>',
    snow:    '<path d="M7 14h10.5a3.6 3.6 0 0 0 .4-7.2 5.6 5.6 0 0 0-10.8 1.4A3 3 0 0 0 7 14z"/><path d="M8.5 18h.01M12 20h.01M15.5 18h.01M10 21.5h.01M14 21.5h.01" stroke-width="2.6"/>',
    storm:   '<path d="M7 14h10.5a3.6 3.6 0 0 0 .4-7.2 5.6 5.6 0 0 0-10.8 1.4A3 3 0 0 0 7 14z"/><path d="m12.5 15-2.5 4h3.5l-2 3.5"/>',
    fog:     '<path d="M4 9h16M6 13h12M4 17h16"/>',
  };

  function icon(name, strokeWidth = 1.7) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", String(strokeWidth));
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");
    svg.innerHTML = ICONS[name]; // yalnızca yukarıdaki sabit metinler
    return svg;
  }

  // ---------- Veriler ----------
  // bg/fg/ic: logo yoksa kullanılan renkler. logoBg: logo varken kartın zemini.
  const APPS = [
    { label: "YouTube",       pkg: "com.google.android.youtube.tv",      icon: "play",  bg: "#D9252B", fg: "#fff",    ic: "#fff",    logo: "logolar/youtube.svg",       logoBg: "#ffffff", logoW: "72%", logoH: "40%" },
    { label: "TV+",           pkg: "com.turkcell.ott",                   icon: "plus",  bg: "#17245E", fg: "#fff",    ic: "#FFC93C", logo: "logolar/tvplus.svg",        logoBg: "#14204F", logoW: "46%", logoH: "46%" },
    { label: "Amazon Prime",  pkg: "com.amazon.amazonvideo.livingroom",  icon: "video", bg: "#0A68B8", fg: "#fff",    ic: "#fff",    logo: "logolar/prime-video.svg",   logoBg: "#0F171E", logoW: "74%", logoH: "50%" },
    { label: "S Sport Plus",  pkg: "com.ssportplus.dice",                icon: "ball",  bg: "#0E5A3A", fg: "#fff",    ic: "#fff",    logo: "logolar/s-sport-plus.png",  logoBg: "#ffffff", logoW: "70%", logoH: "84%" },
    { label: "Apple TV",      pkg: "com.apple.atve.androidtv.appletv",   icon: "tv",    bg: "#ECECEF", fg: "#111114", ic: "#111114", logo: "logolar/apple-tv.svg",      logoBg: "#ECECEF", logoW: "52%", logoH: "42%" },
    { label: "YouTube Music", pkg: "com.google.android.youtube.tvmusic", icon: "music", bg: "#18181B", fg: "#fff",    ic: "#FF4A52", logo: "logolar/youtube-music.svg", logoBg: "#18181B", logoW: "76%", logoH: "36%" },
    { label: "Netflix",       pkg: "com.netflix.ninja",                  icon: "film",  bg: "#7F0A12", fg: "#fff",    ic: "#fff",    logo: "logolar/netflix.svg",       logoBg: "#000000", logoW: "70%", logoH: "36%" },
  ];
  const BUILTIN = new Map(APPS.map((a) => [a.pkg, a]));

  // Bilgisayarda önizlerken TV'deki diğer uygulamaların yerine geçen örnekler
  const DEMO_INSTALLED = [
    { pkg: "com.spotify.tv.android", label: "Spotify" },
    { pkg: "com.disney.disneyplus", label: "Disney+" },
    { pkg: "org.xbmc.kodi", label: "Kodi" },
    { pkg: "com.google.android.youtube.tvkids", label: "YouTube Kids" },
  ];
  const DEMO_INPUTS = [{ device: "" }, { device: "PlayStation 5" }, { device: "" }];

  const HDMI_NAMES = ["Otomatik", "PlayStation", "Xbox", "Nintendo Switch", "Uydu alıcısı", "Bilgisayar", "Ses sistemi", "Apple TV", "TV kutusu", "Kamera"];

  const CITIES = [
    ["İstanbul", 41.01, 28.98], ["Ankara", 39.93, 32.86], ["İzmir", 38.42, 27.14], ["Bursa", 40.19, 29.06],
    ["Antalya", 36.9, 30.71], ["Adana", 37.0, 35.32], ["Konya", 37.87, 32.48], ["Gaziantep", 37.07, 37.38],
    ["Kocaeli", 40.77, 29.92], ["Mersin", 36.8, 34.64], ["Kayseri", 38.73, 35.49], ["Eskişehir", 39.78, 30.52],
    ["Samsun", 41.29, 36.33], ["Trabzon", 41.0, 39.72], ["Diyarbakır", 37.91, 40.24], ["Şanlıurfa", 37.17, 38.79],
    ["Erzurum", 39.9, 41.27], ["Malatya", 38.35, 38.31], ["Van", 38.5, 43.38], ["Hatay", 36.2, 36.16],
    ["Denizli", 37.78, 29.09], ["Muğla", 37.22, 28.36], ["Aydın", 37.85, 27.84], ["Manisa", 38.61, 27.43],
    ["Balıkesir", 39.65, 27.88], ["Çanakkale", 40.15, 26.41], ["Tekirdağ", 40.98, 27.51], ["Edirne", 41.68, 26.56],
    ["Sakarya", 40.76, 30.4], ["Kahramanmaraş", 37.58, 36.94],
  ];

  // Sıra değişmemeli: seçilen arka plan sıra numarasıyla saklanır. Yeniler sona eklenir.
  const WALLPAPERS = [
    { name: "Dağlarda gün batımı", file: "dag-gunbatimi",  kind: "manzara" },
    { name: "Kuzey ışıkları",      file: "kuzey-isiklari", kind: "manzara" },
    { name: "Okyanusta ay",        file: "okyanus-ay",     kind: "manzara" },
    { name: "Çöl kumulları",       file: "col-kumullari",  kind: "manzara" },
    { name: "Sisli orman",         file: "sisli-orman",    kind: "manzara" },
    { name: "Samanyolu",           file: "samanyolu",      kind: "manzara" },
    { name: "Vadide balonlar",     file: "balonlar",       kind: "manzara" },
    { name: "Retro ufuk",          file: "retro-ufuk",     kind: "oyun" },
    { name: "Piksel tepeler",      file: "piksel-tepeler", kind: "oyun" },
    { name: "Piksel uzay",         file: "piksel-uzay",    kind: "oyun" },
    { name: "Kumanda deseni",      file: "kumanda-deseni", kind: "oyun" },
    { name: "Neon şehir",          file: "neon-sehir",     kind: "oyun" },
    { name: "Platform oyunu",      file: "platform-oyunu", kind: "oyun" },
    { name: "Neon labirent",       file: "neon-labirent",  kind: "oyun" },
    { name: "Göl yansıması",       file: "gol-yansima",    kind: "manzara" },
    { name: "Lavanta tarlası",     file: "lavanta",        kind: "manzara" },
    { name: "Karlı dağlar",        file: "karli-daglar",   kind: "manzara" },
    { name: "Tropik ada",          file: "tropik-ada",     kind: "manzara" },
    { name: "Kiraz bahçesi",       file: "kiraz-bahcesi",  kind: "manzara" },
    { name: "Piksel kale",         file: "piksel-kale",    kind: "oyun" },
    { name: "Piksel zindan",       file: "piksel-zindan",  kind: "oyun" },
    { name: "Voksel ada",          file: "voksel-ada",     kind: "oyun" },
    { name: "Tel dağlar",          file: "tel-daglar",     kind: "oyun" },
    { name: "Piksel kış köyü",     file: "piksel-kis",     kind: "oyun" },
  ].map((w) => ({
    name: w.name,
    file: w.file,
    kind: w.kind,
    src: `arka-planlar/${w.file}.jpg`,          // 1920×1080 tam ekran
    thumb: `arka-planlar/kucuk/${w.file}.jpg`,  // seçici için 400×225
  }));
  const WALL_INDEX = Object.fromEntries(WALLPAPERS.map((w, i) => [w.file, i]));

  // "Günün saatine göre": [başlangıç saati, uygun görseller]. 23:00–05:00 gece.
  const TIME_SLOTS = [
    [5,  ["col-kumullari", "balonlar", "gol-yansima", "kiraz-bahcesi"]],
    [9,  ["sisli-orman", "balonlar", "piksel-tepeler", "platform-oyunu", "kiraz-bahcesi", "voksel-ada"]],
    [17, ["dag-gunbatimi", "retro-ufuk", "lavanta", "tropik-ada", "piksel-kis"]],
    [20, ["neon-sehir", "okyanus-ay", "kumanda-deseni", "piksel-kale", "piksel-zindan", "karli-daglar"]],
    [23, ["samanyolu", "kuzey-isiklari", "piksel-uzay", "neon-labirent", "tel-daglar"]],
  ];

  // Ekran koruyucu seçenekleri: [değer, görünen ad]
  const SS_SETS = [["hepsi", "Tüm görseller"], ["manzara", "Manzaralar"], ["oyun", "Oyun temalı"], ["secili", "Seçtiğim arka plan"], ["yok", "Görsel yok (yalnızca saat)"]];
  const SS_STEPS = [[15, "15 saniye"], [30, "30 saniye"], [60, "1 dakika"], [180, "3 dakika"], [300, "5 dakika"]];
  const SS_MOTIONS = [["yakin", "Yavaş yakınlaşma"], ["kayma", "Yatay kayma"], ["sabit", "Hareketsiz"]];
  const SS_CLOCKS = [["kose", "Sol altta"], ["orta", "Ortada büyük"], ["yok", "Gizli"]];
  const SS_DIMS = [[0, "Kapalı"], [30, "%30"], [60, "%60"]];
  const SS_DEFAULT = { set: "hepsi", step: 30, motion: "yakin", clock: "kose", dim: 0 };

  const BG_MODES = [["sabit", "Seçtiğim görsel"], ["saat", "Günün saatine göre"], ["gun", "Her gün farklı"]];

  const CUSTOM = "custom";
  const STORE = { bg: "tv.arkaPlan", custom: "tv.kendiGorselim", cfg: "tv.ayarlar", last: "tv.sonUygulama" };
  const PKG_RE = /^[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)+$/;

  // ---------- Kalıcı ayarlar (yalnızca bu TV'de saklanır) ----------
  function load(key) {
    try { return localStorage.getItem(key); } catch { return null; }
  }
  function save(key, value) {
    try { localStorage.setItem(key, value); return true; } catch { return false; }
  }

  function loadCfg() {
    let raw;
    try { raw = JSON.parse(load(STORE.cfg) || "{}") || {}; } catch { raw = {}; }
    const c = { apps: APPS.map((a) => a.pkg), names: {}, hidden: [], bgMode: "sabit", city: -1, startLast: true, ss: { ...SS_DEFAULT } };
    if (Array.isArray(raw.apps)) {
      c.apps = [...new Set(raw.apps.filter((p) => typeof p === "string" && PKG_RE.test(p)))].slice(0, 40);
    }
    if (raw.names && typeof raw.names === "object") {
      for (const [k, v] of Object.entries(raw.names)) {
        if (/^hdmi[1-4]$/.test(k) && Number.isInteger(v) && v > 0 && v < HDMI_NAMES.length) c.names[k] = v;
      }
    }
    if (Array.isArray(raw.hidden)) c.hidden = raw.hidden.filter((id) => /^(tv|usb|hdmi[1-4])$/.test(id));
    if (BG_MODES.some((m) => m[0] === raw.bgMode)) c.bgMode = raw.bgMode;
    if (Number.isInteger(raw.city) && raw.city >= -1 && raw.city < CITIES.length) c.city = raw.city;
    if (typeof raw.startLast === "boolean") c.startLast = raw.startLast;
    if (raw.ss && typeof raw.ss === "object") {
      const pick = (list, v, d) => (list.some((o) => o[0] === v) ? v : d);
      c.ss = {
        set: pick(SS_SETS, raw.ss.set, SS_DEFAULT.set),
        step: pick(SS_STEPS, raw.ss.step, SS_DEFAULT.step),
        motion: pick(SS_MOTIONS, raw.ss.motion, SS_DEFAULT.motion),
        clock: pick(SS_CLOCKS, raw.ss.clock, SS_DEFAULT.clock),
        dim: pick(SS_DIMS, raw.ss.dim, SS_DEFAULT.dim),
      };
    }
    return c;
  }

  const cfg = loadCfg();
  const saveCfg = () => save(STORE.cfg, JSON.stringify(cfg));

  let customSrc = load(STORE.custom);
  if (customSrc && !customSrc.startsWith("data:image/")) customSrc = null;
  let currentBg = load(STORE.bg) ?? "0";
  if (currentBg === CUSTOM ? !customSrc : !WALLPAPERS[Number(currentBg)]) currentBg = "0";

  // ---------- TV'den gelen bilgiler ----------
  function readInstalled() {
    if (!bridge) return DEMO_INSTALLED;
    try {
      const list = JSON.parse(bridge.listApps());
      if (!Array.isArray(list)) return [];
      return list
        .filter((a) => a && typeof a.pkg === "string" && PKG_RE.test(a.pkg) && typeof a.label === "string")
        .map((a) => ({ pkg: a.pkg, label: a.label.slice(0, 40) }));
    } catch { return []; }
  }

  function readInputs() {
    let ports = DEMO_INPUTS;
    if (bridge) {
      try { ports = JSON.parse(bridge.listInputs()); } catch { ports = []; }
      if (!Array.isArray(ports)) ports = [];
    }
    const count = ports.length ? Math.min(4, ports.length) : 3;
    const list = [{ id: "tv", label: "Canlı TV", icon: "antenna" }];
    for (let n = 1; n <= count; n++) {
      const p = ports[n - 1];
      const device = p && typeof p.device === "string" ? p.device.trim().slice(0, 28) : "";
      list.push({ id: `hdmi${n}`, port: `HDMI ${n}`, device, icon: "hdmi" });
    }
    list.push({ id: "usb", label: "USB", icon: "usb" });
    return list;
  }

  const installed = readInstalled();
  const installedMap = new Map(installed.map((a) => [a.pkg, a]));
  const inputs = readInputs();

  // TV'den kaldırılmış uygulamaları listeden çıkar (liste alınamadıysa dokunma).
  if (bridge && installed.length) {
    const before = cfg.apps.length;
    cfg.apps = cfg.apps.filter((p) => BUILTIN.has(p) || installedMap.has(p));
    if (cfg.apps.length !== before) saveCfg();
  }

  function appByPkg(pkg) {
    if (BUILTIN.has(pkg)) return BUILTIN.get(pkg);
    const a = installedMap.get(pkg);
    return a ? { pkg, label: a.label } : null;
  }
  const visibleApps = () => cfg.apps.map(appByPkg).filter(Boolean);
  const visibleSources = () => inputs.filter((s) => !cfg.hidden.includes(s.id));

  function sourceName(s) {
    if (!s.port) return s.label;
    const k = cfg.names[s.id];
    return k ? HDMI_NAMES[k] : s.device || s.port;
  }

  const imageCache = new Map();
  function appImage(pkg) {
    if (!bridge) return null;
    if (imageCache.has(pkg)) return imageCache.get(pkg);
    let v = null;
    try {
      const o = JSON.parse(bridge.appImage(pkg));
      if (o && typeof o.src === "string" && o.src.startsWith("data:image/png;base64,")) v = { src: o.src, banner: o.banner === true };
    } catch { v = null; }
    imageCache.set(pkg, v);
    return v;
  }

  // ---------- Çizim (metinler textContent ile: HTML olarak yorumlanmaz) ----------
  const $ = (id) => document.getElementById(id);
  const stage = $("stage");

  function el(tag, className, text) {
    const n = document.createElement(tag);
    if (className) n.className = className;
    if (text != null) n.textContent = text;
    return n;
  }

  function renderHeader() {
    for (const btn of document.querySelectorAll(".actions [data-icon]")) {
      btn.appendChild(icon(btn.dataset.icon));
      btn.dataset.label = btn.getAttribute("aria-label");
    }
  }

  // Uygulama kartı: hazır uygulamalarda logo, diğerlerinde TV'nin verdiği afiş ya da simge.
  function appTile(app) {
    const btn = el("button", "app");
    btn.setAttribute("aria-label", app.label);
    const known = BUILTIN.get(app.pkg);
    if (known) {
      btn.style.setProperty("--tile-bg", known.bg);
      btn.style.setProperty("--tile-fg", known.fg);
      btn.style.setProperty("--tile-ic", known.ic);
      const ic = el("span", "icon");
      ic.appendChild(icon(known.icon));
      const logo = el("img", "logo");
      logo.alt = "";
      logo.style.setProperty("--logo-w", known.logoW);
      logo.style.setProperty("--logo-h", known.logoH);
      logo.addEventListener("load", () => {
        btn.classList.add("has-logo");
        btn.style.setProperty("--tile-bg", known.logoBg);
      });
      logo.src = known.logo;
      btn.append(ic, el("span", "name", known.label), logo);
      return btn;
    }
    btn.classList.add("extra");
    const img = appImage(app.pkg);
    if (img && img.banner) {
      const banner = el("img", "banner");
      banner.alt = "";
      banner.src = img.src;
      btn.append(banner);
      return btn;
    }
    if (img) {
      const ic = el("img", "app-icon");
      ic.alt = "";
      ic.src = img.src;
      btn.append(ic);
    } else {
      const ic = el("span", "icon");
      ic.appendChild(icon("grid"));
      btn.append(ic);
    }
    btn.append(el("span", "name", app.label));
    return btn;
  }

  function renderApps() {
    const row = $("apps");
    row.replaceChildren();
    row.dataset.shift = "0";
    row.style.transform = "";
    for (const app of visibleApps()) {
      const btn = appTile(app);
      btn.classList.add("focusable");
      Object.assign(btn.dataset, { action: "app", target: app.pkg, label: app.label });
      row.appendChild(btn);
    }
    const add = el("button", "app add-tile focusable");
    add.setAttribute("aria-label", "Uygulama ekle");
    Object.assign(add.dataset, { action: "editor-apps", label: "Uygulama ekle" });
    add.appendChild(icon("plusSm", 2));
    row.appendChild(add);
  }

  function renderSources() {
    const row = $("sources");
    row.replaceChildren();
    for (const s of visibleSources()) {
      const name = sourceName(s);
      const btn = el("button", "pill-btn focusable");
      Object.assign(btn.dataset, { action: "input", target: s.id, label: name });
      btn.append(icon(s.icon), el("span", null, name));
      if (s.port && name !== s.port) btn.append(el("small", "port", s.port));
      row.appendChild(btn);
    }
    row.closest("section").hidden = !row.children.length;
  }

  // ---------- Arka plan ----------
  function dayOfYear(d) {
    return Math.floor((d - new Date(d.getFullYear(), 0, 0)) / 86_400_000);
  }

  function effectiveBg(now = new Date()) {
    if (cfg.bgMode === "gun") return String(dayOfYear(now) % WALLPAPERS.length);
    if (cfg.bgMode === "saat") {
      const h = now.getHours();
      let files = TIME_SLOTS[TIME_SLOTS.length - 1][1];
      for (const [start, list] of TIME_SLOTS) if (h >= start) files = list;
      return String(WALL_INDEX[files[dayOfYear(now) % files.length]]);
    }
    return currentBg;
  }

  function bgSrc(key) {
    return key === CUSTOM ? customSrc : WALLPAPERS[Number(key)].src;
  }

  let shownBg = null;
  function showBg() {
    const src = bgSrc(effectiveBg());
    if (src !== shownBg) {
      $("wallpaper").src = src;
      shownBg = src;
    }
  }

  // Seçiciden elle seçim: otomatik mod açıksa kapatılır.
  function applyBg(key) {
    currentBg = key;
    save(STORE.bg, key);
    if (cfg.bgMode !== "sabit") {
      cfg.bgMode = "sabit";
      saveCfg();
      toast("Otomatik arka plan kapatıldı");
    }
    showBg();
    syncScreensaver();
  }

  function renderPicker() {
    const grid = $("bgGrid");
    grid.replaceChildren();
    const byKind = (k) => WALLPAPERS.map((w, i) => ({ key: String(i), name: w.name, src: w.thumb, kind: w.kind }))
      .filter((w) => w.kind === k);
    const items = byKind("manzara").concat(byKind("oyun"), { key: CUSTOM, name: "Kendi görselim", src: customSrc });
    const active = effectiveBg();

    for (const it of items) {
      const btn = el("button", "thumb");
      btn.dataset.key = it.key;
      if (it.kind) btn.dataset.kind = it.kind === "oyun" ? "Oyun" : "Manzara";
      const frame = el("span", "frame");
      if (it.src) {
        const img = el("img");
        img.alt = "";
        img.src = it.src;
        frame.appendChild(img);
      } else {
        const add = el("span", "add");
        add.appendChild(icon("add", 1.6));
        frame.appendChild(add);
      }
      const check = el("span", "check");
      check.appendChild(icon("check", 2.6));
      frame.appendChild(check);
      btn.append(frame, el("span", "label", it.name));
      if (it.key === active) btn.classList.add("is-current");
      grid.appendChild(btn);
    }
    return [...grid.children];
  }

  // Seçilen fotoğrafı 1920×1080'e küçültüp cihazda saklar (internete gönderilmez).
  function importImage(file) {
    if (!file || !file.type.startsWith("image/")) return;
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        const W = 1920, H = 1080;
        const canvas = document.createElement("canvas");
        canvas.width = W;
        canvas.height = H;
        const s = Math.max(W / img.width, H / img.height);
        const w = img.width * s, h = img.height * s;
        canvas.getContext("2d").drawImage(img, (W - w) / 2, (H - h) / 2, w, h);
        const data = canvas.toDataURL("image/jpeg", 0.85);
        if (!save(STORE.custom, data)) toast("Görsel çok büyük, kaydedilemedi");
        customSrc = data;
        if (bridge && bridge.setCustomImage) bridge.setCustomImage(data);
        applyBg(CUSTOM);
        closePicker();
        toast("Kendi görselin ayarlandı");
      };
      img.onerror = () => toast("Bu görsel açılamadı");
      img.src = reader.result;
    };
    reader.onerror = () => toast("Bu görsel okunamadı");
    reader.readAsDataURL(file);
  }

  // ---------- Ekran koruyucu ----------
  // Ayarlar Android tarafına iletilir (ekran koruyucu sayfadan bağımsız çalışır).
  let lastSs = "";
  function syncScreensaver() {
    if (!bridge || !bridge.setScreensaver) return;
    const ss = cfg.ss;
    let files;
    if (ss.set === "yok") files = [];
    else if (ss.set === "secili") {
      const key = effectiveBg();
      files = [key === CUSTOM ? "custom" : WALLPAPERS[Number(key)].file];
    } else files = WALLPAPERS.filter((w) => ss.set === "hepsi" || w.kind === ss.set).map((w) => w.file);
    const json = JSON.stringify({ files, step: ss.step, motion: ss.motion, clock: ss.clock, dim: ss.dim });
    if (json === lastSs) return;
    lastSs = json;
    bridge.setScreensaver(json);
  }

  const label = (list, v) => (list.find((o) => o[0] === v) || list[0])[1];
  function ssOption(lbl, sub, list, key) {
    return {
      label: lbl, sub,
      value: () => label(list, cfg.ss[key]),
      change: (d) => {
        const i = Math.max(0, list.findIndex((o) => o[0] === cfg.ss[key]));
        cfg.ss[key] = list[cycle(i, d, list.length)][0];
      },
    };
  }

  // ---------- Hava durumu ----------
  // Yalnızca kullanıcı şehir seçtiyse; istek Android tarafında, sabit adrese yapılır.
  let weather = null;
  let weatherTimer = 0;

  function weatherInfo(code, day) {
    if (code === 0) return [day ? "sun" : "moon", "Açık"];
    if (code <= 2) return [day ? "partly" : "cloud", "Parçalı bulutlu"];
    if (code === 3) return ["cloud", "Kapalı"];
    if (code === 45 || code === 48) return ["fog", "Sisli"];
    if (code >= 51 && code <= 57) return ["rain", "Çiseleme"];
    if (code >= 61 && code <= 67) return ["rain", "Yağmurlu"];
    if (code >= 80 && code <= 82) return ["rain", "Sağanak"];
    if ((code >= 71 && code <= 77) || code === 85 || code === 86) return ["snow", "Karlı"];
    if (code >= 95) return ["storm", "Gök gürültülü"];
    return ["cloud", "Bulutlu"];
  }

  function renderWeather() {
    const box = $("weather");
    box.replaceChildren();
    if (cfg.city < 0 || !weather) {
      box.hidden = true;
      return;
    }
    const [t, code, day] = weather;
    const [ic, desc] = weatherInfo(code, day);
    box.append(icon(ic, 1.8), el("span", "temp", `${t}°`), el("span", "desc", `${desc} · ${CITIES[cfg.city][0]}`));
    box.hidden = false;
  }

  function requestWeather() {
    if (cfg.city < 0) {
      weather = null;
      renderWeather();
      return;
    }
    const [, lat, lon] = CITIES[cfg.city];
    if (bridge) bridge.weather(lat, lon, cfg.city);
    else window.onWeather([14, 2, 1, cfg.city]); // önizleme: örnek veri
  }

  window.onWeather = (w) => {
    if (!Array.isArray(w) || w.length !== 4 || !w.every(Number.isFinite)) return;
    if (w[3] !== cfg.city) return; // eski şehirden gelen geç yanıt
    weather = w.slice(0, 3).map(Math.round);
    renderWeather();
  };

  // ---------- Saat ----------
  const dateFmt = new Intl.DateTimeFormat("tr-TR", { weekday: "long", day: "numeric", month: "long" });

  function greetingFor(h) {
    if (h >= 5 && h < 12) return "Günaydın";
    if (h >= 12 && h < 18) return "İyi günler";
    if (h >= 18 && h < 23) return "İyi akşamlar";
    return "İyi geceler";
  }

  // Yalnızca değişen metin yazılır: her 10 saniyede gereksiz yeniden çizim olmaz.
  function setText(id, text) {
    const n = $(id);
    if (n.textContent !== text) n.textContent = text;
  }

  function tick() {
    const now = new Date();
    setText("clock", `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`);
    setText("date", dateFmt.format(now));
    setText("greeting", greetingFor(now.getHours()));
    showBg();
  }

  function fit() {
    const s = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    stage.style.setProperty("--scale", s.toFixed(4));
  }

  // ---------- Odak ve gezinme (ana ekran) ----------
  let rows = [];
  let pos = { r: 1, c: 0 };
  let picker = null; // açıkken { items, i }
  let editor = null; // açıkken düzenleme paneli durumu

  function collectRows() {
    rows = [...document.querySelectorAll("[data-row]")]
      .map((row) => [...row.querySelectorAll(".focusable")])
      .filter((items) => items.length)
      .sort((a, b) => a[0].getBoundingClientRect().top - b[0].getBoundingClientRect().top);
  }

  // Uygulama satırı ekrana sığmazsa odaktaki kart görünecek kadar kaydırılır.
  function ensureVisible(node) {
    const row = node.parentElement;
    if (!row || !row.classList.contains("scroll")) return;
    const viewW = row.parentElement.clientWidth;
    const pad = 40;
    let shift = Number(row.dataset.shift || 0);
    const left = node.offsetLeft - shift;
    const right = left + node.offsetWidth;
    if (right > viewW - pad) shift += right - (viewW - pad);
    else if (left < pad) shift -= pad - left;
    shift = Math.max(0, Math.min(shift, Math.max(0, row.scrollWidth - viewW + pad)));
    row.dataset.shift = String(shift);
    row.style.transform = shift ? `translateX(${-shift}px)` : "";
  }

  function setFocus(next, prev) {
    if (prev) prev.classList.remove("is-focused");
    if (next) {
      next.classList.add("is-focused");
      next.focus({ preventScroll: true });
      ensureVisible(next);
    }
  }

  function focusAt(r, c) {
    const elNext = rows[r] && rows[r][c];
    if (!elNext) return;
    setFocus(elNext, rows[pos.r] && rows[pos.r][pos.c]);
    pos = { r, c };
  }

  function centerX(node) {
    const b = node.getBoundingClientRect();
    return b.left + b.width / 2;
  }

  function moveHome(dx, dy) {
    if (dx) return focusAt(pos.r, Math.max(0, Math.min(rows[pos.r].length - 1, pos.c + dx)));
    const r = pos.r + dy;
    if (r < 0 || r >= rows.length) return;
    const x = centerX(rows[pos.r][pos.c]);
    let best = 0;
    rows[r].forEach((node, i) => {
      if (Math.abs(centerX(node) - x) < Math.abs(centerX(rows[r][best]) - x)) best = i;
    });
    focusAt(r, best);
  }

  const appsRowIndex = () => rows.findIndex((row) => row[0].closest("#apps"));

  // Ana ekranı ayarlara göre yeniden çizer; odak aynı yerde kalır (gerekirse sınıra çekilir).
  function renderHome() {
    lastHome = homeSignature();
    const cur = rows[pos.r] && rows[pos.r][pos.c];
    const focusedApp = cur && cur.dataset.target;
    renderApps();
    renderSources();
    collectRows();
    for (const n of document.querySelectorAll(".layout .is-focused")) n.classList.remove("is-focused");
    pos.r = Math.min(pos.r, rows.length - 1);
    const same = focusedApp ? rows[pos.r].findIndex((n) => n.dataset.target === focusedApp) : -1;
    pos.c = same >= 0 ? same : Math.min(pos.c, rows[pos.r].length - 1);
    if (!picker && !editor) setFocus(rows[pos.r][pos.c]);
  }

  function initialFocus() {
    const r = Math.max(0, appsRowIndex());
    let c = 0;
    if (cfg.startLast) {
      const last = load(STORE.last);
      const i = rows[r].findIndex((n) => n.dataset.action === "app" && n.dataset.target === last);
      if (i >= 0) c = i;
    }
    focusAt(r, c);
  }

  // ---------- Arka plan seçici ----------
  function pickerFocus(i) {
    setFocus(picker.items[i], picker.items[picker.i]);
    picker.i = i;
    // Izgara ekrana sığmadığında odaktaki görsel görünecek kadar kaydırılır.
    const grid = $("bgGrid");
    const node = picker.items[i];
    const top = node.offsetTop - 16;
    const bottom = node.offsetTop + node.offsetHeight + 16;
    if (top < grid.scrollTop) grid.scrollTop = Math.max(0, top);
    else if (bottom > grid.scrollTop + grid.clientHeight) grid.scrollTop = bottom - grid.clientHeight;
  }

  function movePicker(dx, dy) {
    const n = picker.items.length;
    const i = picker.i + dx + dy * 5;
    if (dy && (i < 0 || i >= n)) return;
    pickerFocus(Math.max(0, Math.min(n - 1, i)));
  }

  function openPicker() {
    const items = renderPicker();
    picker = { items, i: 0 };
    $("picker").hidden = false;
    items.forEach((node, i) => {
      node.addEventListener("mouseenter", () => pickerFocus(i));
      node.addEventListener("click", (e) => { e.preventDefault(); pickerFocus(i); choose(node); });
    });
    const start = Math.max(0, items.findIndex((n) => n.dataset.key === effectiveBg()));
    $("bgGrid").scrollTop = 0;
    rows[pos.r][pos.c].classList.remove("is-focused");
    picker.i = start;
    pickerFocus(start);
  }

  function closePicker() {
    if (!picker) return;
    picker.items[picker.i].classList.remove("is-focused");
    picker = null;
    $("picker").hidden = true;
    setFocus(rows[pos.r][pos.c]);
  }

  function choose(node) {
    const key = node.dataset.key;
    // "Kendi görselim": yoksa ya da zaten seçiliyse yeni fotoğraf seçtir.
    if (key === CUSTOM && (!customSrc || effectiveBg() === CUSTOM)) {
      $("filePick").value = "";
      $("filePick").click();
      return;
    }
    applyBg(key);
    closePicker();
  }

  // ---------- Düzenleme paneli ----------
  // Sayfalar: "main" (ayar listesi), "apps" (uygulama ızgarası), "sources" (kaynak listesi).
  const GRID_COLS = 6;

  function cycle(i, d, n) {
    return (i + d + n) % n;
  }

  const PAGES = {
    main: () => ({
      title: "Ana ekranı düzenle",
      hint: "▲ ▼ seç · ◀ ▶ değiştir · OK aç · Geri kapat",
      kind: "list",
      note: "İpucu: Kumandadaki 1–9 tuşları ana ekrandaki uygulamaları sırasıyla doğrudan açar.",
      entries: [
        {
          label: "Uygulamalar", sub: "Sırala, gizle ya da TV'deki diğer uygulamaları ekle",
          value: () => `${visibleApps().length} uygulama`, ok: () => openEditor("apps", 0, "main"),
        },
        {
          label: "Kaynaklar", sub: "HDMI girişlerine ad ver, kullanmadıklarını gizle",
          value: () => `${visibleSources().length} kaynak`, ok: () => openEditor("sources", 0, "main"),
        },
        {
          label: "Arka plan", sub: "Kendiliğinden değişsin mi?",
          value: () => BG_MODES.find((m) => m[0] === cfg.bgMode)[1],
          change: (d) => {
            const i = BG_MODES.findIndex((m) => m[0] === cfg.bgMode);
            cfg.bgMode = BG_MODES[cycle(i, d, BG_MODES.length)][0];
          },
        },
        {
          label: "Hava durumu", sub: "Açıkken yalnızca seçilen şehrin konumu open-meteo.com'a gider",
          value: () => (cfg.city < 0 ? "Kapalı" : CITIES[cfg.city][0]),
          change: (d) => {
            cfg.city = cycle(cfg.city + 1, d, CITIES.length + 1) - 1;
            weather = null;
            renderWeather();
            clearTimeout(weatherTimer);
            weatherTimer = setTimeout(requestWeather, 1200); // hızlı gezinirken her şehre istek atma
          },
        },
        {
          label: "Son kullanılan uygulama", sub: "Ana ekran açılınca seçim orada başlasın",
          value: () => (cfg.startLast ? "Açık" : "Kapalı"),
          change: () => { cfg.startLast = !cfg.startLast; },
        },
        {
          label: "Ekran koruyucu", sub: "Görseller, geçiş süresi, hareket, saat ve karartma",
          value: () => `${label(SS_SETS, cfg.ss.set)} · ${label(SS_STEPS, cfg.ss.step)}`,
          ok: () => openEditor("ss", 0, "main"),
        },
      ],
    }),

    ss: () => ({
      title: "Ekran koruyucu",
      hint: "▲ ▼ seç · ◀ ▶ değiştir · OK ile önizle · Geri dön",
      kind: "list",
      note: "TV boşta kalınca açılır, herhangi bir tuş kapatır. Değişiklikler hemen geçerli olur.",
      entries: [
        ssOption("Görseller", "Hangi duvar kağıtları gösterilsin?", SS_SETS, "set"),
        ssOption("Geçiş süresi", "Her görsel ne kadar kalsın?", SS_STEPS, "step"),
        ssOption("Hareket", "Görseller ekranda nasıl hareket etsin?", SS_MOTIONS, "motion"),
        ssOption("Saat", "Saat ve tarih nerede dursun?", SS_CLOCKS, "clock"),
        ssOption("Karartma", "Gece izlerken göz yormasın", SS_DIMS, "dim"),
        {
          label: "Önizle", sub: "Bu ayarlarla şimdi göster", value: () => "Başlat",
          ok: () => {
            if (!bridge) return toast("Önizleme yalnızca TV'de çalışır");
            syncScreensaver();
            if (!bridge.previewScreensaver()) toast("Ekran koruyucu açılamadı");
          },
        },
      ],
    }),

    sources: () => ({
      title: "Kaynaklar",
      hint: "▲ ▼ seç · ◀ ▶ ad seç ya da gizle · Geri dön",
      kind: "list",
      note: "“Otomatik”, bağlı cihaz adını bildiriyorsa (HDMI-CEC) onu, yoksa giriş adını gösterir.",
      entries: inputs.map((s) => {
        const hidden = () => cfg.hidden.includes(s.id);
        const setHidden = (h) => {
          cfg.hidden = cfg.hidden.filter((id) => id !== s.id);
          if (h) cfg.hidden.push(s.id);
        };
        if (!s.port) {
          return {
            label: s.label, sub: hidden() ? "Ana ekranda görünmüyor" : "Ana ekranda görünüyor",
            value: () => (hidden() ? "Gizli" : "Göster"),
            change: () => setHidden(!hidden()),
          };
        }
        return {
          label: s.port, sub: s.device ? `Bağlı cihaz: ${s.device}` : "Bağlı cihaz adını bildirmedi",
          value: () => {
            if (hidden()) return "Gizli";
            const k = cfg.names[s.id];
            return k ? HDMI_NAMES[k] : `Otomatik (${s.device || s.port})`;
          },
          change: (d) => {
            // Seçenekler: HDMI_NAMES (0 = Otomatik) ve en sonda "Gizli"
            const n = HDMI_NAMES.length + 1;
            const cur = hidden() ? HDMI_NAMES.length : cfg.names[s.id] || 0;
            const next = cycle(cur, d, n);
            setHidden(next === HDMI_NAMES.length);
            if (next > 0 && next < HDMI_NAMES.length) cfg.names[s.id] = next;
            else delete cfg.names[s.id];
          },
        };
      }),
    }),

    apps: () => {
      const shown = visibleApps();
      const others = APPS.filter((a) => !cfg.apps.includes(a.pkg))
        .concat(
          installed
            .filter((a) => !cfg.apps.includes(a.pkg) && !BUILTIN.has(a.pkg))
            .sort((a, b) => a.label.localeCompare(b.label, "tr"))
        );
      return {
        title: "Uygulamalar",
        hint: "OK: taşı ya da kaldır · soluk olanları OK ile ekle · Geri dön",
        kind: "grid",
        entries: shown
          .map((app, i) => ({ app, shown: true, n: i + 1, ok: () => appMenu(app, i) }))
          .concat(others.map((app) => ({ app, shown: false, ok: () => addApp(app) }))),
      };
    },
  };

  function renderEntry(entry) {
    if (entry.app) {
      const cell = el("div", entry.shown ? "gt" : "gt is-off");
      const tile = appTile(entry.app);
      const badge = el("span", "badge");
      if (entry.shown) badge.textContent = String(entry.n);
      else badge.appendChild(icon("plusSm", 2.4));
      tile.appendChild(badge);
      cell.append(tile, el("span", "label", entry.app.label));
      return cell;
    }
    const row = el("button", entry.change ? "set-row is-option" : "set-row");
    const text = el("span", "set-text");
    text.append(el("span", "set-label", entry.label));
    if (entry.sub) text.append(el("span", "set-sub", entry.sub));
    const val = el("span", "set-value");
    if (entry.change) val.append(icon("chevL", 2), el("span", null, entry.value()), icon("chevR", 2));
    else val.append(el("span", null, entry.value()), icon("chevR", 2));
    row.append(text, val);
    return row;
  }

  function renderEditor(focus = editor.i) {
    const page = PAGES[editor.page]();
    $("editorTitle").textContent = page.title;
    $("editorHint").textContent = editor.moving ? MOVING_HINT : page.hint;
    editor.entries = page.entries;
    editor.kind = page.kind;
    editor.hint = page.hint;

    const body = $("editorBody");
    const scroll = body.scrollTop;
    body.replaceChildren();
    const wrap = el("div", page.kind === "grid" ? "app-grid" : "set-list");
    editor.items = page.entries.map((entry, i) => {
      const node = renderEntry(entry);
      node.addEventListener("click", (e) => { e.preventDefault(); editorFocus(i); editorOk(); });
      wrap.appendChild(node);
      return node;
    });
    body.appendChild(wrap);
    if (page.note) body.appendChild(el("p", "set-note", page.note));
    body.scrollTop = scroll;

    editor.i = Math.max(0, Math.min(editor.items.length - 1, focus));
    const cur = editor.items[editor.i];
    if (cur) {
      cur.classList.add("is-focused");
      if (editor.moving) cur.classList.add("is-moving");
    }
    ensureEditorVisible();
  }

  function ensureEditorVisible() {
    const body = $("editorBody");
    const node = editor.items[editor.i];
    if (!node) return;
    const top = node.offsetTop - 20;
    const bottom = node.offsetTop + node.offsetHeight + 20;
    if (top < body.scrollTop) body.scrollTop = Math.max(0, top);
    else if (bottom > body.scrollTop + body.clientHeight) body.scrollTop = bottom - body.clientHeight;
  }

  function editorFocus(i) {
    if (i < 0 || i >= editor.items.length || i === editor.i) return;
    editor.items[editor.i].classList.remove("is-focused");
    editor.i = i;
    editor.items[i].classList.add("is-focused");
    ensureEditorVisible();
  }

  // root: Geri tuşunun döneceği sayfa (null = paneli kapat)
  function openEditor(page, focus = 0, root = null) {
    if (picker) closePicker();
    if (!editor) {
      const cur = rows[pos.r] && rows[pos.r][pos.c];
      if (cur) cur.classList.remove("is-focused");
      $("editor").hidden = false;
    }
    editor = { page, root, i: 0, items: [], entries: [], menu: null, moving: false };
    $("editorBody").scrollTop = 0;
    renderEditor(focus);
  }

  function closeEditor() {
    if (!editor) return;
    closeMenu();
    editor = null;
    $("editor").hidden = true;
    if (homeSignature() !== lastHome) renderHome();
    else setFocus(rows[pos.r][pos.c]);
  }

  function editorBack() {
    if (editor.root) openEditor(editor.root, { apps: 0, sources: 1, ss: 5 }[editor.page] || 0, null);
    else closeEditor();
  }

  // Ana ekranın görünümünü belirleyen ayarlar; yalnızca bunlar değişince ana ekran yeniden çizilir.
  const homeSignature = () => JSON.stringify([cfg.apps, cfg.names, cfg.hidden]);
  let lastHome = "";

  // Bir ayar değişti: kaydet, ana ekrana yansıt, paneli tazele.
  function commit() {
    saveCfg();
    if (homeSignature() !== lastHome) renderHome();
    showBg();
    syncScreensaver();
    renderEditor(editor.i);
  }

  function editorOk() {
    const entry = editor.entries[editor.i];
    if (!entry) return;
    if (entry.ok) return entry.ok();
    if (entry.change) {
      entry.change(1);
      commit();
    }
  }

  // ----- Uygulama ızgarası: menü, taşıma, ekleme -----
  const MOVING_HINT = "◀ ▶ ▲ ▼ yerini değiştir · OK ya da Geri: bırak";

  function appMenu(app, index) {
    openMenu(app.label, [
      { label: "Taşı", run: startMoving },
      { label: "Ana ekrandan kaldır", run: () => {
        cfg.apps.splice(index, 1);
        commit();
        toast(`${app.label} kaldırıldı`);
      } },
      { label: "Vazgeç", run: () => {} },
    ]);
  }

  function addApp(app) {
    cfg.apps.push(app.pkg);
    saveCfg();
    renderHome();
    renderEditor(visibleApps().length - 1);
    toast(`${app.label} ana ekrana eklendi`);
  }

  function startMoving() {
    editor.moving = true;
    editor.items[editor.i].classList.add("is-moving");
    $("editorHint").textContent = MOVING_HINT;
  }

  function stopMoving() {
    editor.moving = false;
    commit();
  }

  function moveApp(dx, dy) {
    const count = visibleApps().length;
    const from = editor.i;
    const to = Math.max(0, Math.min(count - 1, from + dx + dy * GRID_COLS));
    if (to === from) return;
    const [pkg] = cfg.apps.splice(from, 1);
    cfg.apps.splice(to, 0, pkg);
    renderEditor(to);
  }

  // ----- Küçük seçenek menüsü -----
  function openMenu(title, options) {
    const box = el("div", "menu");
    box.append(el("div", "menu-title", title));
    const items = options.map((o, i) => {
      const b = el("button", "menu-item", o.label);
      b.addEventListener("click", (e) => { e.stopPropagation(); editor.menu.i = i; runMenu(); });
      box.append(b);
      return b;
    });
    $("editorPanel").appendChild(box);
    items[0].classList.add("is-focused");
    editor.menu = { box, items, options, i: 0 };
  }

  function closeMenu() {
    if (!editor || !editor.menu) return;
    editor.menu.box.remove();
    editor.menu = null;
  }

  function runMenu() {
    const o = editor.menu.options[editor.menu.i];
    closeMenu();
    o.run();
  }

  function menuMove(dy) {
    const m = editor.menu;
    const i = Math.max(0, Math.min(m.items.length - 1, m.i + dy));
    m.items[m.i].classList.remove("is-focused");
    m.items[i].classList.add("is-focused");
    m.i = i;
  }

  function editorKey(key, move, back) {
    if (editor.menu) {
      if (move && move[1]) menuMove(move[1]);
      else if (key === "Enter") runMenu();
      else if (back) closeMenu();
      return;
    }
    if (editor.moving) {
      if (move) moveApp(...move);
      else if (key === "Enter" || back) stopMoving();
      return;
    }
    if (move) {
      const [dx, dy] = move;
      if (editor.kind === "list") {
        if (dy) editorFocus(editor.i + dy);
        else {
          const entry = editor.entries[editor.i];
          if (entry.change) {
            entry.change(dx);
            commit();
          }
        }
        return;
      }
      const n = editor.items.length;
      const row = Math.floor(editor.i / GRID_COLS);
      let j = editor.i + dx + dy * GRID_COLS;
      if (dx && Math.floor(j / GRID_COLS) !== row) return;
      if (j >= n && dy > 0 && Math.floor((n - 1) / GRID_COLS) > row) j = n - 1;
      editorFocus(j);
      return;
    }
    if (key === "Enter") editorOk();
    else if (back) editorBack();
  }

  // ---------- Eylemler ----------
  let toastTimer = 0;
  function toast(text) {
    const t = $("toast");
    t.textContent = text;
    t.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.remove("show"), 1800);
  }

  function activate(node) {
    const { action, target, label } = node.dataset;
    if (action === "picker") return openPicker();
    if (action === "editor") return openEditor("main");
    if (action === "editor-apps") return openEditor("apps");
    if (action === "app") save(STORE.last, target);
    if (bridge) {
      let ok = false;
      if (action === "app") ok = bridge.launchApp(target);
      else if (action === "input") ok = bridge.openInput(target);
      else if (action === "settings") ok = bridge.openSettings(target);
      if (!ok) toast(`${label} açılamadı`);
      return;
    }
    // Demo modu
    toast(action === "input" ? `${label} kaynağına geçiliyor…` : `${label} açılıyor…`);
  }

  // Sayı tuşu: ana ekrandaki n. uygulamayı doğrudan açar.
  function launchNumber(n) {
    const tiles = [...$("apps").querySelectorAll('[data-action="app"]')];
    const tile = tiles[n - 1];
    if (!tile) return;
    const r = rows.findIndex((row) => row.includes(tile));
    focusAt(r, rows[r].indexOf(tile));
    activate(tile);
  }

  const MOVES = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

  function onKey(e) {
    const back = e.key === "Escape" || e.key === "Backspace" || e.key === "GoBack" || e.key === "BrowserBack";
    const digit = /^[1-9]$/.test(e.key);
    const move = MOVES[e.key];
    if (!move && e.key !== "Enter" && !back && !digit) return;
    e.preventDefault();
    if (editor) return editorKey(e.key, move, back);
    if (picker) {
      if (move) movePicker(...move);
      else if (e.key === "Enter") choose(picker.items[picker.i]);
      else if (back) closePicker();
      return;
    }
    if (digit) launchNumber(Number(e.key));
    else if (move) moveHome(...move);
    else if (e.key === "Enter") activate(rows[pos.r][pos.c]);
  }

  function locate(node) {
    const r = rows.findIndex((row) => row.includes(node));
    return r < 0 ? null : [r, rows[r].indexOf(node)];
  }

  function bindPointer() {
    // Ana ekran kartları yeniden çizilebildiği için olaylar tek yerden dinlenir.
    const layout = stage.querySelector(".layout");
    layout.addEventListener("mouseover", (e) => {
      const node = e.target.closest(".focusable");
      const at = node && !picker && !editor && locate(node);
      if (at) focusAt(...at);
    });
    layout.addEventListener("click", (e) => {
      const node = e.target.closest(".focusable");
      const at = node && !picker && !editor && locate(node);
      if (!at) return;
      e.preventDefault();
      focusAt(...at);
      activate(node);
    });
    $("closePicker").addEventListener("click", closePicker);
    $("picker").addEventListener("click", (e) => { if (e.target === $("picker")) closePicker(); });
    $("closeEditor").addEventListener("click", closeEditor);
    $("editor").addEventListener("click", (e) => { if (e.target === $("editor")) closeEditor(); });
    $("filePick").addEventListener("change", (e) => importImage(e.target.files[0]));
  }

  // ---------- Başlat ----------
  renderHeader();
  renderApps();
  renderSources();
  showBg();
  fit();
  tick();
  collectRows();
  bindPointer();
  initialFocus();
  lastHome = homeSignature();
  requestWeather();
  syncScreensaver();
  if (bridge && bridge.hasCustomImage && customSrc && !bridge.hasCustomImage()) bridge.setCustomImage(customSrc);

  // Kumandanın Geri tuşu (Android tarafı çağırır): açık pencere varsa kapatır.
  window.tvBack = () => {
    if (editor) {
      editorKey("GoBack", null, true);
      return true;
    }
    if (picker) {
      closePicker();
      return true;
    }
    return false;
  };

  // Home tuşu (Android tarafı çağırır): açık pencereler kapanır, ana ekran temiz açılır.
  window.tvHome = () => {
    if (editor) closeEditor();
    if (picker) closePicker();
  };

  window.addEventListener("resize", fit);
  document.addEventListener("keydown", onKey);
  setInterval(tick, 10_000);
  setInterval(requestWeather, 30 * 60_000);
})();
