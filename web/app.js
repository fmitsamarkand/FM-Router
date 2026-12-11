/* FM Router — интерфейс. Данные приходят из Python через window.pywebview.api.
   Если открыть страницу просто в браузере, включается демо-режим с примерными данными. */
"use strict";

/* ---------- иконки (линейные, 24×24) ---------- */
const ICONS = {
  router: '<rect x="2" y="14" width="20" height="7" rx="2"/><path d="M6.01 18H6M10.01 18H10M15 10v4M17.84 7.17a4 4 0 0 0-5.66 0M20.66 4.34a8 8 0 0 0-11.31 0"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  lock: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  eyeOff: '<path d="M10.7 5.1A10.4 10.4 0 0 1 12 5c6.5 0 10 7 10 7a17 17 0 0 1-2.2 3.2M6.6 6.6A17.6 17.6 0 0 0 2 12s3.5 7 10 7a9.7 9.7 0 0 0 5.4-1.6M2 2l20 20M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
  login: '<path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4M10 17l5-5-5-5M15 12H3"/>',
  logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
  devices: '<rect x="2" y="4" width="14" height="10" rx="2"/><path d="M6 18h6M9 14v4"/><rect x="17" y="8" width="5" height="12" rx="1.5"/>',
  wifi: '<path d="M5 12.55a11 11 0 0 1 14.08 0M1.42 9a16 16 0 0 1 21.16 0M8.53 16.11a6 6 0 0 1 6.95 0M12 20h.01"/>',
  ban: '<circle cx="12" cy="12" r="9"/><path d="M5.7 5.7l12.6 12.6"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
  refresh: '<path d="M21 12a9 9 0 0 1-15.5 6.2L3 16M3 12a9 9 0 0 1 15.5-6.2L21 8M21 3v5h-5M3 21v-5h5"/>',
  cable: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
  guest: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 7M18 14.5a6.5 6.5 0 0 1 3.5 5.5"/>',
  unknown: '<circle cx="12" cy="12" r="9"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>',
  check: '<path d="M20 6L9 17l-5-5"/>',
  alert: '<path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0zM12 9v4M12 17h.01"/>',
  unlock: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 7.9-1"/>',
  key: '<circle cx="7.5" cy="15.5" r="4.5"/><path d="M10.7 12.3L21 2M16 7l3 3M18 5l2 2"/>',
  activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  copy: '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  down: '<path d="M12 5v14M19 12l-7 7-7-7"/>',
  // типы устройств
  phone: '<rect x="6.5" y="2" width="11" height="20" rx="2.5"/><path d="M11 18.5h2"/>',
  tablet: '<rect x="4" y="2.5" width="16" height="19" rx="2.5"/><path d="M11 18h2"/>',
  laptop: '<rect x="4" y="4.5" width="16" height="11" rx="1.5"/><path d="M2 19.5h20M9.5 19.5l.5-1h4l.5 1"/>',
  desktop: '<rect x="2.5" y="3.5" width="19" height="13" rx="2"/><path d="M8 21h8M12 16.5V21"/>',
  tv: '<rect x="2" y="5" width="20" height="13" rx="2"/><path d="M8 2.5l4 2.5 4-2.5M7 21h10"/>',
  printer: '<path d="M6 9V3h12v6"/><rect x="2.5" y="9" width="19" height="8" rx="2"/><path d="M6 14h12v7H6z"/>',
  console: '<path d="M6.5 8h11a4.5 4.5 0 0 1 4.4 5.4l-.8 4a2.6 2.6 0 0 1-4.6 1l-1.5-2.4H9l-1.5 2.4a2.6 2.6 0 0 1-4.6-1l-.8-4A4.5 4.5 0 0 1 6.5 8z"/><path d="M7.5 11v3M6 12.5h3M15.5 12.5h.01M17.5 13.8h.01"/>',
  watch: '<rect x="6" y="6" width="12" height="12" rx="3"/><path d="M9 6l.6-3.5h4.8L15 6M9 18l.6 3.5h4.8L15 18M12 10v2.5l1.5 1"/>',
  speaker: '<rect x="5" y="2" width="14" height="20" rx="3"/><circle cx="12" cy="14" r="3.5"/><path d="M12 6.5h.01"/>',
  camera: '<path d="M3 7.5a1.5 1.5 0 0 1 1.5-1.5h9A1.5 1.5 0 0 1 15 7.5v7a1.5 1.5 0 0 1-1.5 1.5h-9A1.5 1.5 0 0 1 3 14.5z"/><path d="M15 10l6-3v8l-6-3M7 16l-1.5 5M11 16l1.5 5"/>',
  network: '<rect x="2" y="13" width="20" height="7" rx="2"/><path d="M6 16.5h.01M10 16.5h.01M8 13V9M16 13V9M5.5 6.5a7 7 0 0 1 13 0"/>',
  iot: '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.4 1 1.1 1 1.8V16h5v-.3c0-.7.4-1.4 1-1.8A6 6 0 0 0 12 3z"/>',
  lan: '<rect x="7" y="2.5" width="10" height="8" rx="1.5"/><path d="M10 6h.01M14 6h.01M12 10.5V16M5 21v-5h14v5"/>',
  edit: '<path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  x: '<path d="M18 6L6 18M6 6l12 12"/>',
  qr: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM20 14v.01M14 20h.01M17 17h4v4h-4"/>',
  save: '<path d="M12 3v12M7 10l5 5 5-5M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/>',
  share: '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/>',
};
const KIND_ICON = { phone: "phone", tablet: "tablet", laptop: "laptop", desktop: "desktop", tv: "tv", printer: "printer",
  console: "console", watch: "watch", speaker: "speaker", camera: "camera", network: "network", iot: "iot", unknown: "unknown" };
const KIND_PLURAL = { phone: "Телефоны", tablet: "Планшеты", laptop: "Ноутбуки", desktop: "Компьютеры", tv: "Телевизоры",
  printer: "Принтеры", console: "Приставки", watch: "Часы", speaker: "Колонки", camera: "Камеры", network: "Сеть",
  iot: "Умный дом", unknown: "Другие" };
