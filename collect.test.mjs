import test from 'node:test';
import assert from 'node:assert/strict';
import { branchOf, score } from './collect.mjs';
import { templateSite } from './sitegen.mjs';

test('branche : le préfixe NAF le plus long gagne', () => {
  assert.equal(branchOf('10.71C'), 'Métiers de bouche');
  assert.equal(branchOf('96.02A'), 'Coiffure & beauté');
  assert.equal(branchOf('96.01A'), 'Services à la personne');
  assert.equal(branchOf('99.99Z'), 'Autres');
});

test('score : bonne note + avis, zéro si déjà un site', () => {
  assert.ok(score({ google: { rating: 4.8, reviews: 120 } }) > score({ google: { rating: 4.8, reviews: 3 } }));
  assert.equal(score({ website: 'oui', google: { rating: 5, reviews: 99 } }), 0);
  assert.equal(score({}), 0);
});

test('modèle de site : échappe le HTML', () => {
  const html = templateSite({ name: '<script>x</script>', city: 'Langres', branch: 'Autres', address: '1 rue' });
  assert.ok(!html.includes('<script>x'));
});

test('exclusions : associations et holdings', async () => {
  const { EXCLUDED } = await import('./collect.mjs');
  assert.ok(EXCLUDED.test('94.99Z') && EXCLUDED.test('70.10Z'));
  assert.ok(!EXCLUDED.test('56.10A'));
});

test('suivi : valide statut, date et note', async () => {
  const { cleanSuivi } = await import('./server.mjs');
  assert.deepEqual(cleanSuivi({ statut: 'signe', relance: '2026-12-01', note: 'ok' }), { statut: 'signe', relance: '2026-12-01', note: 'ok' });
  assert.throws(() => cleanSuivi({ statut: 'pirate' }));
  assert.throws(() => cleanSuivi({ relance: '../x' }));
  assert.equal(cleanSuivi({ note: 'x'.repeat(9000) }).note.length, 5000);
});

test('messages modèle : mentionne le lien de la maquette', async () => {
  const { templateMessages } = await import('./sitegen.mjs');
  const m = templateMessages({ name: 'CHEZ PAUL', city: 'LANGRES' }, 'https://x.netlify.app');
  assert.ok(m.email.includes('https://x.netlify.app') && m.sms.length <= 160, m.sms.length);
  assert.ok(m.email.includes('STOP') && m.sms.includes('STOP'), 'mention de refus RGPD');
});

test('Facebook seulement : détecté et prioritaire', async () => {
  const { isSocial } = await import('./collect.mjs');
  assert.ok(isSocial('https://www.facebook.com/salon') && isSocial('https://instagram.com/x') && !isSocial('https://salon-eva.fr'));
  const g = { rating: 4.5, reviews: 40 };
  assert.ok(score({ website: 'facebook', google: g }) > score({ website: 'non', google: g }));
});

test('export CSV et nom de domaine', async () => {
  const { toCsv, slug } = await import('./server.mjs');
  assert.equal(toCsv([['a;b', 'dit "oui"']]), '﻿"a;b";"dit ""oui"""');
  assert.equal(slug("Boulangerie L'Épi d'Or"), 'boulangerie-l-epi-d-or');
});

test('site : avis Google échappés et mentions légales', () => {
  const p = { name: 'EVA', legalName: 'EVA SARL', id: '12345678900011', city: 'Langres', branch: 'Autres', address: '1 rue' };
  const html = templateSite(p, { photos: [{ url: 'https://x/a.jpg', auteur: 'Bob' }, { url: 'https://x/b.jpg', auteur: 'Ann' }], reviews: [{ note: 5, texte: '<img onerror=x>', auteur: 'Zoé', quand: 'il y a 1 mois' }] });
  assert.ok(!html.includes('<img onerror') && html.includes('SIRET 12345678900011') && html.includes('Photo : Ann'));
});

test('nom de domaine : validation', async () => {
  const { isDomain } = await import('./publish.mjs');
  assert.ok(isDomain('boulangerie-dupont.fr') && isDomain('www.salon.com'));
  assert.ok(!isDomain('x.fr/../a') && !isDomain('-x.fr') && !isDomain('a..fr'));
});

