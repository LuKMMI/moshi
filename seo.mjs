// SEO local : ce qu'on ajoute à chaque site publié, et l'audit qu'on en fait.
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const title = s => String(s).toLowerCase().replace(/(^|[\s'-])\p{L}/gu, m => m.toUpperCase());

// Données structurées LocalBusiness : c'est ce que Google lit pour la recherche locale et Maps.
export function jsonLd(p, url) {
  const ld = {
    '@context': 'https://schema.org', '@type': 'LocalBusiness', name: title(p.name), url,
    address: { '@type': 'PostalAddress', streetAddress: p.address?.replace(/\s*\d{5}\s.*$/, ''), postalCode: p.address?.match(/\d{5}/)?.[0], addressLocality: title(p.city || ''), addressCountry: 'FR' },
  };
  if (p.lat) ld.geo = { '@type': 'GeoCoordinates', latitude: p.lat, longitude: p.lon };
  if (p.google?.phone) ld.telephone = p.google.phone;
  if (p.google?.mapsUrl) ld.hasMap = p.google.mapsUrl;
  return JSON.stringify(ld).replace(/</g, '\\u003c');
}

// Complète la page sans toucher au contenu : lang, canonique, Open Graph, LocalBusiness, analytics.
export function enhance(html, p, url, extraHead = '') {
  let h = html.replace(/<html(?![^>]*\blang=)/i, '<html lang="fr"');
  const t = h.match(/<title>([^<]*)<\/title>/i)?.[1] || title(p.name);
  const d = h.match(/<meta\s+name=["']description["']\s+content=["']([^"']*)/i)?.[1] || `${title(p.name)}, ${p.branch} à ${title(p.city || '')}.`;
  const add = [
    !/rel=["']canonical/i.test(h) && `<link rel="canonical" href="${esc(url)}">`,
    !/<meta\s+name=["']description/i.test(h) && `<meta name="description" content="${esc(d)}">`,
    !/property=["']og:title/i.test(h) && `<meta property="og:title" content="${esc(t)}"><meta property="og:description" content="${esc(d)}"><meta property="og:type" content="website"><meta property="og:url" content="${esc(url)}"><meta property="og:locale" content="fr_FR">`,
    !/"LocalBusiness"/.test(h) && `<script type="application/ld+json">${jsonLd(p, url)}</script>`,
    extraHead,
  ].filter(Boolean).join('\n');
  return h.replace(/<\/head>/i, `${add}\n</head>`);
}

export const robots = url => `User-agent: *\nAllow: /\nSitemap: ${new URL('/sitemap.xml', url)}\n`;
export const sitemap = url => `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>${esc(url)}</loc><lastmod>${new Date().toISOString().slice(0, 10)}</lastmod></url></urlset>\n`;

// Audit SEO local : 12 points vérifiables dans la page, avec le conseil à appliquer.
export function seoCheck(html, p, ctx = {}) {
  const text = s => (s || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
  const t = text(html.match(/<title>([\s\S]*?)<\/title>/i)?.[1]);
  const d = html.match(/<meta\s+name=["']description["']\s+content=["']([^"']*)/i)?.[1] || '';
  const h1 = [...html.matchAll(/<h1[^>]*>([\s\S]*?)<\/h1>/gi)].map(m => text(m[1]));
  const imgs = [...html.matchAll(/<img\b[^>]*>/gi)].map(m => m[0]);
  const city = (p.city || '').toLowerCase().split(/[-\s]/)[0];
  const kb = Math.round(Buffer.byteLength(html) / 1024);
  const checks = [
    [t.length >= 20 && t.length <= 65, `Titre de page (${t.length} caractères)`, 'Entre 20 et 65 caractères, avec le métier et la ville.'],
    [d.length >= 70 && d.length <= 160, `Description Google (${d.length} caractères)`, 'Entre 70 et 160 caractères : c’est le texte affiché sous le lien dans Google.'],
    [h1.length === 1, `Un seul grand titre H1 (${h1.length} trouvé${h1.length > 1 ? 's' : ''})`, 'Une page = un seul H1, le nom du commerce.'],
    [!!city && (t + ' ' + h1.join(' ') + ' ' + d).toLowerCase().includes(city), 'Ville citée dans le titre ou la description', 'Les gens cherchent « coiffeur Chaumont » : la ville doit apparaître.'],
    [/name=["']viewport/i.test(html), 'Adapté au mobile (viewport)', 'Ajoutez la balise viewport.'],
    [/"LocalBusiness"/.test(html), 'Fiche entreprise pour Google (données structurées)', 'Ajoutée automatiquement à la publication.'],
    [/<link[^>]+rel=["']canonical/i.test(html), 'Adresse officielle de la page (canonique)', 'Ajoutée automatiquement à la publication.'],
    [/og:title/i.test(html), 'Aperçu Facebook / WhatsApp (Open Graph)', 'Ajouté automatiquement à la publication.'],
    [imgs.every(i => /\balt=["'][^"']+/i.test(i)), `Photos décrites (${imgs.filter(i => /\balt=["'][^"']+/i.test(i)).length}/${imgs.length})`, 'Chaque photo doit avoir un texte alternatif (alt).'],
    [/href=["']tel:/i.test(html), 'Téléphone cliquable', 'Un lien « tel: » permet d’appeler en un geste sur mobile.'],
    [kb <= 600, `Poids de la page (${kb} Ko)`, 'Au-delà de 600 Ko la page est lente sur mobile : réduisez les photos.'],
    [!!ctx.domaine, ctx.domaine ? `Nom de domaine propre (${ctx.domaine})` : 'Nom de domaine propre', 'Une adresse en .fr inspire confiance et se référence mieux qu’un .netlify.app.'],
  ].map(([ok, label, conseil]) => ({ ok: !!ok, label, conseil }));
  return { score: Math.round(100 * checks.filter(c => c.ok).length / checks.length), checks };
}
