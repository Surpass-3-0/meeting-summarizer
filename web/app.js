"use strict";

/* ---------- icons (Lucide paths, inlined so the tool works offline) ---------- */
const ICONS = {
  mic: '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><path d="M12 19v3"/>',
  speaker: '<path d="M11 4.7a.7.7 0 0 0-1.2-.5L6.4 7.6A1.4 1.4 0 0 1 5.4 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.4a1.4 1.4 0 0 1 1 .4l3.4 3.4a.7.7 0 0 0 1.2-.5z"/><path d="M16 9a5 5 0 0 1 0 6"/><path d="M19.4 18.4a9 9 0 0 0 0-12.8"/>',
  file: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
  fileDown: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M12 18v-6"/><path d="m9 15 3 3 3-3"/>',
  folder: '<path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2"/>',
  trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/><path d="M10 11v6"/><path d="M14 11v6"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
  send: '<path d="M14.5 21.7a.5.5 0 0 0 .9 0l6.5-19a.5.5 0 0 0-.6-.6l-19 6.5a.5.5 0 0 0 0 .9l7.9 3.2a2 2 0 0 1 1.1 1.1z"/><path d="m21.9 2.1-11 11"/>',
  sparkles: '<path d="M9.9 15.5A2 2 0 0 0 8.5 14l-6.1-1.6a.5.5 0 0 1 0-1L8.5 10A2 2 0 0 0 9.9 8.5l1.6-6.1a.5.5 0 0 1 1 0L14 8.5A2 2 0 0 0 15.5 10l6.1 1.6a.5.5 0 0 1 0 1L15.5 14a2 2 0 0 0-1.4 1.4l-1.6 6.1a.5.5 0 0 1-1 0z"/>',
  alert: '<path d="m21.7 18-8-14a2 2 0 0 0-3.5 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.7-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
  x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  back: '<path d="m9 18 6-6-6-6"/>',
  up: '<path d="m5 12 7-7 7 7"/><path d="M12 19V5"/>',
  down: '<path d="M12 5v14"/><path d="m19 12-7 7-7-7"/>',
  plus: '<path d="M5 12h14"/><path d="M12 5v14"/>',
  drive: '<path d="M22 12H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><path d="M6 16h.01"/><path d="M10 16h.01"/>',
  book: '<path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>',
  video: '<path d="m16 13 5.2 3.5a.5.5 0 0 0 .8-.4V7.9a.5.5 0 0 0-.8-.4L16 10.5"/><rect x="2" y="6" width="14" height="12" rx="2"/>',
  users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9"/><path d="M16 3.1a4 4 0 0 1 0 7.8"/>',
  owner: '<path d="m16 11 2 2 4-4"/><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>',
  bold: '<path d="M6 12h9a4 4 0 0 1 0 8H7a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h7a4 4 0 0 1 0 8"/>',
  indent: '<path d="M21 12H11"/><path d="M21 18H11"/><path d="M21 6H11"/><path d="m3 8 4 4-4 4"/>',
  undo: '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
  mail: '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-9 5.7a2 2 0 0 1-2 0L2 7"/>',
  loader: '<path d="M21 12a9 9 0 1 1-6.2-8.6"/>',
  image: '<rect width="18" height="18" x="3" y="3" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3-3a2 2 0 0 0-2.8 0L6 21"/>',
  chat: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  wave: '<path d="M2 10v3"/><path d="M6 6v11"/><path d="M10 3v18"/><path d="M14 8v7"/><path d="M18 5v13"/><path d="M22 10v3"/>',
  calendar: '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  open: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h3"/>',
};
const FLIP = new Set(["send", "indent"]);

function icon(name, cls = "") {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.setAttribute("viewBox", "0 0 24 24");
  s.setAttribute("class", `i ${FLIP.has(name) ? "flip" : ""} ${cls}`);
  s.setAttribute("aria-hidden", "true");
  s.innerHTML = ICONS[name] || "";
  return s;
}