function icon(name) {
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICONS[name] || ""}</svg>`;
}
function paintIcons(root = document) {
  root.querySelectorAll("i[data-icon]").forEach((el) => { if (!el.firstChild) el.innerHTML = icon(el.dataset.icon); });
}

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ---------- демо-режим (страница открыта не из программы) ---------- */
const DEMO_DEVICES = [
  // имя, IP, подключение, в сети, заблокирован, это ПК, тип, модель, производитель по MAC, случайный MAC
  ["DESKTOP-FMIT", "192.168.1.122", "Кабель", 1, 0, 1, "desktop", "Компьютер Windows", "Intel"],
  ["LAPTOP-7F3K2Q", "192.168.1.118", "Wi‑Fi 5", 1, 0, 0, "laptop", "Ноутбук Windows", "Intel"],
  ["FM-HUNTER", "192.168.1.140", "Wi‑Fi 5", 1, 0, 0, "laptop", "Ноутбук ASUS", "ASUS"],
  ["Galaxy-S24-Ultra", "192.168.1.117", "Wi‑Fi 5", 1, 0, 0, "phone", "Samsung Galaxy S24 Ultra", "Samsung"],
  ["iPhone", "192.168.1.151", "Wi‑Fi 5", 1, 0, 0, "phone", "Apple iPhone", "", 1],
  ["iPad", "192.168.1.152", "Wi‑Fi 5", 1, 0, 0, "tablet", "Apple iPad", "Apple"],
  ["Redmi-Note-13-Pro", "192.168.1.160", "Wi‑Fi 2.4", 1, 0, 0, "phone", "Xiaomi Redmi Note 13 Pro", "Xiaomi"],
  ["Galaxy-Tab-A9", "192.168.1.161", "Wi‑Fi 5", 0, 0, 0, "tablet", "Samsung Galaxy Tab A9", "Samsung"],
  ["DS-2CD1043G2", "192.168.1.64", "Кабель", 1, 0, 0, "camera", "Hikvision DS-2CD1043G2", "Hikvision"],
  ["chuangmi-camera-ipc019", "192.168.1.65", "Wi‑Fi 2.4", 1, 0, 0, "camera", "Xiaomi Camera Ipc019", "Xiaomi"],
  ["xiaomi-camera-c300", "192.168.1.66", "Wi‑Fi 2.4", 1, 0, 0, "camera", "Xiaomi Camera C300", "Xiaomi"],
  ["NVR-Office", "192.168.1.60", "Кабель", 1, 0, 0, "camera", "Видеорегистратор", "Dahua"],
  ["HP4F2A1C", "192.168.1.70", "Кабель", 1, 0, 0, "printer", "Принтер HP", "HP"],
  ["Гость", "192.168.0.12", "Гость 2.4", 1, 0, 0, "phone", "Телефон", "", 1],
  ["Galaxy-A17", "192.168.1.130", "Wi‑Fi 2.4", 0, 1, 0, "phone", "Samsung Galaxy A17", "Samsung"],
  ["Без имени", "192.168.1.50", "Кабель", 0, 0, 0, "unknown", "", ""],
];
const KIND_LABEL = { phone: "Телефон", tablet: "Планшет", laptop: "Ноутбук", desktop: "Компьютер", tv: "Телевизор",
  printer: "Принтер", console: "Игровая приставка", watch: "Часы", speaker: "Умная колонка", camera: "Камера",
  network: "Сетевое устройство", iot: "Умное устройство", unknown: "Устройство" };
function demoLink(conn) {
  if (conn === "Кабель") return { link: "lan", link_label: "LAN · кабель" };
  if (conn.startsWith("Гость")) return { link: "guest", link_label: "Wi‑Fi · гостевая " + conn.split(" ").pop() + " ГГц" };
  return { link: "wifi", link_label: "Wi‑Fi · " + conn.split(" ").pop() + " ГГц" };
}
function demoDevice([name, ip, conn, active, blocked, me, kind, model, vendor, rnd], i) {
  return { name, router_name: name, ip, mac: "AA:BB:CC:00:00:" + String(i).padStart(2, "0"), conn, active: !!active,
    blocked: !!blocked, me: !!me, custom: false, ...demoLink(conn), kind, kind_label: KIND_LABEL[kind], model,
    vendor, brand: vendor, random_mac: !!rnd, sure: true };
}
const DEMO = {
  wifi: [{ band: "2.4 ГГц", ssid: "FMIT", enabled: false, stack: "1,0,0,0,0,0", hidden: false }, { band: "5 ГГц", ssid: "FMIT_5G", enabled: true, stack: "2,0,0,0,0,0", hidden: false }],
  saved: async () => ({ ok: true, version: "демо", host: "192.168.1.1", user: "admin", has_password: false }),
  login: async () => { await sleep(700); return { ok: true, user: "admin", host: "192.168.1.1", model: "XC220-G3v 2.0" }; },
  logout: async () => ({ ok: true }),
  snapshot: async () => { await sleep(500); return {
    ok: true,
    devices: DEMO_DEVICES.map(demoDevice).map((d) => ({ ...d, trusted: !!DEMO._trust[d.mac] })),
    wifi: DEMO.wifi.map((w) => ({ ...w })),
    rules: [{ name: "Galaxy-A17", mac: "AA:BB:CC:00:00:14" }], acl: true, rules_error: "",
  }; },
  block: async () => { await sleep(600); return { ok: true, message: "Устройство добавлено в чёрный список." }; },
  unblock: async () => { await sleep(600); return { ok: true, message: "Устройство разблокировано." }; },
  set_wifi_password: async () => { await sleep(600); return { ok: true, message: "Пароль изменён." }; },
  set_device_info: async () => { await sleep(300); return { ok: true, message: "Сохранено." }; },
  set_trusted: async (mac, on) => { await sleep(200); DEMO._trust[mac] = on; return { ok: true, message: on ? "Добавлено в доверенные." : "Убрано из доверенных." }; },
  share_wifi: async (stack) => {
    await sleep(700);
    return { ok: true, ssid: stack.startsWith("1") ? "FMIT" : "FMIT_5G", band: stack.startsWith("1") ? "2.4 ГГц" : "5 ГГц",
      qr: demoQr(), pc: { status: "updated", message: "Пароль сети на этом компьютере обновлён — он переподключится сам." } };
  },
  wifi_qr: async (stack) => { await sleep(300); return { ok: true, ssid: stack.startsWith("1") ? "FMIT" : "FMIT_5G", qr: demoQr() }; },
  save_qr: async () => { await sleep(300); return { ok: true, message: "Картинка сохранена: Загрузки\\Wi-Fi FMIT.png" }; },
  copy_qr: async () => { await sleep(300); return { ok: true, message: "Картинка скопирована — вставьте её в чат через Ctrl+V." }; },
  check_update: async () => { await sleep(800); return { ok: true, current: "1.4", latest: "1.5", newer: true, size: 54e6, notes: "• Пример: что нового в версии 1.5\n• Исправления" }; },
  install_update: async () => { DEMO._dl = 0; return { ok: true }; },
  update_status: async () => { DEMO._dl = Math.min(54e6, (DEMO._dl || 0) + 9e6); return { ok: true, stage: DEMO._dl >= 54e6 ? "ready" : "download", done: DEMO._dl, total: 54e6 }; },
  finish_update: async () => ({ ok: true }),
  update_on_exit: async () => ({ ok: true }),
  set_wifi_enabled: async (stack, on) => { await sleep(900); const n = DEMO.wifi.find((w) => w.stack === stack); if (n) n.enabled = on; return { ok: true, message: on ? "Сеть включена." : "Сеть выключена." }; },
  set_wifi_hidden: async (stack, h) => { await sleep(400); return { ok: true, message: h ? "Сеть скрыта." : "Сеть снова видна." }; },
  set_wifi_ssid: async (stack, s) => { await sleep(400); return { ok: true, message: `Сеть теперь называется «${s}».` }; },
  _trust: { "AA:BB:CC:00:00:03": true, "AA:BB:CC:00:00:05": true, "AA:BB:CC:00:00:01": true },
  wifi_password: async (stack) => { await sleep(400); return { ok: true, password: stack.startsWith("1") ? "FmIt2026!office" : "FmIt5G#secure" }; },
  set_traffic_stats: async () => { await sleep(500); DEMO._on = true; return { ok: true, message: "Статистика трафика включена." }; },
  traffic: async (period) => {
    await sleep(250);
    const G = 1024 ** 3, M = 1024 ** 2, k = { today: 1, 7: 5.5, 30: 21, router: 9 }[period];
    const rnd = (a, b) => a + Math.random() * (b - a);
    const plan = { 2: [6.2, rnd(2.5, 4.2) * M], 3: [2.9, rnd(0.3, 0.9) * M], 0: [1.6, rnd(40, 160) * 1024],
      9: [1.1, rnd(0.25, 0.5) * M], 8: [0.9, rnd(0.2, 0.45) * M], 4: [0.74, rnd(0, 30) * 1024], 6: [0.55, 0],
      12: [0.31, 0], 13: [0.12, 0], 1: [0.4, rnd(0, 60) * 1024] };
    const rows = Object.entries(plan).map(([i, [used, rate]]) => {
      const d = demoDevice(DEMO_DEVICES[i], +i);
      return { ...d, rate: { total: rate, down: rate * 0.93, up: rate * 0.07 },
        used: { total: used * G * k, down: used * G * k * 0.9, up: used * G * k * 0.1 } };
    });
    const n = period === "30" ? 30 : 7, today = new Date();
    const daily = Array.from({ length: n }, (_, i) => {
      const d = new Date(today); d.setDate(today.getDate() - (n - 1 - i));
      const wk = d.getDay() === 0 || d.getDay() === 6;
      return { date: d.toISOString().slice(0, 10), total: (wk ? 2 : 9) * G * (0.6 + ((i * 37) % 10) / 12) };
    });
    return { ok: true, enabled: DEMO._on !== false, source: "stat", error: "", period, rows, since: daily[0].date, daily };
  },
};
function demoQr() {   // демо: похожий на QR узор (настоящий код рисует Python)
  const n = 29, F = [[0, 0], [n - 7, 0], [0, n - 7]]; let p = "", s = 7;
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const f = F.find(([a, b]) => x >= a && x < a + 7 && y >= b && y < b + 7);
    const on = f ? Math.max(Math.abs(x - f[0] - 3), Math.abs(y - f[1] - 3)) !== 2 : ((s = (s * 1103515245 + 12345) & 0x7fffffff) % 100) < 48;
    if (on) p += `M${x + 3},${y + 3}h1v1h-1z`;
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 35 35" shape-rendering="crispEdges"><rect width="35" height="35" rx="2" fill="#fff"/><path d="${p}" fill="#06100a"/></svg>`;
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let API = null;
function getApi() {
  return new Promise((resolve) => {
    if (window.pywebview && window.pywebview.api) return resolve(window.pywebview.api);
    window.addEventListener("pywebviewready", () => resolve(window.pywebview.api), { once: true });
    setTimeout(() => resolve(window.pywebview && window.pywebview.api ? window.pywebview.api : DEMO), 1500);
  });
}
async function call(name, ...args) {
  try { return await API[name](...args); }
  catch (e) { return { ok: false, error: (e && e.message) || String(e) }; }
}

/* ---------- уведомления и подтверждения ---------- */
function toast(text, err = false) {
  const t = document.createElement("div");
  t.className = "toast" + (err ? " err" : "");
  t.innerHTML = `<i data-icon="${err ? "alert" : "check"}"></i><span>${esc(text)}</span>`;
  paintIcons(t);
  $("#toasts").appendChild(t);
  setTimeout(() => { t.classList.add("out"); setTimeout(() => t.remove(), 300); }, err ? 6500 : 3800);
}
function confirmBox({ title, text, yes = "Да", danger = false, iconName = "ban" }) {
  return new Promise((resolve) => {
    $("#mTitle").textContent = title;
    $("#mText").textContent = text;
    const ib = $("#mIcon");
    ib.className = "ico-box ico-lg" + (danger ? " danger" : "");
    ib.innerHTML = `<i data-icon="${iconName}"></i>`; paintIcons(ib);
    const y = $("#mYes");
    y.textContent = yes; y.className = "btn " + (danger ? "btn-red" : "btn-green");
    $("#modal").hidden = false;
    const done = (v) => { $("#modal").hidden = true; y.onclick = $("#mNo").onclick = null; document.onkeydown = null; resolve(v); };
    y.onclick = () => done(true);
    $("#mNo").onclick = () => done(false);
    document.onkeydown = (e) => { if (e.key === "Escape") done(false); if (e.key === "Enter") done(true); };
  });
}
function busy(btn, on) { if (!btn) return; btn.disabled = on; btn.classList.toggle("loading", on); }

