// Interface web : prospects, suivi commercial, sites, messages, devis. Aucune dépendance serveur.
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir, copyFile, readdir, rm } from 'node:fs/promises';
import { extname } from 'node:path';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { pathToFileURL } from 'node:url';
import { generateSite, generateMessages, placeIdOf } from './sitegen.mjs';
import { publish, linkDomain, isDomain } from './publish.mjs';
import QRCode from 'qrcode';
import { enhance, robots, sitemap, seoCheck, preflight, contactForm } from './seo.mjs';
import * as analytics from './analytics.mjs';

const file = p => new URL(p, import.meta.url);
const DATA = file('./data/prospects.json'), SEED = file('./data/seed.json'), SUIVI = file('./data/suivi.json'), FACTURES = file('./data/factures.json');
const TYPES = { '.html': 'text/html; charset=utf-8', '.json': 'application/json', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png' };
export const STATUTS = ['', 'contacte', 'interesse', 'devis', 'signe', 'refuse', 'exclu'];
let collecting = false;

const load = async () => JSON.parse(await readFile(DATA, 'utf8').catch(() => readFile(SEED, 'utf8')));
const loadSuivi = async () => JSON.parse(await readFile(SUIVI, 'utf8').catch(() => '{}'));
const save = (url, obj) => writeFile(url, JSON.stringify(obj, null, 1));
const send = (res, code, obj) => res.writeHead(code, { 'Content-Type': 'application/json' }).end(JSON.stringify(obj));
async function body(req) {
  let s = '';
  for await (const c of req) if ((s += c).length > 5e6) throw new Error('requête trop grosse');
  return s ? JSON.parse(s) : {};
}

// Valide une mise à jour du suivi venant du navigateur.
export function cleanSuivi(b) {
  const out = {};
  if ('statut' in b) { if (!STATUTS.includes(b.statut)) throw new Error('statut invalide'); out.statut = b.statut; }
  if ('note' in b) out.note = String(b.note).slice(0, 5000);
  if ('montant' in b) { const m = Number(b.montant); if (!(m >= 0)) throw new Error('montant invalide'); out.montant = m; }
  if ('relance' in b) { if (b.relance && !/^\d{4}-\d{2}-\d{2}$/.test(b.relance)) throw new Error('date invalide'); out.relance = b.relance; }
  return out;
}

// Nom de domaine probable : "Boulangerie Dupont" -> "boulangerie-dupont".
export const slug = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 63);

// CSV lisible par Excel en français : séparateur ";", BOM UTF-8, guillemets échappés.
export const toCsv = rows => '\ufeff' + rows.map(r => r.map(v => `"${String(v ?? '').replace(/"/g, '""')}"`).join(';')).join('\r\n');

// RDAP : registre officiel des noms de domaine. 404 = libre.
async function domainFree(d) {
  const url = d.endsWith('.fr') ? `https://rdap.nic.fr/domain/${d}` : `https://rdap.verisign.com/com/v1/domain/${d}`;
  const r = await fetch(url).catch(() => null);
  return r?.status === 404 ? 'libre' : r?.ok ? 'pris' : 'inconnu';
}

// PageSpeed Insights (gratuit) : note mobile de performance et de référencement d'un site existant.
async function audit(siteUrl) {
  const q = new URLSearchParams({ url: siteUrl, strategy: 'mobile' });
  q.append('category', 'PERFORMANCE'); q.append('category', 'SEO');
  if (process.env.GOOGLE_PLACES_API_KEY) q.set('key', process.env.GOOGLE_PLACES_API_KEY);
  const r = await fetch(`https://www.googleapis.com/pagespeedonline/v5/runPagespeed?${q}`);
  const d = await r.json();
  if (!r.ok) throw new Error(d.error?.message || `PageSpeed ${r.status}`);
  const c = d.lighthouseResult.categories;
  return { perf: Math.round(c.performance.score * 100), seo: Math.round(c.seo.score * 100), at: new Date().toISOString() };
}

// Sauvegarde du suivi à chaque démarrage ; on garde les 30 dernières.
async function backup() {
  const dir = file('./data/sauvegardes/');
  await mkdir(dir, { recursive: true });
  const day = new Date().toISOString().slice(0, 10);
  await copyFile(SUIVI, new URL(`suivi-${day}.json`, dir)).catch(() => {});
  await copyFile(FACTURES, new URL(`factures-${day}.json`, dir)).catch(() => {});
  for (const old of (await readdir(dir)).sort().reverse().slice(60)) await rm(new URL(old, dir));
}