function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "html") el.innerHTML = v;
    else if (k === "value") el.value = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) {
    if (kid == null || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}

// replaceChildren would print null as "null" and an array as "[object ...]"; this skips and flattens them
function fill(el, ...kids) {
  el.replaceChildren(...kids.flat(Infinity).filter((k) => k != null && k !== false)
    .map((k) => (k instanceof Node ? k : document.createTextNode(String(k)))));
}

const $app = document.getElementById("app");

/* ---------- api ---------- */
async function call(method, url, body) {
  const r = await fetch(url, {
    method, headers: body !== undefined ? { "Content-Type": "application/json" } : {},
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) {
    let msg = r.statusText;
    try { msg = (await r.json()).detail || msg; } catch { /* not json */ }
    throw new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
  }
  return r.json();
}
const api = {
  get: (u) => call("GET", u),
  post: (u, b = {}) => call("POST", u, b),
  patch: (u, b) => call("PATCH", u, b),
  put: (u, b) => call("PUT", u, b),
};
async function act(fn, okMsg) {
  try { const r = await fn(); if (okMsg) toast(okMsg); return r; } catch (e) { toast(e.message, 6000); return null; }
}
const openPath = (path, select = false) => act(() => api.post("/api/open", { path, select }));

/* ---------- small ui helpers ---------- */
let toastTimer;
function toast(msg, ms = 3200) {
  document.querySelector(".toast")?.remove();
  const t = h("div", { class: "toast", role: "status" }, msg);
  document.body.append(t);
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.remove(), ms);
}

function modal({ title, body, confirm = "אישור", danger = false, cancel = "ביטול" }) {
  return new Promise((resolve) => {
    const close = (v) => { scrim.remove(); document.removeEventListener("keydown", onKey); resolve(v); };
    const onKey = (e) => { if (e.key === "Escape") close(false); };
    const ok = h("button", { class: `btn ${danger ? "danger solid" : "primary"}`, onclick: () => close(true) }, confirm);
    const scrim = h("div", { class: "scrim", onclick: (e) => { if (e.target === scrim) close(false); } },
      h("div", { class: "modal", role: "dialog", "aria-modal": "true", "aria-label": title },
        h("h2", {}, title), body,
        h("div", { class: "row", style: "justify-content:flex-end" },
          h("button", { class: "btn ghost", onclick: () => close(false) }, cancel), ok)));
    document.body.append(scrim);
    document.addEventListener("keydown", onKey);
    ok.focus();
  });
}

/* Redraw part of the page without losing what the user is typing there: every input with data-keep gets back
   its text, the focus and the cursor. */
function keeping(root, draw) {
  const was = {};
  let focus = null, sel = null;
  root.querySelectorAll("[data-keep]").forEach((el) => {
    was[el.dataset.keep] = el.value;
    if (el === document.activeElement) { focus = el.dataset.keep; try { sel = [el.selectionStart, el.selectionEnd]; } catch { /* no selection */ } }
  });
  draw();
  root.querySelectorAll("[data-keep]").forEach((el) => {
    const k = el.dataset.keep;
    if (k in was && !el.value) el.value = was[k];
    if (k !== focus) return;
    el.focus({ preventScroll: true });
    try { if (sel) el.setSelectionRange(...sel); } catch { /* no selection */ }
  });
}
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

const pad = (n) => String(n).padStart(2, "0");
function fmtTs(sec) {
  sec = Math.max(0, Math.floor(sec || 0));
  const hh = Math.floor(sec / 3600), mm = Math.floor((sec % 3600) / 60), ss = sec % 60;
  return hh ? `${hh}:${pad(mm)}:${pad(ss)}` : `${pad(mm)}:${pad(ss)}`;
}
function parseTs(s) {
  if (!s) return null;
  const p = String(s).split(":").map(Number);
  if (p.some(isNaN)) return null;
  return p.reduce((a, b) => a * 60 + b, 0);
}
function fmtDur(sec) {
  if (!sec) return "";
  const m = Math.round(sec / 60);
  return m < 60 ? `${m} דק'` : `${Math.floor(m / 60)}:${pad(m % 60)} שע'`;
}
function fmtSize(b) {
  if (b == null) return "";
  if (b < 1024 * 1024) return `${Math.max(1, Math.round(b / 1024))} KB`;
  if (b < 1024 ** 3) return `${(b / 1024 ** 2).toFixed(b < 10 * 1024 ** 2 ? 1 : 0)} MB`;
  return `${(b / 1024 ** 3).toFixed(1)} GB`;
}
const dt = (iso) => (iso ? new Date(iso) : null);
const fmtTime = (iso) => { const d = dt(iso); return d ? `${pad(d.getHours())}:${pad(d.getMinutes())}` : ""; };
const fmtDay = (iso) => { const d = dt(iso); return d ? `${pad(d.getDate())}.${pad(d.getMonth() + 1)}` : ""; };
const firstName = (s) => (s || "").split("<")[0].trim();
const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

const AUDIO_PILL = {
  ok: ["ok", "check", "שמע תקין"],
  low: ["warn", "alert", "שמע חלקי"],
  silent: ["bad", "alert", "בלי שמע"],
  no_stream: ["bad", "alert", "בלי שמע"],
};
function audioPill(status) {
  if (!status) return h("span", { class: "pill neutral" }, icon("loader", "spin"), "בודק שמע");
  const [cls, ic, label] = AUDIO_PILL[status] || ["neutral", "wave", status];
  return h("span", { class: `pill ${cls}` }, icon(ic), label);
}
const STATUS = {
  new: ["neutral", "חדשה"], recording: ["bad", "בהקלטה"], processing: ["accent", "בעיבוד"], ready: ["warn", "לסיום והערות"],
  wrapup: ["warn", "לסיום והערות"],
  drafting: ["accent", "Claude כותב"], review: ["warn", "לעריכה"], approved: ["ok", "אושרה"],
};
function statusPill(m) {
  if (m.error) return h("span", { class: "pill bad" }, icon("alert"), "שגיאה");
  if (m.progress && m.progress.pct != null) {
    return h("span", { class: "pill accent" }, icon("loader", "spin"), `${STAGE[m.progress.stage] || ""} ${Math.round(m.progress.pct * 100)}%`);
  }
  if (m.progress) return h("span", { class: "pill accent" }, icon("loader", "spin"), STAGE[m.progress.stage] || "עובד");
  if (m.held) return h("span", { class: "pill warn" }, "מחכה לאישור תמלול");
  const [cls, label] = STATUS[m.status] || ["neutral", m.status];
  return h("span", { class: `pill ${cls}` }, label);
}
const STAGE = { export: "Word ו-PDF", check: "בדיקת שמע", frames: "תמונות", transcribe: "תמלול", review: "בדיקת תמלול", topics: "נושאים", draft: "טיוטה", refine: "עדכון", approve: "אישור", email: "מייל" };

/* ---------- router and polling ---------- */
let poll = null;
let cleanup = null;
let routeNo = 0;  // which page is shown; a page that finishes loading after the user left it must not draw
let pollNo = 0;   // and a poll that was waiting for the server when the page changed must not go on
function setPoll(fn, ms) {
  clearTimeout(poll);
  const mine = ++pollNo;
  const wait = () => (typeof ms === "function" ? ms() : ms);
  const loop = async () => {
    try { await fn(); } catch (e) { console.warn(e); }
    if (mine === pollNo) poll = setTimeout(loop, wait());
  };
  poll = setTimeout(loop, wait());
}

function renderNav(active) {
  const nav = document.getElementById("nav");
  fill(nav, 
    ...[["#/", "file", "פגישות", "home"], ["#/check", "mic", "בדיקה לפני פגישה", "check"], ["#/storage", "drive", "אחסון", "storage"], ["#/lessons", "book", "לקחים והגדרות", "lessons"]]
      .map(([href, ic, label, key]) => h("a", { href, class: active === key ? "on" : "", "aria-current": active === key ? "page" : null },
        icon(ic), h("span", {}, label))));
}

async function route() {
  const mine = ++routeNo;
  clearTimeout(poll);
  pollNo += 1;
  if (cleanup) {  // what was typed on the page we leave is saved before the next page reads it
    const leave = cleanup;
    cleanup = null;
    await leave();
    if (mine !== routeNo) return;
  }
  const hash = location.hash || "#/";
  window.scrollTo(0, 0);
  renderRec();
  const here = () => mine === routeNo;
  try { await page(hash, here); } catch (e) {
    if (!here()) return;
    clearTimeout(poll);
    fill($app, h("div", { class: "page" }, h("div", { class: "banner err", role: "alert" }, icon("alert"),
      h("div", { style: "flex:1" }, h("b", {}, "הדף לא נטען"), h("p", {}, e instanceof TypeError ? `השרת לא עונה, או שיש תקלה בדף (${e.message}). אם הכלי כבוי, מפעילים את start.bat.` : e.message)),
      h("a", { class: "btn sm", href: "#/" }, "לרשימת הפגישות"),
      h("button", { class: "btn sm", onclick: () => route() }, icon("refresh"), "לנסות שוב"))));
    console.error(e);
  }
}

async function page(hash, here) {
  if (hash.startsWith("#/m/")) { renderNav("home"); return Meeting(decodeURIComponent(hash.slice(4)), here); }
  if (hash.startsWith("#/storage")) { renderNav("storage"); return Storage(here); }
  if (hash.startsWith("#/check")) { renderNav("check"); return Check(here); }
  if (hash.startsWith("#/lessons")) { renderNav("lessons"); return Lessons(here); }
  renderNav("home");
  const m = hash.match(/#rec=(.+)$/);
  return Home(m ? decodeURIComponent(m[1]) : null, here);
}
window.addEventListener("hashchange", route);

/* ---------- the live meeting widget (always in the top bar) ---------- */
const $rec = document.getElementById("rec");
let recState = { running: false };
function meter(label, db, ic) {
  const pct = Math.max(0, Math.min(100, ((db + 60) / 60) * 100));
  return h("div", { class: `meter ${db < -50 ? "quiet" : ""}`, title: `${Math.round(db)} dB` },
    h("span", { class: "row", style: "gap:4px" }, icon(ic), label),
    h("div", { class: "meter-bar" }, h("div", { class: "meter-fill", style: `width:${pct}%` })));
}
/* ----- what to capture: online or in-person meeting, and which monitors ----- */
let SCREENS = [];
const THUMB_T = Date.now();
async function loadScreens() { SCREENS = await api.get("/api/screens").catch(() => []); return SCREENS; }
function defaultCapture() {
  const last = window.__settings?.last_capture;
  const known = new Set(SCREENS.map((x) => x.id));
  if (last) return { mode: last.mode, screens: (last.screens || []).filter((id) => known.has(id)) };
  return { mode: "online", screens: SCREENS.filter((x) => x.primary).map((x) => x.id) };
}
let homeCapture = null;

/* ----- summary style: for a client (formal, or concise the way Or writes it), for the team, or as it went ----- */
const STYLES = [["formal", "פורמלי (ללקוח)"], ["brief", "תמציתי (על פי אור)"], ["technical", "טכני (לצוות)"], ["natural", "טבעי (מהלך השיחה)"]];
const STYLE_HINTS = {
  formal: "ללקוח: הפורמט של Surpass, עם סעיפי תוכן, מה סוכם, נושאים פתוחים וטבלת משימות.",
  brief: "ללקוח, קצר: כמו הסיכומים של אור לאגף תכנון ולאגף ביצוע. בערך עמוד: מטרת הפגישה, הנקודות שעלו במשפט אחד כל אחת וצעדים להמשך. בלי טבלת משימות.",
  technical: "לצוות: כל הפרטים הטכניים, החלטות, שאלות פתוחות ומשימות בשם. ישיר וקצר.",
  natural: "מה קרה בשיחה, חלק אחרי חלק, עם הדברים החשובים, ציטוטים ומה הלאה. בצבעי פסטל משלו, בגופנים של Surpass.",
};
const chosenStyle = (d) => d.details.summary_style
  || (d.details.meeting_type === "internal" ? "technical" : window.__settings?.default_client_style || "formal");
// a summary keeps the style it was written in; before there is one, the style chosen for the meeting
const styleOf = (M) => M.summary?.style || chosenStyle(M.data);
function stylePicker(M, onPick) {
  const box = h("div", { class: "seg-toggle wrap", role: "radiogroup", "aria-label": "סגנון הסיכום" });
  fill(box, ...STYLES.map(([v, label]) => h("button", {
    class: styleOf(M) === v ? "on" : "", role: "radio", "aria-checked": String(styleOf(M) === v), title: STYLE_HINTS[v],
    onclick: () => { if (styleOf(M) !== v) onPick(v); },
  }, label)));
  return box;
}

/* ----- which microphone to record from (also switchable mid-recording) ----- */
function micPicker() {
  const sel = h("select", { class: "input", "aria-label": "מיקרופון להקלטה", style: "flex:1;min-width:0" });
  const note = h("span", { class: "muted small" });
  let list = [], chosen = null;
  const label = (m) => {
    const lvl = m.db == null ? "" : m.db < -80 ? " · לא קולט כלום" : m.db < -55 ? " · שקט" : " · קולט";
    return m.name + lvl;
  };
  const draw = () => {
    const def = list.find((m) => m.default);
    fill(sel,
      h("option", { value: "" }, `ברירת המחדל של Windows${def ? ` (${label(def)})` : ""}`),
      ...list.map((m) => h("option", { value: m.id, selected: m.id === chosen }, label(m))),
      chosen && !list.some((m) => m.id === chosen)
        ? h("option", { value: chosen, disabled: true }, "המיקרופון שנבחר לא מחובר, אז יוקלט מברירת המחדל") : null);
    sel.value = chosen || "";
  };
  const load = async (measure) => {
    note.textContent = measure ? "בודק כל מיקרופון..." : "";
    try {
      const r = await api.get(`/api/mics${measure ? "?measure=1" : ""}`);
      list = r.mics; chosen = r.chosen; draw();
      note.textContent = measure ? "דבר עכשיו ולחץ שוב כדי לראות מי קולט אותך." : "";
    } catch (e) { note.textContent = `לא הצלחתי לקרוא את המיקרופונים: ${e.message}`; }
  };
  sel.addEventListener("change", async () => {
    const r = await act(() => api.put("/api/recorder/mic", { mic_id: sel.value || null }),
      recState.running ? "המיקרופון הוחלף, ההקלטה ממשיכה" : "המיקרופון נשמר");
    if (r) chosen = r.chosen;
  });
  load(true);
  return h("div", { class: "field mic-pick" }, h("span", {}, "מיקרופון"),
    h("div", { class: "row", style: "flex-wrap:nowrap" }, sel,
      h("button", { class: "btn sm ghost", type: "button", title: "מודד כמה כל מיקרופון קולט עכשיו", onclick: () => load(true) }, icon("refresh"), "בדוק")),
    note);
}

function capturePicker(cap, onChange, { thumbs = true } = {}) {
  const box = h("div", { class: "capture" });
  const draw = () => {
    const modes = h("div", { class: "seg-toggle", role: "radiogroup", "aria-label": "סוג הפגישה" },
      ...[["online", "פגישה ברשת"], ["in_person", "פגישה פיזית"]].map(([v, label]) => h("button", {
        class: cap.mode === v ? "on" : "", role: "radio", "aria-checked": String(cap.mode === v),
        onclick: () => {
          if (cap.mode === v) return;
          cap.mode = v;
          // online: the primary monitor unless something is chosen; in person: no screenshots unless chosen
          cap.screens = v === "online" ? (cap.screens.length ? cap.screens : SCREENS.filter((x) => x.primary).map((x) => x.id)) : [];
          draw(); onChange(cap);
        },
      }, icon(v === "online" ? "video" : "users"), label)));
    const screens = SCREENS.map((sc) => {
      const on = cap.screens.includes(sc.id);
      return h("button", {
        class: `screen ${on ? "on" : ""} ${thumbs ? "" : "chip-like"}`, "aria-pressed": on,
        title: `${sc.width}x${sc.height}`,
        onclick: () => { cap.screens = on ? cap.screens.filter((x) => x !== sc.id) : [...cap.screens, sc.id]; draw(); onChange(cap); },
      }, thumbs ? h("img", { src: `/api/screens/thumb?id=${encodeURIComponent(sc.id)}&t=${THUMB_T}`, alt: `תצוגה של ${sc.name}` }) : null,
      h("span", { class: "row small", style: "gap:4px" }, h("input", { type: "checkbox", checked: on, tabindex: -1, "aria-hidden": "true" }), sc.name));
    });
    const n = cap.screens.length;
    const hint = n ? `צילום מסך כל 15 שניות של ${n === 1 ? "המסך המסומן" : `${n} המסכים המסומנים`}.`
      : cap.mode === "in_person" ? "רק שמע, בלי צילומי מסך. אם תציג משהו על המסך, אפשר לסמן אותו גם באמצע הפגישה."
        : "בלי צילומי מסך. כדאי לסמן את המסך שבו רואים את Teams, כדי ש-Claude יזהה מי מדבר.";
    fill(box, h("div", { class: "row" }, modes),
      SCREENS.length ? h("div", { class: "screens" }, ...screens) : null,
      h("div", { class: "muted small" }, hint));
  };
  draw();
  return box;
}

/* Claude Code's own sign-in expires now and then; catch it before the meeting, not when the summary fails */
function claudeLoginBanner() {
  const box = h("div", { class: "hidden" });
  const check = async (fresh) => {
    let r;
    try { r = await api.get(`/api/claude/status${fresh ? "?fresh=1" : ""}`); } catch { return; }
    if (r.logged_in !== false) {
      box.className = "hidden"; fill(box);
      if (fresh) toast("Claude Code מחובר");
      return;
    }
    box.className = "banner bad";
    box.setAttribute("role", "alert");
    fill(box, icon("alert"), h("div", { style: "flex:1" },
      h("b", {}, "Claude Code לא מחובר"),
      h("p", {}, "ההקלטה והתמלול עובדים, אבל בלי חיבור Claude לא יכתוב סיכום. כדי לחבר: פותחים PowerShell, מריצים ", h("code", { dir: "ltr" }, "claude"), ", כותבים בתוכו ", h("code", { dir: "ltr" }, "/login"), " ומתחברים בדפדפן.")),
      h("button", { class: "btn sm", onclick: () => check(true) }, icon("refresh"), "בדוק שוב"));
  };
  check(false);
  const t = setInterval(() => { if (!box.isConnected) clearInterval(t); else check(false); }, 60000);
  return box;
}

/* before recording: make sure the microphone that will be used hears the room. A new webcam or dock can
   become Windows' default microphone without anyone noticing, and then only the other side is recorded. */
async function checkMicBeforeStart(btn) {
  const was = btn?.textContent;
  if (btn) btn.textContent = "בודק את המיקרופון...";
  let r;
  try { r = await api.get("/api/mics?measure=1"); } catch { return true; }  // can't measure: don't block the meeting
  finally { if (btn) btn.textContent = was; }
  const mics = r.mics || [];
  const used = mics.find((m) => m.id === r.chosen) || mics.find((m) => m.default);
  const alive = (m) => m.db != null && m.db > -80;
  if (!used || alive(used)) return true;
  const live = mics.filter(alive).sort((a, b) => b.db - a.db);
  if (!live.length) {
    return modal({
      title: "אף מיקרופון לא קולט",
      body: h("p", {}, `"${used.name}" ושאר המיקרופונים שקטים לגמרי. אולי המיקרופון מושתק בכפתור באוזניות או במחשב. אפשר להתחיל בכל זאת: אם מיקרופון יתחיל לקלוט באמצע, ההקלטה תעבור אליו לבד.`),
      confirm: "התחל בכל זאת",
    });
  }
  let pick = live[0].id;
  const list = h("div", { class: "stack", style: "gap:6px" }, ...live.map((m) => h("label", { class: "row", style: "gap:8px;cursor:pointer" },
    h("input", { type: "radio", name: "mic-pick", value: m.id, checked: m.id === pick, onchange: () => { pick = m.id; } }),
    h("span", {}, m.name, h("span", { class: "muted small" }, m.db > -55 ? " · קולט" : " · שקט")))));
  const ok = await modal({
    title: "המיקרופון לא קולט כלום",
    body: h("div", { class: "stack", style: "gap:10px" },
      h("p", {}, `ההקלטה הייתה יוצאת מ-"${used.name}", והוא שקט לגמרי, כך שהקול שלך לא היה נקלט. המיקרופונים האלה כן קולטים:`),
      list, h("p", { class: "muted small" }, "הבחירה נשמרת לפגישות הבאות. אפשר להחליף גם באמצע ההקלטה.")),
    confirm: "הקלט מהמיקרופון הזה",
  });
  if (!ok) return false;
  return !!(await act(() => api.put("/api/recorder/mic", { mic_id: pick })));
}

async function startMeeting(mid = null, btn = null, capture = null) {
  if (btn) btn.disabled = true;
  if (!(await checkMicBeforeStart(btn))) { if (btn) btn.disabled = false; return; }
  const body = { ...(mid ? { mid } : {}), ...(capture ? { capture } : {}) };
  const m = await act(() => api.post("/api/live/start", body));
  if (btn) btn.disabled = false;
  if (!m) return;
  recLoop();
  if (location.hash !== `#/m/${m.id}`) location.hash = `#/m/${m.id}`; else route();
}
async function finishMeeting(mid) {
  const r = await act(() => api.post("/api/live/stop", { mid }));
  if (!r) return;
  recState = { running: false };
  renderRec();
  if (location.hash !== `#/m/${mid}`) location.hash = `#/m/${mid}`; else route();
}
function renderRec() {
  const s = recState;
  if (!s.running) {
    fill($rec, location.hash.startsWith("#/m/") || location.hash === "" || location.hash === "#/" ? null : h("button", {
      class: "btn primary sm", onclick: (e) => startMeeting(null, e.currentTarget),
    }, h("span", { class: "rec-ico" }), "התחל פגישה"));
    return;
  }
  fill($rec, h("div", { class: "rec-live" },
    h("span", { class: "rec-dot", "aria-hidden": "true" }),
    h("a", { href: `#/m/${s.meeting_id}`, class: "num ltr", style: "font-weight:700;color:inherit;text-decoration:none", title: "לפגישה" }, fmtTs(s.elapsed)),
    meter("מיקרופון", s.mic_db, "mic"),
    s.expect_call === false ? null : meter("שיחה", s.sys_db, "speaker"),
    s.sys_warning ? h("span", { class: "rec-warn" }, icon("alert"), `לא נשמעת השיחה ${Math.floor(s.sys_quiet_sec / 60)} דק'`) : null,
    h("button", { class: "btn sm", onclick: () => finishMeeting(s.meeting_id) },
      h("span", { style: "width:10px;height:10px;background:currentColor;border-radius:2px" }), "סיימתי")));
}
let recTimer;
async function recLoop() {
  clearTimeout(recTimer);
  try { recState = await api.get("/api/recorder"); } catch { /* server restarting */ }
  renderRec();
  window.__onRec?.();
  recTimer = setTimeout(recLoop, recState.running ? 500 : 5000);
}

/* ================= CHECK BEFORE A MEETING ================= */
async function Check(here) {
  await loadScreens();
  if (!here()) return;
  if (!homeCapture) homeCapture = defaultCapture();
  const seen = { mic: -120, sys: -120 };   // the loudest level heard since the page opened
  const res = { tone: null, mictest: null, system: null };
  const top = h("div");
  const micMeter = h("div"), micHint = h("p", { class: "small muted", style: "margin:0" });
  const sysMeter = h("div"), sysHint = h("p", { class: "small muted", style: "margin:0" });
  const micResult = h("div", { class: "stack", style: "gap:8px" });
  const toneResult = h("div");
  const sysList = h("div", { class: "check-list" });
  const recBanner = h("div");

  const bigMeter = (db, peak) => {
    const pct = (x) => Math.max(0, Math.min(100, ((x + 70) / 70) * 100));
    return h("div", { class: `meter big ${db < -50 ? "quiet" : ""}`, title: `${Math.round(db)} dB` },
      h("div", { class: "meter-bar" }, h("div", { class: "meter-fill", style: `width:${pct(db)}%` }),
        h("div", { class: "meter-peak", style: `inset-inline-start:${pct(peak)}%` })));
  };
  const state = (ok, okText, badText, unknown = "לא נבדק") =>
    ok == null ? ["neutral", unknown] : ok ? ["ok", okText] : ["bad", badText];

  const drawTop = () => {
    const sy = res.system;
    const items = [
      ["מיקרופון", ...state(seen.mic > -120 ? seen.mic > -80 : null, "קולט", "לא קולט", "בודק...")],
      ["שמע השיחה", ...state(seen.sys > -50 ? true : res.tone ? res.tone.ok : null, "נקלט", "לא נקלט")],
      ["Claude", ...state(sy ? sy.claude : null, "מחובר", "לא מחובר", "בודק...")],
      ["תמלול", ...state(sy ? sy.model : null, "מוכן", "חסר מודל", "בודק...")],
      ["Word", ...state(sy ? sy.word : null, "מוכן", "חסר", "בודק...")],
      ["דיסק", ...state(sy ? sy.disk_ok : null, sy ? `${sy.disk_gb}GB פנויים` : "", sy ? `רק ${sy.disk_gb}GB` : "", "בודק...")],
    ];
    const bad = items.filter((x) => x[1] === "bad");
    const pending = items.filter((x) => x[1] === "neutral");
    fill(top, h("div", { class: `banner ${bad.length ? "bad" : pending.length ? "info" : "ok"}` },
      icon(bad.length ? "alert" : "check"), h("div", { style: "flex:1" },
        h("b", {}, bad.length ? `צריך לתקן: ${bad.map((x) => x[0]).join(", ")}` : pending.length ? "כמעט מוכן: נשאר לבדוק את מה שמסומן \"לא נבדק\"" : "הכול מוכן לפגישה"),
        h("div", { class: "row", style: "gap:6px;margin-top:8px;flex-wrap:wrap" },
          ...items.map(([name, cls, text]) => h("span", { class: `pill ${cls}` }, `${name}: ${text}`))))));
  };

  const levels = async () => {
    const l = await api.get("/api/check/levels");
    if (l.recording) {
      fill(recBanner, h("div", { class: "banner warn" }, icon("alert"), h("div", {}, h("b", {}, "יש הקלטה פעילה"),
        h("p", {}, "הבדיקה עובדת רק כשלא מקליטים. את המיקרופון אפשר להחליף גם בכרטיס ההקלטה בפגישה."))));
      return;
    }
    fill(recBanner);
    seen.mic = Math.max(seen.mic, l.mic.peak);
    seen.sys = Math.max(seen.sys, l.system.peak);
    fill(micMeter, bigMeter(l.mic.db, l.mic.peak));
    const dead = l.mic.peak <= -80;
    micHint.textContent = l.mic.error ? `שגיאה במיקרופון: ${l.mic.error}`
      : dead ? `"${l.mic.name || "המיקרופון"}" לא קולט כלום. בחר מיקרופון אחר למעלה, או בדוק שהוא לא מושתק.`
        : l.mic.peak <= -55 ? `"${l.mic.name}" קולט, אבל חלש. דבר בקול רגיל ותראה שהמד זז.`
          : `"${l.mic.name}" קולט. כשאתה מדבר המד צריך לזוז.`;
    micHint.className = `small ${dead || l.mic.error ? "bad-text" : "muted"}`;
    fill(sysMeter, bigMeter(l.system.db, l.system.peak));
    sysHint.textContent = l.system.peak > -50 ? `שמע נקלט עכשיו מ-"${l.system.name}".`
      : "שקט כרגע. השמע צליל בדיקה, או נגן משהו במחשב, והמד צריך לזוז.";
    drawTop();
  };

  const micTest = async (btn) => {
    btn.disabled = true;
    let left = 5;
    const say = h("p", { class: "small", style: "margin:0" }, `מקליט ${left} שניות. דבר עכשיו, למשל: "בדיקה, אחת שתיים שלוש".`);
    fill(micResult, say);
    const timer = setInterval(() => {
      left -= 1;
      say.textContent = left > 0 ? `מקליט ${left} שניות. דבר עכשיו...` : "מתמלל את מה שהוקלט (בפעם הראשונה זה לוקח כחצי דקה)...";
      if (left <= 0) clearInterval(timer);
    }, 1000);
    const r = await act(() => api.post("/api/check/mic-test"));
    clearInterval(timer);
    btn.disabled = false;
    if (!r) { fill(micResult); return; }
    res.mictest = r;
    fill(micResult,
      r.dead ? h("div", { class: "banner bad" }, icon("alert"), h("div", {}, h("b", {}, "לא נקלט כלום"),
        h("p", {}, `"${r.device}" שקט לגמרי. בחר מיקרופון אחר למעלה ונסה שוב.`)))
        : h("div", { class: `banner ${r.text ? "ok" : "warn"}` }, icon(r.text ? "check" : "alert"), h("div", { style: "flex:1" },
          h("b", {}, r.text ? "זה מה שהתמלול שמע:" : "נקלט שמע, אבל לא זוהה דיבור"),
          h("p", {}, r.text ? `"${r.text}"` : "דבר קרוב יותר למיקרופון ובקול רגיל, ונסה שוב."),
          r.quiet ? h("p", { class: "muted small" }, "העוצמה חלשה. אם המיקרופון רחוק, כדאי לקרב אותו.") : null)),
      r.dead ? null : h("div", { class: "row", style: "gap:8px" }, h("span", { class: "muted small" }, "ההקלטה עצמה:"),
        h("audio", { controls: true, src: `/api/check/mic-test.wav?t=${Date.now()}`, style: "height:32px" })));
    drawTop();
  };

  const tone = async (btn) => {
    btn.disabled = true;
    fill(toneResult, h("p", { class: "muted small", style: "margin:0" }, "משמיע צליל קצר..."));
    const r = await act(() => api.post("/api/check/tone"));
    btn.disabled = false;
    if (!r) { fill(toneResult); return; }
    res.tone = r;
    fill(toneResult, h("div", { class: `banner ${r.ok ? "ok" : "bad"}` }, icon(r.ok ? "check" : "alert"), h("div", {},
      h("b", {}, r.ok ? "הצליל נקלט" : "הצליל לא נקלט"),
      h("p", {}, r.ok ? `מה שמתנגן ב-"${r.speaker}" נקלט, כך שהצד השני של השיחה יוקלט.`
        : `הצליל הושמע ב-"${r.speaker}" אבל לא נקלט. בדוק שהרמקול לא מושתק ושזה ההתקן שדרכו אתה שומע את Teams.`))));
    drawTop();
  };

  const loadSystem = async (btn) => {
    if (btn) btn.disabled = true;
    fill(sysList, h("p", { class: "muted small", style: "margin:0" }, "בודק..."));
    res.system = await api.get("/api/check/system").catch(() => null);
    if (btn) btn.disabled = false;
    const sy = res.system || {};
    const row = (ok, title, okText, badText) => h("div", { class: "check-row" },
      h("span", { class: `pill ${ok ? "ok" : "bad"}` }, icon(ok ? "check" : "alert"), ok ? "תקין" : "לא תקין"),
      h("div", {}, h("b", {}, title), h("p", { class: "muted small", style: "margin:2px 0 0" }, ...[].concat(ok ? okText : badText))));
    fill(sysList,
      row(sy.claude, "Claude Code מחובר", "Claude יוכל לבדוק את התמלול ולכתוב את הסיכום.",
        ["לא מחובר, ולכן לא ייכתב סיכום (ההקלטה והתמלול כן עובדים). לחיבור: ב-PowerShell מריצים ", h("code", { dir: "ltr" }, "claude"),
          ", בתוכו ", h("code", { dir: "ltr" }, "/login"), ", ואז \"בדוק שוב\"."]),
      row(sy.model, "מודל התמלול", "המודל העברי שמור במחשב, התמלול יעבוד גם בלי אינטרנט.", "המודל לא הורד עדיין. הוא יורד בתמלול הראשון (1.5GB), אז כדאי שיהיה אינטרנט."),
      row(sy.word, "בניית קובץ ה-Word", "הסקיל של הסיכום ו-Node מותקנים.", "חסר הסקיל meeting-summary, Node או הספרייה docx. ההוראות ב-README, \"התקנה מחדש\"."),
      row(sy.disk_ok, "מקום בדיסק", `${sy.disk_gb}GB פנויים.`, `רק ${sy.disk_gb}GB פנויים. שעת הקלטה עם צילומי מסך תופסת כמה מאות MB.`));
    drawTop();
  };

  const micBtn = h("button", { class: "btn", onclick: (e) => micTest(e.currentTarget) }, icon("mic"), "הקלט 5 שניות ובדוק");
  const toneBtn = h("button", { class: "btn", onclick: (e) => tone(e.currentTarget) }, icon("speaker"), "השמע צליל בדיקה");
  fill($app, h("div", { class: "stack check-page" },
    h("div", { class: "page-head" }, h("div", {},
      h("h1", {}, "בדיקה לפני פגישה"),
      h("p", { class: "lead", style: "margin:8px 0 0" }, "דקה לפני שהפגישה מתחילה: שהמיקרופון קולט אותך, שהשיחה עצמה נקלטת, ושכל מה שצריך לסיכום מוכן. שום דבר מהבדיקה לא נשמר."))),
    top, recBanner,
    h("div", { class: "card" },
      h("div", { class: "card-head" }, icon("mic"), h("h2", {}, "המיקרופון שלך")),
      h("div", { class: "card-body stack", style: "gap:12px" },
        micPicker(), micMeter, micHint,
        h("div", { class: "row" }, micBtn, h("span", { class: "muted small" }, "מקליט ומריץ את אותו תמלול כמו בפגישה, כדי לראות שהמילים יוצאות נכון.")),
        micResult)),
    h("div", { class: "card" },
      h("div", { class: "card-head" }, icon("speaker"), h("h2", {}, "שמע השיחה (הצד השני)")),
      h("div", { class: "card-body stack", style: "gap:12px" },
        h("p", { class: "muted small", style: "margin:0" }, "הכלי מאזין לכל התקני השמע של המחשב: רמקולים, אוזניות ו-Bluetooth."),
        sysMeter, sysHint,
        h("div", { class: "row" }, toneBtn), toneResult,
        h("p", { class: "muted small", style: "margin:0" }, "בדיקה מלאה עם Teams: בהגדרות של Teams, \"התקנים\", לוחצים \"בצע שיחת ניסיון\". בזמן השיחה המד צריך לזוז."))),
    h("div", { class: "card" },
      h("div", { class: "card-head" }, icon("image"), h("h2", {}, "צילום מסך")),
      h("div", { class: "card-body" }, capturePicker(homeCapture, () => {}))),
    h("div", { class: "card" },
      h("div", { class: "card-head" }, icon("sparkles"), h("h2", {}, "Claude, תמלול ו-Word"), h("span", { class: "spacer" }),
        h("button", { class: "btn sm ghost", onclick: (e) => loadSystem(e.currentTarget) }, icon("refresh"), "בדוק שוב")),
      h("div", { class: "card-body" }, sysList)),
    h("div", { class: "row", style: "justify-content:center;padding:8px 0 24px" },
      h("button", { class: "btn primary hero-btn", onclick: (e) => startMeeting(null, e.currentTarget, homeCapture) },
        h("span", { class: "rec-ico" }), "התחל פגישה"))));
  drawTop();
  loadSystem();
  await levels().catch(() => {});
  if (here()) setPoll(levels, 250);
}

/* ================= HOME ================= */
async function Home(highlight, here) {
  let last = "";
  await loadScreens();
  if (!here()) return;
  if (!homeCapture) homeCapture = defaultCapture();
  const draw = async () => {
    const s = await api.get("/api/state");
    if (!here()) return;
    window.__clients = s.clients;
    window.__settings = s.settings;
    const key = JSON.stringify([s.recordings, s.backups, s.meetings, s.recorder.running]);
    if (key === last) return;
    last = key;
    fill($app, homeView(s, highlight));
    if (highlight) {
      const el = document.querySelector(`[data-rec="${CSS.escape(highlight)}"]`);
      if (el) { el.scrollIntoView({ block: "center" }); el.classList.add("flash"); }
      highlight = null;
    }
  };
  await draw();
  if (here()) setPoll(draw, 3000);
}

function homeView(s, highlight) {
  const recs = s.recordings;
  const live = s.recorder.running;
  const hero = h("div", { class: "card hero" },
    h("div", { class: "hero-text" },
      h("p", { class: "hello" }, live ? "יש פגישה בהקלטה" : "מתחילים פגישה?"),
      h("p", { class: "lead", style: "margin:0" }, live
        ? "ההקלטה רצה. אפשר לחזור לפגישה כדי לכתוב הערות ולסיים."
        : (window.__settings?.live_transcribe ? "לחיצה אחת מקליטה את השמע ומתמללת תוך כדי." : "לחיצה אחת מקליטה את השמע. התמלול מתחיל רק אחרי הפגישה, כשתאשר אותו, כדי שהמחשב לא יהיה עמוס בזמן הפגישה.")
          + " בפגישה ברשת נשמר גם צילום מסך של המסך שבחרת. בסוף לוחצים \"סיימתי\" ומשלימים הערות. רק אז Claude כותב את הסיכום."),
      live ? null : h("a", { href: "#/check", class: "btn sm ghost", style: "margin-top:12px;width:fit-content" }, icon("mic"), "בדיקת מיקרופון, שמע ו-Claude לפני פגישה")),
    live ? h("a", { class: "btn primary hero-btn", href: `#/m/${s.recorder.meeting_id}` }, icon("back"), "חזרה לפגישה")
      : h("button", { class: "btn primary hero-btn", onclick: (e) => startMeeting(null, e.currentTarget, homeCapture) },
        h("span", { class: "rec-ico" }), "התחל פגישה"),
    live ? null : h("div", { class: "hero-capture" }, capturePicker(homeCapture, () => {}), micPicker()));
  return h("div", { class: "home" },
    h("section", { class: "stack" },
      claudeLoginBanner(),
      hero,
      h("div", { class: "card" },
        h("div", { class: "card-head" }, icon("file"), h("h2", {}, "פגישות"), h("span", { class: "spacer" }),
          h("button", { class: "btn sm", title: s.paths.summaries, onclick: () => openPath(s.paths.summaries) }, icon("folder"), "תיקיית הסיכומים"),
          h("button", {
            class: "btn sm", title: "פגישה שלא הוקלטה: מסכמים רק מההערות",
            onclick: async () => { const m = await act(() => api.post("/api/meetings", { notes_only: true })); if (m) location.hash = `#/m/${m.id}`; },
          }, icon("plus"), "בלי הקלטה")),
        s.meetings.length ? h("div", { class: "list" }, s.meetings.map(meetingRow))
          : h("div", { class: "empty" }, "עוד אין פגישות. לוחצים \"התחל פגישה\" כשהפגישה מתחילה."))),
    h("aside", { class: "stack" },
      h("div", { class: "card" },
        h("div", { class: "card-head" }, icon("video"), h("h2", {}, "הקלטות קיימות"), h("span", { class: "spacer" }),
          h("button", { class: "btn ghost sm", onclick: () => openPath(s.paths.recordings) }, icon("folder"), "פתח תיקייה")),
        h("p", { class: "muted small", style: "margin:0;padding:8px 24px 0" }, "הקלטות מכלי החיתוך נבדקות אוטומטית. אפשר לסכם אחת מהן, או לצרף אותה לפגישה קיימת מתוך דף הפגישה."),
        recs.length || s.backups.length ? h("div", { class: "list" },
          recs.map((r) => recItem(r, s.meetings)), s.backups.map((b) => backupItem(b)))
          : h("div", { class: "empty" }, "אין הקלטות."))));
}

function whenBox(iso) {
  return h("div", { class: "when", "aria-hidden": "true" }, h("b", { class: "num" }, fmtTime(iso)), h("span", { class: "num" }, fmtDay(iso)));
}

function recItem(r, meetings) {
  const st = r.check?.status;
  const linked = r.meeting && meetings.find((m) => m.id === r.meeting);
  const cls = st === "silent" || st === "no_stream" ? "bad" : st === "low" ? "warn" : "";
  return h("div", { class: `item ${cls}`, "data-rec": r.name },
    whenBox(r.start || r.end),
    h("div", {},
      h("div", { class: "item-title" }, linked?.subject || `הקלטה מ-${fmtDay(r.end)} בשעה ${fmtTime(r.start || r.end)}`),
      h("div", { class: "item-sub" }, audioPill(st), r.duration ? h("span", {}, fmtDur(r.duration)) : null, h("span", { class: "num" }, fmtSize(r.size))),
      cls ? h("div", { class: "item-msg" }, r.check.message) : null),
    h("div", { class: "row" },
      !r.check ? h("button", { class: "btn ghost sm", onclick: () => act(() => api.post("/api/check", { path: r.path }), "נבדק") }, "בדוק עכשיו") : null,
      linked ? h("a", { class: "btn", href: `#/m/${linked.id}` }, "פתח פגישה")
        : h("button", {
          class: "btn primary",
          onclick: async (e) => {
            e.currentTarget.disabled = true;
            const m = await act(() => api.post("/api/meetings", { paths: [r.path] }));
            if (m) location.hash = `#/m/${m.id}`; else e.currentTarget.disabled = false;
          },
        }, icon("sparkles"), cls === "bad" ? "סכם מההערות" : "סכם")));
}

function backupItem(b) {
  return h("div", { class: "item" },
    whenBox(b.start),
    h("div", {}, h("div", { class: "item-title" }, `הקלטת שמע מ-${fmtDay(b.start)} בשעה ${fmtTime(b.start)}`),
      h("div", { class: "item-sub" }, h("span", {}, fmtDur(b.duration)), h("span", { class: "num" }, fmtSize(b.size)))),
    h("div", { class: "row" }, b.meeting ? h("a", { class: "btn", href: `#/m/${b.meeting}` }, "פתח פגישה")
      : h("button", {
        class: "btn", onclick: async () => { const m = await act(() => api.post("/api/meetings", { paths: [b.path] })); if (m) location.hash = `#/m/${m.id}`; },
      }, icon("sparkles"), "סכם מהשמע")));
}

function meetingRow(m) {
  return h("a", { class: "item", href: `#/m/${m.id}`, style: "text-decoration:none;color:inherit;grid-template-columns:1fr auto" },
    h("div", {},
      h("div", { class: "item-title" }, m.subject || `פגישה ${m.date || ""}`),
      h("div", { class: "item-sub" }, m.client ? h("span", {}, m.client) : null, h("span", { class: "num" }, m.date || ""))),
    h("div", { class: "row", style: "justify-content:flex-end;gap:6px" },
      m.record ? h("span", { class: "pill accent", title: m.record }, icon("loader", "spin"), "תיעוד מלא") : null,
      m.media_left ? h("span", { class: "pill neutral", title: "ההקלטות והתמונות של הפגישה עוד שמורות. אפשר למחוק אותן בדף הפגישה, לא חובה." }, "יש קבצים למחיקה") : null,
      statusPill(m)));
}

/* ================= MEETING ================= */
async function Meeting(id, here) {
  const M = {
    id, data: null, summary: null, serverSummary: "", tab: "transcript", search: "", saveTimer: null, el: {},
    edits: { details: {} },  // what the user changed and the server has not confirmed yet
    seq: 0,                  // goes up with every save: an answer the server gave before it is out of date
    url: `/api/meetings/${encodeURIComponent(id)}`,
  };
  let data;
  try { data = await api.get(M.url); } catch (e) {
    if (here()) fill($app, h("div", { class: "empty" }, e.message, " ", h("a", { href: "#/" }, "חזרה")));
    return;
  }
  if (!here()) return;
  M.here = here;
  buildMeeting(M, data);
  setPoll(() => (document.hidden ? null : refresh(M)),
    () => (M.data?.progress || M.data?.record_progress || ["processing", "recording"].includes(M.data?.status) ? 2000 : 4000));
  const onKey = (e) => { if (e.key === "s" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); flushSaves(M); } };
  const onShow = () => { if (!document.hidden) refresh(M).catch(() => {}); };
  const onLeave = () => leaveSaves(M);
  document.addEventListener("keydown", onKey);
  document.addEventListener("visibilitychange", onShow);
  window.addEventListener("pagehide", onLeave);
  cleanup = async () => {
    document.removeEventListener("keydown", onKey);
    document.removeEventListener("visibilitychange", onShow);
    window.removeEventListener("pagehide", onLeave);
    window.__onRec = null;
    await flushSaves(M);
  };
}

/* ----- saving. The page is redrawn from the server every few seconds, so a change the user made is kept aside
   until the server has it: a poll never undoes a tick or a word. ----- */
function withEdits(M, d) {
  Object.assign(d.details, M.edits.details);
  for (const k of ["notes", "hotwords", "topics"]) if (k in M.edits) d[k] = M.edits[k];
  return d;
}
function edit(M, change) {
  if (change.details) Object.assign(M.edits.details, change.details);
  for (const k of ["notes", "hotwords", "topics"]) if (k in change) M.edits[k] = change[k];
  withEdits(M, M.data);
  clearTimeout(M.editTimer);
  M.editTimer = setTimeout(() => saveEdits(M), 400);
}
const editDetails = (M, details) => edit(M, { details });
const hasEdits = (M) => Object.keys(M.edits.details).length || ["notes", "hotwords", "topics"].some((k) => k in M.edits);

async function saveEdits(M) {
  clearTimeout(M.editTimer);
  if (M.saving) { await M.saving; }
  if (!hasEdits(M)) return true;
  const sent = JSON.parse(JSON.stringify(M.edits));
  if (!Object.keys(sent.details).length) delete sent.details;
  M.saving = (async () => {
    try {
      await api.patch(M.url, sent);
      M.seq += 1;
      // what changed again while this was on its way stays for the next save
      for (const [k, v] of Object.entries(sent.details || {})) if (same(M.edits.details[k], v)) delete M.edits.details[k];
      for (const k of ["notes", "hotwords", "topics"]) if (k in sent && same(M.edits[k], sent[k])) delete M.edits[k];
      M.saveFailed = false;
      return true;
    } catch (e) {
      if (!M.saveFailed) toast(`השמירה נכשלה, מנסה שוב: ${e.message}`, 6000);
      M.saveFailed = true;
      if (M.here?.()) M.editTimer = setTimeout(() => saveEdits(M), 3000);
      return false;
    }
  })();
  const ok = await M.saving;
  M.saving = null;
  if (ok && hasEdits(M)) { clearTimeout(M.editTimer); M.editTimer = setTimeout(() => saveEdits(M), 400); }
  return ok;
}

async function flushSaves(M) {
  if (M.saveTimer || M.savingSummary) await saveSummaryNow(M);
  await saveEdits(M);
}

// the tab is closing: a request that outlives the page
function leaveSaves(M) {
  const body = { ...JSON.parse(JSON.stringify(M.edits)) };
  if (!Object.keys(body.details).length) delete body.details;
  if (M.saveTimer && M.summary) body.summary = M.summary;
  if (!Object.keys(body).length) return;
  fetch(M.url, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), keepalive: true }).catch(() => {});
}