/* ---------- экраны ---------- */
function show(screen) {
  document.body.dataset.screen = screen;
  $("#login").hidden = screen !== "login";
  $("#main").hidden = screen !== "main";
}

/* ---------- вход ---------- */
let hasSavedPassword = false;
async function initLogin() {
  const s = await call("saved");
  if (s.ok) {
    $("#host").value = s.host; $("#user").value = s.user;
    $("#ver").textContent = "версия " + s.version;
    hasSavedPassword = s.has_password;
    if (hasSavedPassword) { $("#pwd").placeholder = "сохранён в Windows"; $("#remember").checked = true; }
  }
}
$("#loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const pwd = $("#pwd").value;
  if (!pwd && !hasSavedPassword) { $("#loginError").textContent = "Введите пароль администратора."; $("#pwd").focus(); return; }
  $("#loginError").textContent = "";
  const btn = $("#loginBtn"); busy(btn, true);
  const r = await call("login", $("#host").value.trim(), $("#user").value.trim(), pwd, $("#remember").checked);
  busy(btn, false);
  if (!r.ok) { $("#loginError").textContent = r.error; return; }
  $("#pwd").value = "";
  $("#model").textContent = r.model;
  $("#who").textContent = `${r.user} · ${r.host}`;
  show("main");
  refresh();
});
document.querySelectorAll(".eye").forEach((b) => b.addEventListener("click", () => {
  const inp = document.getElementById(b.dataset.for);
  const vis = inp.type === "password";
  inp.type = vis ? "text" : "password";
  b.innerHTML = `<i data-icon="${vis ? "eyeOff" : "eye"}"></i>`; paintIcons(b);
}));
$("#logoutBtn").addEventListener("click", async () => {
  await call("logout");
  state = { devices: [], wifi: [], rules: [] };
  wifiSig = ""; traffic = null; clearTimeout(trafTimer);
  $("#wifiList").innerHTML = "";
  show("login");
});

/* ---------- навигация ---------- */
let page = "devices";
document.querySelectorAll(".nav button").forEach((b) => b.addEventListener("click", () => {
  page = b.dataset.page;
  document.querySelectorAll(".nav button").forEach((x) => x.classList.toggle("active", x === b));
  document.querySelectorAll(".page").forEach((p) => { p.hidden = p.dataset.page !== b.dataset.page; });
  if (page === "traffic") loadTraffic();
}));

/* ---------- данные ---------- */
let state = { devices: [], wifi: [], rules: [], acl: null, rules_error: "" };
let filter = "all";
let loading = false;

async function refresh() {
  if (loading) return;
  loading = true;
  $("#refreshBtn").classList.add("spin");
  if (!state.devices.length) $("#devList").innerHTML = '<div class="sk"></div>'.repeat(5);
  const r = await call("snapshot");
  loading = false;
  $("#refreshBtn").classList.remove("spin");
  if (!r.ok) {
    $("#connPill").className = "pill-stat bad"; $("#connPill").textContent = "нет связи";
    if (!state.devices.length) $("#devList").innerHTML = emptyHtml("alert", "Не удалось загрузить данные", r.error);
    toast(r.error, true);
    return;
  }
  $("#connPill").className = "pill-stat ok"; $("#connPill").textContent = "подключено";
  state = r;
  $("#updated").textContent = "обновлено в " + new Date().toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" });
  renderAll();
}
$("#refreshBtn").addEventListener("click", refresh);
const modalsClosed = () => ["#modal", "#editModal", "#pickModal", "#shareModal", "#qrModal", "#promptModal", "#updModal"].every((s) => $(s).hidden);
setInterval(() => { if (document.body.dataset.screen === "main" && modalsClosed()) refresh(); }, 30000);

function renderAll() { renderStats(); renderDevices(); renderWifi(); renderTrust(); renderBlocked(); }

function renderStats() {
  const d = state.devices;
  const online = d.filter((x) => x.active);
  $("#tOnline").textContent = online.length;
  $("#tWifi").textContent = online.filter((x) => /Wi|Гость/.test(x.conn)).length;
  $("#tCable").textContent = online.filter((x) => x.conn === "Кабель").length;
  $("#tAll").textContent = d.length;
  $("#tBlocked").textContent = (state.rules || []).length;
  $("#badgeOnline").textContent = online.length;
  $("#badgeBlocked").textContent = (state.rules || []).length;
}

function connIcon(conn) {
  if (conn === "Кабель") return "cable";
  if (conn.startsWith("Гость")) return "guest";
  if (conn.startsWith("Wi")) return "wifi";
  return "unknown";
}
function emptyHtml(ic, title, text) {
  return `<div class="empty"><div class="ico-box ico-lg off"><i data-icon="${ic}"></i></div><div class="e-title">${esc(title)}</div><div>${esc(text)}</div></div>`;
}

let kindF = "all", linkF = "all";
// диапазон Wi‑Fi устройства: «Wi‑Fi 2.4» / «Гость 5» → "2.4" / "5"; у кабеля — ""
const bandOf = (d) => (d.link === "wifi" || d.link === "guest") ? (d.conn || "").split(" ").pop().replace(",", ".") : "";
const LINK_ICON = { lan: "lan", wifi: "wifi", guest: "guest", unknown: "unknown" };
function linkBadge(d) {
  const l = d.link || "unknown";
  return `<span class="link ${l}" title="${l === "lan" ? "Подключено кабелем к роутеру" : l === "unknown" ? "" : "Подключено по Wi‑Fi"}"><i data-icon="${LINK_ICON[l]}"></i>${esc(d.link_label || d.conn || "—")}</span>`;
}
function modelLine(d) {
  // «Samsung Galaxy S24 Ultra» · Телефон  — или догадка по производителю
  const bits = [];
  if (d.model) bits.push(esc(d.model));
  else if (d.kind_label && d.kind !== "unknown") bits.push(esc(d.kind_label));
  if (d.vendor && !(d.model || "").includes(d.vendor)) bits.push(`<span class="guess">сетевая карта ${esc(d.vendor)}</span>`);
  if (!d.vendor && d.random_mac) bits.push('<span class="guess">скрытый MAC</span>');
  if (!bits.length) bits.push('<span class="guess">тип не определён — нажмите, чтобы указать</span>');
  return bits.join(" · ");
}
function renderChips() {
  const counts = {};
  state.devices.forEach((d) => { const k = d.kind || "unknown"; counts[k] = (counts[k] || 0) + 1; });
  const order = Object.keys(KIND_PLURAL).filter((k) => counts[k]);
  if (kindF !== "all" && !counts[kindF]) kindF = "all";
  const box = $("#kindChips");
  box.innerHTML = `<button class="chip ${kindF === "all" ? "active" : ""}" data-k="all">Все типы <span class="n">${state.devices.length}</span></button>` +
    order.map((k) => `<button class="chip ${kindF === k ? "active" : ""}" data-k="${k}"><i data-icon="${KIND_ICON[k]}"></i>${KIND_PLURAL[k]} <span class="n">${counts[k]}</span></button>`).join("");
  paintIcons(box);
}
$("#kindChips").addEventListener("click", (e) => {
  const c = e.target.closest("[data-k]"); if (!c) return;
  kindF = c.dataset.k; renderChips(); renderDevices();
});
document.querySelectorAll("#linkFilter button").forEach((b) => b.addEventListener("click", () => {
  linkF = b.dataset.l;
  document.querySelectorAll("#linkFilter button").forEach((x) => x.classList.toggle("active", x === b));
  renderDevices();
}));

function renderDevices() {
  renderChips();
  const q = $("#search").value.trim().toLowerCase();
  let list = state.devices.filter((d) =>
    (filter === "all") || (filter === "online" && d.active) || (filter === "offline" && !d.active) || (filter === "blocked" && d.blocked));
  if (kindF !== "all") list = list.filter((d) => (d.kind || "unknown") === kindF);
  // счётчики на кнопках подключения — с учётом выбранного статуса и типа
  const isWifi = (d) => d.link === "wifi" || d.link === "guest";
  const cnt = (fn) => { const n = list.filter(fn).length; return n ? String(n) : ""; };
  $("#nLan").textContent = cnt((d) => d.link === "lan");
  $("#nWifi").textContent = cnt(isWifi);
  $("#n24").textContent = cnt((d) => bandOf(d) === "2.4");
  $("#n5").textContent = cnt((d) => bandOf(d) === "5");
  if (linkF === "lan") list = list.filter((d) => d.link === "lan");
  if (linkF === "wifi") list = list.filter(isWifi);
  if (linkF === "2.4" || linkF === "5") list = list.filter((d) => bandOf(d) === linkF);
  if (q) list = list.filter((d) => [d.name, d.router_name, d.ip, d.mac, d.model, d.vendor, d.kind_label, d.link_label].join(" ").toLowerCase().includes(q));
  const box = $("#devList");
  if (!list.length) { box.innerHTML = emptyHtml("search", "Ничего не найдено", "Измените фильтр или строку поиска."); paintIcons(box); return; }
  box.innerHTML = list.map((d, i) => {
    const cls = d.me ? "me" : d.blocked ? "blocked" : d.active ? "" : "off";
    const status = d.blocked ? '<span class="pill-stat bad">заблокирован</span>'
      : d.active ? '<span class="pill-stat ok">в сети</span>' : '<span class="pill-stat off">не в сети</span>';
    const act = d.me ? '<span class="pill-stat me">этот компьютер</span>'
      : d.blocked ? `<button class="btn btn-green btn-sm" data-unblock="${esc(d.mac)}"><i data-icon="unlock"></i>Разблокировать</button>`
      : `<button class="btn btn-dark btn-sm" data-block="${esc(d.mac)}"><i data-icon="ban"></i>Заблокировать</button>`;
    const ib = d.blocked ? "danger" : d.active ? "" : "off";
    const renamed = d.router_name && d.router_name !== d.name ? ` · в роутере «${esc(d.router_name)}»` : "";
    return `<div class="row ${cls}" style="animation-delay:${Math.min(i, 12) * 25}ms">
      <div class="ico-box ${ib}" data-edit="${esc(d.mac)}" title="${esc(d.kind_label || "Устройство")} — изменить"><i data-icon="${devIcon(d)}"></i></div>
      <div style="min-width:0"><div class="r-name">${esc(d.name)}${d.trusted ? ' <i data-icon="check" class="trust-mark" title="Доверенное"></i>' : ""}
          <button class="r-edit" data-edit="${esc(d.mac)}" title="Изменить имя и тип"><i data-icon="edit"></i></button></div>
        <div class="r-model">${modelLine(d)}</div>
        <div class="r-sub">${esc(d.ip)} · ${esc(d.mac)}${renamed}</div></div>
      <div class="r-conn">${linkBadge(d)}</div>
      <div>${status}</div>
      <div class="r-act">${act}</div></div>`;
  }).join("");
  paintIcons(box);
}
$("#search").addEventListener("input", renderDevices);

