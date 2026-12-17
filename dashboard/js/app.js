// Dashboard Auto5G Edge – affichage uniquement : aucune décision ni aucun mouvement générés ici.
const POLL_MS = 500, STALE_MS = 2000, MAP_M = 200, PX = 3;
const SOURCES = ['live', 'normal', 'conflict', 'slowdown'];
const canvas = document.getElementById('map'), ctx = canvas.getContext('2d');
const $ = id => document.getElementById(id);
const ANGLE = { EAST: 0, SOUTH: Math.PI / 2, WEST: Math.PI, NORTH: -Math.PI / 2 };
const COLORS = { 'CAR-01': '#1b6ef3', 'CAR-02': '#c2410c' };

const q = new URLSearchParams(location.search).get('mock');
let source = SOURCES.includes(q) ? q : 'live';
const framesCache = {};
let frameIdx = 0, timer = null;
let gen = 0, busy = false;   // gen : change à chaque sélection de source ; busy : une requête en cours
const view = {};             // vehicle_id -> état affiché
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

async function fetchSnapshots(src) {
  if (src === 'live') {
    const [v, e] = await Promise.all([getJSON('/vehicles'), getJSON('/events')]);
    if (!Array.isArray(v.vehicles) || !Array.isArray(e.events)) throw new Error('schéma invalide');
    return { vehicles: v.vehicles, events: e.events };
  }
  if (!framesCache[src]) framesCache[src] = (await getJSON(`mocks/${src}.json`)).frames;
  const frames = framesCache[src];
  const f = frames[frameIdx % frames.length];
  return { vehicles: f.vehicles.vehicles, events: f.events.events };
}

async function poll() {
  if (busy) return;                  // D06 : jamais deux requêtes en parallèle
  busy = true;
  const myGen = gen, src = source;
  try {
    const snap = await fetchSnapshots(src);
    if (myGen !== gen) return;       // D06 : réponse d'une ancienne source -> ignorée
    if (src !== 'live') frameIdx++;
    setApi(true);
    ingest(snap.vehicles);           // D08 : un snapshot réussi remplace tout
    events = snap.events;
  } catch (err) {
    if (myGen !== gen) return;
    setApi(false);                   // échec : on conserve le dernier état connu
  } finally {
    if (myGen === gen) busy = false;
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
  const seen = new Set(list.map(v => v.vehicle_id));
  for (const id of Object.keys(view)) if (!seen.has(id)) delete view[id];   // D08
  for (const v of list) {
    let s = view[v.vehicle_id];
    if (!s) { s = view[v.vehicle_id] = { dx: v.x, dy: v.y, changedAt: now, lastUpdate: null }; }
    // Fraîcheur : on observe si last_update change (pas de comparaison d'horloges entre machines).
    if (s.lastUpdate !== v.last_update) { s.lastUpdate = v.last_update; s.changedAt = now; }
    s.data = v;
  }
}

const isStale = s => performance.now() - s.changedAt > STALE_MS;

function alertText() {
  // D03 : on affiche seulement ce qu'Edge a envoyé. Le risque n'est jamais déclaré « résolu » par le dashboard.
  const risk = [...events].reverse().find(e => e.type === 'COLLISION_RISK');
  if (!risk) return null;
  let t = `Dernier risque de collision signalé par Edge à ${risk.timestamp.slice(11, 19)} UTC`;
  if (risk.vehicle_id) t += ` (${risk.vehicle_id})`;
  if (risk.message) t += ` : ${risk.message}`;
  t += '. ';
  if (!risk.command_id) return t + 'Aucune commande associée.';
  const owner = Object.values(view).map(s => s.data.last_command).find(c => c && c.command_id === risk.command_id);
  t += owner ? `Commande ${owner.command_id} : ${owner.action} – ${owner.status}.` : `Commande ${risk.command_id} (statut non disponible).`;
  return t;
}

function renderPanels() {
  const a = $('alert'), txt = alertText();
  a.hidden = !txt;
  if (txt) a.textContent = txt + (apiUp ? '' : ' (dernières données connues, API indisponible)');

  const box = $('vehicles'); box.replaceChildren();
  const ids = Object.keys(view).sort();
  if (!ids.length) box.append(el('div', 'empty', 'Aucun véhicule reçu pour le moment.'));
  for (const id of ids) {
    const s = view[id], v = s.data, stale = isStale(s);
    const unknown = stale || !apiUp;                    // D07
    const act = flag => unknown ? 'inconnu (donnée périmée)' : (flag ? 'oui' : 'non');
    const c = el('div', 'vcard' + (id === 'CAR-02' ? ' v2' : '') + (stale ? ' stale' : ''));
    const head = el('div', 'row'); head.append(el('b', '', id));
    head.append(el('span', 'tag ' + (stale ? 'bad' : 'ok'), stale ? 'STALE (pas de mise à jour)' : v.status));
    const r1 = el('div', 'row');
    r1.append(el('span', '', `Vitesse : ${(v.speed_mps * 3.6).toFixed(1)} km/h`), el('span', '', `Batterie : ${v.battery} %`));
    const r2 = el('div', 'row');
    r2.append(el('span', '', `Position : (${v.x.toFixed(1)} ; ${v.y.toFixed(1)}) m`), el('span', '', v.direction));
    const r3 = el('div', 'row');
    r3.append(el('span', '', `Trafic récent – Safety : ${act(v.safety_active)}`), el('span', '', `Telemetry : ${act(v.telemetry_active)}`));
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
  gen++; busy = false;                       // D06 : invalide toute requête en cours
  for (const k in view) delete view[k];
  events = []; frameIdx = 0; apiUp = true;
  $('source').value = source;
  $('api-state').textContent = '…'; $('api-state').className = 'pill';
  renderPanels();
  poll(); timer = setInterval(poll, POLL_MS);
}
$('source').addEventListener('change', e => { source = e.target.value; start(); });
start(); requestAnimationFrame(draw);