async function refresh(M) {
  const seq = M.seq;
  const d = await api.get(M.url);
  if (seq !== M.seq || !M.here()) return;  // something was saved meanwhile: this answer may not have it
  updateMeeting(M, d);
}
// after an action: the page as it is now
async function reload(M) {
  M.seq += 1;
  try { await refresh(M); } catch (e) { console.warn(e); }
}
// run an action that Claude or Word takes time for: show it at once, then follow the server
async function start(M, url, body, stage, message) {
  const r = await act(() => api.post(`${M.url}/${url}`, body || {}));
  if (r) {
    M.seq += 1;
    const d = { ...M.data, error: null };
    if (stage && r.started !== false) d.progress = { stage, pct: null, message };
    updateMeeting(M, d);
    reload(M);
  }
  return r;
}

function buildMeeting(M, d) {
  const E = M.el;
  E.title = h("h1", {});
  E.clientPill = h("span", { class: "pill neutral" });
  E.steps = h("ol", { class: "steps", "aria-label": "שלבי הפגישה" });
  E.banners = h("div", { class: "stack", style: "gap:8px" });
  E.stage = h("div", {});  // the live card while recording, the wrap-up card after it
  E.details = h("div", { class: "card" });
  E.notes = h("div", { class: "card" });
  E.summary = h("div", { class: "card" });
  E.chat = h("div", { class: "card chat-card hidden" });  // corrections with Claude, right under the summary
  E.finish = h("div", { class: "card" });
  E.cleanup = h("div", { class: "card hidden" });  // deleting the recordings: a step of its own, after the approval
  E.media = h("div", { class: "card", style: "overflow:hidden" });
  E.panel = h("div", { class: "card panel" });

  fill($app,
    h("div", { class: "page-head" },
      h("a", { href: "#/", class: "btn ghost", "aria-label": "חזרה לכל הפגישות" }, icon("back"), "כל הפגישות"),
      h("div", { class: "row" }, E.title, E.clientPill), E.steps),
    h("div", { class: "ws" },
      h("section", { class: "stack" }, E.banners, E.stage, E.notes, E.details, E.summary, E.chat, E.finish, E.cleanup),
      h("aside", { class: "side" }, E.media, E.panel)));

  M.data = d;
  M.summary = d.summary;  // the style of the summary decides how the rest is drawn
  renderHead(M);
  renderBanners(M);
  renderStage(M);
  renderDetails(M);
  renderNotes(M);
  renderMedia(M);
  renderPanel(M);
  setSummaryFromServer(M, d.summary);
  renderChat(M);
  renderFinish(M);
  window.__onRec = () => { if (M.data.status === "recording") renderLive(M); };
}

function updateMeeting(M, d) {
  const prev = M.drawn || M.data;
  withEdits(M, d);
  M.data = d;
  // a copy of what the page shows now, to compare the next answer with (M.data itself changes as the user edits)
  M.drawn = { ...d, details: { ...d.details } };
  const diff = (...keys) => keys.some((k) => !same(prev[k], d[k]));
  renderHead(M);
  if (diff("progress", "error", "audio_check", "status", "sources")) renderBanners(M);
  if (diff("status", "sources", "topics", "transcript_fixed", "draft_requested", "has_draft") || !!prev.progress !== !!d.progress) renderStage(M);
  if (diff("details", "participants_seen", "sources", "status", "looked_up", "hotwords") || (prev.media || []).length !== (d.media || []).length) refreshDetails(M);
  if (document.activeElement !== M.el.notesArea && M.el.notesArea.value !== (d.notes || "")) M.el.notesArea.value = d.notes || "";
  if (diff("sources", "audio_check", "purged") || (prev.media || []).length !== (d.media || []).length) renderMedia(M);
  if (diff("topics", "questions", "transcript_fixed", "understanding", "frames", "progress")
    || prev.transcript.length !== d.transcript.length || (prev.chat || []).length !== (d.chat || []).length) renderPanel(M, true);
  const s = JSON.stringify(d.summary);
  let firstDraft = false;
  if (s !== M.serverSummary && !M.saveTimer && !M.savingSummary) {
    firstDraft = !M.summary && d.summary;
    setSummaryFromServer(M, d.summary);
    renderStage(M);
    if (firstDraft) toast("הטיוטה מוכנה. אפשר לערוך אותה ישירות, או לבקש מ-Claude תיקונים בתיבה שמתחת לסיכום.");
  }
  if (firstDraft || diff("status", "questions", "progress") || (prev.chat || []).length !== (d.chat || []).length) renderChat(M, true);
  if (firstDraft || diff("status", "docx_path", "pdf_path", "pdf_error", "purged", "email_body", "media", "has_prev", "docx_stale", "docx_edited",
    "record_progress", "record_error", "has_record", "record_path", "transcript_path", "cleanup_skipped", "new_lessons", "approved_at")
    || !!prev.progress !== !!d.progress || !same(place(prev), place(d))) {
    renderFinish(M);
    renderNotes(M, true);
    renderSummaryHead(M);
  }
  lockEditor(M);
}
const place = (d) => [d.details.folder, d.details.client, d.details.meeting_type];

/* Where the meeting is. One step is "now", and only one; the ones before it are done. */
const STEPS = ["הקלטה", "תמלול ובדיקה", "סיום והערות", "סיכום", "אישור", "מחיקת קבצים"];
function stepsOf(d) {
  const stage = d.progress?.stage;
  const held = (d.sources || []).some((s) => s.status === "held");  // recorded; the transcription waits for the OK
  const rest = d.status === "recording" ? 0
    : ["processing", "new"].includes(d.status) || held ? 1
      : d.approved_at || d.status === "approved" ? ((d.media || []).length && !d.cleanup_skipped ? 5 : 6)
        : d.status === "drafting" || d.summary ? 3 : 2;
  const now = d.status === "recording" ? 0
    : ["check", "frames", "transcribe", "review", "topics"].includes(stage) ? 1
      : stage === "draft" || stage === "refine" ? 3
        : stage === "approve" ? 4 : rest;
  return STEPS.map((label, i) => ({ label, now: i === now, done: i !== now && (i < now || i < rest) }));
}

function renderHead(M) {
  const d = M.data, det = d.details;
  M.el.title.textContent = det.subject || `פגישה מ-${det.date}`;
  const internal = det.meeting_type === "internal";
  M.el.clientPill.textContent = internal ? "פנימית" : det.client || "";
  M.el.clientPill.classList.toggle("hidden", !internal && !det.client);
  const steps = stepsOf(d);
  const key = JSON.stringify(steps);
  if (key === M.stepsKey) return;
  M.stepsKey = key;
  fill(M.el.steps, ...steps.map((x, i) => h("li", { class: `step ${x.now ? "now" : x.done ? "done" : ""}`, "aria-current": x.now ? "step" : null },
    h("span", { class: "n" }, x.done ? icon("check") : i + 1), x.label)));
  M.el.steps.querySelectorAll(".n svg").forEach((svg) => { svg.style.width = "12px"; svg.style.height = "12px"; });
}

const RETRY = {
  draft: "לנסות שוב לכתוב סיכום", refine: "לנסות שוב לתקן", approve: "לנסות שוב לאשר", email: "לנסות שוב ליצור טיוטה",
  review: "לנסות שוב לבדוק את התמלול", topics: "לנסות שוב לחלק לנושאים", process: "להריץ שוב",
};