/* правка имени и типа устройства */
let editMac = null, editKind = null;
function openEdit(mac) {
  const d = state.devices.find((x) => x.mac === mac); if (!d) return;
  editMac = mac; editKind = d.kind || "unknown";
  $("#eName").value = d.name === d.router_name ? "" : d.name;
  $("#eName").placeholder = d.router_name || "Без имени";
  $("#eSub").textContent = `${d.model || d.kind_label || "Устройство"}\n${d.ip} · ${d.mac} · ${d.link_label || d.conn}` +
    (d.vendor ? `\nПроизводитель сетевой карты: ${d.vendor}` : d.random_mac ? "\nУстройство скрывает настоящий MAC (так делают телефоны)" : "");
  const kinds = (state.kinds && Object.keys(state.kinds)) || Object.keys(KIND_LABEL);
  $("#eKinds").innerHTML = kinds.filter((k) => k !== "unknown").map((k) =>
    `<button type="button" data-kind="${k}" class="${k === editKind ? "active" : ""}"><i data-icon="${KIND_ICON[k]}"></i>${KIND_LABEL[k]}</button>`).join("");
  paintIcons($("#eKinds"));
  const ib = $("#eIcon"); ib.innerHTML = `<i data-icon="${KIND_ICON[editKind] || "unknown"}"></i>`; paintIcons(ib);
  $("#eTrust").checked = !!d.trusted;
  $("#editModal").hidden = false; $("#eName").focus();
}
$("#eKinds").addEventListener("click", (e) => {
  const b = e.target.closest("[data-kind]"); if (!b) return;
  editKind = b.dataset.kind;
  $("#eKinds").querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
  const ib = $("#eIcon"); ib.innerHTML = `<i data-icon="${KIND_ICON[editKind]}"></i>`; paintIcons(ib);
});
const closeEdit = () => { $("#editModal").hidden = true; editMac = null; };
$("#eClose").addEventListener("click", closeEdit);
$("#editModal").addEventListener("click", (e) => { if (e.target.id === "editModal") closeEdit(); });
async function saveEdit(reset) {
  const d = state.devices.find((x) => x.mac === editMac); if (!d) return closeEdit();
  const name = reset ? "" : $("#eName").value.trim();
  const kind = reset ? "" : editKind;
  const trust = $("#eTrust").checked;
  let r = await call("set_device_info", editMac, name, kind);
  if (r.ok && trust !== !!d.trusted) r = await call("set_trusted", editMac, trust);
  closeEdit();
  toast(r.ok ? (reset ? "Вернул автоматическое определение." : "Сохранено.") : r.error, !r.ok);
  if (r.ok) {
    if (API === DEMO) { if (name) d.name = name; if (kind) { d.kind = kind; d.kind_label = KIND_LABEL[kind]; } d.trusted = trust; renderDevices(); renderTrust(); }
    else refresh();
  }
}
$("#eSave").addEventListener("click", () => saveEdit(false));
$("#eReset").addEventListener("click", () => saveEdit(true));
$("#eName").addEventListener("keydown", (e) => { if (e.key === "Enter") saveEdit(false); if (e.key === "Escape") closeEdit(); });
document.addEventListener("click", (e) => { const t = e.target.closest("#devList [data-edit]"); if (t) openEdit(t.dataset.edit); });
document.querySelectorAll("#filter button").forEach((b) => b.addEventListener("click", () => {
  filter = b.dataset.f;
  document.querySelectorAll("#filter button").forEach((x) => x.classList.toggle("active", x === b));
  renderDevices();
}));

/* блокировка / разблокировка — общий обработчик для всех списков */
document.addEventListener("click", async (e) => {
  const bl = e.target.closest("[data-block]"), un = e.target.closest("[data-unblock]");
  if (bl) {
    const d = state.devices.find((x) => x.mac === bl.dataset.block);
    const ok = await confirmBox({ title: `Заблокировать «${d ? d.name : bl.dataset.block}»?`,
      text: `${d ? d.ip + " · " : ""}${bl.dataset.block}\nУ устройства пропадёт интернет, пока вы его не разблокируете.`,
      yes: "Заблокировать", danger: true, iconName: "ban" });
    if (!ok) return;
    busy(bl, true);
    const r = await call("block", bl.dataset.block);
    busy(bl, false);
    toast(r.ok ? r.message : r.error, !r.ok);
    if (r.ok) refresh();
  } else if (un) {
    busy(un, true);
    const r = await call("unblock", un.dataset.unblock);
    busy(un, false);
    toast(r.ok ? r.message : r.error, !r.ok);
    if (r.ok) refresh();
  }
});

