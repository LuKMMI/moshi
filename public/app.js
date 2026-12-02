import { hbars, vbars, funnel, stack, line, spark } from './charts.js';

const STATUTS = { '': 'À contacter', contacte: 'Contacté', interesse: 'Intéressé', devis: 'Devis envoyé', signe: 'Signé', refuse: 'Refusé', exclu: 'Pas un prospect' };
let all = [], suivi = {}, branch = '', statut = null, clients = [], analyticsOn = false;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const nf = n => (n ?? 0).toLocaleString('fr-FR');
const eur = n => (n || 0).toLocaleString('fr-FR', { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 });
const actifs = () => all.filter(p => st(p).statut !== 'exclu');
const today = () => new Date().toISOString().slice(0, 10);
const st = p => suivi[p.id] || {};
const aRelancer = p => st(p).relance && st(p).relance <= today() && !['signe', 'refuse'].includes(st(p).statut);
const api = (path, data) => fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data || {}) })
  .then(async r => { const j = await r.json(); if (!r.ok) throw Object.assign(new Error(j.error), { data: j }); return j; });
const get = path => fetch(path).then(async r => { const j = await r.json(); if (!r.ok) throw new Error(j.error); return j; });
const title = s => String(s).toLowerCase().replace(/(^|[\s'-])\p{L}/gu, m => m.toUpperCase());

// ---------- Onglets ----------
function show(view) {
  document.querySelectorAll('nav.tabs button').forEach(b => b.setAttribute('aria-selected', b.dataset.view === view));
  document.querySelectorAll('.view').forEach(v => v.hidden = v.id !== 'v-' + view);
  try { localStorage.setItem('moshi.view', view); } catch {}
  if (view === 'dash') renderDash(); if (view === 'clients') loadClients(); if (view === 'prospects') render();
  scrollTo(0, 0);
}
document.querySelector('nav.tabs').addEventListener('click', e => { const b = e.target.closest('[data-view]'); if (b) show(b.dataset.view); });

// ---------- Tableau de bord ----------
const kpi = (cls, ico, v, l, d = '') => `<div class="card kpi ${cls}"><div class="ico" aria-hidden="true">${ico}</div><div class="v">${v}</div><div class="l">${l}</div>${d ? `<div class="d">${d}</div>` : ''}</div>`;

function renderDash() {
  const all = actifs(), S = all.map(st), signes = all.filter(p => st(p).statut === 'signe');
  const contactes = S.filter(s => s.statut).length, ca = signes.reduce((a, p) => a + (st(p).montant || 0), 0);
  const sans = all.filter(p => p.website !== 'oui'), fb = all.filter(p => p.website === 'facebook').length;
  const verifies = all.filter(p => p.google).length, enLigne = S.filter(s => s.url).length, relance = all.filter(aRelancer);
  const interesses = S.filter(s => ['interesse', 'devis', 'signe'].includes(s.statut)).length;
  $('kpis').innerHTML = [
    kpi('hero', '💶', eur(ca), "Chiffre d'affaires signé", `${signes.length} client${signes.length > 1 ? 's' : ''} signé${signes.length > 1 ? 's' : ''}`),
    kpi('c1', '🏪', nf(sans.length), 'Prospects sans site', `sur ${nf(all.length)} établissements`),
    kpi('c2', '🔥', nf(fb), 'Facebook seulement', 'les plus chauds'),
    kpi('c3', '✅', nf(verifies), 'Vérifiés sur Google', `${nf(all.length - verifies)} restants`),
    kpi('c5', '📞', nf(contactes), 'Contactés', `${nf(interesses)} intéressés`),
    kpi('c4', '🎯', contactes ? Math.round(100 * signes.length / contactes) + ' %' : '–', 'Taux de signature', 'signés / contactés'),
    kpi('c3', '🌐', nf(enLigne), 'Sites en ligne', ''),
    kpi('c2', '⏰', nf(relance.length), 'À relancer', relance.length ? "aujourd'hui ou en retard" : 'rien en attente'),
  ].join('');

  const count = (arr, key) => Object.entries(arr.reduce((m, p) => (m[key(p)] = (m[key(p)] || 0) + 1, m), {})).sort((a, b) => b[1] - a[1]);
  hbars($('ch-metiers'), count(sans, p => p.branch).slice(0, 10).map(([label, value]) => ({ label, value })), { color: 'var(--s1)' });
  hbars($('ch-villes'), count(sans, p => title(p.city || '?')).slice(0, 8).map(([label, value]) => ({ label, value })), { color: 'var(--s2)' });
  const w = k => all.filter(p => p.website === k).length;
  stack($('ch-web'), [
    { label: 'Aucun site (confirmé)', value: w('non'), color: 'var(--s1)' },
    { label: 'Facebook seulement', value: fb, color: 'var(--s2)' },
    { label: 'Pas encore vérifié', value: w('inconnu'), color: 'var(--s3)' },
    { label: 'A déjà un site', value: w('oui'), color: 'var(--s4)' },
  ]);
  const n = k => S.filter(s => k.includes(s.statut)).length;
  contactes ? funnel($('ch-funnel'), [
    { label: 'Contactés', value: contactes }, { label: 'Intéressés', value: n(['interesse', 'devis', 'signe']) },
    { label: 'Devis envoyés', value: n(['devis', 'signe']) }, { label: 'Signés', value: n(['signe']) },
  ]) : $('ch-funnel').innerHTML = '<div class="empty">Passez vos premiers prospects en « Contacté » pour voir l\'entonnoir.</div>';

  const months = Array.from({ length: 6 }, (_, i) => { const d = new Date(); d.setDate(1); d.setMonth(d.getMonth() - 5 + i); return d.toISOString().slice(0, 7); });
  vbars($('ch-ca'), months.map(m => ({
    label: new Date(m + '-01').toLocaleDateString('fr-FR', { month: 'short' }),
    value: signes.filter(p => (st(p).signeLe || st(p).maj || '').startsWith(m)).reduce((a, p) => a + (st(p).montant || 0), 0), m,
  })), { color: 'var(--s3)', fmt: eur, tipLabel: r => new Date(r.m + '-01').toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' }) });

  const item = (p, right) => `<div class="it" data-open="${p.id}"><span><b>${esc(p.name)}</b><br><span class="mute">${esc(p.branch)} · ${esc(title(p.city || ''))}</span></span>${right}</div>`;
  $('l-relance').innerHTML = relance.slice(0, 6).map(p => item(p, `<span class="badge ${st(p).statut || ''}">${new Date(st(p).relance).toLocaleDateString('fr-FR')}</span>`)).join('')
    || '<div class="empty">Aucune relance en attente 🎉</div>';
  $('l-top').innerHTML = sans.filter(p => p.score > 0 && !st(p).statut).sort((a, b) => b.score - a.score).slice(0, 6)
    .map(p => item(p, `<span class="stars">★ ${p.google.rating} <span class="mute">(${p.google.reviews})</span></span>`)).join('')
    || '<div class="empty">Cliquez « Vérifier sur Google » pour classer les prospects par avis.</div>';
}

// ---------- Prospects ----------
function filtered() {
  const q = $('q').value.toLowerCase(), city = $('city').value, web = $('web').value, min = +$('rating').value;
  return all.filter(p => (!branch || p.branch === branch) && (!city || p.city === city)
    && (statut === null ? st(p).statut !== 'exclu' : true) && (statut === null || (statut === 'relance' ? aRelancer(p) : (st(p).statut || '') === statut))
    && (statut !== null || !web || (web === 'sans' ? p.website !== 'oui' : p.website === web))
    && (!min || (p.google?.rating ?? 0) >= min)
    && (!q || `${p.name} ${p.legalName} ${p.city} ${st(p).note || ''}`.toLowerCase().includes(q)));
}
const mapsLink = p => p.google?.mapsUrl || `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(p.name + ' ' + p.city)}`;

function row(p) {
  const g = p.google, s = st(p);
  const rating = g?.rating ? `<span class="stars">★ ${g.rating}</span> <span class="mute">(${g.reviews} avis)</span>`
    : `<span class="mute">${g?.expire ? 'à revérifier' : g ? 'pas de fiche Google' : 'non vérifié'}</span>`;
  const web = { oui: `<span class="yes">a un site</span>${s.audit ? ` <span class="${s.audit.perf < 50 ? 'warn' : 'mute'}">(${s.audit.perf}/100)</span>` : ''}`, facebook: `<span class="warn">Facebook seulement 🔥</span>`, non: `<span class="no">aucun site</span>`, inconnu: `<span class="mute">site inconnu</span>` }[p.website];
  return `<div class="row"><div><div class="name" data-open="${p.id}">${esc(p.name)}</div><div class="mute">${esc(p.address)}</div></div>
    <div>${rating} · <a href="${esc(mapsLink(p))}" target="_blank" rel="noopener">Maps</a></div>
    <div>${web}${g?.phone ? `<div class="mute">${esc(g.phone)}</div>` : ''}</div>
    <div><span class="badge ${s.statut || ''}">${STATUTS[s.statut || '']}</span>${s.relance ? `<div class="mute ${aRelancer(p) ? 'no' : ''}">relance ${new Date(s.relance).toLocaleDateString('fr-FR')}</div>` : ''}</div>
    <div class="actions">${p.siteGenerated ? `<a href="/sites/${p.id}/" target="_blank">Voir le site</a>` : `<button class="go" data-site="${p.id}">Créer le site</button>`}
      <button class="alt" data-open="${p.id}">Fiche</button></div></div>`;
}

function renderPipeline() {
  const n = k => all.filter(p => (st(p).statut || '') === k).length;
  const suivis = Object.keys(STATUTS).filter(Boolean).map(k => [k, `${STATUTS[k]} · ${n(k)}`]);
  const rel = all.filter(aRelancer).length;
  $('pipeline').innerHTML = [[null, 'Tous les prospects'], ...suivis, ...(rel ? [['relance', `⏰ À relancer · ${rel}`]] : [])]
    .map(([k, l]) => `<button class="chip ${k === 'relance' ? 'hot' : ''}" data-statut="${k ?? ''}" data-all="${k === null}" aria-pressed="${statut === k}">${l}</button>`).join('');
}

function render() {
  renderPipeline();
  const list = filtered(), groups = {};
  for (const p of list) (groups[p.branch] ??= []).push(p);
  const open = branch || statut !== null || Object.keys(groups).length < 3;
  $('list').innerHTML = Object.entries(groups).sort((a, b) => b[1].length - a[1].length).map(([b, ps]) =>
    `<details class="grp" ${open ? 'open' : ''}><summary><span>${esc(b)}</span><span class="mute">${ps.length}</span></summary>
     ${ps.sort((x, y) => y.score - x.score).slice(0, 300).map(row).join('')}
     ${ps.length > 300 ? `<div class="row mute">… ${ps.length - 300} de plus : affinez la recherche</div>` : ''}</details>`).join('')
    || '<div class="empty">Aucun prospect pour ces filtres.</div>';
}
const refresh = () => { if (!$('v-prospects').hidden) render(); if (!$('v-dash').hidden) renderDash(); };

const slug = s => String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 63);

async function createSite(id, btn) {
  if (st({ id }).modifie && !confirm('Ce site a été modifié à la main. Le régénérer effacera vos modifications. Continuer ?')) return;
  btn.disabled = true; btn.textContent = 'Génération… (1 à 2 min)';
  try {
    const r = await api(`/api/sites/${id}`);
    all.find(x => x.id === id).siteGenerated = { engine: r.engine };
    window.open(r.url, '_blank');
  } catch (e) { alert('Échec : ' + e.message); }
  refresh(); if ($('fiche').open) openFiche(id);
}

const auditText = a => `Mobile : <b class="${a.perf < 50 ? 'no' : 'yes'}">${a.perf}/100</b> · Référencement : <b class="${a.seo < 80 ? 'no' : 'yes'}">${a.seo}/100</b>${a.perf < 50 || a.seo < 80 ? ' → <b class="warn">à améliorer</b>' : ''}`;

function openFiche(id) {
  const p = all.find(x => x.id === id), s = st(p), g = p.google, d = $('fiche');
  d.innerHTML = `<div class="dh"><div><h2>${esc(p.name)}</h2><div class="mute">${esc(p.branch)} · ${esc(p.address)}</div></div>
    <button class="alt" data-close aria-label="Fermer">✕</button></div>
  <div class="db">
    <div class="mute">${g?.rating ? `<span class="stars">★ ${g.rating}</span> (${g.reviews} avis) · ` : ''}${g?.phone ? `<a href="tel:${esc(g.phone.replace(/\s/g, ''))}">${esc(g.phone)}</a> · ` : ''}<a href="${esc(mapsLink(p))}" target="_blank" rel="noopener">Google Maps</a> · NAF ${esc(p.naf)} · SIRET ${p.id} · ${esc(p.legalName)}</div>
    <section><h3>Suivi</h3><div class="grid2">
      <label>Statut<select data-f="statut">${Object.entries(STATUTS).map(([k, l]) => `<option value="${k}" ${k === (s.statut || '') ? 'selected' : ''}>${l}</option>`).join('')}</select></label>
      <label>Relancer le<input type="date" data-f="relance" value="${esc(s.relance || '')}"></label>
      <label>Montant signé (€)<input type="number" min="0" step="1" data-f="montant" value="${esc(s.montant ?? '')}"></label></div>
      <label style="margin-top:8px">Notes (appels, rendez-vous, besoins…)<textarea data-f="note" rows="3">${esc(s.note || '')}</textarea></label></section>
    ${p.website === 'oui' && /^http/.test(p.websiteUrl || '') ? `<section><h3>Site actuel</h3><div class="actions"><a href="${esc(p.websiteUrl)}" target="_blank" rel="noopener">${esc(p.websiteUrl)}</a>
      <button class="alt" data-audit>Analyser le site actuel</button><span id="auditRes">${s.audit ? auditText(s.audit) : ''}</span></div></section>` : ''}
    <section><h3>Site</h3><div class="actions">
      <button class="go" data-site="${p.id}">${p.siteGenerated ? 'Régénérer le site' : 'Créer le site'}</button>
      ${p.siteGenerated ? `<a href="/sites/${p.id}/" target="_blank">Voir la maquette</a> <a href="/edit.html?id=${p.id}" target="_blank">✏️ Modifier le site</a>
      <button class="alt" data-publish>${s.url ? 'Republier' : 'Publier en ligne'}</button>` : ''}
      ${s.url ? `<a href="${esc(s.domaine ? 'https://' + s.domaine : s.url)}" target="_blank" rel="noopener">${esc(s.domaine || s.url)}</a>` : ''}</div>
      ${s.url ? `<div class="actions" style="margin-top:8px"><input id="dom" value="${esc(s.domaine || slug(p.name) + '.fr')}" aria-label="Nom de domaine" style="flex:1 1 220px">
        <button class="alt" data-relier>Relier le domaine</button></div><div id="dnsRes"></div>` : ''}</section>
    <section><h3>Démarchage</h3><div class="actions">
      <button class="alt" data-msg>✉️ E-mail, SMS et script d'appel</button>
      <button class="alt" data-devis>📄 Devis</button>
      <button class="alt" data-domaine>🌐 Domaine libre ?</button>
      <button class="alt" data-qr>⭐ QR code avis</button>
      ${s.statut === 'exclu' ? '' : '<button class="alt" data-exclu title="Franchise, pas de boutique, hors cible…">🚫 Pas un prospect</button>'}<span id="domRes"></span></div><div id="msgs"></div></section>
  </div>`;
  if (!d.open) d.showModal();
  d.dataset.id = id;
}

$('fiche').addEventListener('change', async e => {
  const f = e.target.dataset.f; if (!f) return;
  const id = $('fiche').dataset.id;
  try { suivi[id] = await api(`/api/suivi/${id}`, { [f]: e.target.value }); refresh(); }
  catch (err) { alert('Échec : ' + err.message); }
});

$('fiche').addEventListener('click', async e => {
  const d = $('fiche'), id = d.dataset.id, t = e.target;
  if (t === d || t.closest('[data-close]')) return d.close();
  if (t.closest('[data-domaine]')) {
    $('domRes').textContent = 'Vérification…';
    const r = await fetch(`/api/domaine/${id}`).then(r => r.json());
    $('domRes').innerHTML = Object.entries(r).map(([d, v]) => `${esc(d)} : <b class="${v === 'libre' ? 'yes' : 'no'}">${esc(v)}</b>`).join(' · ');
    return;
  }
  if (t.closest('[data-audit]')) {
    $('auditRes').textContent = 'Analyse (30 s)…';
    try { const a = await api(`/api/audit/${id}`); (suivi[id] ??= {}).audit = a; $('auditRes').innerHTML = auditText(a); refresh(); }
    catch (err) { $('auditRes').textContent = 'Échec : ' + err.message; }
    return;
  }
  if (t.closest('[data-exclu]')) { suivi[id] = await api(`/api/suivi/${id}`, { statut: 'exclu' }); d.close(); return refresh(); }
  if (t.closest('[data-qr]')) return window.open(`/qr.html?id=${id}`, '_blank');
  if (t.closest('[data-relier]')) {
    $('dnsRes').textContent = 'Configuration…';
    try {
      const r = await api(`/api/relier/${id}`, { domain: $('dom').value });
      suivi[id].domaine = r.domain;
      $('dnsRes').innerHTML = `<p>Chez votre registrar (ex. OVH → Domaines → ${esc(r.domain)} → <b>Zone DNS</b>), créez ou remplacez :</p>
        <table class="stats"><tr><th>Type</th><th>Sous-domaine</th><th>Cible</th></tr>${r.dns.map(x => `<tr><td>${x.type}</td><td>${esc(x.nom)}</td><td><b>${esc(x.valeur)}</b></td></tr>`).join('')}</table>
        <p class="mute">Supprimez les anciens enregistrements A / CNAME du même nom. Le site répond en quelques heures, avec HTTPS automatique.</p>`;
    } catch (err) { $('dnsRes').textContent = 'Échec : ' + err.message; }
    return;
  }
  if (t.closest('[data-devis]')) return window.open(`/devis.html?id=${id}`, '_blank');
  if (t.closest('[data-copy]')) { navigator.clipboard.writeText($(t.dataset.copy).value); t.textContent = 'Copié ✓'; return; }
  if (t.closest('[data-publish]')) {
    t.disabled = true; t.textContent = 'Publication…';
    const go = async force => { const r = await api(`/api/publish/${id}`, { force }); (suivi[id] ??= {}).url ??= r.url; window.open(r.url, '_blank'); };
    try { await go(false); }
    catch (err) {
      const issues = err.data?.issues;
      if (issues && confirm(`Avant de publier, il reste :\n\n• ${issues.join('\n• ')}\n\nPour une maquette de démonstration, vous pouvez publier quand même. Publier ?`))
        await go(true).catch(e => alert('Échec : ' + e.message));
      else if (!issues) alert('Échec : ' + err.message);
    }
    return openFiche(id);
  }
  if (t.closest('[data-msg]')) {
    t.disabled = true; t.textContent = 'Rédaction…';
    try {
      const m = await api(`/api/message/${id}`), p = all.find(x => x.id === id);
      const box = (k, label, rows) => `<label>${label}<textarea id="m-${k}" rows="${rows}">${esc(m[k])}</textarea></label><button class="alt" data-copy="m-${k}">Copier</button>`;
      $('msgs').innerHTML = `<div class="db" style="padding:12px 0 0">${box('objet', 'Objet', 1)}${box('email', 'E-mail', 9)}
        <a href="mailto:?subject=${encodeURIComponent(m.objet)}&body=${encodeURIComponent(m.email)}">Ouvrir dans ma messagerie</a>
        ${box('sms', 'SMS', 3)}${p.google?.phone ? `<a href="sms:${esc(p.google.phone.replace(/\s/g, ''))}?body=${encodeURIComponent(m.sms)}">Envoyer le SMS depuis le téléphone</a>` : ''}
        ${box('appel', 'Script d’appel', 10)}</div>`;
    } catch (err) { alert('Échec : ' + err.message); }
    t.disabled = false; t.textContent = 'Rédiger à nouveau';
  }
});

document.addEventListener('click', e => {
  const site = e.target.closest('button[data-site]'); if (site) return createSite(site.dataset.site, site);
  const cl = e.target.closest('[data-client]'); if (cl) return openClient(cl.dataset.client);
  const open = e.target.closest('[data-open]'); if (open) return openFiche(open.dataset.open);
  const c = e.target.closest('.chip[data-b]');
  if (c) { branch = branch === c.dataset.b ? '' : c.dataset.b; document.querySelectorAll('.chip[data-b]').forEach(x => x.setAttribute('aria-pressed', x.dataset.b === branch)); return render(); }
  const s = e.target.closest('.chip[data-statut]');
  if (s) { statut = s.dataset.all === 'true' ? null : s.dataset.statut; render(); }
});
['q', 'city', 'web', 'rating'].forEach(id => $(id).addEventListener('input', render));

// ---------- Clients & SEO ----------
const scoreColor = n => n >= 80 ? 'var(--good)' : n >= 50 ? 'var(--warn)' : 'var(--bad)';
const ring = (n, label) => `<div class="score" style="--p:${n ?? 0};--c:${scoreColor(n ?? 0)}"><div>${n ?? '–'}<small>${label}</small></div></div>`;
const traffic = {};

async function loadClients() {
  try { ({ clients, analytics: analyticsOn } = await get('/api/clients')); } catch { clients = []; }
  await Promise.all(clients.filter(c => c.trafic && analyticsOn).map(c => get(`/api/trafic/${c.id}`).then(t => traffic[c.id] = t).catch(() => {})));
  const visites = id => (traffic[id] || []).reduce((a, d) => a + d.visites, 0);
  const seoAvg = clients.filter(c => c.seo != null);
  $('c-kpis').innerHTML = [
    kpi('hero', '🤝', nf(clients.filter(c => c.statut === 'signe').length), 'Clients signés', eur(clients.reduce((a, c) => a + (c.statut === 'signe' ? c.montant || 0 : 0), 0))),
    kpi('c1', '🌐', nf(clients.filter(c => c.url).length), 'Sites en ligne'),
    kpi('c3', '👀', analyticsOn ? nf(clients.reduce((a, c) => a + visites(c.id), 0)) : '–', 'Visites sur 30 jours', analyticsOn ? 'tous sites confondus' : 'mesure non activée'),
    kpi('c4', '🔎', seoAvg.length ? Math.round(seoAvg.reduce((a, c) => a + c.seo, 0) / seoAvg.length) + '/100' : '–', 'Score SEO moyen'),
  ].join('');
  $('c-setup').innerHTML = analyticsOn ? '' : `<div class="card" style="margin-top:16px"><h2>📈 Activer le suivi du trafic (gratuit)</h2>
    <p class="sub">Cloudflare Web Analytics : gratuit, sans cookie, aucun bandeau à afficher.</p>
    <ol class="guide"><li><span>Créez un compte gratuit sur <b>dash.cloudflare.com</b>.</span></li>
    <li><span>Copiez votre <b>Account ID</b> (dans l'URL du tableau de bord ou la page « Vue d'ensemble »).</span></li>
    <li><span><b>Mon profil → Jetons d'API → Créer un jeton</b> personnalisé avec les droits <b>Compte · Web Analytics · Modifier</b> et <b>Compte · Analytics du compte · Lire</b>.</span></li>
    <li><span>Ajoutez dans le fichier <code>.env</code> : <code>CLOUDFLARE_ACCOUNT_ID=…</code> et <code>CLOUDFLARE_API_TOKEN=…</code>, relancez, puis <b>republiez</b> chaque site.</span></li></ol></div>`;
  $('c-list').innerHTML = clients.map(c => `<div class="card client">
      <div class="hd"><div><h3>${esc(c.name)}</h3><div class="mute">${esc(c.branch)} · ${esc(title(c.city || ''))}</div>
        ${c.url ? `<a href="${esc(c.url)}" target="_blank" rel="noopener" class="mute">${esc(c.url.replace(/^https:\/\//, ''))}</a>` : '<span class="mute">pas encore publié</span>'}</div>${ring(c.seo, 'SEO')}</div>
      <div class="metrics"><div><b>${analyticsOn && c.trafic ? nf(visites(c.id)) : '–'}</b><span>visites 30 j</span></div>
        <div><b class="${c.audit ? (c.audit.perf < 50 ? 'no' : 'yes') : ''}">${c.audit ? c.audit.perf : '–'}</b><span>vitesse mobile</span></div>
        <div><b>${c.google?.rating ? '★ ' + c.google.rating : '–'}</b><span>${c.google?.reviews ?? 0} avis Google</span></div></div>
      <div class="actions" style="justify-content:space-between"><span class="spark" data-id="${c.id}"></span><button class="go" data-client="${c.id}">Détails</button></div>
    </div>`).join('') || '<div class="empty" style="grid-column:1/-1">Vos clients apparaîtront ici dès qu\'un site est publié ou qu\'un prospect passe en « Signé ».</div>';
  const factures = await get('/api/factures').catch(() => []);
  const retard = f => !f.payeLe && f.echeance < today();
  $('c-factures').innerHTML = factures.length ? `<table class="stats"><tr><th>Facture</th><th>Client</th><th>Date</th><th>Montant</th><th>Statut</th></tr>
    ${factures.slice().reverse().map(f => `<tr><td><a href="/facture.html?n=${f.numero}" target="_blank">${f.numero}</a></td><td>${esc(f.client.nom)}</td><td>${new Date(f.date).toLocaleDateString('fr-FR')}</td><td>${eur(f.ttc)}</td>
      <td><span class="badge ${f.payeLe ? 'signe' : retard(f) ? 'refuse' : 'devis'}">${f.payeLe ? 'Payée' : retard(f) ? 'En retard' : 'À payer'}</span></td></tr>`).join('')}</table>
    <p class="mute">À encaisser : <b>${eur(factures.filter(f => !f.payeLe).reduce((a, f) => a + f.ttc, 0))}</b> · Créez une facture depuis le devis d'un client (« Transformer en facture »).</p>`
    : '<div class="empty">Aucune facture. Ouvrez le devis d\'un client signé et cliquez « Transformer en facture ».</div>';
  document.querySelectorAll('.spark').forEach(s => traffic[s.dataset.id] && spark(s, traffic[s.dataset.id].map(d => ({ value: d.visites }))));
}

async function openClient(id) {
  const c = clients.find(x => x.id === id), d = $('clientDlg');
  d.innerHTML = `<div class="dh"><div><h2>${esc(c.name)}</h2><div class="mute">${c.url ? esc(c.url) : 'pas encore publié'}</div></div><button class="alt" data-close aria-label="Fermer">✕</button></div>
    <div class="db"><div class="grid half">
      <div class="card"><h2>Visites par jour</h2><p class="sub">30 derniers jours</p><div id="cd-line"></div></div>
      <div class="card"><h2>Vitesse et référencement (Google)</h2><p class="sub">PageSpeed Insights, mobile</p>
        <div class="actions" style="gap:18px">${ring(c.audit?.perf, 'vitesse')}${ring(c.audit?.seo, 'SEO')}</div>
        <div class="actions" style="margin-top:14px"><button class="alt" data-paudit>Lancer l'analyse</button><span id="cd-audit" class="mute">${c.audit ? 'Dernière analyse : ' + new Date(c.audit.at).toLocaleDateString('fr-FR') : ''}</span></div></div>
    </div>
    <div class="card"><div class="hd" style="display:flex;justify-content:space-between;gap:12px"><div><h2>Audit SEO de la page</h2><p class="sub">12 points vérifiés sur la version publiée</p></div><div id="cd-ring"></div></div><ul class="checks" id="cd-checks"></ul></div>
    <div class="actions"><button class="alt" data-open="${id}">Ouvrir la fiche</button><a class="btn" href="/edit.html?id=${id}" target="_blank">✏️ Modifier le site</a></div></div>`;
  d.showModal();
  const box = $('cd-line');
  if (!analyticsOn) box.innerHTML = '<div class="empty">Activez Cloudflare Web Analytics (voir l\'onglet) pour suivre les visites.</div>';
  else if (!traffic[id]) box.innerHTML = '<div class="empty">Republiez ce site pour activer la mesure.</div>';
  else line(box, traffic[id].map(t => ({ date: t.date, value: t.visites })), { color: 'var(--s3)', label: 'Visites' });
  try {
    const r = await get(`/api/seo/${id}`);
    $('cd-ring').innerHTML = ring(r.score, 'SEO');
    $('cd-checks').innerHTML = r.checks.sort((a, b) => a.ok - b.ok).map(k => `<li class="${k.ok ? 'ok' : 'ko'}"><span class="c" aria-label="${k.ok ? 'validé' : 'à corriger'}">${k.ok ? '✓' : '✗'}</span><span>${esc(k.label)}${k.ok ? '' : `<small>${esc(k.conseil)}</small>`}</span></li>`).join('');
  } catch (e) { $('cd-checks').innerHTML = `<li class="ko"><span class="c">✗</span><span>Pas encore de site pour ce client<small>Ouvrez la fiche, cliquez « Créer le site » puis « Publier en ligne ».</small></span></li>`; }
}
$('clientDlg').addEventListener('click', async e => {
  const d = $('clientDlg');
  if (e.target === d || e.target.closest('[data-close]')) return d.close();
  if (e.target.closest('[data-open]')) d.close();
  const b = e.target.closest('[data-paudit]'); if (!b) return;
  b.disabled = true; $('cd-audit').textContent = 'Analyse en cours (30 s)…';
  try { const a = await api(`/api/audit/${d.querySelector('[data-open]').dataset.open}`); clients.find(x => x.id === d.querySelector('[data-open]').dataset.open).audit = a; openClient(d.querySelector('[data-open]').dataset.open); }
  catch (err) { $('cd-audit').textContent = 'Échec : ' + err.message; b.disabled = false; }
});

// ---------- Carte ----------
const COULEURS = { '': '#8a8f9c', contacte: '#3b6fd4', interesse: '#d49b00', devis: '#8a3fc0', signe: '#1f8a5c', refuse: '#c0392b' };
let map, layer;
$('carte').onclick = () => {
  $('mapDlg').showModal();
  if (!map) {
    map = L.map('map', { preferCanvas: true }).setView([48.1, 5.14], 9);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { attribution: '© OpenStreetMap' }).addTo(map);
  }
  layer?.remove(); layer = L.layerGroup().addTo(map);
  const pts = filtered().filter(p => p.lat);
  for (const p of pts) L.circleMarker([p.lat, p.lon], { radius: 6, color: COULEURS[st(p).statut || ''], fillOpacity: .8 })
    .bindPopup(`<b>${esc(p.name)}</b><br>${esc(p.address)}<br><button class="go" data-open="${p.id}">Fiche</button>`).addTo(layer);
  setTimeout(() => { map.invalidateSize(); if (pts.length) map.fitBounds(pts.map(p => [p.lat, p.lon]), { maxZoom: 15 }); }, 50);
};
$('mapDlg').addEventListener('click', e => { if (e.target === $('mapDlg') || e.target.closest('[data-close]')) $('mapDlg').close(); });

$('collect').addEventListener('click', async () => {
  const b = $('collect'); b.disabled = true; b.textContent = 'Vérification…';
  try { await api('/api/collect'); location.reload(); }
  catch (e) { alert('Échec : ' + e.message); b.disabled = false; b.textContent = '↻ Vérifier sur Google'; }
});

let rz; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => !$('v-dash').hidden && renderDash(), 200); });

// ---------- Démarrage ----------
get('/api/prospects').then(d => {
  all = d.prospects; suivi = d.suivi || {};
  const counts = {}; all.forEach(p => counts[p.branch] = (counts[p.branch] || 0) + 1);
  $('branches').innerHTML = Object.entries(counts).sort((a, b) => b[1] - a[1])
    .map(([b, n]) => `<button class="chip" data-b="${esc(b)}" aria-pressed="false">${esc(b)} · ${n}</button>`).join('');
  $('city').innerHTML += [...new Set(all.map(p => p.city))].sort().map(c => `<option>${esc(c)}</option>`).join('');
  const h = new Date().getHours();
  document.querySelector('h1.page').textContent = (h < 18 ? 'Bonjour' : 'Bonsoir') + ' 👋';
  $('meta').textContent = `${nf(all.length)} établissements en Haute-Marne · ${nf(all.filter(p => p.google).length)} vérifiés sur Google · données du ${new Date(d.updatedAt).toLocaleDateString('fr-FR')}`;
  let v = 'dash'; try { v = localStorage.getItem('moshi.view') || 'dash'; } catch {}
  show(v);
}).catch(() => $('meta').textContent = 'Aucune donnée : cliquez sur « Vérifier sur Google ».');