function renderBanners(M) {
  const d = M.data, out = [];
  if (d.progress) {
    const p = d.progress;
    out.push(h("div", { class: "banner info", "aria-live": "polite" },
      icon("loader", "spin"),
      h("div", { class: "progress" },
        h("div", { class: "row" }, h("b", { style: "font-size:15px" }, STAGE[p.stage] || "עובד"), h("span", { class: "muted" }, p.message)),
        h("div", { class: `bar ${p.pct == null ? "indet" : ""}` }, h("i", { style: p.pct == null ? "" : `width:${Math.round(p.pct * 100)}%` })))));
  }
  const ac = d.status === "recording" ? null : d.audio_check;  // while recording, the live card shows the levels
  if (ac && (ac.status === "silent" || ac.status === "no_stream")) {
    out.push(h("div", { class: "banner bad", role: "alert" }, icon("alert"),
      h("div", {}, h("b", {}, "אין שמע בהקלטה"), h("p", {}, ac.message))));
  } else if (ac && (ac.status === "low" || ac.message.includes("בהקלטה "))) {
    out.push(h("div", { class: "banner warn" }, icon("alert"), h("div", {}, h("b", {}, "השמע חלקי"), h("p", {}, ac.message))));
  }
  if (d.error && !d.progress) {
    const action = d.error_action || (d.sources.some((s) => s.status === "pending") ? "process" : "draft");
    out.push(h("div", { class: "banner err", role: "alert" }, icon("alert"),
      h("div", { style: "flex:1" }, h("b", {}, "משהו נכשל"), h("p", { style: "margin:4px 0 0" }, d.error)),
      h("button", {
        class: "btn sm", onclick: async () => {
          if (action === "draft" && M.summary && !(await confirmNewDraft())) return;
          await flushSaves(M);
          start(M, "retry");
        },
      }, icon("refresh"), RETRY[action] || "לנסות שוב"),
      h("button", { class: "btn ghost icon", title: "הסתר את ההודעה", "aria-label": "הסתר את ההודעה", onclick: () => start(M, "dismiss-error") }, icon("x"))));
  }
  fill(M.el.banners, ...out);
  M.el.banners.classList.toggle("hidden", !out.length);
}

/* ----- live card and wrap-up card ----- */
function renderStage(M) {
  const d = M.data;
  if (d.status === "recording") return renderLive(M);
  if (["wrapup", "ready", "processing", "new"].includes(d.status) && !d.summary) return keeping(M.el.stage, () => renderWrapup(M));
  fill(M.el.stage);
}

const confirmNewDraft = () => modal({
  title: "לכתוב טיוטה חדשה?", confirm: "כן, טיוטה חדשה",
  body: h("p", { style: "margin:0" }, "הטיוטה החדשה תחליף את הסיכום הנוכחי, כולל העריכות שלך. אם רוצים רק לשנות משהו, עדיף לבקש מ-Claude בתיבה שמתחת לסיכום. אפשר לחזור לגרסה הקודמת ב\"בטל שינוי אחרון\"."),
});

function renderLive(M) {
  const s = recState;
  const mine = s.running && s.meeting_id === M.id;
  if (!mine) {
    M.live = null;
    fill(M.el.stage, h("div", { class: "card live" }, h("div", { class: "card-body row" }, icon("loader", "spin"), "מתחבר להקלטה...")));
    return;
  }
  if (!M.live || !M.el.stage.contains(M.live.card)) {
    const L = (M.live = {});
    L.time = h("div", { class: "live-time num ltr" });
    L.meters = h("div", { class: "live-meters" });
    L.warn = h("div", {});
    L.outputs = h("span", {});
    const cap = M.data.capture ? { mode: M.data.capture.mode, screens: [...(M.data.capture.screens || [])] } : defaultCapture();
    const save = debounce(async (c) => {
      const r = await act(() => api.put(`/api/meetings/${M.id}/capture`, { capture: c }));
      if (r) M.data.capture = r;
    }, 400);
    L.card = h("div", { class: "card live" },
      h("div", { class: "live-top" },
        h("span", { class: "rec-dot", "aria-hidden": "true" }),
        h("div", {}, L.time, h("div", { class: "muted small" }, window.__settings?.live_transcribe ? "מקליט ומתמלל תוך כדי" : "מקליט. התמלול יתחיל אחרי הפגישה, באישור שלך")),
        L.meters,
        h("button", { class: "btn primary hero-btn", onclick: () => finishMeeting(M.id) },
          h("span", { style: "width:12px;height:12px;background:currentColor;border-radius:2px" }), "סיימתי את הפגישה")),
      h("div", { class: "card-body stack", style: "gap:8px;padding-top:0" },
        L.warn,
        claudeLoginBanner(),
        L.mic = h("details", { class: "live-capture" }, L.micSummary = h("summary", {}, "מיקרופון"), micPicker()),
        h("details", { class: "live-capture" }, h("summary", {}, "סוג הפגישה וצילום מסך (אפשר לשנות גם עכשיו)"),
          capturePicker(cap, save, { thumbs: false })),
        h("div", { class: "muted small" }, "כותבים הערות כאן למטה תוך כדי הפגישה. "
          + (window.__settings?.live_transcribe ? "התמלול מתעדכן בלשונית בצד." : "התמלול יתחיל אחרי הפגישה, כשתאשר אותו, כדי שהמחשב לא יהיה עמוס בזמן הפגישה."), L.outputs)));
    fill(M.el.stage, L.card);
  }
  const L = M.live;
  const inPerson = s.expect_call === false;
  L.time.textContent = fmtTs(s.elapsed);
  fill(L.meters, meter("מיקרופון", s.mic_db, "mic"), inPerson ? null : meter("שיחה", s.sys_db, "speaker"));
  L.micSummary.textContent = `מיקרופון: ${s.devices?.mic || ""} (אפשר להחליף גם עכשיו)`;
  if (s.mic_warning && !L.micOpened) { L.mic.open = true; L.micOpened = true; }  // open the picker once when the mic is dead
  const sw = s.mic_switched;
  fill(L.warn,
    sw && !s.mic_warning ? h("div", { class: "banner info" }, icon("mic"), h("div", {},
      h("b", {}, `עברתי למיקרופון "${sw.to}"`),
      h("p", {}, `"${sw.from}" לא קלט כלום, אז מדקה ${fmtTs(sw.at)} ההקלטה ממשיכה מ-"${sw.to}". אם זה לא המיקרופון הנכון, אפשר להחליף למטה.`))) : null,
    s.mic_warning ? h("div", { class: "banner bad" }, icon("alert"), h("div", {},
      h("b", {}, "המיקרופון לא קולט כלום"),
      h("p", {}, `"${s.devices?.mic || "המיקרופון"}" שקט לגמרי כבר יותר מ-20 שניות, אז הקול שלך לא נקלט. בחר מיקרופון אחר למטה: ההקלטה ממשיכה והמעבר מיידי.`))) : null,
    s.sys_warning ? h("div", { class: "banner warn" }, icon("alert"), h("div", {},
      h("b", {}, `כבר ${Math.floor(s.sys_quiet_sec / 60)} דקות לא נשמעת השיחה`),
      h("p", {}, "ההקלטה ממשיכה. אם מדברים בשיחה ואתה שומע אותם, כנראה השיחה מושתקת או עוברת בהתקן שלא נקלט. אם זו פגישה פיזית, אפשר לשנות את סוג הפגישה למטה."))) : null);
  const outputs = (s.devices?.outputs || []).filter((o) => o.live);
  const loud = outputs.filter((o) => o.db > -50);
  L.outputs.textContent = inPerson || !outputs.length ? ""
    : loud.length ? ` שמע השיחה מגיע עכשיו מ: ${loud.map((o) => o.name).join(", ")}.` : ` מאזין לשמע השיחה ב-${outputs.length} התקני השמע של המחשב.`;
}

/* ----- topics: Claude splits the talk into small topics, the user keeps what belongs in the summary ----- */
const saveTopics = (M) => edit(M, { topics: M.data.topics });
const topicAt = (topics, seg) => {
  const t = (seg.start + (seg.end ?? seg.start)) / 2;
  return (topics || []).find((x) => x.start <= t && t < x.end);
};
function topicsBox(M) {
  const d = M.data;
  const topics = d.topics || [];
  const busy = !!d.progress;
  const split = (label, cls = "btn sm") => h("button", {
    class: cls, disabled: busy, title: "Claude מחלק את השיחה לנושאים קטנים ומסמן מה שייך לסיכום",
    onclick: () => start(M, "topics", {}, "topics", "Claude מחלק את השיחה לנושאים"),
  }, icon("sparkles"), label);
  if (!topics.length) {
    if (!(d.transcript_fixed || []).length || busy) return null;
    return h("div", { class: "row" }, h("span", { class: "muted small", style: "flex:1" }, "אפשר לחלק את השיחה לנושאים ולבחור מה ייכנס לסיכום."),
      split("חלק לנושאים"));
  }
  const kept = topics.filter((t) => t.include !== false).length;
  // a poll replaces M.data, so always change the current list, never the objects this render captured
  const setAll = (on) => { M.data.topics.forEach((t) => { t.include = on ? true : t.suggested; }); saveTopics(M); renderStage(M); renderPanel(M, true); };
  const changed = topics.some((t) => (t.include !== false) !== t.suggested);
  const rows = topics.map((t, k) => {
    const on = t.include !== false;
    return h("label", { class: `topic ${on ? "" : "off"}` },
      h("input", {
        type: "checkbox", checked: on,
        onchange: (e) => { M.data.topics[k].include = e.target.checked; saveTopics(M); renderStage(M); renderPanel(M, true); },
      }),
      h("button", { class: "btn sm ghost", onclick: (e) => { e.preventDefault(); seek(M, t.start); }, title: "השמע מתחילת הנושא" },
        h("span", { class: "num ltr" }, fmtTs(t.start))),
      h("span", { class: "topic-text" },
        h("b", {}, t.title), t.gist ? h("span", { class: "muted" }, ` ${t.gist}`) : null,
        !t.suggested ? h("span", { class: "seg-note" }, `Claude: לא שייך לסיכום${t.why ? `. ${t.why}` : ""}`) : null),
      h("span", { class: "muted small num" }, t.end - t.start < 60 ? `${Math.round(t.end - t.start)} שנ'` : fmtDur(t.end - t.start)));
  });
  return h("div", { class: "stack", style: "gap:8px" },
    h("div", { class: "row" }, h("h3", { style: "margin:0;flex:1" }, `נושאים בפגישה: ${kept} מתוך ${topics.length} ייכנסו לסיכום`),
      changed ? h("button", { class: "btn sm ghost", onclick: () => setAll(false) }, "חזור להצעה של Claude") : null,
      kept < topics.length ? h("button", { class: "btn sm ghost", onclick: () => setAll(true) }, "סמן הכול") : null,
      split("חלק מחדש", "btn sm ghost")),
    h("p", { class: "muted small", style: "margin:0" }, "Claude חילק את השיחה לנושאים וסימן מה לא קשור לסיכום. נושא בלי סימון לא ייכנס לסיכום. ההערות שלך תמיד נכנסות."),
    h("div", { class: "topics" }, ...rows));
}

function renderWrapup(M) {
  const d = M.data;
  const busy = ["processing", "new"].includes(d.status) || !!d.progress;
  const held = d.sources.filter((s) => s.status === "held");
  const heldMin = Math.max(1, Math.round(held.reduce((a, s) => a + (s.duration || 0), 0) / 60));
  const askBox = held.length ? h("div", { class: "banner warn" }, icon("mic"),
    h("div", { style: "flex:1" }, h("b", {}, "להתחיל את התמלול?"),
      h("p", { style: "margin:4px 0 0" }, `ההקלטה נשמרה (${heldMin} דק'). התמלול לוקח בערך ${Math.max(1, Math.round(heldMin / 3))} דק' ומעמיס על המחשב. לכן הוא מחכה לאישור שלך. אפשר בינתיים להשלים הערות ופרטים.`)),
    h("button", {
      class: "btn primary", onclick: async (e) => {
        const btn = e.currentTarget;
        btn.disabled = true;
        if (!(await start(M, "transcribe", {}, "transcribe", "מתחיל את התמלול"))) btn.disabled = false;
      },
    }, icon("check"), "כן, להתחיל תמלול")) : null;
  const fixed = d.transcript_fixed || [];
  const unclear = fixed.map((s, i) => ({ s, i })).filter(({ s }) => s.unclear);
  const shown = M.showAllUnclear ? unclear : unclear.slice(0, 5);
  const unclearBox = unclear.length ? h("div", { class: "stack", style: "gap:8px" },
    h("h3", {}, `קטעים שלא היו ברורים בתמלול (${unclear.length})`),
    h("p", { class: "muted small", style: "margin:0" }, "אם אתה זוכר מה נאמר, כתוב כאן. אפשר ללחוץ על הזמן כדי לשמוע. מה שלא תמלא, Claude לא יכניס לסיכום כעובדה."),
    ...shown.map(({ s, i }) => {
      const inp = h("input", { class: "input", placeholder: "מה נאמר באמת?", "data-keep": `seg-${i}` });
      const save = async () => {
        if (!inp.value.trim()) return;
        const r = await act(() => api.post(`${M.url}/segment`, { i, text: inp.value }), "נשמר");
        if (r) { inp.value = ""; reload(M); }
      };
      inp.addEventListener("keydown", (e) => { if (e.key === "Enter") save(); });
      return h("div", { class: "q" },
        h("div", { class: "row" },
          h("button", { class: "btn sm ghost", onclick: () => seek(M, s.start), title: "השמע את הקטע" }, icon("video"), h("span", { class: "num ltr" }, fmtTs(s.start))),
          s.speaker ? h("span", { class: "pill neutral" }, s.speaker) : null,
          h("span", { class: "q-text", style: "flex:1" }, s.text)),
        typeof s.unclear === "string" ? h("div", { class: "seg-note" }, s.unclear) : null,
        h("div", { class: "row" }, inp, h("button", { class: "btn sm", onclick: save }, icon("check"), "שמור")));
    }),
    unclear.length > shown.length ? h("button", { class: "btn ghost sm", style: "justify-self:start", onclick: () => { M.showAllUnclear = true; renderStage(M); } },
      `הצג את כל ${unclear.length} הקטעים`) : null) : null;
  const instr = h("textarea", {
    class: "input", style: "min-height:64px", "data-keep": "instructions",
    placeholder: "למשל: תמציתי מאוד, להבהיר בדיוק אילו מסמכים אנחנו צריכים מהם",
    oninput: (e) => editDetails(M, { instructions: e.target.value }),
  });
  instr.value = d.details.instructions || "";
  const goButton = (cls) => h("button", {
    class: `btn primary ${cls}`, disabled: !!d.draft_requested || held.length > 0,
    onclick: async (e) => {
      e.currentTarget.disabled = true;
      const btn = e.currentTarget;
      await flushSaves(M);
      const r = await start(M, "draft", {}, "draft", "Claude כותב טיוטה");
      if (!r) btn.disabled = false;
    },
  }, icon("sparkles"), held.length ? "כתוב סיכום (אחרי אישור התמלול)" : d.draft_requested ? "הסיכום ייכתב כשהתמלול יסתיים" : busy ? "סיימתי, כתוב סיכום כשהתמלול יסתיים" : "סיימתי, כתוב סיכום");
  const go = goButton("hero-btn");
  const goTop = unclear.length > 1 ? goButton("") : null;
  fill(M.el.stage, h("div", { class: "card wrap" },
    h("div", { class: "card-head" }, icon("check"), h("h2", {}, "סיום הפגישה"), h("span", { class: "spacer" }), goTop),
    h("div", { class: "card-body stack", style: "gap:16px" },
      askBox,
      h("p", { style: "margin:0" }, "לפני ש-Claude כותב את הסיכום: להשלים את ההערות, לבדוק מי השתתף ומה הלקוח, ולעבור על הקטעים הלא ברורים.",
        busy ? " התמלול והבדיקה עוד רצים, אפשר להתחיל בינתיים." : ""),
      topicsBox(M),
      unclearBox,
      h("div", { class: "field" }, h("span", {}, "סגנון הסיכום"),
        stylePicker(M, (x) => { editDetails(M, { summary_style: x }); renderStage(M); }),
        h("span", { class: "muted small" }, STYLE_HINTS[styleOf(M)] || STYLE_HINTS.formal)),
      h("label", { class: "field" }, h("span", {}, "הנחיות לסיכום הזה (לא חובה)"), instr),
      h("div", { class: "row" }, go))));
}

/* ----- notes ----- */
function renderNotes(M, onlyActions = false) {
  const d = M.data;
  const busy = !!d.progress;
  const btn = M.summary ? h("button", {
    class: "btn", disabled: busy,
    onclick: async () => {
      if (!(await confirmNewDraft())) return;
      await flushSaves(M);
      start(M, "draft", {}, "draft", "Claude כותב טיוטה");
    },
  }, icon("sparkles"), "טיוטה חדשה מאפס") : null;
  const hint = d.status === "recording" ? "ההערות נשמרות תוך כדי. הן המקור העיקרי לסיכום."
    : d.status === "drafting" ? "Claude כותב עכשיו את הסיכום."
      : M.summary ? "" : "ההערות שלך הן המקור העיקרי. התמלול והצילומים משלימים אותן.";
  if (onlyActions && M.el.notesActions) { fill(M.el.notesActions, h("span", { class: "muted small", style: "flex:1" }, hint), btn); return; }
  M.el.notesArea = h("textarea", {
    class: "input notes", placeholder: "ההערות שלך מהפגישה: מה הוחלט, מי אחראי על מה, מה חשוב ללקוח...",
    oninput: (e) => edit(M, { notes: e.target.value }),
  });
  M.el.notesArea.value = d.notes || "";
  M.el.notesActions = h("div", { class: "row" }, h("span", { class: "muted small", style: "flex:1" }, hint), btn);
  fill(M.el.notes,
    h("div", { class: "card-head" }, icon("file"), h("h2", {}, "ההערות שלך")),
    h("div", { class: "card-body stack", style: "gap:16px" }, M.el.notesArea, M.el.notesActions));
}
/* ----- recordings of the meeting (in the details card) ----- */
const KIND = { video: "הקלטת מסך", audio: "הקלטת שמע", live: "הקלטה של הכלי" };
function sourcesBox(M) {
  const d = M.data;
  const rows = d.sources.map((s, k) => h("div", { class: "row small src-row" },
    h("span", { class: "pill neutral" }, `${k + 1}`),
    h("span", {}, KIND[s.kind] || s.kind),
    h("span", { class: "muted num" }, `${fmtTime(s.start)}${s.duration ? ` · ${fmtDur(s.duration)}` : ""}`),
    s.status === "recording" ? h("span", { class: "pill bad" }, "מקליט") : s.status === "pending" ? h("span", { class: "pill accent" }, "ממתין לעיבוד")
      : s.status === "missing" ? h("span", { class: "pill bad" }, "הקובץ חסר") : s.check ? audioPill(s.check.status) : null));
  const live = recState.running;
  return h("div", { class: "field" }, h("span", {}, "ההקלטות של הפגישה"),
    rows.length ? h("div", { class: "stack", style: "gap:4px" }, ...rows) : h("span", { class: "muted small" }, "אין הקלטות."),
    d.status === "approved" ? null : h("div", { class: "row", style: "margin-top:4px" },
      d.status === "recording" ? null : h("button", {
        class: "btn sm", disabled: live, title: live ? "כבר מקליטים פגישה" : "אם ההקלטה נעצרה באמצע: ממשיכים להקליט לאותה פגישה",
        onclick: (e) => startMeeting(M.id, e.currentTarget, M.data.capture || null),
      }, h("span", { class: "rec-ico" }), "המשך להקליט"),
      h("button", { class: "btn sm", onclick: () => attachDialog(M) }, icon("plus"), "צרף הקלטה קיימת")));
}