/* ---------- Wi‑Fi ---------- */
function checkPwd(p) {
  if (p.length < 8 || p.length > 63) return "От 8 до 63 символов.";
  if (![...p].every((c) => c.charCodeAt(0) > 32 && c.charCodeAt(0) < 127)) return "Только латинские буквы, цифры и символы, без пробелов.";
  return "";
}
let wifiSig = "";
function renderWifi() {
  const box = $("#wifiList");
  // не перерисовываем без изменений — иначе автообновление стирало бы набранный пароль
  const sig = JSON.stringify(state.wifi);
  if (sig === wifiSig && box.children.length) return;
  wifiSig = sig;
  if (!state.wifi.length) { box.innerHTML = `<div class="card glass">${emptyHtml("wifi", "Сети не найдены", "Роутер не отдал список сетей Wi‑Fi.")}</div>`; paintIcons(box); return; }
  box.innerHTML = state.wifi.map((n, i) => `
    <div class="card glass wcard">
      <div class="w-top">
        <div class="ico-box ico-lg ${n.enabled ? "" : "off"}"><i data-icon="wifi"></i></div>
        <div class="w-title">
          <div class="w-meta"><span class="w-band">${esc(n.band)}</span>
            <span class="pill-stat ${n.enabled ? "ok" : "off"}">${n.enabled ? "включена" : "выключена"}</span>
            ${n.hidden ? '<span class="pill-stat hid">скрытая</span>' : ""}</div>
          <div class="w-ssid"><span class="w-name" title="${esc(n.ssid)}">${esc(n.ssid || "—")}</span>
            <button class="r-edit show" data-rename="${i}" title="Сменить имя сети"><i data-icon="edit"></i></button></div>
        </div>
        <button class="btn btn-dark btn-sm qr-btn" data-qr="${i}" title="QR‑код для подключения и отправки"><i data-icon="qr"></i>QR‑код</button>
      </div>
      <label class="hide-row en-row ${n.enabled ? "" : "off"}">
        <input type="checkbox" data-en="${i}" ${n.enabled ? "checked" : ""}><span class="switch"></span>
        <span><b>${n.enabled ? "Сеть включена" : "Сеть выключена"}</b><br><small>${n.enabled
          ? "устройства могут подключаться к этой сети"
          : `к ней сейчас никто не может подключиться${n.band.startsWith("2") ? ", в том числе камеры" : ""} — включите переключателем`}</small></span>
      </label>
      <label class="hide-row ${n.hidden === null || n.hidden === undefined ? "na" : ""}" title="${n.hidden == null ? "Роутер не показал эту настройку — пришлите отчёт проверки" : ""}">
        <input type="checkbox" data-hide="${i}" ${n.hidden ? "checked" : ""} ${n.hidden == null ? "disabled" : ""}><span class="switch"></span>
        <span><b>Скрыть сеть</b><br><small>${n.hidden == null ? "недоступно в этой прошивке" : "её не будет в списке сетей на телефонах; кто уже подключён — останется"}</small></span>
      </label>
      <div class="cur-pwd glass-in">
        <i data-icon="lock"></i><span class="cp-lbl">Текущий пароль</span>
        <span class="cp-val hidden-pwd" id="cp${i}">••••••••••</span>
        <button type="button" class="icon-btn icon-btn-sm" data-copy="${i}" title="Скопировать" hidden><i data-icon="copy"></i></button>
        <button type="button" class="icon-btn icon-btn-sm" data-show="${i}" title="Показать пароль"><i data-icon="eye"></i></button>
      </div>
      <div class="w-form">
        <div class="field"><i data-icon="key"></i><input type="password" id="wp${i}" placeholder="Новый пароль" spellcheck="false">
          <button type="button" class="icon-btn icon-btn-sm eye2" data-for="wp${i}" title="Показать"><i data-icon="eye"></i></button></div>
        <button class="btn btn-green" data-wifi="${i}">Сменить</button>
      </div>
      <div class="w-hint" id="wh${i}">8–63 символа: латиница, цифры, знаки.</div>
    </div>`).join("");
  paintIcons(box);
  box.querySelectorAll(".eye2").forEach((b) => b.addEventListener("click", () => {
    const inp = document.getElementById(b.dataset.for); const vis = inp.type === "password";
    inp.type = vis ? "text" : "password"; b.innerHTML = `<i data-icon="${vis ? "eyeOff" : "eye"}"></i>`; paintIcons(b);
  }));
  // текущий пароль: скрыт; «глаз» запрашивает его у роутера и показывает, через 30 с прячет снова
  const hidePwd = (i) => {
    const v = $("#cp" + i), sb = box.querySelector(`[data-show="${i}"]`), cb = box.querySelector(`[data-copy="${i}"]`);
    if (!v) return;
    v.textContent = "••••••••••"; v.className = "cp-val hidden-pwd"; delete v.dataset.pwd;
    sb.innerHTML = '<i data-icon="eye"></i>'; sb.title = "Показать пароль"; paintIcons(sb); cb.hidden = true;
  };
  box.querySelectorAll("[data-show]").forEach((b) => b.addEventListener("click", async () => {
    const i = b.dataset.show, v = $("#cp" + i);
    if (v.dataset.pwd) { hidePwd(i); return; }
    b.classList.add("loading");
    const r = await call("wifi_password", state.wifi[i].stack);
    b.classList.remove("loading");
    if (!r.ok) { toast(r.error, true); return; }
    v.dataset.pwd = r.password; v.textContent = r.password; v.className = "cp-val shown";
    b.innerHTML = '<i data-icon="eyeOff"></i>'; b.title = "Скрыть пароль"; paintIcons(b);
    box.querySelector(`[data-copy="${i}"]`).hidden = false;
    clearTimeout(v._t); v._t = setTimeout(() => hidePwd(i), 30000);
  }));
  box.querySelectorAll("[data-copy]").forEach((b) => b.addEventListener("click", async () => {
    const v = $("#cp" + b.dataset.copy);
    if (!v.dataset.pwd) return;
    try { await navigator.clipboard.writeText(v.dataset.pwd); }
    catch { const ta = document.createElement("textarea"); ta.value = v.dataset.pwd; document.body.appendChild(ta); ta.select(); document.execCommand("copy"); ta.remove(); }
    toast("Пароль скопирован.");
  }));
  box.querySelectorAll("input[id^=wp]").forEach((inp) => inp.addEventListener("input", () => {
    const i = inp.id.slice(2), err = inp.value ? checkPwd(inp.value) : "";
    const h = $("#wh" + i); h.textContent = err || (inp.value ? "Пароль подходит." : "8–63 символа: латиница, цифры, знаки.");
    h.classList.toggle("bad", !!err); inp.closest(".field").classList.toggle("bad", !!err);
  }));
  box.querySelectorAll("[data-wifi]").forEach((b) => b.addEventListener("click", async () => {
    const i = b.dataset.wifi, n = state.wifi[i], pwd = $("#wp" + i).value;
    const err = checkPwd(pwd);
    if (err) { toast(err, true); return; }
    const stuck = stuckDevices(n);
    const ok = await confirmBox({ title: `Сменить пароль сети «${n.ssid}»?`,
      text: (stuck.length
        ? `ВНИМАНИЕ: на этой сети ${stuck.length} ${plural(stuck.length, "устройство", "устройства", "устройств")}, которые не умеют сканировать QR‑код:\n${stuck.map((d) => "• " + d.name + (d.model ? " (" + d.model + ")" : "")).join("\n")}\nПосле смены пароля они отключатся, и вернуть их можно только настройкой на самом устройстве (у камер Xiaomi — сброс кнопкой).\n\n`
        : "") + `${n.band}\nВсе устройства этой сети отключатся. Этот компьютер переподключится сам, а для телефонов и планшетов появится QR‑код с новым паролем.`,
      yes: stuck.length ? "Всё равно сменить" : "Сменить пароль", danger: !!stuck.length, iconName: stuck.length ? "alert" : "key" });
    if (!ok) return;
    busy(b, true);
    const r = await call("set_wifi_password", n.stack, pwd);
    busy(b, false);
    toast(r.ok ? r.message : r.error, !r.ok);
    if (r.ok) { $("#wp" + i).value = ""; openShare(n, pwd); }
  }));
}

/* ---------- устройства, которые не переподключить QR-кодом ---------- */
const NO_QR = ["camera", "iot", "printer", "tv", "speaker", "network", "console"];
function plural(n, one, few, many) {
  const m10 = n % 10, m100 = n % 100;
  return m10 === 1 && m100 !== 11 ? one : m10 >= 2 && m10 <= 4 && (m100 < 10 || m100 >= 20) ? few : many;
}
function onBand(n) {   // «2.4 ГГц» ↔ «Wi‑Fi 2.4», «5 ГГц» ↔ «Wi‑Fi 5» (гостевая сеть — отдельная, с другим паролем)
  const b = n.band.split(" ")[0];
  return state.devices.filter((d) => d.link === "wifi" && d.conn.split(" ").pop() === b);
}
const stuckDevices = (n) => onBand(n).filter((d) => NO_QR.includes(d.kind));

/* ---------- QR-код сети: показать и поделиться ---------- */
let qrStack = null;
async function openQr(n) {
  qrStack = n.stack;
  $("#qTitle").textContent = n.ssid;
  $("#qSub").textContent = `${n.band}${n.hidden ? " · скрытая сеть" : ""}`;
  $("#qQr").innerHTML = '<div class="sk" style="height:100%"></div>';
  $("#qrModal").hidden = false;
  const r = await call("wifi_qr", n.stack);
  if (!r.ok) { $("#qrModal").hidden = true; toast(r.error, true); return; }
  $("#qQr").innerHTML = r.qr || emptyHtml("alert", "QR‑код недоступен", "Установите пакет qrcode.");
  paintIcons($("#qQr"));
}
async function shareQr(kind, btn) {
  busy(btn, true);
  const r = await call(kind === "save" ? "save_qr" : "copy_qr", qrStack);
  busy(btn, false);
  toast(r.ok ? r.message : r.error, !r.ok);
}
$("#qSave").addEventListener("click", (e) => shareQr("save", e.currentTarget));
$("#qCopy").addEventListener("click", (e) => shareQr("copy", e.currentTarget));
$("#sShareSave").addEventListener("click", (e) => shareQr("save", e.currentTarget));
$("#sShareCopy").addEventListener("click", (e) => shareQr("copy", e.currentTarget));
const closeQr = () => { $("#qrModal").hidden = true; $("#qQr").innerHTML = ""; qrStack = null; };
$("#qClose").addEventListener("click", closeQr);
$("#qrModal").addEventListener("click", (e) => { if (e.target.id === "qrModal") closeQr(); });

document.addEventListener("click", async (e) => {
  const q = e.target.closest("[data-qr]");
  if (q) return openQr(state.wifi[q.dataset.qr]);
  const rn = e.target.closest("[data-rename]");
  if (rn) return renameNet(state.wifi[rn.dataset.rename]);
});

/* включить / выключить сеть */
document.addEventListener("change", async (e) => {
  const c = e.target.closest("[data-en]"); if (!c) return;
  const n = state.wifi[c.dataset.en], on = c.checked;
  if (!on) {
    const users = onBand(n).filter((d) => d.active);
    const cams = stuckDevices(n);
    const ok = await confirmBox({ title: `Выключить сеть «${n.ssid}»?`,
      text: `${n.band}\nВсе устройства этой сети отключатся${users.length ? ` (сейчас подключено: ${users.length})` : ""}. Компьютеры по кабелю и FM Router продолжат работать.` +
        (cams.length ? `\n\nВажно: ${cams.map((d) => d.name).join(", ")} — камеры и умные устройства пропадут, пока сеть снова не включат.` : ""),
      yes: "Выключить", danger: true, iconName: "alert" });
    if (!ok) { c.checked = true; return; }
  }
  c.disabled = true;
  const row = c.closest(".en-row"); row.classList.add("busy");
  const r = await call("set_wifi_enabled", n.stack, on);
  c.disabled = false; row.classList.remove("busy");
  toast(r.ok ? r.message : r.error, !r.ok);
  if (!r.ok) { c.checked = !on; return; }
  n.enabled = on; wifiSig = ""; renderWifi();
  refresh();
});

/* скрыть сеть — с подстраховкой для камер */
document.addEventListener("change", async (e) => {
  const c = e.target.closest("[data-hide]"); if (!c) return;
  const n = state.wifi[c.dataset.hide], hide = c.checked;
  const cams = stuckDevices(n);
  if (hide) {
    const ok = await confirmBox({ title: `Скрыть сеть «${n.ssid}»?`,
      text: "Сеть пропадёт из списка на телефонах и ноутбуках. Пароль не меняется, уже настроенные устройства продолжат работать.\n\n" +
        (cams.length ? `Важно: ${cams.map((d) => d.name).join(", ")} — камеры и умные устройства (особенно Xiaomi) часто не находят скрытые сети. ` +
          "FM Router 10 минут будет следить за ними и, если они не вернутся, предложит сразу снова показать сеть." : ""),
      yes: "Скрыть", iconName: "eyeOff" });
    if (!ok) { c.checked = false; return; }
  }
  c.disabled = true;
  const r = await call("set_wifi_hidden", n.stack, hide);
  c.disabled = false;
  toast(r.ok ? r.message : r.error, !r.ok);
  if (!r.ok) { c.checked = !hide; return; }
  n.hidden = hide;
  if (hide && cams.length) watchHidden(n, cams.map((d) => d.mac));
  refresh();
});

