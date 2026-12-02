// Petits graphiques SVG sans bibliothèque : barres horizontales/verticales, barre empilée 100 %, courbe.
// Règles : marques fines, bouts arrondis, 2 px d'espace, valeurs écrites, info-bulle au survol.
const NS = 'http://www.w3.org/2000/svg';
const el = (tag, attrs = {}, parent) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); parent?.appendChild(e); return e; };
const nf = n => n.toLocaleString('fr-FR');
// Largeur réelle du conteneur : le texte du SVG s'affiche alors à sa vraie taille.
const width = box => Math.max(300, Math.round(box.clientWidth) || 560);

// Info-bulle partagée : valeur en gras, libellé ensuite ; contenu inséré en textContent (données non fiables).
const tip = document.getElementById('tip');
function showTip(e, value, label) {
  tip.replaceChildren(Object.assign(document.createElement('b'), { textContent: value }), document.createElement('br'), document.createTextNode(label));
  const r = e.target.getBoundingClientRect?.() || { left: e.clientX, top: e.clientY, width: 0 };
  const x = e.clientX ?? r.left + r.width / 2, y = e.clientY ?? r.top;
  tip.style.left = Math.min(innerWidth - 270, x + 14) + 'px'; tip.style.top = (y - 10) + 'px'; tip.style.opacity = 1;
}
const hideTip = () => tip.style.opacity = 0;
function hover(mark, value, label) {
  mark.setAttribute('tabindex', 0); mark.classList.add('mark');
  mark.addEventListener('pointermove', e => showTip(e, value, label));
  mark.addEventListener('focus', e => showTip(e, value, label));
  mark.addEventListener('pointerleave', hideTip); mark.addEventListener('blur', hideTip);
}
// Rectangle aux bouts arrondis côté valeur seulement (ancré à la ligne de base).
function bar(svg, x, y, w, h, color, horizontal) {
  const r = Math.min(4, horizontal ? h / 2 : w / 2, horizontal ? w : h);
  const d = horizontal
    ? `M${x},${y}h${w - r}a${r},${r} 0 0 1 ${r},${r}v${h - 2 * r}a${r},${r} 0 0 1 -${r},${r}h-${w - r}z`
    : `M${x},${y + h}v-${h - r}a${r},${r} 0 0 1 ${r},-${r}h${w - 2 * r}a${r},${r} 0 0 1 ${r},${r}v${h - r}z`;
  return el('path', { d, fill: color }, svg);
}

// Barres horizontales : rows = [{ label, value }], une couleur (une seule série).
export function hbars(box, rows, { color = 'var(--s1)', fmt = nf, unit = '' } = {}) {
  box.replaceChildren();
  if (!rows.length) return box.append(Object.assign(document.createElement('div'), { className: 'empty', textContent: 'Pas encore de données' }));
  const W = width(box), lw = Math.min(170, W * .34), rh = 30, H = rows.length * rh, max = Math.max(...rows.map(r => r.value)) || 1;
  const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart', role: 'img' }, box);
  rows.forEach((r, i) => {
    const y = i * rh, w = Math.max(2, (W - lw - 60) * r.value / max);
    el('text', { x: lw - 10, y: y + rh / 2 + 4, 'text-anchor': 'end' }, svg).textContent = r.label.length > 24 ? r.label.slice(0, 23) + '…' : r.label;
    hover(bar(svg, lw, y + 6, w, rh - 12, color, true), fmt(r.value) + unit, r.label);
    el('text', { x: lw + w + 8, y: y + rh / 2 + 4, class: 'val' }, svg).textContent = fmt(r.value);
  });
}

// Barres verticales (série temporelle courte) : rows = [{ label, value }].
export function vbars(box, rows, { color = 'var(--s1)', fmt = nf, tipLabel = r => r.label } = {}) {
  box.replaceChildren();
  const W = width(box), H = 220, pb = 26, pt = 18, max = Math.max(...rows.map(r => r.value)) || 1;
  const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart', role: 'img' }, box);
  const g = el('g', { class: 'grid' }, svg);
  [0, .5, 1].forEach(t => el('line', { x1: 0, x2: W, y1: H - pb - (H - pb - pt) * t, y2: H - pb - (H - pb - pt) * t }, g));
  const bw = W / rows.length;
  rows.forEach((r, i) => {
    const h = (H - pb - pt) * r.value / max, x = i * bw + bw * .2;
    if (r.value) hover(bar(svg, x, H - pb - h, bw * .6, h, color, false), fmt(r.value), tipLabel(r));
    el('text', { x: x + bw * .3, y: H - 8, 'text-anchor': 'middle' }, svg).textContent = r.label;
    if (r.value) el('text', { x: x + bw * .3, y: H - pb - h - 6, 'text-anchor': 'middle', class: 'val' }, svg).textContent = fmt(r.value);
  });
}