async function attachDialog(M) {
  const s = await api.get("/api/state");
  const free = [...s.recordings.filter((r) => !r.meeting).map((r) => ({ path: r.path, label: `הקלטת מסך ${fmtDay(r.end)} ${fmtTime(r.start || r.end)}`, size: r.size, dur: r.duration })),
    ...s.backups.filter((b) => !b.meeting).map((b) => ({ path: b.path, label: `הקלטת שמע ${fmtDay(b.start)} ${fmtTime(b.start)}`, size: b.size, dur: b.duration }))];
  if (!free.length) return toast("אין הקלטות שעוד לא שייכות לפגישה");
  const checks = free.map(() => h("input", { type: "checkbox", style: "accent-color:var(--accent);width:16px;height:16px" }));
  const ok = await modal({
    title: "לצרף הקלטה לפגישה", confirm: "צרף",
    body: h("div", { class: "stack", style: "gap:8px" },
      h("p", { class: "muted small", style: "margin:0" }, "ההקלטות יתומללו ויצטרפו לתמלול לפי השעה שבה הוקלטו."),
      ...free.map((f, i) => h("label", { class: "row" }, checks[i], h("span", { style: "flex:1" }, f.label),
        h("span", { class: "muted small num" }, [fmtDur(f.dur), fmtSize(f.size)].filter(Boolean).join(" · "))))),
  });
  if (!ok) return;
  for (const [i, f] of free.entries()) {
    if (checks[i].checked) await act(() => api.post(`/api/meetings/${M.id}/attach`, { path: f.path }));
  }
  reload(M);
}

/* ----- media side ----- */
function playable(d) {
  const media = new Set((d.media || []).map((x) => x.path));
  return d.sources.map((s, k) => ({ ...s, k })).filter((s) => s.status !== "recording" && media.has(s.path));
}

function renderMedia(M) {
  const d = M.data;
  const list = playable(d);
  if (M.srcIdx == null || !list.some((s) => s.k === M.srcIdx)) {
    M.srcIdx = (list.find((s) => s.kind === "video") || list[0])?.k ?? null;
  }
  const kids = [];
  M.player = null;
  const cur = list.find((s) => s.k === M.srcIdx);
  if (cur) {
    const video = cur.kind === "video";
    M.player = h(video ? "video" : "audio", { class: video ? "player" : "audio-player", controls: true, preload: "metadata", src: `${M.url}/media?i=${cur.k}` });
    M.player.addEventListener("timeupdate", () => onTime(M));
    kids.push(h("div", { style: video ? "" : "padding:16px" }, M.player));
    if (list.length > 1) {
      kids.push(h("div", { class: "row small", style: "padding:8px 16px 0" }, h("span", { class: "muted" }, "הקלטה:"),
        ...list.map((s) => h("button", { class: `btn sm ${s.k === M.srcIdx ? "primary" : "ghost"}`, onclick: () => { M.srcIdx = s.k; renderMedia(M); } },
          `${s.k + 1} · ${KIND[s.kind] || s.kind}`))));
    }
  } else {
    kids.push(h("div", { class: "card-body muted small" },
      d.status === "recording" ? "ההקלטה רצה. אפשר יהיה להאזין לה כשהפגישה תסתיים."
        : d.purged ? "ההקלטות נמחקו. התמלול, ההערות והסיכום נשארו." : d.sources.length ? "ההקלטה עוד בעיבוד." : "פגישה בלי הקלטה."));
  }
  const rep = cur && cur.check;
  if (rep && rep.levels && rep.levels.length) {
    M.levels = levelsChart(rep.levels, rep.duration_sec, (t) => seek(M, cur.offset + t));
    M.levelsOffset = cur.offset;
    kids.push(h("div", { style: "padding:8px 16px 16px" },
      h("div", { class: "row small", style: "justify-content:space-between;margin-bottom:4px" },
        h("span", { class: "muted" }, "רמת השמע לאורך ההקלטה"), audioPill(rep.status)),
      M.levels.svg));
  } else {
    M.levels = null;
  }
  fill(M.el.media, ...kids);
}

function levelsChart(levels, duration, onSeek) {
  const W = 600, H = 44, n = levels.length, bw = W / n;
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("class", "levels");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "רמת השמע לאורך ההקלטה. לחיצה קופצת לנקודה");
  levels.forEach((db, i) => {
    const v = Math.max(0, Math.min(1, (db + 60) / 60));
    const r = document.createElementNS(NS, "rect");
    const hgt = Math.max(1.5, v * H);
    // RTL timeline: the start of the meeting is on the right
    r.setAttribute("x", W - (i + 1) * bw + bw * 0.15);
    r.setAttribute("y", H - hgt);
    r.setAttribute("width", bw * 0.7);
    r.setAttribute("height", hgt);
    if (db > -45) r.setAttribute("class", "on");
    svg.append(r);
  });
  const cur = document.createElementNS(NS, "line");
  cur.setAttribute("class", "cursor");
  cur.setAttribute("y1", 0); cur.setAttribute("y2", H); cur.setAttribute("x1", W); cur.setAttribute("x2", W);
  svg.append(cur);
  svg.addEventListener("click", (e) => {
    const box = svg.getBoundingClientRect();
    onSeek(((box.right - e.clientX) / box.width) * duration);
  });
  return { svg, set: (t) => { const x = W - (t / duration) * W; cur.setAttribute("x1", x); cur.setAttribute("x2", x); } };
}

function seek(M, t) {
  // t is on the meeting timeline; play it from the recording that covers it
  if (t == null) return;
  const list = playable(M.data);
  const covering = list.filter((s) => t >= s.offset - 1 && t <= s.offset + (s.duration || 1e9));
  const best = covering.find((s) => s.k === M.srcIdx) || covering.find((s) => s.kind === "video") || covering[0];
  if (!best) return;
  if (best.k !== M.srcIdx) { M.srcIdx = best.k; renderMedia(M); }
  if (!M.player) return;
  const go = () => { M.player.currentTime = Math.max(0, t - best.offset - 1); M.player.play().catch(() => {}); };
  if (M.player.readyState >= 1) go(); else M.player.addEventListener("loadedmetadata", go, { once: true });
}

function onTime(M) {
  const cur = playable(M.data).find((s) => s.k === M.srcIdx);
  const rel = M.player.currentTime;
  const t = rel + (cur ? cur.offset : 0);
  M.levels?.set(rel);
  if (M.tab !== "transcript" || !M.el.segs) return;
  const segs = M.data.transcript;
  let idx = -1;
  for (let i = 0; i < segs.length; i++) { if (segs[i].start <= t) idx = i; else break; }
  if (idx === M.curSeg) return;
  M.el.segs.querySelector(".seg.now")?.classList.remove("now");
  M.curSeg = idx;
  const el = M.el.segs.querySelector(`[data-i="${idx}"]`);
  if (el) {
    el.classList.add("now");
    if (!M.userScrolling) el.scrollIntoView({ block: "nearest" });
  }
}

/* ----- details ----- */
function renderDetails(M) {
  const d = M.data, det = d.details;
  const E = M.el;
  const inp = (key, attrs = {}) => {
    const el = h("input", {
      class: "input", value: det[key] || "", ...attrs,
      oninput: (e) => { editDetails(M, { [key]: e.target.value }); renderHead(M); },
      onchange: () => renderFinish(M),
    });
    el.dataset.key = key;
    return el;
  };
  E.client = inp("client", { placeholder: "כפי שיופיע במסמך, למשל נתיבי ישראל" });
  E.clientField = h("label", { class: "field" }, h("span", {}, "לקוח (בעל הפרויקט, לא ספק שעובד מולו)"), E.client);
  E.type = h("div", { class: "seg-toggle", role: "radiogroup", "aria-label": "סוג הפגישה" });
  E.drawType = () => {
    const t = M.data.details.meeting_type || "client";
    if (E.typeShown !== t) {
      E.typeShown = t;
      fill(E.type, [["client", "עם לקוח"], ["internal", "פנימית של Surpass"]].map(([v, label]) => h("button", {
        class: t === v ? "on" : "", role: "radio", "aria-checked": t === v,
        onclick: () => { editDetails(M, { meeting_type: v }); E.drawType(); renderHead(M); renderStage(M); renderFinish(M); },
      }, label)));
    }
    E.clientField.classList.toggle("hidden", t === "internal");
  };
  E.drawType();
  E.folderSel = h("select", { class: "input" });
  E.drawFolders = () => {
    const cur = M.data.details.folder || "";
    const names = [...new Set([...(window.__clients || []), ...(cur ? [cur] : [])])].sort((a, b) => a.localeCompare(b, "he"));
    const key = JSON.stringify([names, cur]);
    if (E.foldersKey !== key) {
      E.foldersKey = key;
      fill(E.folderSel, h("option", { value: "" }, "בחר תיקייה"), ...names.map((c) => h("option", { value: c }, c)),
        h("option", { value: "+" }, "תיקייה חדשה..."));
    }
    E.folderSel.value = cur;
  };
  E.folderSel.addEventListener("change", async () => {
    let v = E.folderSel.value;
    if (v === "+") v = (await askFolder()) ?? (M.data.details.folder || "");
    editDetails(M, { folder: v });
    E.drawFolders();
    renderFinish(M);
  });
  E.drawFolders();
  E.subject = inp("subject", { placeholder: "יתמלא מהיומן אם הפגישה נמצאה" });
  E.date = inp("date", { class: "input ltr num", style: "text-align:right", placeholder: "DD.MM.YYYY" });
  E.people = h("div", { class: "chips" });
  E.sources = h("div", {});
  E.organizer = h("span", { class: "muted small" });
  E.hot = h("input", {
    class: "input", value: d.hotwords || "", placeholder: "למשל: קריא אישו, Creatio, מכרזים",
    oninput: (e) => edit(M, { hotwords: e.target.value }),
  });
  E.again = h("span", {});
  E.drawRest = () => {
    const x = M.data;
    const key = JSON.stringify([x.sources, x.status, recState.running]);
    if (E.sourcesKey !== key) { E.sourcesKey = key; fill(E.sources, sourcesBox(M)); }
    E.organizer.textContent = x.details.organizer ? `מזמין: ${x.details.organizer}` : "";
    const can = x.status !== "recording" && (x.media || []).some((f) => f.path.endsWith(".npy") || f.kind === "recording" || f.path.endsWith(".wav"));
    if (E.canAgain === can) return;
    E.canAgain = can;
    fill(E.again, can ? h("button", {
      class: "btn", title: "מתמלל שוב עם השמות והמונחים, בערך שליש מאורך ההקלטה",
      onclick: async () => { await flushSaves(M); start(M, "retranscribe", {}, "transcribe", "מתחיל תמלול מחדש"); },
    }, icon("refresh"), "תמלל מחדש") : null);
  };
  fill(E.details,
    h("div", { class: "card-head" }, icon("calendar"), h("h2", {}, "פרטי הפגישה"), h("span", { class: "spacer" }), E.organizer),
    h("div", { class: "card-body stack", style: "gap:16px" },
      h("div", { class: "field" }, h("span", {}, "סוג הפגישה"), E.type),
      h("div", { class: "grid2" },
        E.clientField,
        h("label", { class: "field" }, h("span", {}, "לאיזו תיקייה בסיכומי הפגישות"), E.folderSel)),
      h("div", { class: "grid2" },
        h("label", { class: "field" }, h("span", {}, "שם הפגישה בזימון"), E.subject),
        h("label", { class: "field" }, h("span", {}, "תאריך"), E.date)),
      h("div", { class: "field" }, h("span", {}, "מי השתתף בפועל? (מסומנים ייכנסו לשורת המשתתפים)"), E.people),
      E.sources,
      h("div", { class: "field" }, h("span", {}, "שמות ומונחים שהתמלול צריך להכיר (מופרדים בפסיק)"),
        h("div", { class: "row", style: "flex-wrap:nowrap" }, E.hot, E.again))));
  E.drawRest();
  renderPeople(M);
}