let watchTimer = null;
function watchHidden(n, macs) {
  clearInterval(watchTimer);
  const t0 = Date.now();
  toast(`Слежу за камерами 10 минут: ${macs.length} ${plural(macs.length, "устройство", "устройства", "устройств")}.`);
  watchTimer = setInterval(async () => {
    const s = await call("snapshot"); if (!s.ok) return;
    state = s; renderAll();
    const devs = macs.map((m) => s.devices.find((d) => d.mac === m)).filter(Boolean);
    const lost = devs.filter((d) => !d.active);
    if (Date.now() - t0 < 10 * 60 * 1000) return;
    clearInterval(watchTimer);
    if (!lost.length) { toast(`Камеры работают со скрытой сетью «${n.ssid}». Можно оставлять так.`); return; }
    const back = await confirmBox({ title: "Камеры не вернулись",
      text: `${lost.map((d) => d.name).join(", ")} не в сети уже несколько минут после скрытия «${n.ssid}».\nПохоже, они не умеют подключаться к скрытой сети. Снова показать сеть? Пароль не меняется — они подключатся сами.`,
      yes: "Показать сеть", danger: true, iconName: "camera" });
    if (back) { const r = await call("set_wifi_hidden", n.stack, false); toast(r.ok ? r.message : r.error, !r.ok); refresh(); }
  }, 30000);
}

/* сменить имя сети */
async function renameNet(n) {
  const name = await promptBox({ title: "Новое имя сети", value: n.ssid, hint: "До 32 символов латиницей (до 16 — кириллицей)." });
  if (name == null || name === n.ssid) return;
  const cams = stuckDevices(n);
  const ok = await confirmBox({ title: `Переименовать «${n.ssid}» в «${name}»?`,
    text: (cams.length ? `ВНИМАНИЕ: ${cams.map((d) => d.name).join(", ")} ищут сеть по старому имени и после переименования не подключатся.\n\n` : "") +
      "Все устройства этой сети отключатся — на телефонах сеть нужно будет выбрать заново (или по QR‑коду).",
    yes: cams.length ? "Всё равно переименовать" : "Переименовать", danger: !!cams.length, iconName: cams.length ? "alert" : "edit" });
  if (!ok) return;
  const r = await call("set_wifi_ssid", n.stack, name);
  toast(r.ok ? r.message : r.error, !r.ok);
  if (r.ok) refresh();
}
function promptBox({ title, value = "", hint = "" }) {
  return new Promise((resolve) => {
    $("#pTitle").textContent = title; $("#pHint").textContent = hint;
    const inp = $("#pInput"); inp.value = value;
    $("#promptModal").hidden = false; inp.focus(); inp.select();
    const done = (v) => { $("#promptModal").hidden = true; $("#pOk").onclick = $("#pCancel").onclick = inp.onkeydown = null; resolve(v); };
    $("#pOk").onclick = () => { const v = inp.value.trim(); if (!v || new TextEncoder().encode(v).length > 32) { $("#pHint").textContent = "Имя от 1 до 32 байт."; $("#pHint").classList.add("bad"); return; } done(v); };
    $("#pCancel").onclick = () => done(null);
    inp.onkeydown = (e) => { if (e.key === "Enter") $("#pOk").click(); if (e.key === "Escape") done(null); };
  });
}

/* ---------- доверенные устройства и раздача нового пароля ---------- */
function trustRow(d, extra = "") {
  const st = d.blocked ? '<span class="pill-stat bad">заблокирован</span>'
    : d.active ? '<span class="pill-stat ok">в сети</span>' : '<span class="pill-stat off">ждём подключения</span>';
  return `<div class="brow">
    <div class="ico-box ${d.active ? "" : "off"}"><i data-icon="${devIcon(d)}"></i></div>
    <div class="b-main"><div class="b-top"><span class="b-name">${esc(d.name)}</span><span class="b-sub">${esc(d.model || d.kind_label || "")}</span></div>
      <div class="b-sub">${linkBadge(d)} ${d.me ? '<span class="pill-stat me">этот компьютер</span>' : ""}</div></div>
    <div class="b-val">${st}${extra}</div></div>`;
}
function howGets(d) {
  if (d.me) return d.link === "lan" ? "по кабелю — пароль Wi‑Fi не нужен" : "обновится автоматически";
  if (d.link === "lan") return "по кабелю — пароль Wi‑Fi не нужен";
  if (["phone", "tablet"].includes(d.kind)) return "QR‑код камерой";
  return "QR‑код или ввести пароль";
}
function renderTrust() {
  const box = $("#trustList"), list = state.devices.filter((d) => d.trusted);
  box.innerHTML = list.length ? list.map((d) => trustRow(d,
    `<div class="b-dir">${howGets(d)}</div><button class="r-edit show" data-untrust="${esc(d.mac)}" title="Убрать из доверенных"><i data-icon="x"></i></button>`)).join("")
    : emptyHtml("check", "Пока нет доверенных устройств", "Нажмите «Выбрать устройства» и отметьте свои телефоны, ноутбуки и компьютеры.");
  paintIcons(box);
}
$("#trustList").addEventListener("click", async (e) => {
  const b = e.target.closest("[data-untrust]"); if (!b) return;
  const r = await call("set_trusted", b.dataset.untrust, false);
  if (!r.ok) return toast(r.error, true);
  const d = state.devices.find((x) => x.mac === b.dataset.untrust); if (d) d.trusted = false;
  renderTrust(); renderDevices();
});
$("#trustAdd").addEventListener("click", () => {
  const list = [...state.devices].sort((a, b) => (b.trusted - a.trusted) || (b.active - a.active) || a.name.localeCompare(b.name));
  $("#pickList").innerHTML = list.map((d) => `
    <label class="pick ${d.trusted ? "on" : ""}"><input type="checkbox" data-mac="${esc(d.mac)}" ${d.trusted ? "checked" : ""}>
      <div class="ico-box ${d.active ? "" : "off"}"><i data-icon="${devIcon(d)}"></i></div>
      <div class="b-main"><div class="b-name">${esc(d.name)}${d.me ? " · этот компьютер" : ""}</div><div class="b-sub">${esc(d.model || d.kind_label || "")} · ${esc(d.link_label || d.conn)}</div></div>
      <span class="switch"></span></label>`).join("");
  paintIcons($("#pickList"));
  $("#pickModal").hidden = false;
});
$("#pickList").addEventListener("change", async (e) => {
  const c = e.target.closest("input[data-mac]"); if (!c) return;
  c.closest(".pick").classList.toggle("on", c.checked);
  const r = await call("set_trusted", c.dataset.mac, c.checked);
  if (!r.ok) { toast(r.error, true); c.checked = !c.checked; return; }
  const d = state.devices.find((x) => x.mac === c.dataset.mac); if (d) d.trusted = c.checked;
});
const closePick = () => { $("#pickModal").hidden = true; renderTrust(); renderDevices(); };
$("#pickDone").addEventListener("click", closePick);
$("#pickClose").addEventListener("click", closePick);

let shareTimer = null;
async function openShare(net, pwd) {
  $("#sTitle").textContent = `Новый пароль сети «${net.ssid}»`;
  $("#sPwd").textContent = pwd;
  $("#sQr").innerHTML = '<div class="sk" style="height:100%"></div>';
  $("#sPc").innerHTML = '<div class="share-line"><i data-icon="refresh" class="spin-i"></i>Обновляю пароль на этом компьютере…</div>';
  paintIcons($("#sPc"));
  renderShareTrust();
  $("#shareModal").hidden = false;
  qrStack = net.stack;
  $("#sCopy").onclick = async () => {
    try { await navigator.clipboard.writeText(pwd); } catch { /* в WebView2 буфер иногда недоступен */ }
    toast("Пароль скопирован.");
  };
  const r = await call("share_wifi", net.stack, pwd);
  if (!r.ok) { $("#sPc").innerHTML = `<div class="share-line bad"><i data-icon="alert"></i>${esc(r.error)}</div>`; paintIcons($("#sPc")); return; }
  $("#sQr").innerHTML = r.qr || emptyHtml("alert", "QR‑код недоступен", "Установите пакет qrcode.");
  const ok = r.pc.status === "updated", none = r.pc.status === "none";
  $("#sPc").innerHTML = `<div class="share-line ${ok ? "ok" : none ? "" : "bad"}"><i data-icon="${ok ? "check" : none ? "desktop" : "alert"}"></i>${esc(r.pc.message)}</div>`;
  paintIcons($("#sPc")); paintIcons($("#sQr"));
  clearInterval(shareTimer);
  shareTimer = setInterval(async () => {
    if ($("#shareModal").hidden) return clearInterval(shareTimer);
    const s = await call("snapshot");
    if (s.ok) { state = s; renderShareTrust(); }
  }, 5000);
}
function renderShareTrust() {
  const list = state.devices.filter((d) => d.trusted && !(d.link === "lan" && !d.me));
  $("#sTrust").innerHTML = list.length ? list.map((d) => trustRow(d, `<div class="b-dir">${howGets(d)}</div>`)).join("")
    : '<div class="muted small">Нет доверенных устройств на Wi‑Fi. Отметьте их на странице Wi‑Fi → «Выбрать устройства».</div>';
  paintIcons($("#sTrust"));
}
$("#shareClose").addEventListener("click", () => {
  $("#shareModal").hidden = true; clearInterval(shareTimer);
  $("#sPwd").textContent = ""; $("#sQr").innerHTML = "";   // не держим пароль на экране
  renderAll();
});

