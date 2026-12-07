// Dashboard Auto5G Edge – affichage uniquement : aucune décision ni aucun mouvement générés ici.
const POLL_MS = 500, STALE_MS = 2000, MAP_M = 200, PX = 3;
const canvas = document.getElementById('map'), ctx = canvas.getContext('2d');
const $ = id => document.getElementById(id);
const ANGLE = { EAST: 0, SOUTH: Math.PI / 2, WEST: Math.PI, NORTH: -Math.PI / 2 };
const COLORS = { 'CAR-01': '#1b6ef3', 'CAR-02': '#c2410c' };

let source = new URLSearchParams(location.search).get('mock') || 'live';
let frames = null, frameIdx = 0, timer = null;
const view = {};        // vehicle_id -> état affiché
let events = [];
let apiUp = true;

const toPx = (x, y) => [x * PX, (MAP_M - y) * PX];   // y inversé pour l'écran

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

async function getJSON(url) {
  const ctl = new AbortController();
  const to = setTimeout(() => ctl.abort(), 1500);
  try {
    const r = await fetch(url, { signal: ctl.signal, cache: 'no-store' });
    if (!r.ok) throw new Error(r.status);
    return await r.json();
  } finally { clearTimeout(to); }
}

async function fetchSnapshots() {
  if (source === 'live') {
    const [v, e] = await Promise.all([getJSON('/vehicles'), getJSON('/events')]);
    return { vehicles: v.vehicles, events: e.events };
  }
  if (!frames) frames = (await getJSON(`mocks/${source}.json`)).frames;
  const f = frames[frameIdx++ % frames.length];
  return { vehicles: f.vehicles.vehicles, events: f.events.events };
}

async function poll() {
  try {
    const snap = await fetchSnapshots();
    setApi(true);
    ingest(snap.vehicles);
    events = snap.events;
  } catch (err) {
    setApi(false);   // on garde le dernier état ; les véhicules deviendront « stale »
  }
  renderPanels();
}

function setApi(up) {
  apiUp = up;
  const p = $('api-state');
  p.textContent = up ? (source === 'live' ? 'API connectée' : 'Mode mock') : 'API indisponible – nouvelle tentative…';
  p.className = 'pill ' + (up ? 'ok' : 'bad');
}

function ingest(list) {
  const now = performance.now();
  for (const v of list) {
    let s = view[v.vehicle_id];
    if (!s) { s = view[v.vehicle_id] = { dx: v.x, dy: v.y, changedAt: now, lastUpdate: null }; }
    // Fraîcheur : on observe si last_update change (pas de comparaison d'horloges entre machines).
    if (s.lastUpdate !== v.last_update) { s.lastUpdate = v.last_update; s.changedAt = now; }
    s.data = v;
  }
}

const isStale = s => performance.now() - s.changedAt > STALE_MS;

function renderPanels() {
  // Alerte : dernier COLLISION_RISK plus récent que le dernier COMMAND_COMPLETED
  const lastRisk = [...events].reverse().findIndex(e => e.type === 'COLLISION_RISK');
  const lastDone = [...events].reverse().findIndex(e => e.type === 'COMMAND_COMPLETED');
  const alert = $('alert');
  const risk = lastRisk !== -1 && (lastDone === -1 || lastRisk < lastDone);
  alert.hidden = !risk;
  if (risk) alert.textContent = 'Risque de collision détecté – commande en cours.';

  const box = $('vehicles'); box.replaceChildren();
  const ids = Object.keys(view).sort();
  if (!ids.length) box.append(el('div', 'empty', 'Aucun véhicule reçu pour le moment.'));
  for (const id of ids) {
    const s = view[id], v = s.data, stale = isStale(s);
    const c = el('div', 'vcard' + (id === 'CAR-02' ? ' v2' : '') + (stale ? ' stale' : ''));
    const head = el('div', 'row'); head.append(el('b', '', id));
    head.append(el('span', 'tag ' + (stale ? 'bad' : 'ok'), stale ? 'STALE (pas de mise à jour)' : v.status));
    const r1 = el('div', 'row');
    r1.append(el('span', '', `Vitesse : ${(v.speed_mps * 3.6).toFixed(1)} km/h`), el('span', '', `Batterie : ${v.battery} %`));
    const r2 = el('div', 'row');
    r2.append(el('span', '', `Position : (${v.x.toFixed(1)} ; ${v.y.toFixed(1)}) m`), el('span', '', v.direction));
    const r3 = el('div', 'row');
    r3.append(el('span', '', `Trafic récent – Safety : ${v.safety_active ? 'oui' : 'non'}`),
              el('span', '', `Telemetry : ${v.telemetry_active ? 'oui' : 'non'}`));
    const lc = v.last_command;
    const r4 = el('div', 'row', lc ? `Dernière commande : ${lc.action} (${lc.status})` : 'Aucune commande');
    c.append(head, r1, r2, r3, r4); box.append(c);
  }

  const ul = $('events'); ul.replaceChildren();
  if (!events.length) ul.append(el('li', 'empty', 'Aucun événement.'));
  for (const e of [...events].reverse()) {
    const li = el('li');
    li.append(el('span', 't', e.timestamp.slice(11, 19)));
    li.append(el('span', '', `${e.type} – ${e.vehicle_id || ''} ${e.command_id || ''} ${e.message || ''}`));
    ul.append(li);
  }
}

// Dessin : lissage visuel vers la dernière position reçue, sans extrapolation.
function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = '#3b4652';
  const w = 24;
  ctx.fillRect(0, (MAP_M / 2) * PX - w / 2, canvas.width, w);
  ctx.fillRect((MAP_M / 2) * PX - w / 2, 0, w, canvas.height);
  ctx.setLineDash([10, 10]); ctx.strokeStyle = '#fff'; ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(0, 300); ctx.lineTo(600, 300); ctx.moveTo(300, 0); ctx.lineTo(300, 600); ctx.stroke();
  ctx.setLineDash([]);
  const [cx, cy] = toPx(100, 100);
  ctx.strokeStyle = '#b3261e'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.arc(cx, cy, 10, 0, 7); ctx.stroke();

  for (const id of Object.keys(view)) {
    const s = view[id], v = s.data, stale = isStale(s);
    if (!stale) { s.dx += (v.x - s.dx) * 0.25; s.dy += (v.y - s.dy) * 0.25; }
    const [px, py] = toPx(s.dx, s.dy);
    ctx.save(); ctx.translate(px, py); ctx.rotate(ANGLE[v.direction] ?? 0);
    ctx.fillStyle = stale ? '#8a949e' : (COLORS[id] || '#222');
    ctx.beginPath(); ctx.moveTo(14, 0); ctx.lineTo(-10, 9); ctx.lineTo(-10, -9); ctx.closePath(); ctx.fill();
    ctx.restore();
    ctx.fillStyle = '#17212b'; ctx.font = '12px system-ui';
    ctx.fillText(`${id} ${(v.speed_mps * 3.6).toFixed(0)} km/h`, px + 12, py - 12);
  }
  requestAnimationFrame(draw);
}

function start() {
  clearInterval(timer);
  for (const k in view) delete view[k];
  events = []; frames = null; frameIdx = 0;
  $('source').value = source;
  poll(); timer = setInterval(poll, POLL_MS);
}
$('source').addEventListener('change', e => { source = e.target.value; start(); });
start(); requestAnimationFrame(draw);