// Publie la page avec le SEO local complété, robots.txt, sitemap.xml et la mesure d'audience.
async function publishSite(p, s) {
  const html = await readFile(file(`./sites/${p.id}/index.html`), 'utf8');
  const deploy = async () => Object.assign(s, await publish(url => ({
    '/index.html': enhance(contactForm(html), p, url, s.cf ? analytics.beacon(s.cf.token) : ''),
    '/robots.txt': robots(url), '/sitemap.xml': sitemap(url),
  }), s.siteId, s.domaine), { publieLe: new Date().toISOString() });
  await deploy();
  // La mesure d'audience se crée avec l'adresse définitive du site, connue seulement après la 1re publication.
  if (analytics.enabled && !s.cf) {
    s.cf = await analytics.registerSite(s.domaine || new URL(s.url).host).catch(e => (console.warn(e.message), undefined));
    if (s.cf) await deploy();
  }
}

// Factures : numérotation continue par année, sans trou ni réutilisation (obligation légale).
// Une facture émise n'est plus modifiable ; seul son paiement s'enregistre.
export function nextNumero(factures, year = new Date().getFullYear()) {
  const n = factures.filter(f => f.numero.startsWith(`F-${year}-`)).length + 1;
  return `F-${year}-${String(n).padStart(4, '0')}`;
}
export function cleanFacture(b) {
  if (!/^\d{14}$/.test(b.id || '')) throw new Error('client invalide');
  const lignes = (b.lignes || []).map(([label, qte, prix]) => [String(label).slice(0, 300), Number(qte), Number(prix)])
    .filter(([label, q, p]) => label.trim() && q > 0 && p >= 0);
  if (!lignes.length || lignes.length > 50) throw new Error('lignes invalides');
  const ht = Math.round(lignes.reduce((a, [, q, p]) => a + q * p, 0) * 100) / 100;
  return { id: b.id, lignes, tva: !!b.tva, ht, ttc: Math.round(ht * (b.tva ? 1.2 : 1) * 100) / 100,
    emetteur: String(b.emetteur || '').slice(0, 1000), conditions: String(b.conditions || '').slice(0, 2000) };
}
const loadFactures = async () => JSON.parse(await readFile(FACTURES, 'utf8').catch(() => '[]'));