/* ---------- чёрный список ---------- */
function renderBlocked() {
  const ban = $("#aclBanner");
  if (state.rules === null) {
    ban.hidden = false; ban.className = "banner glass danger";
    ban.innerHTML = `<i data-icon="alert"></i><div>Чёрный список прочитать не удалось: ${esc(state.rules_error)}</div>`;
  } else if (state.acl === false) {
    ban.hidden = false; ban.className = "banner glass danger";
    ban.innerHTML = `<i data-icon="alert"></i><div>Контроль доступа в роутере выключен, поэтому блокировка пока не действует. Включите его один раз в админке роутера: <b>Безопасность → Контроль доступа → режим «Чёрный список»</b>.</div>`;
  } else ban.hidden = true;
  paintIcons(ban);

  const box = $("#blkList"), rules = state.rules || [];
  if (!rules.length) { box.innerHTML = emptyHtml("check", "Чёрный список пуст", "Заблокировать устройство можно на странице «Устройства»."); paintIcons(box); return; }
  box.innerHTML = rules.map((r, i) => {
    const d = state.devices.find((x) => x.mac === r.mac);
    return `<div class="row blocked" style="animation-delay:${i * 25}ms">
      <div class="ico-box danger"><i data-icon="ban"></i></div>
      <div><div class="r-name">${esc((d && d.name) || r.name || "Устройство")}</div><div class="r-sub">${esc(d ? d.ip + " · " : "")}${esc(r.mac)}</div></div>
      <div class="r-conn">${esc(d ? d.conn : "")}</div>
      <div><span class="pill-stat bad">без интернета</span></div>
      <div class="r-act"><button class="btn btn-green btn-sm" data-unblock="${esc(r.mac)}"><i data-icon="unlock"></i>Разблокировать</button></div></div>`;
  }).join("");
  paintIcons(box);
}

/* ---------- трафик ---------- */
const UNITS = ["Б", "КБ", "МБ", "ГБ", "ТБ"];
function fmtBytes(n) {
  if (n == null || isNaN(n)) return "—";
  let i = 0; while (n >= 1024 && i < UNITS.length - 1) { n /= 1024; i++; }
  return (n >= 100 || i === 0 ? Math.round(n) : n.toFixed(1)).toString().replace(".", ",") + " " + UNITS[i];
}
function fmtRate(bps) {            // байт/с -> Мбит/с, как у провайдера
  if (bps == null || isNaN(bps)) return "—";
  const bits = bps * 8;
  if (bits >= 1e6) return (bits / 1e6).toFixed(bits >= 1e8 ? 0 : 1).replace(".", ",") + " Мбит/с";
  if (bits >= 1e3) return Math.round(bits / 1e3) + " Кбит/с";
  return "0 Кбит/с";
}
const ACTIVE_BPS = 20 * 1024;      // от 20 КБ/с считаем, что устройство «качает»
let traffic = null, period = "today", trafTimer = null, trafBusy = false;
const PERIOD_LBL = { today: "сегодня", 7: "за 7 дней", 30: "за 30 дней", router: "по счётчику роутера" };

async function loadTraffic() {
  clearTimeout(trafTimer);
  if (page !== "traffic" || document.body.dataset.screen !== "main") return;
  if (!trafBusy) {
    trafBusy = true;
    const r = await call("traffic", period);
    trafBusy = false;
    if (r.ok) { traffic = r; renderTraffic(); }
    else if (!traffic) { $("#liveList").innerHTML = emptyHtml("alert", "Не удалось получить статистику", r.error); paintIcons($("#liveList")); }
  }
  trafTimer = setTimeout(loadTraffic, 5000);
}
document.querySelectorAll("#period button").forEach((b) => b.addEventListener("click", () => {
  period = b.dataset.p;
  document.querySelectorAll("#period button").forEach((x) => x.classList.toggle("active", x === b));
  loadTraffic();
}));

function devIcon(row) { return row.kind ? KIND_ICON[row.kind] || "unknown" : connIcon(row.conn || ""); }

function renderTraffic() {
  const t = traffic, rows = t.rows || [];
  // предупреждение, если статистика в роутере выключена
  const ban = $("#trafBanner");
  if (t.enabled === false) {
    ban.hidden = false; ban.className = "banner glass danger";
    ban.innerHTML = `<i data-icon="alert"></i><div>Статистика трафика в роутере выключена — роутер не считает трафик по устройствам${t.source === "wifi" ? " (видны только счётчики Wi‑Fi)" : ""}.</div>
      <button class="btn btn-green btn-sm" id="trafOn">Включить</button>`;
    $("#trafOn").onclick = enableTraffic;
  } else if (t.source === "none") {
    ban.hidden = false; ban.className = "banner glass";
    ban.innerHTML = `<i data-icon="alert"></i><div>Роутер пока не отдал счётчики трафика${t.error ? ": " + esc(t.error) : ""}. Запустите «Проверка связи» и пришлите отчёт — подстрою программу под вашу прошивку.</div>`;
  } else ban.hidden = true;
  paintIcons(ban);

  // плитки
  const live = rows.filter((r) => (r.rate.total || 0) >= ACTIVE_BPS).sort((a, b) => b.rate.total - a.rate.total);
  const speed = rows.reduce((s, r) => s + (r.rate.total || 0), 0);
  const usedSum = rows.reduce((s, r) => s + (r.used.total || 0), 0);
  const byUse = [...rows].filter((r) => r.used.total > 0).sort((a, b) => b.used.total - a.used.total);
  $("#trNow").textContent = live.length;
  $("#trSpeed").textContent = fmtRate(speed);
  $("#trUsed").textContent = fmtBytes(usedSum);
  $("#trUsedLbl").textContent = "израсходовано " + PERIOD_LBL[period];
  $("#trTop").textContent = byUse.length ? byUse[0].name : "—";
  $("#usedTitle").textContent = "Расход " + PERIOD_LBL[period];
  const bl = $("#badgeLive"); bl.hidden = !live.length; bl.textContent = live.length;

  // кто качает сейчас
  const maxRate = live.length ? live[0].rate.total : 1;
  $("#liveList").innerHTML = live.length ? live.slice(0, 8).map((r, i) => `
    <div class="brow" style="animation-delay:${i * 30}ms">
      <div class="ico-box"><i data-icon="${devIcon(r)}"></i></div>
      <div class="b-main"><div class="b-top"><span class="b-name">${esc(r.name)}</span><span class="b-sub">${esc(r.model || r.ip)}</span></div>
        <div class="track"><span style="width:${Math.max(3, (r.rate.total / maxRate) * 100)}%"></span></div></div>
      <div class="b-val"><div class="b-big">${fmtRate(r.rate.total)}</div>
        <div class="b-dir">${r.rate.down != null ? "↓ " + fmtRate(r.rate.down) : ""}${r.rate.up != null ? " · ↑ " + fmtRate(r.rate.up) : ""}</div></div>
    </div>`).join("") : emptyHtml("check", "Сейчас никто не качает", "Устройства без заметной активности (меньше 160 Кбит/с) здесь не показываются.");
  paintIcons($("#liveList"));

  // расход за период
  const maxUse = byUse.length ? byUse[0].used.total : 1;
  $("#usedList").innerHTML = byUse.length ? byUse.map((r, i) => `
    <div class="brow" style="animation-delay:${Math.min(i, 12) * 25}ms">
      <div class="ico-box ${r.active ? "" : "off"}"><i data-icon="${devIcon(r)}"></i></div>
      <div class="b-main"><div class="b-top"><span class="b-name">${esc(r.name)}</span><span class="b-sub">${esc(r.model ? r.model + " · " : "")}${esc(r.ip)}</span></div>
        <div class="track"><span style="width:${Math.max(2, (r.used.total / maxUse) * 100)}%"></span></div></div>
      <div class="b-val"><div class="b-big">${fmtBytes(r.used.total)}</div>
        <div class="b-dir">${r.used.down ? "↓ " + fmtBytes(r.used.down) : ""}${r.used.up ? " · ↑ " + fmtBytes(r.used.up) : ""}${usedSum ? ` <span class="b-share">· ${Math.round((r.used.total / usedSum) * 100)}%</span>` : ""}</div></div>
    </div>`).join("") : emptyHtml("activity", "Пока нет данных", period === "router" ? "Роутер ещё не насчитал трафик." : "Расход появится после нескольких обновлений — программа считает его, пока открыта.");
  paintIcons($("#usedList"));
  renderDaily(t.daily || []);
}

async function enableTraffic() {
  const ok = await confirmBox({ title: "Включить статистику трафика?",
    text: "Роутер начнёт считать трафик по каждому устройству.\nНа некоторых роутерах при этом отключается аппаратное ускорение, и максимальная скорость интернета может немного снизиться.",
    yes: "Включить", iconName: "activity" });
  if (!ok) return;
  const r = await call("set_traffic_stats", true);
  toast(r.ok ? r.message : r.error, !r.ok);
  if (r.ok) loadTraffic();
}