async function askFolder() {
  const name = h("input", { class: "input", placeholder: "שם הלקוח או הפרויקט", autofocus: true });
  const ok = await modal({
    title: "תיקייה חדשה בסיכומי הפגישות", confirm: "צור",
    body: h("label", { class: "field" }, h("span", {}, "שם התיקייה"), name),
  });
  const v = name.value.replace(/[<>:"/\\|?*]/g, "-").trim().replace(/[. ]+$/, "");
  return ok && v ? v : null;
}

function renderPeople(M) {
  const det = M.data.details;
  const attended = new Set(det.attended || []);
  const invitees = det.invitees || [];
  // names from the video are Hebrew and the invite's are usually English, so they cannot be matched up;
  // suggest them only when there is no invite to pick from
  const seen = invitees.length ? [] : (M.data.participants_seen || []);
  // a name added by hand stays in the list when it is unticked, so one wrong click does not make it vanish
  M.names = new Set([...(M.names || []), ...attended]);
  const extra = [...M.names].filter((n) => !invitees.includes(n));
  const searching = M.data.recorded_start && !M.data.looked_up && Date.now() - new Date(M.data.recorded_start) < 5 * 60000;
  const key = JSON.stringify([invitees, [...attended].sort(), extra, seen, !!searching]);
  if (key === M.peopleKey) return;  // nothing to change: never touch the list under the user's mouse
  M.peopleKey = key;
  const toggle = (name, on) => {
    const set = new Set(M.data.details.attended || []);
    on ? set.add(name) : set.delete(name);
    editDetails(M, { attended: [...set] });
    renderPeople(M);
  };
  const chip = (name, label, cls = "") => h("label", { class: `chip ${attended.has(name) ? "on" : ""} ${cls}` },
    h("input", { type: "checkbox", checked: attended.has(name), "data-keep": `p-${name}`, onchange: (e) => toggle(name, e.target.checked) }), label);
  const addName = (el) => { const v = el.value.trim(); if (!v) return; el.value = ""; toggle(v, true); };
  const add = h("input", {
    class: "input", placeholder: "הוסף שם", style: "width:140px;min-height:32px", "data-keep": "add-name",
    onkeydown: (e) => { if (e.key === "Enter") { e.preventDefault(); addName(e.target); } },
    onchange: (e) => addName(e.target),  // leaving the field adds it too
  });
  keeping(M.el.people, () => fill(M.el.people,
    !invitees.length && !extra.length && !seen.length ? h("span", { class: "muted small", style: "align-self:center" },
      searching ? "מחפש את הפגישה ביומן..." : M.data.recorded_start ? "הפגישה לא נמצאה ביומן. אפשר להוסיף שמות ידנית." : "אין זימון. אפשר להוסיף שמות ידנית.") : null,
    ...invitees.map((n) => chip(n, firstName(n))),
    ...extra.map((n) => chip(n, n)),
    ...seen.filter((n) => !extra.includes(n)).map((n) => chip(n, `${n} (מהווידאו)`, "suggest")),
    add));
}

function refreshDetails(M) {
  const det = M.data.details;
  for (const el of [M.el.subject, M.el.date, M.el.client]) {
    if (document.activeElement !== el && el.value !== (det[el.dataset.key] || "")) el.value = det[el.dataset.key] || "";
  }
  if (document.activeElement !== M.el.hot && M.el.hot.value !== (M.data.hotwords || "")) M.el.hot.value = M.data.hotwords || "";
  if (document.activeElement !== M.el.folderSel) M.el.drawFolders();
  M.el.drawType();
  M.el.drawRest();
  renderPeople(M);
}

/* ----- side panel: transcript / Claude / frames ----- */
function renderPanel(M, prev) {
  const d = M.data;
  const tab = (key, ic, label, count) => h("button", {
    class: `tab ${M.tab === key ? "on" : ""}`, role: "tab", "aria-selected": M.tab === key,
    onclick: () => { M.tab = key; renderPanel(M); },
  }, icon(ic), label, count ? h("span", { class: "count num" }, count) : null);
  const scrollTop = M.el.panelBody?.scrollTop || 0;
  const searchFocused = document.activeElement === M.el.searchBox;

  let body;
  if (M.tab === "transcript") body = transcriptPanel(M);
  else if (M.tab === "claude") body = claudePanel(M);
  else body = framesPanel(M);
  fill(M.el.panel, 
    h("div", { class: "tabs", role: "tablist" },
      tab("transcript", "chat", "תמלול", d.transcript.length || null),
      tab("claude", "sparkles", "Claude", null),
      d.frames.length ? tab("frames", "image", "תמונות", null) : null),
    body);
  if (prev && M.el.panelBody) M.el.panelBody.scrollTop = scrollTop;
  if (searchFocused && M.el.searchBox) { M.el.searchBox.focus(); M.el.searchBox.setSelectionRange(M.search.length, M.search.length); }
}

function transcriptPanel(M) {
  const d = M.data;
  const q = M.search.trim();
  M.el.searchBox = h("input", {
    class: "input", type: "search", placeholder: "חיפוש בתמלול", value: M.search, "aria-label": "חיפוש בתמלול",
    oninput: (e) => { M.search = e.target.value; renderPanel(M); },
  });
  const mark = (text) => {
    if (!q) return text;
    const parts = text.split(q);
    return parts.flatMap((p, i) => (i ? [h("mark", {}, q), p] : [p]));
  };
  const fixed = d.transcript_fixed;
  const showFixed = fixed && M.tview !== "orig";
  const segs = showFixed ? fixed : d.transcript;
  const changed = fixed ? fixed.filter((s) => s.orig).length : 0;
  const rows = segs.map((s, i) => ({ s, i })).filter(({ s }) => !q || s.text.includes(q));
  let lastTopic = null;
  M.el.segs = h("div", {}, rows.flatMap(({ s, i }) => {
    const who = showFixed ? s.speaker || s.side : s.side;
    const tp = topicAt(d.topics, s);
    const out = tp && tp.include === false;
    const divider = tp && tp !== lastTopic && !q
      ? h("div", { class: `topic-div ${out ? "out" : ""}` }, tp.title, out ? h("span", { class: "muted" }, " · לא בסיכום") : null) : null;
    lastTopic = tp || lastTopic;
    return [divider, h("div", {
      class: `seg ${i === M.curSeg ? "now" : ""} ${showFixed && s.orig ? "fixed" : ""} ${showFixed && s.unclear ? "unclear" : ""} ${out ? "out" : ""}`,
      "data-i": i, tabindex: 0,
      title: showFixed && s.orig ? `לפני התיקון: ${s.orig}` : showFixed && typeof s.unclear === "string" ? `לא ברור: ${s.unclear}` : null,
      onclick: () => seek(M, s.start), onkeydown: (e) => { if (e.key === "Enter") seek(M, s.start); },
    }, h("span", { class: "t num" }, fmtTs(s.start)), h("span", {}, who ? h("span", { class: "who" }, who) : null, mark(s.text),
      showFixed && typeof s.unclear === "string" ? h("span", { class: "seg-note" }, s.unclear) : null))].filter(Boolean);
  }));
  const empty = !d.transcript.length ? h("div", { class: "empty" },
    d.progress?.stage === "transcribe" ? "התמלול מתחיל. השורות יופיעו כאן תוך כדי." :
      d.status === "recording" && !window.__settings?.live_transcribe ? "התמלול יתחיל אחרי הפגישה, כשתאשר אותו, כדי שהמחשב לא יהיה עמוס בזמן הפגישה." :
      d.sources.some((s) => s.status === "held") ? "התמלול מחכה לאישור שלך: \"כן, להתחיל תמלול\" בכרטיס סיום הפגישה." :
      d.audio_check && !d.audio_check.used ? "אין תמלול, כי אין שמע בהקלטה." : "אין תמלול.") : null;
  M.el.panelBody = h("div", { class: "panel-body", onwheel: () => { M.userScrolling = true; clearTimeout(M.us); M.us = setTimeout(() => { M.userScrolling = false; }, 4000); } },
    empty || M.el.segs);
  const busy = !!d.progress;
  const bar = d.transcript.length && !(d.progress && d.progress.stage === "transcribe") ? h("div", { class: "row small", style: "margin-top:8px" },
    fixed ? h("div", { class: "seg-toggle", role: "group", "aria-label": "איזה תמלול להציג" },
      h("button", { class: M.tview !== "orig" ? "on" : "", onclick: () => { M.tview = "fixed"; renderPanel(M); } }, "אחרי בדיקת Claude"),
      h("button", { class: M.tview === "orig" ? "on" : "", onclick: () => { M.tview = "orig"; renderPanel(M); } }, "מקור")) : null,
    fixed ? h("span", { class: "muted" }, `${changed} קטעים תוקנו`) : h("span", { class: "muted", style: "flex:1" }, "Claude עוד לא בדק את התמלול"),
    h("span", { style: "flex:1" }),
    h("button", {
      class: "btn sm", disabled: busy, title: "Claude עובר על התמלול עם התמונות מהווידאו וההערות, מתקן שמות ומונחים ומזהה מי דיבר",
      onclick: () => start(M, "review", {}, "review", "Claude בודק ומתקן את התמלול"),
    }, icon("sparkles"), fixed ? "בדוק שוב" : "בדוק עם Claude")) : null;
  return [h("div", { class: "tsearch" }, M.el.searchBox, bar), M.el.panelBody];
}

function claudePanel(M) {
  const d = M.data;
  const understood = d.understanding ? h("div", { class: "qs", style: "padding-bottom:0" },
    h("div", { class: "q" }, h("h3", {}, "מה Claude הבין מהפגישה"), h("div", { class: "q-text" }, d.understanding),
      (d.participants || []).length ? h("div", { class: "chips" }, d.participants.map((p) =>
        h("span", { class: "pill neutral" }, p.name, p.org ? ` · ${p.org}` : ""))) : null)) : null;
  M.el.panelBody = h("div", { class: "panel-body" }, understood || h("div", { class: "empty" }, "אחרי שהתמלול ייבדק, כאן יופיע מה Claude הבין מהפגישה."),
    M.summary ? h("p", { class: "muted small", style: "padding:0 16px" }, "השאלות של Claude והשיחה איתו על תיקונים נמצאות מתחת לסיכום.") : null);
  return [M.el.panelBody];
}

/* ----- corrections with Claude: a chat right under the summary, open until approval and after it ----- */
function renderChat(M, keep) {
  const d = M.data;
  const card = M.el.chat;
  card.classList.toggle("hidden", !M.summary);
  if (!M.summary) return;
  // keep what the user typed, and the focus, across re-renders
  if (keep) return keeping(card, () => drawChat(M, card));
  drawChat(M, card);
}

function drawChat(M, card) {
  const d = M.data;
  const busyClaude = !!d.progress;  // whatever runs, the next correction has to wait for it
  const approved = d.status === "approved";
  const qs = d.questions || [];
  const qBox = qs.length ? h("div", { class: "qs" },
    h("h3", {}, `שאלות של Claude (${qs.length})`),
    ...qs.map((q, i) => h("div", { class: "q" },
      h("div", { class: "q-text" }, q.text),
      h("div", { class: "row" },
        parseTs(q.at) != null ? h("button", { class: "btn sm ghost", onclick: () => seek(M, parseTs(q.at)), title: "קפוץ לרגע הזה בהקלטה" }, icon("video"), h("span", { class: "num ltr" }, q.at)) : null,
        h("input", { class: "input", "data-q": i, "data-keep": `q-${q.text}`, placeholder: "תשובה (אפשר לדלג)", onkeydown: (e) => { if (e.key === "Enter") sendAnswers(); } })))),
    h("button", { class: "btn", style: "justify-self:start", disabled: busyClaude, onclick: () => sendAnswers() }, icon("send"), "שלח תשובות")) : null;
  function sendAnswers() {
    const lines = [];
    card.querySelectorAll("[data-q]").forEach((el) => { if (el.value.trim()) lines.push(`- ${qs[+el.dataset.q].text}\n  תשובה: ${el.value.trim()}`); });
    if (!lines.length) return toast("לא מולאה אף תשובה");
    if (M.data.progress) return toast("Claude עוד עובד. אפשר לשלוח כשיסיים.");
    refine(M, `תשובות לשאלות שלך:\n${lines.join("\n")}\nעדכן את הסיכום בהתאם.`);
  }

  const chat = (d.chat || []).filter((c) => c.text);
  M.el.chatLog = chat.length ? h("div", { class: "chat" },
    ...chat.map((c) => h("div", { class: `msg ${c.role}` }, h("span", { class: "who" }, c.role === "user" ? "אתה" : "Claude"), c.text.replace(/\*\*/g, "")))) : null;
  const activity = busyClaude ? h("div", { class: "activity", "aria-live": "polite" }, icon("loader", "spin"), d.progress.message) : null;

  M.el.askArea = h("textarea", {
    class: "input", style: "min-height:72px", "data-keep": "ask",
    placeholder: "מה לתקן? למשל: \"תקצר את סעיף 2\", \"את זה אמרה סהר ולא ויטלי\", \"תוסיף שסוכם להיפגש שוב בשבוע הבא\"",
    onkeydown: (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) send(); },
  });
  async function send() {
    const area = M.el.askArea, t = area.value.trim();
    if (!t) return;
    if (M.data.progress) return toast("Claude עוד עובד. אפשר לשלוח כשיסיים.");
    area.value = "";
    if (!(await refine(M, t)) && !M.el.askArea.value) M.el.askArea.value = t;  // not sent: the text is not lost
  }
  // a summary someone corrected in Word (tracked changes, comments): Claude applies it
  const upload = async (f) => {
    if (!f) return;
    if (!/\.docx$/i.test(f.name)) return toast("צריך קובץ Word מסוג docx");
    await flushSaves(M);
    const fd = new FormData();
    fd.append("file", f);
    const r = await act(async () => {
      const res = await fetch(`${M.url}/refine-docx`, { method: "POST", body: fd });
      const j = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(j.detail || res.statusText);
      return j;
    });
    if (r) reload(M);
  };
  const picker = h("input", { type: "file", accept: ".docx", class: "hidden", onchange: (e) => { upload(e.target.files[0]); e.target.value = ""; } });
  card.ondragover = (e) => { if (busyClaude) return; e.preventDefault(); card.classList.add("drop"); };
  card.ondragleave = () => card.classList.remove("drop");
  card.ondrop = (e) => { e.preventDefault(); card.classList.remove("drop"); if (!busyClaude) upload(e.dataTransfer.files[0]); };
  fill(card,
    h("div", { class: "card-head" }, icon("sparkles"), h("h2", {}, "תיקונים עם Claude")),
    h("div", { class: "card-body stack", style: "gap:12px" },
      h("p", { class: "muted small", style: "margin:0" }, approved
        ? "הסיכום כבר אושר, ואפשר עדיין לתקן. כל שינוי של Claude מעדכן גם את קובצי ה-Word וה-PDF."
        : "כתוב מה לשנות, וכמה פעמים שצריך. העריכות הידניות שלך במסמך נשמרות. כשהסיכום מוכן, מאשרים למטה."),
      M.el.chatLog, qBox, activity,
      h("div", { class: "ask-inline" }, M.el.askArea,
        h("div", { class: "row" }, h("span", { class: "muted small", style: "flex:1" }, "Ctrl+Enter לשליחה. אפשר גם לגרור לכאן Word עם תיקונים."),
          picker,
          h("button", {
            class: "btn", disabled: busyClaude, onclick: () => picker.click(),
            title: "קובץ Word שמישהו תיקן (מעקב שינויים והערות). Claude מקבל את התיקונים ומשלים מה שביקשו להשלים",
          }, icon("fileDown"), "צרף Word עם תיקונים"),
          h("button", { class: "btn primary", disabled: busyClaude, onclick: send }, icon("send"), "בקש תיקון")))));
  if (M.el.chatLog) M.el.chatLog.scrollTop = M.el.chatLog.scrollHeight;
}

async function refine(M, instruction) {
  await flushSaves(M);
  const r = await act(() => api.post(`${M.url}/refine`, { instruction }));
  if (r) {
    M.seq += 1;
    const said = { role: "user", text: instruction };  // show it right away
    updateMeeting(M, { ...M.data, error: null, chat: [...(M.data.chat || []), said], progress: { stage: "refine", pct: null, message: "Claude מעדכן את הסיכום" } });
  }
  return r;
}

function framesPanel(M) {
  M.el.panelBody = h("div", { class: "panel-body" }, h("div", { class: "frames" },
    M.data.frames.map((f) => {
      const m = f.match(/f_(\d\d)-(\d\d)-(\d\d)/);
      const t = m ? +m[1] * 3600 + +m[2] * 60 + +m[3] : 0;
      return h("figure", { onclick: () => seek(M, t + 1), tabindex: 0, onkeydown: (e) => { if (e.key === "Enter") seek(M, t + 1); } },
        h("img", { src: `${M.url}/frames/${f}`, loading: "lazy", alt: `תמונה מדקה ${fmtTs(t)}` }),
        h("figcaption", { class: "num" }, fmtTs(t)));
    })));
  return [h("div", { class: "muted small", style: "padding:8px 16px" }, "Claude מסתכל על התמונות כדי לזהות משתתפים ומי מדבר."), M.el.panelBody];
}

/* ----- summary editor ----- */
function setSummaryFromServer(M, s) {
  M.serverSummary = JSON.stringify(s);
  M.summary = s ? tidySummary(JSON.parse(JSON.stringify(s))) : null;
  renderSummary(M);
  lockEditor(M);
}

// shapes the editor does not know, as the plain lines it does
function tidySummary(s) {
  s.sections = (s.sections || []).filter((x) => x && typeof x === "object");
  for (const sec of s.sections) {
    sec.items = (sec.items || []).filter((it) => it != null).map((it) => (typeof it === "object" ? it : String(it)))
      .map((it) => (typeof it === "object" && !["nested", "sub", "tasks", "table", "image", "quote", "callout", "owner", "by", "bold", "p"].some((k) => k in it)
        ? String(it.text ?? Object.values(it)[0] ?? "") : it));
  }
  return s;
}

// while Claude writes the summary its text can't be edited: what is typed would be lost under the new version
function lockEditor(M) {
  const doc = M.el.summary.querySelector(".doc");
  if (!doc) return;
  const on = ["draft", "refine"].includes(M.data.progress?.stage);
  doc.inert = on;
  doc.classList.toggle("locked", on);
}

function scheduleSave(M) {
  M.el.saveState && (M.el.saveState.textContent = "שומר...");
  clearTimeout(M.saveTimer);
  M.saveTimer = setTimeout(() => saveSummaryNow(M), 700);
}
async function saveSummaryNow(M) {
  if (M.savingSummary) await M.savingSummary;
  if (!M.saveTimer) return;
  clearTimeout(M.saveTimer);
  M.saveTimer = null;
  if (!M.summary) return;
  const sent = JSON.stringify(M.summary);
  M.savingSummary = (async () => {
    try {
      await api.patch(M.url, { summary: JSON.parse(sent) });
      M.seq += 1;
      M.serverSummary = sent;
      if (M.el.saveState && !M.saveTimer) M.el.saveState.textContent = "נשמר";
      M.summaryFailed = false;
      if (M.data.docx_path && !M.data.docx_stale && M.here()) reloadSoon(M);
    } catch (e) {
      if (M.el.saveState) M.el.saveState.textContent = "לא נשמר";
      if (!M.summaryFailed) toast(`השמירה נכשלה, מנסה שוב: ${e.message}`, 6000);
      M.summaryFailed = true;
      if (M.here()) M.saveTimer = M.saveTimer || setTimeout(() => saveSummaryNow(M), 3000);
    }
  })();
  await M.savingSummary;
  M.savingSummary = null;
}
// the Word file is now behind the summary: let the page say so
const reloadSoon = debounce((M) => { if (M.here()) refresh(M).catch(() => {}); }, 300);

function renderSummaryHead(M) {
  if (!M.el.summaryHead) return;
  const was = M.el.saveState?.textContent;
  M.el.saveState = h("span", { class: "save-state", "aria-live": "polite" }, M.summary ? (M.saveTimer ? was : "נשמר") : "");
  const busy = !!M.data.progress;
  const switchStyle = async (v) => {
    if (M.data.progress) return toast("Claude עוד עובד. אפשר להחליף סגנון כשיסיים.");
    const label = STYLES.find((x) => x[0] === v)[1];
    if (!(await modal({
      title: `לכתוב את הסיכום מחדש בסגנון ${label}?`, confirm: "כן, כתוב מחדש",
      body: h("div", {}, h("p", { style: "margin-top:0" }, STYLE_HINTS[v]),
        h("p", { style: "margin-bottom:0" }, "Claude יכתוב טיוטה חדשה מאפס בסגנון הזה. לגרסה הנוכחית אפשר לחזור ב\"בטל שינוי אחרון\".")),
    }))) return;
    editDetails(M, { summary_style: v });
    await flushSaves(M);
    start(M, "draft", {}, "draft", "Claude כותב טיוטה");
  };
  fill(M.el.summaryHead, icon("file"), h("h2", {}, "הסיכום"), M.el.saveState, h("span", { class: "spacer" }),
    M.summary && M.data.status !== "approved" ? stylePicker(M, switchStyle) : null,
    M.data.has_prev && M.summary ? h("button", {
      class: "btn ghost sm", disabled: busy, title: "חזרה לגרסה שלפני השינוי האחרון של Claude",
      onclick: async () => {
        await flushSaves(M);
        const r = await act(() => api.post(`${M.url}/undo`), "חזרנו לגרסה הקודמת");
        if (r) { delete M.edits.details.summary_style; reload(M); }
      },
    }, icon("undo"), "בטל שינוי אחרון") : null);
}

function editable(value, onChange, opts = {}) {
  const el = h(opts.tag || "span", {
    class: `ed ${opts.cls || ""}`, contenteditable: "plaintext-only", spellcheck: "true", "data-ph": opts.ph || "",
    oninput: () => onChange(el.textContent),
    onkeydown: (e) => {
      if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); opts.onEnter?.(); }
      if (e.key === "Backspace" && !el.textContent && opts.onEmptyBackspace) { e.preventDefault(); opts.onEmptyBackspace(); }
    },
  });
  el.textContent = value || "";
  return el;
}

function tool(ic, title, fn) {
  return h("button", { class: "btn ghost icon", title, "aria-label": title, onmousedown: (e) => e.preventDefault(), onclick: fn }, icon(ic));
}

const TONES = [["key", "חשוב"], ["decision", "הוחלט"], ["question", "פתוח"], ["warning", "שימו לב"]];

// The tasks table of the closing section: every row editable, so a task can be fixed here and not only by asking Claude.
function tasksEditor(M, it, rerender, removeTable) {
  const row = (r, ri) => h("tr", {},
    ...[0, 1, 2].map((c) => h("td", {}, editable(r[c], (v) => { r[c] = v; scheduleSave(M); }, { ph: ["משימה", "באחריות", "מועד"][c] }))),
    h("td", { class: "row-tools" }, tool("trash", "מחק משימה", () => { it.tasks.splice(ri, 1); if (!it.tasks.length) removeTable(); else rerender(); })));
  return h("div", { class: "tasks-edit" },
    h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "משימה"), h("th", {}, "באחריות"), h("th", {}, "מועד"), h("th", {}))),
      h("tbody", {}, it.tasks.map(row))),
    h("button", { class: "btn ghost sm", onclick: () => { it.tasks.push(["", "", ""]); rerender(); } }, icon("plus"), "משימה"));
}