test('SEO : enrichissement et audit', async () => {
  const { enhance, seoCheck, sitemap } = await import('./seo.mjs');
  const p = { id: '12345678900011', name: 'SALON EVA', city: 'CHAUMONT', branch: 'Coiffure & beauté', address: '3 RUE DE LA GARE 52000 CHAUMONT', lat: 48.1, lon: 5.1, google: { phone: '03 25 00 00 00' } };
  const html = enhance(templateSite(p), p, 'https://salon-eva.fr/');
  assert.ok(html.includes('"LocalBusiness"') && html.includes('"postalCode":"52000"') && html.includes('rel="canonical"'));
  assert.equal((html.match(/LocalBusiness/g) || []).length, 1);
  const twice = enhance(html, p, 'https://salon-eva.fr/');
  assert.equal((twice.match(/LocalBusiness|rel="canonical"/g) || []).length, 2, 'republier ne duplique rien');
  const r = seoCheck(html, p, { domaine: 'salon-eva.fr' });
  assert.ok(r.score >= 75, JSON.stringify(r.checks.filter(c => !c.ok)));
  assert.ok(sitemap('https://salon-eva.fr/').includes('<loc>https://salon-eva.fr/</loc>'));
});

test('sécurité : seules les requêtes de l’interface passent', async () => {
  const { allowed } = await import('./server.mjs');
  const r = (headers, method = 'POST', url = '/api/suivi/1') => allowed({ url, method, headers: { host: 'localhost:3000', ...headers } });
  assert.ok(r({ 'content-type': 'application/json', origin: 'http://localhost:3000', 'sec-fetch-site': 'same-origin' }));
  assert.ok(!r({ 'content-type': 'text/plain' }), 'formulaire ou fetch no-cors');
  assert.ok(!r({ 'content-type': 'application/json', origin: 'https://evil.example', 'sec-fetch-site': 'cross-site' }));
  assert.ok(!r({ 'sec-fetch-site': 'cross-site' }, 'GET', '/api/qr/1'), 'image ou lien piégé');
  assert.ok(!allowed({ url: '/', method: 'GET', headers: { host: 'evil.example:3000' } }), 'DNS rebinding');
  assert.ok(r({ 'sec-fetch-site': 'same-origin' }, 'GET', '/api/prospects'));
});

test('factures : numérotation continue et validation', async () => {
  const { nextNumero, cleanFacture } = await import('./server.mjs');
  assert.equal(nextNumero([], 2026), 'F-2026-0001');
  assert.equal(nextNumero([{ numero: 'F-2025-0007' }, { numero: 'F-2026-0001' }], 2026), 'F-2026-0002');
  const f = cleanFacture({ id: '12345678900011', lignes: [['Site', 1, 490], ['Maintenance', 12, 15], ['', 1, 9]], tva: true });
  assert.deepEqual([f.lignes.length, f.ht, f.ttc], [2, 670, 804]);
  assert.throws(() => cleanFacture({ id: '../x', lignes: [['a', 1, 1]] }));
  assert.throws(() => cleanFacture({ id: '12345678900011', lignes: [] }));
});

test('avant publication : manques et contenu Google signalés', async () => {
  const { preflight, contactForm } = await import('./seo.mjs');
  assert.equal(preflight('<p>Horaires</p>').length, 0);
  assert.equal(preflight('<p>[À compléter avec le commerçant]</p><img src="https://lh3.googleusercontent.com/x">').length, 2);
  const h = contactForm('<html><body><main></main><footer>x</footer></body></html>');
  assert.ok(h.indexOf('data-netlify') < h.indexOf('<footer') && contactForm(h) === h);
});

test('Google : données effacées après 30 jours, identifiant gardé', async () => {
  const { expireGoogle } = await import('./collect.mjs');
  const g = { found: true, placeId: 'abc', rating: 4.5, reviews: 10, phone: '03', checkedAt: 0 };
  assert.deepEqual(expireGoogle(g, 31 * 864e5), { found: true, placeId: 'abc', checkedAt: 0, expire: true });
  assert.equal(expireGoogle(g, 5 * 864e5), g);
});