/* столбики расхода по дням (один ряд — один цвет, подсказка при наведении) */
function renderDaily(days) {
  const box = $("#dailyChart");
  // рисуем в реальную ширину блока, чтобы подписи не растягивались и не сжимались
  const W = Math.max(280, Math.round(box.clientWidth) || 520), H = 210, L = 52, R = 6, T = 10, B = 26;
  const max = Math.max(1, ...days.map((d) => d.total));
  const step = niceStep(max);
  const top = Math.ceil(max / step) * step;
  const n = days.length, gap = n > 10 ? 2 : 6, bw = Math.max(3, (W - L - R) / n - gap);
  const y = (v) => T + (H - T - B) * (1 - v / top);
  const DOW = ["вс", "пн", "вт", "ср", "чт", "пт", "сб"];
  let grid = "";
  for (let v = 0; v <= top + 1; v += step) grid += `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/><text x="${L - 8}" y="${y(v) + 3.5}" text-anchor="end">${fmtBytes(v)}</text>`;
  const cols = days.map((d, i) => {
    const x = L + i * ((W - L - R) / n) + gap / 2, h = Math.max(d.total > 0 ? 2 : 0, (H - T - B) - (y(d.total) - T));
    const dt = new Date(d.date + "T12:00:00"), label = n <= 10 ? DOW[dt.getDay()] : (i % 5 === n % 5 ? dt.getDate() : "");
    const r = Math.min(4, bw / 2);
    // столбик со скруглённым верхом, прижатый к оси
    const path = h > 0 ? `M${x},${H - B} V${H - B - h + r} Q${x},${H - B - h} ${x + r},${H - B - h} H${x + bw - r} Q${x + bw},${H - B - h} ${x + bw},${H - B - h + r} V${H - B} Z` : "";
    return `<g class="col" data-i="${i}"><rect class="hit" x="${x - gap / 2}" y="${T}" width="${bw + gap}" height="${H - T}"/>
      <path class="bar${i === n - 1 ? " today" : ""}" d="${path}"/>
      <g class="xl"><text x="${x + bw / 2}" y="${H - 8}" text-anchor="middle">${label}</text></g></g>`;
  }).join("");
  box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Расход трафика по дням">
    <defs><linearGradient id="gBar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#77f194"/><stop offset="1" stop-color="#12b850"/></linearGradient>
    <linearGradient id="gBarToday" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b5ffcb"/><stop offset="1" stop-color="#1fdf64"/></linearGradient></defs>
    <g class="grid">${grid}</g>${cols}</svg>`;
  const sum = days.reduce((s, d) => s + d.total, 0);
  $("#dailySum").textContent = `всего ${fmtBytes(sum)}` + (traffic && traffic.since ? ` · учёт с ${new Date(traffic.since + "T12:00:00").toLocaleDateString("ru-RU")}` : "");
  const tip = $("#tip");
  box.querySelectorAll("g.col").forEach((g) => {
    g.addEventListener("mousemove", (e) => {
      const d = days[+g.dataset.i], dt = new Date(d.date + "T12:00:00");
      tip.innerHTML = `${dt.toLocaleDateString("ru-RU", { weekday: "short", day: "numeric", month: "long" })}: <b>${fmtBytes(d.total)}</b>`;
      tip.style.left = e.clientX + "px"; tip.style.top = e.clientY - 8 + "px"; tip.hidden = false;
    });
    g.addEventListener("mouseleave", () => { tip.hidden = true; });
  });
}
function niceStep(max) {
  const raw = max / 4, p = 1024 ** Math.floor(Math.log(raw) / Math.log(1024) || 0);
  const m = raw / p;
  return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 5 ? 5 : m <= 10 ? 10 : m <= 25 ? 25 : m <= 50 ? 50 : m <= 100 ? 100 : m <= 250 ? 250 : 500) * p;
}

/* ---------- обновления ---------- */
let updInfo = null;
const fmtMB = (b) => (b / 1024 / 1024).toFixed(1).replace(".", ",") + " МБ";
function updView({ icon = "refresh", title, text = "", notes = "", bar = null, btns = false, danger = false }) {
  const ib = $("#uIcon"); ib.className = "ico-box ico-lg" + (danger ? " danger" : "");
  ib.innerHTML = `<i data-icon="${icon}"></i>`; paintIcons(ib);
  $("#uTitle").textContent = title; $("#uText").textContent = text;
  $("#uNotes").hidden = !notes; $("#uNotes").textContent = notes;
  $("#uBar").hidden = bar === null; if (bar !== null) $("#uBar span").style.width = Math.round(bar * 100) + "%";
  $("#uBtns").hidden = !btns;
}
async function checkUpdate(silent = false) {
  const b = $("#updBtn"); b.classList.add("busy");
  if (!silent) { updView({ title: "Проверяю обновления…", bar: 0.15 }); $("#updModal").hidden = false; }
  const r = await call("check_update");
  b.classList.remove("busy");
  if (r.ok) updInfo = r;
  const has = r.ok && r.newer;
  b.classList.toggle("has", has); $("#updDot").hidden = !has;
  b.querySelector("b").textContent = has ? `Доступна версия ${r.latest}` : "Проверить обновления";
  if (silent) { if (has) autoFetch(r); return; }
  if (!r.ok) return updView({ icon: "alert", title: "Не удалось проверить", text: r.error, danger: true });
  if (!has) return updView({ icon: "check", title: "У вас последняя версия", text: `FM Router ${r.current}` });
  if (readyVer === r.latest) return showReady(r.latest);
  updView({ icon: "save", title: `Доступна версия ${r.latest}`, text: `Сейчас установлена ${r.current}.${r.size ? ` Размер ${fmtMB(r.size)}.` : ""}\nПрограмма скачает обновление, закроется и откроется уже новой — настройки и история сохранятся.`,
    notes: r.notes, btns: true });
}

/* обновление приходит само: нашли → тихо скачали → предложили поставить, иначе ставим при закрытии */
let readyVer = null, fetching = false;
async function autoFetch(r) {
  if (fetching || readyVer === r.latest) return;
  fetching = true;
  const s0 = await call("install_update");
  if (!s0.ok) { fetching = false; return; }
  let s;
  do { await sleep(3000); s = await call("update_status"); } while (s.ok && (s.stage === "download" || s.stage === "verify"));
  fetching = false;
  if (!s.ok || s.stage !== "ready") return;     // не скачалось — попробуем при следующей проверке
  readyVer = r.latest;
  await call("update_on_exit", true);           // даже если окно проигнорируют — поставится при закрытии
  const b = $("#updBtn"); b.querySelector("b").textContent = `Версия ${r.latest} готова`;
  if (modalsClosed()) showReady(r.latest, r.notes);
  else toast(`Обновление FM Router ${r.latest} скачано — установится, когда закроете программу.`);
}
function showReady(ver, notes = "") {
  updView({ icon: "check", title: `Обновление ${ver} готово`,
    text: "Новая версия уже скачана. Обновить сейчас — займёт около 10 секунд, программа откроется снова.\nИли нажмите «Позже» — обновление установится само, когда закроете FM Router.",
    notes, btns: true });
  $("#updModal").hidden = false;
}
$("#updBtn").addEventListener("click", () => checkUpdate(false));
const closeUpd = () => {
  if ($("#uGo").disabled) return;
  $("#updModal").hidden = true;
  if (readyVer) toast(`Обновление ${readyVer} установится, когда закроете FM Router.`);
};
$("#uClose").addEventListener("click", closeUpd);
$("#uLater").addEventListener("click", closeUpd);
$("#uGo").addEventListener("click", async () => {
  const go = $("#uGo"); busy(go, true); $("#uLater").disabled = true;
  const r = await call("install_update");
  if (!r.ok) { busy(go, false); $("#uLater").disabled = false; return updView({ icon: "alert", title: "Не удалось обновить", text: r.error, danger: true }); }
  const tick = async () => {
    const s = await call("update_status");
    if (s.stage === "download" || s.stage === "verify") {
      updView({ icon: "save", title: s.stage === "verify" ? "Проверяю файл…" : "Скачиваю обновление…",
        text: s.total ? `${fmtMB(s.done)} из ${fmtMB(s.total)}` : fmtMB(s.done), bar: s.total ? s.done / s.total : 0.5 });
      return setTimeout(tick, 400);
    }
    busy(go, false); $("#uLater").disabled = false;
    if (s.stage === "error") return updView({ icon: "alert", title: "Не удалось скачать", text: s.error, danger: true });
    updView({ icon: "check", title: "Устанавливаю…", text: "FM Router сейчас закроется и откроется уже новой версии.", bar: 1 });
    const f = await call("finish_update");
    if (!f.ok) updView({ icon: "alert", title: "Не удалось запустить установку", text: f.error, danger: true });
  };
  tick();
});

/* ---------- старт ---------- */
(async function start() {
  paintIcons();
  const t0 = Date.now();
  API = await getApi();
  await initLogin();
  await sleep(Math.max(0, 1400 - (Date.now() - t0)));
  $("#intro").classList.add("out");
  setTimeout(() => $("#intro").remove(), 500);
  show("login");
  ($("#pwd").placeholder.startsWith("сохран") ? $("#loginBtn") : $("#pwd")).focus();
  setTimeout(() => checkUpdate(true), 4000);                 // тихая проверка при запуске
  setInterval(() => checkUpdate(true), 6 * 60 * 60 * 1000);  // и каждые 6 часов, если программа долго открыта
})();