// Seule l'interface elle-même peut appeler l'API : bloque les autres sites ouverts dans le navigateur
// (requêtes « cross-site ») et le DNS rebinding (nom d'hôte étranger qui pointe vers 127.0.0.1).
export function allowed(req) {
  const h = req.headers, local = /^(localhost|127\.0\.0\.1)(:\d+)?$/;
  if (!local.test(h.host || '')) return false;
  if (!req.url.startsWith('/api/')) return true;
  if (h['sec-fetch-site'] && !['same-origin', 'none'].includes(h['sec-fetch-site'])) return false;
  if (h.origin && !local.test(h.origin.replace(/^http:\/\//, ''))) return false;
  return req.method !== 'POST' || /^application\/json/.test(h['content-type'] || '');
}

async function handle(req, res) {
  if (!allowed(req)) return send(res, 403, { error: 'requête refusée' });
  const url = new URL(req.url, 'http://x');
  const [, action, id] = url.pathname.match(/^\/api\/(sites|suivi|publish|message|prospect|audit|domaine|html|relier|qr|trafic|seo)\/(\d{14})$/) || [];
  const post = req.method === 'POST';

  if (action) {
    const db = await load(), p = db.prospects.find(x => x.id === id);
    if (!p) return send(res, 404, { error: 'prospect inconnu' });
    const suivi = await loadSuivi(), s = suivi[id] ??= {};
    const siteFile = file(`./sites/${id}/index.html`);

    if (action === 'prospect') return send(res, 200, { ...p, suivi: s });
    if (action === 'sites' && post) {
      const { html, engine } = await generateSite(p);
      await mkdir(file(`./sites/${id}/`), { recursive: true });
      await writeFile(siteFile, html);
      p.siteGenerated = { at: new Date().toISOString(), engine };
      await save(DATA, db);
      return send(res, 200, { url: `/sites/${id}/`, engine });
    }
    if (action === 'suivi' && post) {
      const upd = cleanSuivi(await body(req));
      if (upd.statut === 'signe' && s.statut !== 'signe') upd.signeLe = new Date().toISOString();
      Object.assign(s, upd, { maj: new Date().toISOString() });
      await save(SUIVI, suivi);
      return send(res, 200, s);
    }
    if (action === 'publish' && post) {
      const html = await readFile(siteFile, 'utf8').catch(() => null);
      if (!html) return send(res, 400, { error: 'créez d’abord le site' });
      // Une maquette peut partir avec ses manques ; on demande confirmation (force) en le disant clairement.
      const issues = preflight(html);
      if (issues.length && !(await body(req)).force) return send(res, 409, { error: 'à vérifier avant publication', issues });
      await publishSite(p, s);
      await save(SUIVI, suivi);
      return send(res, 200, { url: s.domaine ? `https://${s.domaine}` : s.url });
    }
    if (action === 'audit' && post) {
      // Le site qu'on a publié pour le client, sinon son site actuel.
      const target = s.domaine ? `https://${s.domaine}/` : s.url || (p.website === 'oui' ? p.websiteUrl : '');
      if (!/^https?:\/\//.test(target || '')) return send(res, 400, { error: 'adresse du site inconnue' });
      s.audit = await audit(target);
      await save(SUIVI, suivi);
      return send(res, 200, s.audit);
    }
    if (action === 'domaine') {
      const base = slug(p.name);
      const [fr, com] = await Promise.all([domainFree(`${base}.fr`), domainFree(`${base}.com`)]);
      return send(res, 200, { [`${base}.fr`]: fr, [`${base}.com`]: com });
    }
    if (action === 'html' && post) {
      const { html } = await body(req);
      if (typeof html !== 'string' || !/<\/html>\s*$/i.test(html)) return send(res, 400, { error: 'page invalide' });
      await writeFile(siteFile, html);
      s.modifie = new Date().toISOString();
      await save(SUIVI, suivi);
      return send(res, 200, { ok: true });
    }
    if (action === 'relier' && post) {
      const domain = String((await body(req)).domain || '').trim().toLowerCase();
      if (!isDomain(domain)) return send(res, 400, { error: 'nom de domaine invalide' });
      if (preflight(await readFile(siteFile, 'utf8')).length) return send(res, 409, { error: 'corrigez d’abord le site (mentions « [À compléter] » ou contenu Google) : voir Clients & SEO' });
      if (!s.siteId) return send(res, 400, { error: 'publiez d’abord le site en ligne' });
      Object.assign(s, { domaine: domain.replace(/^www\./, '') });
      const r = await linkDomain(s.siteId, domain);
      await publishSite(p, s); // republie : adresse canonique et sitemap pointent sur le nouveau domaine
      await save(SUIVI, suivi);
      return send(res, 200, r);
    }
    if (action === 'trafic') {
      if (!analytics.enabled) return send(res, 400, { error: 'ajoutez CLOUDFLARE_API_TOKEN et CLOUDFLARE_ACCOUNT_ID dans .env' });
      if (!s.cf) return send(res, 400, { error: 'republiez le site pour activer la mesure du trafic' });
      return send(res, 200, await analytics.traffic(s.cf.tag));
    }
    if (action === 'seo') {
      const html = await readFile(siteFile, 'utf8').catch(() => null);
      if (!html) return send(res, 400, { error: 'créez d’abord le site' });
      return send(res, 200, seoCheck(enhance(contactForm(html), p, s.domaine ? `https://${s.domaine}/` : s.url || 'https://exemple.fr/'), p, s));
    }
    if (action === 'qr') {
      const placeId = await placeIdOf(p).catch(() => null);
      const avis = placeId ? `https://search.google.com/local/writereview?placeid=${placeId}` : null;
      const site = s.domaine ? `https://${s.domaine}` : s.url;
      const svg = t => t ? QRCode.toString(t, { type: 'svg', margin: 1 }) : null;
      return send(res, 200, { name: p.name, avis, site, avisSvg: await svg(avis), siteSvg: await svg(site) });
    }
    if (action === 'message' && post) return send(res, 200, await generateMessages(p, s.url));
    return send(res, 405, { error: 'méthode non permise' });
  }

  if (url.pathname === '/api/collect' && post) {
    if (collecting) return send(res, 409, { error: 'collecte déjà en cours' });
    collecting = true;
    // La collecte tourne dans son propre processus ; les clés du .env sont héritées.
    try { await promisify(execFile)(process.execPath, ['collect.mjs'], { cwd: file('.'), maxBuffer: 1 << 26 }); }
    finally { collecting = false; }
    return send(res, 200, { ok: true });
  }
  if (url.pathname === '/api/export.csv') {
    const [db, suivi] = await Promise.all([load(), loadSuivi()]);
    const rows = db.prospects.filter(p => suivi[p.id] || url.searchParams.has('tout')).map(p => {
      const s = suivi[p.id] || {};
      return [p.name, p.branch, p.address, p.google?.phone, p.google?.rating, p.google?.reviews, p.website, s.statut, s.relance, s.montant, s.note, s.url, p.id];
    });
    res.writeHead(200, { 'Content-Type': 'text/csv; charset=utf-8', 'Content-Disposition': 'attachment; filename="prospects.csv"' });
    return res.end(toCsv([['Nom', 'Métier', 'Adresse', 'Téléphone', 'Note Google', 'Avis', 'Site web', 'Statut', 'Relance', 'Montant signé (€)', 'Notes', 'Site publié', 'SIRET'], ...rows]));
  }
  if (url.pathname === '/api/factures') {
    const factures = await loadFactures();
    if (!post) return send(res, 200, factures);
    const f = cleanFacture(await body(req));
    const db = await load(), p = db.prospects.find(x => x.id === f.id);
    if (!p) return send(res, 404, { error: 'client inconnu' });
    const today = new Date();
    Object.assign(f, { numero: nextNumero(factures), date: today.toISOString().slice(0, 10),
      echeance: new Date(today.getTime() + 30 * 864e5).toISOString().slice(0, 10),
      client: { nom: p.name, raison: p.legalName, adresse: p.address, siret: p.id } });
    factures.push(f);
    await save(FACTURES, factures);
    return send(res, 200, f);
  }
  const fac = url.pathname.match(/^\/api\/facture\/(F-\d{4}-\d{4})(\/paye)?$/);
  if (fac) {
    const factures = await loadFactures(), f = factures.find(x => x.numero === fac[1]);
    if (!f) return send(res, 404, { error: 'facture inconnue' });
    if (fac[2] && post) { f.payeLe = f.payeLe ? null : new Date().toISOString().slice(0, 10); await save(FACTURES, factures); }
    return send(res, 200, f);
  }
  if (url.pathname === '/api/clients') {
    const [db, suivi] = await Promise.all([load(), loadSuivi()]);
    const out = [];
    for (const p of db.prospects) {
      const s = suivi[p.id];
      if (!s || !(s.url || s.statut === 'signe')) continue;
      const html = await readFile(file(`./sites/${p.id}/index.html`), 'utf8').catch(() => null);
      const seo = html ? seoCheck(enhance(contactForm(html), p, s.domaine ? `https://${s.domaine}/` : s.url || 'https://exemple.fr/'), p, s) : null;
      out.push({ id: p.id, name: p.name, branch: p.branch, city: p.city, statut: s.statut, montant: s.montant, url: s.domaine ? `https://${s.domaine}` : s.url,
        publieLe: s.publieLe, trafic: !!s.cf, audit: s.audit, seo: seo && seo.score, google: p.google });
    }
    return send(res, 200, { clients: out, analytics: analytics.enabled });
  }
  if (url.pathname === '/api/prospects') return send(res, 200, { ...(await load()), suivi: await loadSuivi() });

  // Fichiers statiques : interface (public/) et sites générés (sites/<siret>/).
  const path = url.pathname === '/' ? '/public/index.html'
    : /^\/sites\/\d{14}\/$/.test(url.pathname) ? `${url.pathname}index.html`
    : /^\/leaflet\/(leaflet\.(js|css)|images\/[\w-]+\.png)$/.test(url.pathname) ? `/node_modules/leaflet/dist${url.pathname.slice(8)}`
    : /^\/[\w-]+\.(html|js|css)$/.test(url.pathname) ? `/public${url.pathname}` : null;
  if (!path) return send(res, 404, { error: 'introuvable' });
  try {
    res.writeHead(200, { 'Content-Type': TYPES[extname(path)] }).end(await readFile(file(`.${path}`)));
  } catch { send(res, 404, { error: 'introuvable' }); }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const port = process.env.PORT || 3000;
  await backup();
  // Accessible uniquement depuis cet ordinateur : personne d'autre sur le Wi-Fi n'utilise vos clés.
  createServer((req, res) => handle(req, res).catch(e => { console.error(e); send(res, 500, { error: e.message }); }))
    .listen(port, '127.0.0.1', () => console.log(`Prospects Haute-Marne : http://localhost:${port}`));
}