function renderSummary(M) {
  const s = M.summary;
  M.el.summaryHead = h("div", { class: "card-head" });
  if (!s) {
    fill(M.el.summary, M.el.summaryHead, h("div", { class: "empty" },
      h("p", { style: "margin:0 0 8px" }, "הטיוטה תופיע כאן, בעיצוב של מסמך הסיכום."),
      h("p", { class: "small", style: "margin:0" }, "אפשר יהיה לערוך כל שורה, להזיז, למחוק ולסמן אחריות, או לבקש מ-Claude שינוי.")));
    renderSummaryHead(M);
    return;
  }
  const rerender = (focus) => { renderSummary(M); lockEditor(M); scheduleSave(M); if (focus) requestAnimationFrame(() => { const el = M.el.summary.querySelector(focus); if (el) { el.focus(); placeCaretEnd(el); } }); };
  const meta = h("table", { class: "meta" }, h("tbody", {}, (s.meta || []).map((row, i) => h("tr", {},
    h("td", {}, editable(row[0], (v) => { s.meta[i][0] = v; scheduleSave(M); })),
    h("td", {}, editable(row[1], (v) => { s.meta[i][1] = v; scheduleSave(M); }))))));

  const style = styleOf(M);
  const natural = style === "natural", brief = style === "brief";
  const sections = (s.sections || []).map((sec, si) => {
    const items = h("ul", { class: "bullets" });
    sec.items.forEach((it, ii) => {
      const move = (dir) => { const j = ii + dir; if (j < 0 || j >= sec.items.length) return; [sec.items[ii], sec.items[j]] = [sec.items[j], sec.items[ii]]; rerender(); };
      const remove = () => { sec.items.splice(ii, 1); rerender(); };
      const addAfter = () => { sec.items.splice(ii + 1, 0, ""); rerender(`[data-b="${si}-${ii + 1}"]`); };
      const backspace = () => { sec.items.splice(ii, 1); rerender(ii > 0 ? `[data-b="${si}-${ii - 1}"]` : null); };
      if (it && it.nested) {
        it.nested.forEach((n, ni) => {
          const bare = n && typeof n === "object" ? String(n.text ?? n.bold ?? "") : n;
          const txt = editable(bare, (v) => { if (n && typeof n === "object") n["text" in n ? "text" : "bold"] = v; else it.nested[ni] = v; scheduleSave(M); }, {
            cls: "txt", ph: "תת-בולט",
            onEnter: () => { it.nested.splice(ni + 1, 0, ""); rerender(`[data-n="${si}-${ii}-${ni + 1}"]`); },
            onEmptyBackspace: () => { it.nested.splice(ni, 1); if (!it.nested.length) sec.items.splice(ii, 1); rerender(); },
          });
          txt.dataset.n = `${si}-${ii}-${ni}`;
          const own = n && typeof n === "object" && "owner" in n
            ? editable(n.owner, (v) => { n.owner = v; scheduleSave(M); }, { cls: "owner" }) : null;
          items.append(h("li", { class: "bl sub" }, own ? h("span", { class: "txt" }, own, " ", txt) : txt, h("span", { class: "tools" },
            tool("indent", "בטל הזחה", () => { n = it.nested[ni]; it.nested.splice(ni, 1); sec.items.splice(ii + 1, 0, n); if (!it.nested.length) sec.items.splice(ii, 1); rerender(); }),
            tool("trash", "מחק", () => { it.nested.splice(ni, 1); if (!it.nested.length) sec.items.splice(ii, 1); rerender(); }))));
        });
        return;
      }
      if (it && typeof it === "object" && "sub" in it) {
        const t = editable(it.sub, (v) => { it.sub = v; scheduleSave(M); }, { cls: "txt-inner", ph: "כותרת משנה" });
        items.append(h("li", { class: "bl subhead" }, h("span", { class: "txt" }, t), h("span", { class: "tools" },
          tool("up", "הזז למעלה", () => move(-1)), tool("down", "הזז למטה", () => move(1)), tool("trash", "מחק", remove))));
        return;
      }
      if (it && it.tasks) {
        items.append(h("li", { class: "bl special-block" }, tasksEditor(M, it, () => rerender(), remove)));
        return;
      }
      if (it && typeof it === "object" && "quote" in it) {
        items.append(h("li", { class: "bl quote" }, h("span", { class: "txt" },
          editable(it.quote, (v) => { it.quote = v; scheduleSave(M); }, { tag: "div", ph: "ציטוט" }),
          editable(it.who, (v) => { it.who = v; scheduleSave(M); }, { tag: "div", cls: "who", ph: "מי אמר" })),
        h("span", { class: "tools" }, tool("up", "הזז למעלה", () => move(-1)), tool("down", "הזז למטה", () => move(1)), tool("trash", "מחק", remove))));
        return;
      }
      if (it && typeof it === "object" && "callout" in it) {
        const tone = h("select", { class: "tone", "aria-label": "סוג ההדגשה", onchange: (e) => { it.tone = e.target.value; rerender(); } },
          TONES.map(([v, l]) => h("option", { value: v, selected: (it.tone || "key") === v }, l)));
        items.append(h("li", { class: `bl callout tone-${it.tone || "key"}` }, tone,
          h("span", { class: "txt" }, editable(it.callout, (v) => { it.callout = v; scheduleSave(M); }, { ph: "הדבר שכדאי לזכור" })),
          h("span", { class: "tools" }, tool("up", "הזז למעלה", () => move(-1)), tool("down", "הזז למטה", () => move(1)), tool("trash", "מחק", remove))));
        return;
      }
      if (it && (it.table || it.image)) {
        items.append(h("li", { class: "bl special" }, h("span", { class: "txt" }, it.table ? `טבלה (${it.table.rows.length} שורות), תיכנס למסמך כמו שהיא` : `תמונה: ${it.caption || ""}`),
          h("span", { class: "tools" }, tool("trash", "מחק", remove))));
        return;
      }
      const isOwner = it && typeof it === "object" && "owner" in it;
      const isBy = it && typeof it === "object" && "by" in it;  // a step of the brief style: the task, then who it is on
      const isBold = it && typeof it === "object" && "bold" in it;
      const isPara = it && typeof it === "object" && "p" in it;
      const key = isOwner || isBy ? "text" : isPara ? "p" : "bold";
      const now = () => (typeof sec.items[ii] === "string" ? sec.items[ii] : it[key]) || "";  // what is written there now
      const whole = () => (isBy && it.by ? `${now()} - ${it.by}` : now());  // who it is on stays in the line
      const setText = (v) => { if (typeof it === "string") sec.items[ii] = v; else it[key] = v; scheduleSave(M); };
      const txt = editable(now(), setText, { cls: "txt-inner", ph: isPara ? "פסקה" : isBy ? "המשימה" : "בולט", onEnter: addAfter, onEmptyBackspace: backspace });
      txt.dataset.b = `${si}-${ii}`;
      const line = h("span", { class: "txt" },
        isOwner ? editable(it.owner, (v) => { it.owner = v; scheduleSave(M); }, { cls: "owner", ph: "תווית" }) : null,
        isOwner ? " " : null, txt,
        isBy ? h("span", { class: "by" }, " - ", editable(it.by, (v) => { it.by = v; scheduleSave(M); }, { cls: "owner", ph: "אחראי" })) : null);
      const step = brief && si === s.sections.length - 1;
      const label = brief ? "נושא:" : "באחריותנו";
      items.append(h("li", { class: `bl ${isBold ? "boldline" : ""} ${isPara ? "para" : ""}` }, line, h("span", { class: "tools" },
        tool("owner", isBy ? "הסר את האחראי" : isOwner ? (brief ? "הסר את התווית" : "הסר אחריות") : step ? "הוסף אחראי בסוף השורה"
          : brief ? "הוסף תווית מודגשת בתחילת השורה" : "סמן אחריות (באחריותנו / באחריות...)", () => {
          sec.items[ii] = isOwner || isBy ? now() : step ? { text: now(), by: "Surpass" } : { owner: label, text: now() }; rerender();
        }),
        brief || isPara ? tool("file", isPara ? "הפוך לבולט" : "הפוך לפסקה בלי בולט", () => { sec.items[ii] = isPara ? now() : { p: whole() }; rerender(); }) : null,
        tool("bold", isBold ? "בטל הדגשה" : "הדגש את כל השורה", () => { sec.items[ii] = isBold ? now() : { bold: whole() }; rerender(); }),
        brief ? null : tool("indent", "הזח (תת-בולט)", () => {
          const prevIt = sec.items[ii - 1];
          if (prevIt && prevIt.nested) { prevIt.nested.push(now()); sec.items.splice(ii, 1); } else sec.items[ii] = { nested: [now()] };
          rerender();
        }),
        tool("up", "הזז למעלה", () => move(-1)),
        tool("down", "הזז למטה", () => move(1)),
        tool("trash", "מחק", remove))));
    });
    const moveSec = (dir) => { const j = si + dir; if (j < 0 || j >= s.sections.length) return; [s.sections[si], s.sections[j]] = [s.sections[j], s.sections[si]]; rerender(); };
    const kindLabel = { tldr: "בקצרה", part: "חלק בשיחה", highlights: "הדברים החשובים" }[sec.kind];
    return h("div", { class: `sec ${sec.kind ? `kind-${sec.kind}` : ""}`, "data-s": si },
      h("div", { class: "sec-head" },
        natural || brief ? null : h("span", { class: "sec-num num" }, `${si + 1}.`),
        editable(sec.title, (v) => { sec.title = v; scheduleSave(M); }, { cls: "sec-title", ph: "כותרת הסעיף" }),
        sec.kind === "part" ? editable(sec.time, (v) => { sec.time = v; scheduleSave(M); }, { cls: "sec-time ltr", ph: "00:00-05:00" }) : null,
        kindLabel && sec.kind !== "part" ? h("span", { class: "pill" }, kindLabel) : null,
        h("span", { class: "tools" },
          tool("up", "הזז סעיף למעלה", () => moveSec(-1)),
          tool("down", "הזז סעיף למטה", () => moveSec(1)),
          tool("trash", "מחק סעיף", async () => {
            if (await modal({ title: "למחוק את הסעיף?", body: h("p", {}, `"${sec.title}" וכל הבולטים שבו.`), confirm: "מחק", danger: true })) { s.sections.splice(si, 1); rerender(); }
          }))),
      items,
      h("button", { class: "btn ghost sm add-line", onclick: () => { sec.items.push(""); rerender(`[data-b="${si}-${sec.items.length - 1}"]`); } }, icon("plus"), "בולט"));
  });

  fill(M.el.summary, M.el.summaryHead, h("div", { class: `doc ${natural || brief ? style : ""}` },
    h("div", { class: "doc-title" }, { technical: "סיכום פגישה טכני", natural: "סיכום שיחה" }[style] || "סיכום פגישה"),
    editable(s.subtitle, (v) => { s.subtitle = v; scheduleSave(M); }, { tag: "div", cls: "doc-sub", ph: "שם הפגישה | לקוח" }),
    meta, ...sections,
    h("button", {
      class: "btn sm", style: "margin-top:24px",
      onclick: () => { const at = Math.max(0, s.sections.length - 1); s.sections.splice(at, 0, { title: "", items: [""] }); rerender(`[data-s="${at}"] .sec-title`); },
    }, icon("plus"), "סעיף חדש (לפני הסעיף האחרון)")));
  renderSummaryHead(M);
}

function placeCaretEnd(el) {
  const r = document.createRange();
  r.selectNodeContents(el);
  r.collapse(false);
  const sel = getSelection();
  sel.removeAllRanges();
  sel.addRange(r);
}

/* ----- approval: the Word, the PDF and the sources ----- */
function renderFinish(M) {
  const d = M.data;
  M.el.cleanup.classList.add("hidden");
  if (!M.summary) { M.el.finish.classList.add("hidden"); return; }
  M.el.finish.classList.remove("hidden");
  const busy = !!d.progress;
  const docx = d.docx_path;
  const pdf = d.pdf_path;
  const docRow = docx ? h("div", { class: "stack", style: "gap:6px" },
    h("div", { class: "row small" }, icon("file"), h("span", { class: "ltr muted", style: "word-break:break-all" }, pdf || docx)),
    h("div", { class: "row" },
      pdf ? h("button", { class: "btn sm", onclick: () => openPath(pdf) }, icon("open"), "פתח PDF") : null,
      h("button", { class: "btn sm" + (pdf ? " ghost" : ""), onclick: () => openPath(docx) }, icon("open"), "פתח ב-Word"),
      h("button", { class: "btn sm ghost", onclick: () => (d.out_dir ? openPath(d.out_dir) : openPath(pdf || docx, true)) }, icon("folder"), "תיקיית הפגישה"),
      h("button", {
        class: "btn sm ghost", title: d.out_dir || docx,
        onclick: () => navigator.clipboard.writeText(d.out_dir || docx).then(() => toast("הנתיב הועתק"), () => toast("לא הצלחתי להעתיק")),
      }, "העתק נתיב")),
    pdf ? h("p", { class: "muted small", style: "margin:0" }, "לאור וללקוח שולחים את ה-PDF. הוא נוצר מחדש בכל עדכון של קובץ ה-Word.") : null,
    d.pdf_error ? h("div", { class: "banner warn" }, icon("alert"), h("div", {}, h("b", {}, "ה-PDF לא נוצר"), h("p", {}, d.pdf_error))) : null,
    d.docx_edited ? h("div", { class: "banner info" }, icon("alert"), h("div", {}, h("b", {}, "קובץ ה-Word תוקן ידנית אחרי שהכלי בנה אותו"),
      h("p", {}, "בעדכון הבא הגרסה הידנית תישמר בתיקייה \"גרסאות קודמות\". כדי שהתיקונים ייכנסו גם לסיכום כאן, אפשר לצרף את הקובץ בתיבה \"תיקונים עם Claude\"."))) : null) : null;

  const exportBtn = h("button", {
    class: "btn", disabled: busy, onclick: async (e) => {
      e.currentTarget.disabled = true;
      await flushSaves(M);
      updateMeeting(M, { ...M.data, progress: { stage: "export", pct: null, message: "בונה את קובצי ה-Word וה-PDF" } });
      await act(() => api.post(`${M.url}/export`), "המסמך נשמר");
      reload(M);
    },
  }, icon("fileDown"), docx ? "עדכן את ה-Word וה-PDF" : "ייצא ל-Word ול-PDF");

  const body = [];
  if (d.status !== "approved") {
    // same rule as the export: the folder, else the client's folder (an internal meeting can go to "כללי")
    const noPlace = !d.details.folder && !d.details.client && d.details.meeting_type !== "internal";
    const why = busy ? "אפשר לאשר כשהפעולה שרצה עכשיו תסתיים." : noPlace ? "כדי לאשר צריך לבחור לקוח או תיקייה בפרטי הפגישה (למעלה), כדי לדעת לאיזו תיקייה לשמור." : "";
    body.push(
      h("p", { class: "muted", style: "margin:0" }, "כשהסיכום מוכן, מאשרים. הכלי שומר בתיקייה של הפגישה את ה-Word וה-PDF, ולידם בתיקייה \"מקורות\" תיעוד מלא של כל מה שנאמר והתמלול. שום דבר לא נמחק, וגם אחרי האישור אפשר לתקן."),
      docRow,
      h("div", { class: "row" },
        h("button", {
          class: "btn primary", disabled: !!why, title: why || null,
          onclick: async (e) => {
            e.currentTarget.disabled = true;
            await flushSaves(M);
            start(M, "approve", {}, "approve", "בונה את קובצי ה-Word וה-PDF");
          },
        }, icon("check"), "אשר את הסיכום"), exportBtn),
      why ? h("p", { class: "muted small", style: "margin:0" }, why) : null);
  } else {
    if (d.docx_stale) exportBtn.classList.add("primary");
    body.push(
      h("div", { class: "row" }, h("span", { class: "pill ok" }, icon("check"), "אושר"), h("span", { class: "muted small num" }, (d.approved_at || "").replace(/^(\d+)-(\d+)-(\d+)T(\d+:\d+).*$/, "$3.$2.$1, $4"))),
      docRow,
      d.docx_stale ? h("div", { class: "banner warn" }, icon("alert"), h("div", {},
        h("b", {}, "הסיכום השתנה אחרי שקובץ ה-Word נוצר"), h("p", {}, "לחיצה על \"עדכן את ה-Word וה-PDF\" מעדכנת אותו לפני שליחה."))) : null,
      h("div", { class: "row" }, exportBtn,
        h("button", {
          class: "btn ghost", disabled: busy, title: "מחזיר את הסיכום לעריכה. הקבצים שנשמרו נשארים עד האישור הבא",
          onclick: async () => { const r = await act(() => api.post(`${M.url}/reopen`), "הסיכום חזר לעריכה"); if (r) reload(M); },
        }, icon("undo"), "חזור לעריכה")),
      recordBox(M));
    if ((d.new_lessons || []).length) {
      body.push(h("div", { class: "lessons-new" }, h("b", {}, "מה למדתי מהתיקונים שלך:"),
        h("ul", {}, d.new_lessons.map((l) => h("li", {}, l))), h("a", { href: "#/lessons", class: "small" }, "כל הלקחים")));
    }
    body.push(emailBox(M));
    renderCleanup(M);
  }
  fill(M.el.finish, h("div", { class: "card-head" }, icon("check"), h("h2", {}, d.status === "approved" ? "הסיכום אושר" : "אישור")),
    h("div", { class: "card-body finish" }, ...body));
}

/* ----- the sources: the full record of the conversation and the transcript ----- */
function recordBox(M) {
  const d = M.data;
  const write = (rewrite) => async () => {
    const r = await act(() => api.post(`${M.url}/record`, { rewrite }));
    if (r) reload(M);
  };
  const files = h("div", { class: "row" },
    d.record_path || d.record_pdf ? h("button", { class: "btn sm", onclick: () => openPath(d.record_pdf || d.record_path) }, icon("open"), "פתח את התיעוד המלא") : null,
    d.transcript_path ? h("button", { class: "btn sm ghost", onclick: () => openPath(d.transcript_path) }, icon("open"), "פתח את התמלול המלא") : null);
  const out = [h("h3", {}, "מקורות: כל מה שנאמר בשיחה")];
  if (d.record_progress) {
    out.push(h("div", { class: "banner info", "aria-live": "polite" }, icon("loader", "spin"), h("div", {},
      h("b", {}, "התיעוד המלא נכתב ברקע"), h("p", {}, `${d.record_progress}. אפשר להמשיך לעבוד על הסיכום בינתיים, או לצאת מהדף.`))), files);
  } else if (d.record_error) {
    out.push(h("div", { class: "banner warn" }, icon("alert"), h("div", { style: "flex:1" }, h("b", {}, "התיעוד המלא לא נכתב"), h("p", {}, d.record_error)),
      h("button", { class: "btn sm", onclick: write(false) }, icon("refresh"), "לנסות שוב")), files);
  } else if (d.record_path) {
    out.push(h("p", { class: "muted small", style: "margin:0" }, "מסמך פנימי עם כל מה שנאמר, לפי הסדר, ולידו התמלול. נשמרים בתיקייה \"מקורות\" של הפגישה גם אחרי שמוחקים את ההקלטות."), files,
      h("div", { class: "row" }, h("button", {
        class: "btn sm ghost", disabled: !!d.progress, onclick: async () => {
          if (await modal({ title: "לכתוב את התיעוד המלא מחדש?", confirm: "כתוב מחדש", body: h("p", { style: "margin:0" }, "Claude יכתוב אותו מההתחלה, לפי התמלול וההערות. המסמך הקיים יוחלף.") })) write(true)();
        },
      }, icon("refresh"), "כתוב מחדש")));
  } else {
    out.push(h("p", { class: "muted small", style: "margin:0" }, "Claude יכול לכתוב מסמך פנימי עם כל מה שנאמר בשיחה, לפי הסדר, שיישמר ליד הסיכום."), files,
      h("div", { class: "row" }, h("button", { class: "btn sm", onclick: write(false) }, icon("sparkles"), "כתוב תיעוד מלא")));
  }
  return h("div", { class: "stack", style: "gap:8px" }, ...out);
}

/* ----- deleting the recordings: after the approval, separate from it, and only if the user wants to ----- */
function renderCleanup(M) {
  const d = M.data;
  const media = d.media || [];
  const card = M.el.cleanup;
  if (!media.length && !d.purged) { card.classList.add("hidden"); return; }
  card.classList.remove("hidden");
  const total = media.reduce((a, f) => a + f.size, 0);
  const head = h("div", { class: "card-head" }, icon("trash"), h("h2", {}, "מחיקת קבצים"), media.length ? h("span", { class: "muted small" }, "לא חובה") : null);
  const purgedLine = d.purged && d.purged.files.length ? h("div", { class: "row" },
    h("span", { class: "pill ok" }, icon("trash"), `נמחקו ${d.purged.files.length} קבצים, התפנו ${fmtSize(d.purged.freed)}`)) : null;
  if (!media.length) return fill(card, head, h("div", { class: "card-body finish" }, purgedLine,
    h("p", { class: "muted small", style: "margin:0" }, "התמלול, ההערות, הסיכום והמקורות נשארו.")));
  if (d.cleanup_skipped) {
    return fill(card, head, h("div", { class: "card-body finish" }, purgedLine,
      h("div", { class: "row" }, h("span", { class: "muted", style: "flex:1" }, `ההקלטות והתמונות נשמרות (${fmtSize(total)}).`),
        h("button", { class: "btn sm", onclick: async () => { if (await act(() => api.post(`${M.url}/cleanup-skip`, { skip: false }))) reload(M); } }, "בכל זאת למחוק..."))));
  }
  M.unticked = M.unticked || new Set();  // survives redraws
  const wait = d.record_progress ? "התיעוד המלא עוד נכתב ונעזר בקבצים האלה. אפשר למחוק כשיסתיים." : d.progress ? "אפשר למחוק כשהפעולה שרצה עכשיו תסתיים." : "";
  const picked = () => media.filter((f) => !M.unticked.has(f.path));
  const size = () => picked().reduce((a, f) => a + f.size, 0);
  const btn = h("button", { class: "btn danger", disabled: !!wait, title: wait || null }, icon("trash"), h("span", {}, ""));
  const label = () => { btn.lastChild.textContent = picked().length ? `מחק קבצים מסומנים (${fmtSize(size())})` : "מחק קבצים מסומנים"; btn.disabled = !!wait || !picked().length; };
  const rows = media.map((f) => h("tr", {},
    h("td", { style: "width:28px" }, h("input", {
      type: "checkbox", checked: !M.unticked.has(f.path), "aria-label": f.label,
      onchange: (e) => { if (e.target.checked) M.unticked.delete(f.path); else M.unticked.add(f.path); label(); },
    })),
    h("td", {}, h("div", {}, f.label), h("div", { class: "path ltr" }, f.path)),
    h("td", { class: "num", style: "white-space:nowrap" }, fmtSize(f.size)),
    h("td", {}, h("button", { class: "btn ghost icon", title: "הצג בתיקייה", "aria-label": "הצג בתיקייה", onclick: () => openPath(f.path, true) }, icon("folder")))));
  label();
  btn.onclick = async () => {
    const files = picked();
    if (!files.length) return;
    const ok = await modal({
      title: "למחוק את הקבצים לצמיתות?", confirm: `מחק ${fmtSize(size())}`, danger: true,
      body: h("div", {}, h("p", { style: "margin-top:0" }, "הקבצים יימחקו לגמרי (לא לסל המיחזור). התמלול, ההערות, הסיכום והמקורות נשארים."),
        d.docx_stale ? h("p", { class: "bad-text" }, "שים לב: הסיכום השתנה אחרי שקובץ ה-Word נוצר, והוא עוד לא עודכן.") : null,
        !d.record_path && !d.record_pdf ? h("p", { class: "bad-text" }, "שים לב: עוד אין תיעוד מלא של הפגישה. אחרי המחיקה אפשר לכתוב אותו רק מהתמלול, בלי התמונות.") : null,
        h("ul", { class: "small" }, files.map((f) => h("li", {}, `${f.label} (${fmtSize(f.size)})`)))),
    });
    if (!ok) return;
    const r = await act(() => api.post(`${M.url}/purge`, { paths: files.map((f) => f.path) }));
    if (!r) return;
    const left = files.length - r.deleted.length;
    toast(`נמחקו ${r.deleted.length} קבצים, התפנו ${fmtSize(r.freed) || "0"}${left ? `. ${left} לא נמחקו, כנראה כי הם פתוחים` : ""}`, left ? 7000 : 3200);
    reload(M);
  };
  fill(card, head, h("div", { class: "card-body finish" },
    h("p", { class: "muted", style: "margin:0" }, "הסיכום אושר ושמור. כשכל התיקונים נגמרו אפשר למחוק את ההקלטות, צילומי המסך והשמע המפוענח כדי לפנות מקום. אפשר גם להשאיר, או לחזור לזה בפעם אחרת."),
    purgedLine,
    h("table", { class: "files" }, h("tbody", {}, rows)),
    h("div", { class: "row" }, btn,
      h("button", { class: "btn ghost", onclick: async () => { if (await act(() => api.post(`${M.url}/cleanup-skip`, { skip: true }), "הקבצים נשארים")) reload(M); } }, "השאר את הקבצים")),
    wait ? h("p", { class: "muted small", style: "margin:0" }, wait) : null));
}