// Entonnoir : étapes ordonnées, rampe d'une seule teinte du clair au foncé.
export function funnel(box, steps) {
  box.replaceChildren();
  const ramp = ['var(--ramp1)', 'var(--ramp2)', 'var(--ramp3)', 'var(--ramp4)'];
  const W = width(box), rh = 46, H = steps.length * rh, max = steps[0]?.value || 1;
  const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart', role: 'img' }, box);
  steps.forEach((s, i) => {
    const w = Math.max(4, (W - 140) * s.value / max), x = (W - 140 - w) / 2;
    const m = el('rect', { x, y: i * rh + 3, width: w, height: rh - 6, rx: 6, fill: ramp[i % 4] }, svg);
    hover(m, nf(s.value), s.label + (i ? ` · ${max ? Math.round(100 * s.value / max) : 0} % des contactés` : ''));
    el('text', { x: W - 130, y: i * rh + rh / 2 + 4 }, svg).textContent = s.label;
    el('text', { x: W - 10, y: i * rh + rh / 2 + 4, 'text-anchor': 'end', class: 'val' }, svg).textContent = nf(s.value);
  });
}

// Barre empilée 100 % avec légende chiffrée (identité jamais portée par la couleur seule).
export function stack(box, parts) {
  box.replaceChildren();
  const total = parts.reduce((a, p) => a + p.value, 0) || 1, W = width(box), H = 34;
  const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart', role: 'img' }, box);
  let x = 0;
  parts.forEach((p, i) => {
    const w = W * p.value / total; if (w <= 0) return;
    const r = el('rect', { x: x + 1, y: 0, width: Math.max(0, w - 2), height: H, rx: 4, fill: p.color }, svg);
    hover(r, `${nf(p.value)} (${Math.round(100 * p.value / total)} %)`, p.label);
    x += w;
  });
  const lg = Object.assign(document.createElement('div'), { className: 'legend' });
  for (const p of parts) {
    const s = document.createElement('span'), i = document.createElement('i'), b = document.createElement('b');
    i.style.background = p.color; b.textContent = nf(p.value);
    s.append(i, document.createTextNode(p.label + ' '), b); lg.append(s);
  }
  box.append(lg);
}

// Courbe d'une série avec réticule : points = [{ date, value }].
export function line(box, points, { color = 'var(--s1)', label = 'Visites' } = {}) {
  box.replaceChildren();
  const W = width(box), H = 200, pl = 34, pb = 24, pt = 12, max = Math.max(1, ...points.map(p => p.value));
  const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart', role: 'img' }, box);
  const X = i => pl + (W - pl - 8) * i / Math.max(1, points.length - 1), Y = v => H - pb - (H - pb - pt) * v / max;
  const g = el('g', { class: 'grid' }, svg);
  [0, .5, 1].forEach(t => { el('line', { x1: pl, x2: W, y1: Y(max * t), y2: Y(max * t) }, g); el('text', { x: pl - 6, y: Y(max * t) + 4, 'text-anchor': 'end' }, svg).textContent = nf(Math.round(max * t)); });
  const pts = points.map((p, i) => `${X(i)},${Y(p.value)}`).join(' ');
  el('polygon', { points: `${X(0)},${Y(0)} ${pts} ${X(points.length - 1)},${Y(0)}`, fill: color, opacity: .12 }, svg);
  el('polyline', { points: pts, fill: 'none', stroke: color, 'stroke-width': 2, 'stroke-linejoin': 'round' }, svg);
  const fmtD = d => new Date(d).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' });
  [0, Math.floor(points.length / 2), points.length - 1].forEach(i => points[i] && (el('text', { x: X(i), y: H - 6, 'text-anchor': i ? (i === points.length - 1 ? 'end' : 'middle') : 'start' }, svg).textContent = fmtD(points[i].date)));
  const cross = el('line', { y1: pt, y2: H - pb, stroke: 'var(--mute)', 'stroke-dasharray': '3 3', opacity: 0 }, svg);
  const dot = el('circle', { r: 5, fill: color, stroke: 'var(--card)', 'stroke-width': 2, opacity: 0 }, svg);
  const hit = el('rect', { x: pl, y: 0, width: W - pl, height: H, fill: 'transparent' }, svg);
  hit.addEventListener('pointermove', e => {
    const b = svg.getBoundingClientRect(), vx = (e.clientX - b.left) * W / b.width;
    const i = Math.max(0, Math.min(points.length - 1, Math.round((vx - pl) / ((W - pl - 8) / Math.max(1, points.length - 1)))));
    cross.setAttribute('x1', X(i)); cross.setAttribute('x2', X(i)); cross.setAttribute('opacity', 1);
    dot.setAttribute('cx', X(i)); dot.setAttribute('cy', Y(points[i].value)); dot.setAttribute('opacity', 1);
    showTip(e, `${nf(points[i].value)} ${label.toLowerCase()}`, fmtD(points[i].date));
  });
  hit.addEventListener('pointerleave', () => { hideTip(); cross.setAttribute('opacity', 0); dot.setAttribute('opacity', 0); });
}

// Mini-courbe pour les cartes clients.
export function spark(box, points, color = 'var(--s3)') {
  box.replaceChildren();
  const W = 120, H = 32, max = Math.max(1, ...points.map(p => p.value));
  const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart', width: W, height: H, 'aria-hidden': 'true' }, box);
  el('polyline', { points: points.map((p, i) => `${W * i / Math.max(1, points.length - 1)},${H - 2 - (H - 4) * p.value / max}`).join(' '), fill: 'none', stroke: color, 'stroke-width': 2 }, svg);
}