function emailBox(M) {
  const d = M.data;
  const s = window.__settings || {};
  const busy = d.progress?.stage === "email";
  return h("div", { class: "stack", style: "gap:8px" },
    h("h3", {}, `טיוטה ל${s.reviewer_name || "אור"} לבדיקה`),
    d.email_body ? h("div", { class: "msg claude", style: "max-width:100%;justify-self:stretch" }, h("span", { class: "who" }, "נוצרה טיוטה ב-Outlook (לא נשלחה). צריך לצרף את ה-PDF ידנית."), d.email_body) : null,
    h("div", { class: "row" }, h("button", {
      class: "btn", disabled: !!d.progress, onclick: async () => {
        const ok = await modal({
          title: "ליצור טיוטה ב-Outlook?", confirm: "צור טיוטה",
          body: h("p", { style: "margin:0" }, `Claude ייצור טיוטה (בלי לשלוח) אל ${s.reviewer_name || "אור"} (${s.reviewer_email || ""}), בסגנון שלך. את ה-PDF מצרפים ידנית.`),
        });
        if (ok) start(M, "email", {}, "email", "Claude כותב טיוטה ב-Outlook");
      },
    }, busy ? icon("loader", "spin") : icon("mail"), d.email_body ? "צור טיוטה נוספת" : "צור טיוטה ב-Outlook")));
}

/* ================= STORAGE ================= */
async function Storage(here) {
  const draw = async () => {
    const s = await api.get("/api/storage");
    if (!here()) return;
    const mediaTotal = s.meetings.reduce((a, m) => a + m.media.reduce((b, f) => b + f.size, 0), 0) + s.loose.reduce((a, r) => a + r.size, 0);
    fill($app, h("div", { class: "stack" },
      h("div", { class: "page-head" }, h("div", {},
        h("h1", {}, "איפה הקבצים נשמרים"),
        h("p", { class: "lead", style: "margin:8px 0 0" }, "כל מה שהכלי יוצר או משתמש בו, עם הגודל והמיקום. קבצי מדיה (וידאו, שמע ותמונות) אפשר למחוק אחרי שהסיכום אושר, בדף הפגישה או כאן. הסיכום, המקורות, התמלול וההערות נשארים תמיד."))),
      h("div", { class: "card" },
        h("div", { class: "card-head" }, icon("drive"), h("h2", {}, "תיקיות"), h("span", { class: "spacer" }),
          h("span", { class: "pill neutral num" }, `מדיה שאפשר למחוק: ${fmtSize(mediaTotal)}`)),
        h("table", { class: "files" }, h("tbody", {}, s.locations.map((l) => h("tr", {},
          h("td", {}, l.label), h("td", { class: "path ltr" }, l.path), h("td", { class: "num", style: "white-space:nowrap" }, l.size == null ? "" : fmtSize(l.size)),
          h("td", {}, l.size == null ? null : h("button", { class: "btn sm", onclick: () => openPath(l.path) }, icon("folder"), "פתח"))))))),
      h("div", { class: "card" },
        h("div", { class: "card-head" }, icon("file"), h("h2", {}, "לפי פגישה")),
        s.meetings.length ? h("table", { class: "files" },
          h("thead", {}, h("tr", {}, h("th", {}, "פגישה"), h("th", {}, "ההקלטה המקורית"), h("th", {}, "קבצי עבודה"), h("th", {}, "סיכום ותמלול"), h("th", {}, ""))),
          h("tbody", {}, s.meetings.map((m) => storageRow(m, draw)))) : h("div", { class: "empty" }, "אין פגישות.")),
      s.loose.length ? h("div", { class: "card" },
        h("div", { class: "card-head" }, icon("video"), h("h2", {}, "הקלטות שלא שויכו לפגישה")),
        h("table", { class: "files" }, h("tbody", {}, s.loose.map((r) => h("tr", {},
          h("td", {}, h("div", {}, r.backup ? "שמע גיבוי" : "הקלטת מסך", " ", h("span", { class: "num" }, `${fmtDay(r.end)} ${fmtTime(r.end)}`)), h("div", { class: "path ltr" }, r.path)),
          h("td", { class: "num" }, fmtSize(r.size)),
          h("td", {}, h("div", { class: "row", style: "justify-content:flex-end" },
            h("button", { class: "btn ghost icon", title: "הצג בתיקייה", "aria-label": "הצג בתיקייה", onclick: () => openPath(r.path, true) }, icon("folder")),
            h("button", {
              class: "btn danger sm", onclick: async () => {
                if (!(await modal({ title: "למחוק את ההקלטה?", danger: true, confirm: `מחק ${fmtSize(r.size)}`, body: h("p", { class: "ltr", style: "margin:0;word-break:break-all" }, r.path) }))) return;
                const x = await act(() => api.post("/api/delete-recording", { path: r.path }));
                if (x) { toast(`התפנו ${fmtSize(x.freed)}`); draw(); }
              },
            }, icon("trash"), "מחק")))))))) : null));
  };
  await draw();
}

function storageRow(m, redraw) {
  const mediaSize = m.media.reduce((a, f) => a + f.size, 0);
  const keptSize = m.kept.reduce((a, f) => a + f.size, 0);
  return h("tr", {},
    h("td", {}, h("a", { href: `#/m/${m.id}` }, m.subject || `פגישה ${m.date}`), h("div", { class: "row small" }, statusPill(m), h("span", { class: "muted num" }, m.date)),
      h("div", { class: "path ltr" }, m.out_dir || m.folder)),
    ...["recording", "work"].map((kind) => {
      const files = m.media.filter((f) => f.kind === kind);
      const size = files.reduce((a, f) => a + f.size, 0);
      return h("td", { class: "num" }, files.length
        ? h("div", { title: files.map((f) => `${f.label}: ${f.path}`).join("\n") }, fmtSize(size),
          kind === "recording" ? h("div", { class: "muted small" }, files.map((f) => f.label).join(", ")) : null)
        : h("span", { class: "muted small" }, kind === "work" && m.purged_info ? "נמחקו" : "אין"));
    }),
    h("td", { class: "num" }, h("details", {}, h("summary", {}, fmtSize(keptSize)),
      h("ul", { class: "small", style: "margin:4px 0;padding-inline-start:16px" }, m.kept.map((f) => h("li", {}, `${f.label}: ${fmtSize(f.size)}`))))),
    h("td", {}, h("div", { class: "row", style: "justify-content:flex-end" },
      h("button", { class: "btn ghost icon", title: "פתח את תיקיית הפגישה", "aria-label": "פתח את תיקיית הפגישה", onclick: () => openPath(m.out_dir || m.folder) }, icon("folder")),
      m.media.length && m.status !== "recording" ? h("button", {
        class: "btn danger sm", disabled: !!m.progress || !!m.record, onclick: async () => {
          const warn = m.status !== "approved" ? h("p", { style: "color:var(--bad);margin-top:0" }, "הסיכום של הפגישה הזו עוד לא אושר. אחרי המחיקה אי אפשר לתמלל מחדש או לבדוק בהקלטה.") : null;
          if (!(await modal({
            title: "למחוק את קבצי המדיה?", danger: true, confirm: `מחק ${fmtSize(mediaSize)}`,
            body: h("div", {}, warn, h("ul", { class: "small" }, m.media.map((f) => h("li", {}, `${f.label} (${fmtSize(f.size)})`)))),
          }))) return;
          const r = await act(() => api.post(`/api/meetings/${m.id}/purge`, { paths: m.media.map((f) => f.path) }));
          if (r) { toast(`התפנו ${fmtSize(r.freed)}`); redraw(); }
        },
      }, icon("trash"), m.media.every((f) => f.kind === "recording") ? "מחק הקלטה" : "מחק מדיה") : null)));
}

/* ================= LESSONS & SETTINGS ================= */
async function Lessons(here) {
  const [l, lb, lt, ln, st, gl, models] = await Promise.all([api.get("/api/lessons"), api.get("/api/lessons?style=brief"), api.get("/api/lessons?style=technical"),
    api.get("/api/lessons?style=natural"), api.get("/api/state"), api.get("/api/glossary"), api.get("/api/models")]);
  if (!here()) return;
  const areaB = h("textarea", { class: "input", style: "min-height:160px", placeholder: "עוד אין לקחים לסיכומים תמציתיים." });
  areaB.value = lb.text;
  const areaT = h("textarea", { class: "input", style: "min-height:200px", placeholder: "עוד אין לקחים לסיכומים טכניים." });
  areaT.value = lt.text;
  const areaN = h("textarea", { class: "input", style: "min-height:160px", placeholder: "עוד אין לקחים לסיכומים טבעיים." });
  areaN.value = ln.text;
  const glArea = h("textarea", { class: "input", style: "min-height:160px", placeholder: "Creatio = קריא אישו, קריאטיו" });
  glArea.value = gl.text;
  const area = h("textarea", { class: "input", style: "min-height:320px", placeholder: "עוד אין לקחים. הם נוספים כשמאשרים סיכום אחרי תיקונים." });
  area.value = l.text;
  const s = st.settings;
  const f = (key, label, attrs = {}) => h("label", { class: "field" }, h("span", {}, label),
    h("input", { class: "input", value: s[key] ?? "", "data-k": key, ...attrs }));
  const form = h("div", { class: "card-body stack", style: "gap:16px" },
    h("div", { class: "grid2" }, f("user_name", "השם שלך (כך יסומן בתמלול)"),
      h("label", { class: "field" }, h("span", {}, "לקוח ברירת מחדל"),
        h("select", { class: "input", "data-k": "default_client" }, st.clients.map((c) => h("option", { value: c, selected: c === s.default_client }, c))))),
    h("div", { class: "grid2" }, f("reviewer_name", "מי בודק את הסיכומים"), f("reviewer_email", "המייל שלו", { class: "input ltr" })),
    h("div", { class: "grid2" }, f("frame_interval_sec", "תמונה מהווידאו כל כמה שניות", { type: "number", min: 5, max: 120 }),
      f("claude_model", "מודל Claude (ריק: ברירת המחדל של Claude Code)", { class: "input ltr", placeholder: "opus / sonnet" })),
    h("label", { class: "field" }, h("span", {}, "מודל התמלול"),
      h("select", { class: "input", "data-k": "whisper_model" }, models.map((m) =>
        h("option", { value: m.id, selected: m.id === s.whisper_model }, m.label + (m.cached ? "" : " (לא הורד עדיין)"))))),
        h("label", { class: "field" }, h("span", {}, "הסגנון שבו מתחיל סיכום של פגישה עם לקוח (אפשר להחליף בכל פגישה)"),
      h("select", { class: "input", "data-k": "default_client_style" }, STYLES.filter(([v]) => ["formal", "brief"].includes(v)).map(([v, label]) =>
        h("option", { value: v, selected: v === (s.default_client_style || "formal") }, label)))),
    h("label", { class: "row", style: "align-items:flex-start;flex-wrap:nowrap" },
      h("input", { type: "checkbox", "data-k": "auto_record", checked: s.auto_record !== false, style: "accent-color:var(--accent);width:16px;height:16px;margin-top:4px" }),
      h("span", {}, h("b", {}, "לכתוב תיעוד מלא אחרי כל אישור"), h("br"),
        h("span", { class: "muted small" }, "מסמך פנימי עם כל מה שנאמר, בתיקייה \"מקורות\" של הפגישה. בלי הסימון נשמר שם רק התמלול, ואפשר לבקש את התיעוד בדף הפגישה."))),
    h("label", { class: "row", style: "align-items:flex-start;flex-wrap:nowrap" },
      h("input", { type: "checkbox", "data-k": "live_transcribe", checked: !!s.live_transcribe, style: "accent-color:var(--accent);width:16px;height:16px;margin-top:4px" }),
      h("span", {}, h("b", {}, "לתמלל כבר בזמן ההקלטה"), h("br"),
        h("span", { class: "muted small" }, "התמלול מוכן כמעט מיד בסוף הפגישה, אבל מודל התמלול מעמיס על המחשב בזמן הפגישה. בלי הסימון הכלי שואל אחרי \"סיימתי\" אם להתחיל את התמלול. הוא מתחיל רק כשמאשרים ולוקח בערך שליש מאורך ההקלטה (פגישה של שעה: כ-20 דקות). כל עיבוד אחר מחכה גם הוא לסוף ההקלטה."))),
    h("div", { class: "row" }, h("button", {
      class: "btn primary", onclick: async () => {
        const vals = {};
        form.querySelectorAll("[data-k]").forEach((el) => {
          vals[el.dataset.k] = el.type === "checkbox" ? el.checked : el.type === "number" ? Number(el.value) : el.value;
        });
        const r = await act(() => api.put("/api/settings", vals), "ההגדרות נשמרו");
        if (r) window.__settings = r;
      },
    }, icon("check"), "שמור הגדרות")));
  const sc = await api.get("/api/shortcuts").catch(() => ({}));
  if (!here()) return;
  const scRow = (kind, label, hint) => h("label", { class: "row", style: "align-items:flex-start;flex-wrap:nowrap" },
    h("input", {
      type: "checkbox", checked: !!sc[kind], style: "accent-color:var(--accent);width:16px;height:16px;margin-top:4px",
      onchange: async (e) => { const r = await act(() => api.post("/api/shortcuts", { kind, on: e.target.checked })); if (r) toast(r[kind] ? "נוצר" : "הוסר"); else e.target.checked = !e.target.checked; },
    }),
    h("span", {}, h("b", {}, label), h("br"), h("span", { class: "muted small" }, hint)));
  form.append(h("div", { class: "stack", style: "gap:8px;padding-top:8px;border-top:1px solid var(--line)" },
    scRow("startup", "להפעיל את הכלי ברקע בכל כניסה ל-Windows", "כך כל הקלטה חדשה נבדקת מיד וקופצת התראה אם אין בה שמע, גם כשהמסכם לא פתוח."),
    scRow("desktop", "קיצור דרך בשולחן העבודה", "פותח את המסכם בדפדפן (ומפעיל אותו אם הוא לא רץ).")));
  fill($app, h("div", { class: "stack", style: "max-width:900px" },
    h("div", { class: "page-head" }, h("div", {}, h("h1", {}, "לקחים מהתיקונים שלך"),
      h("p", { class: "lead", style: "margin:8px 0 0" }, "כל פעם שמאשרים סיכום אחרי שתיקנת אותו, Claude משווה בין הטיוטה שלו לגרסה שלך ומוסיף כאן לקחים כלליים. הם נכנסים לכל טיוטה הבאה, לפני הכללים של הסקיל. אפשר לערוך ולמחוק בחופשיות."))),
    h("div", { class: "card" },
      h("div", { class: "card-head" }, icon("book"), h("h2", {}, "לקחים לסיכומים פורמליים (ללקוח)"), h("span", { class: "spacer" }), h("span", { class: "path ltr small muted" }, l.path)),
      h("div", { class: "card-body stack", style: "gap:16px" },
        h("p", { class: "muted small", style: "margin:0" }, "לקחים נשמרים לפי לקוח: קבוצה שבכותרת שלה כתוב [לקוח: X] נכנסת רק לסיכומים של X. קבוצה בלי התגית נכנסת לכל הלקוחות."),
        area,
        h("div", { class: "row" }, h("button", { class: "btn primary", onclick: () => act(() => api.put("/api/lessons", { text: area.value, style: "formal" }), "הלקחים נשמרו") }, icon("check"), "שמור לקחים")))),
    h("div", { class: "card" },
      h("div", { class: "card-head" }, icon("book"), h("h2", {}, "לקחים לסיכומים תמציתיים (על פי אור)"), h("span", { class: "spacer" }), h("span", { class: "path ltr small muted" }, lb.path)),
      h("div", { class: "card-body stack", style: "gap:16px" }, areaB,
        h("div", { class: "row" }, h("button", { class: "btn primary", onclick: () => act(() => api.put("/api/lessons", { text: areaB.value, style: "brief" }), "הלקחים נשמרו") }, icon("check"), "שמור לקחים")))),
    h("div", { class: "card" },
      h("div", { class: "card-head" }, icon("book"), h("h2", {}, "לקחים לסיכומים טכניים (לצוות)"), h("span", { class: "spacer" }), h("span", { class: "path ltr small muted" }, lt.path)),
      h("div", { class: "card-body stack", style: "gap:16px" }, areaT,
        h("div", { class: "row" }, h("button", { class: "btn primary", onclick: () => act(() => api.put("/api/lessons", { text: areaT.value, style: "technical" }), "הלקחים נשמרו") }, icon("check"), "שמור לקחים")))),
    h("div", { class: "card" },
      h("div", { class: "card-head" }, icon("book"), h("h2", {}, "לקחים לסיכומים טבעיים (מהלך השיחה)"), h("span", { class: "spacer" }), h("span", { class: "path ltr small muted" }, ln.path)),
      h("div", { class: "card-body stack", style: "gap:16px" }, areaN,
        h("div", { class: "row" }, h("button", { class: "btn primary", onclick: () => act(() => api.put("/api/lessons", { text: areaN.value, style: "natural" }), "הלקחים נשמרו") }, icon("check"), "שמור לקחים")))),
    h("div", { class: "card" },
      h("div", { class: "card-head" }, icon("search"), h("h2", {}, "מילון מונחים לתמלול"), h("span", { class: "spacer" }), h("span", { class: "path ltr small muted" }, gl.path)),
      h("div", { class: "card-body stack", style: "gap:16px" },
        h("p", { class: "muted small", style: "margin:0" }, "שמות ומונחים שהתמלול טועה בהם. Claude מוסיף לכאן אחרי כל בדיקת תמלול, והם נכנסים לתמלול הבא (כדי שיזהה אותם) ולבדיקה הבאה. שורה לכל מונח: הכתיב הנכון = איך שהתמלול כתב אותו."),
        glArea,
        h("div", { class: "row" }, h("button", { class: "btn primary", onclick: () => act(() => api.put("/api/glossary", { text: glArea.value }), "המילון נשמר") }, icon("check"), "שמור מילון")))),
    h("div", { class: "card" }, h("div", { class: "card-head" }, icon("users"), h("h2", {}, "הגדרות")), form)));
}

/* ---------- boot ---------- */
(async function boot() {
  try {
    const st = await api.get("/api/state");
    window.__clients = st.clients;
    window.__settings = st.settings;
    recState = st.recorder;
  } catch (e) { toast(e instanceof TypeError ? "השרת לא עונה. צריך להפעיל את start.bat" : `השרת החזיר שגיאה: ${e.message}`, 10000); }
  renderRec();
  recLoop();
  route();
})();
