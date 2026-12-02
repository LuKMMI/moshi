// Publication d'un site sur Netlify (gratuit) via l'API "file digest" : pas de zip, pas de dépendance.
import { createHash } from 'node:crypto';

const API = 'https://api.netlify.com/api/v1';

async function call(path, init) {
  const r = await fetch(API + path, { ...init, headers: { Authorization: `Bearer ${process.env.NETLIFY_TOKEN}`, ...init.headers } });
  if (!r.ok) throw new Error(`Netlify ${r.status} : ${await r.text()}`);
  return r.json();
}
const json = { 'Content-Type': 'application/json' };
const need = () => { if (!process.env.NETLIFY_TOKEN) throw new Error('ajoutez NETLIFY_TOKEN dans le fichier .env (voir README)'); };

// buildFiles(url) reçoit l'adresse définitive du site et renvoie { '/chemin': contenu }.
// On réutilise le site Netlify du prospect s'il existe déjà, pour garder la même adresse.
export async function publish(buildFiles, siteId, domain) {
  need();
  const site = siteId ? await call(`/sites/${siteId}`, { method: 'GET', headers: {} })
    : await call('/sites', { method: 'POST', headers: json, body: '{}' });
  const url = domain ? `https://${domain}/` : `${site.ssl_url || site.url}/`;
  const files = await buildFiles(url);
  const digests = Object.fromEntries(Object.entries(files).map(([path, body]) => [path, createHash('sha1').update(body).digest('hex')]));
  const deploy = await call(`/sites/${site.id}/deploys`, { method: 'POST', headers: json, body: JSON.stringify({ files: digests }) });
  for (const [path, body] of Object.entries(files))
    if (deploy.required?.includes(digests[path]))
      await call(`/deploys/${deploy.id}/files${path}`, { method: 'PUT', headers: { 'Content-Type': 'application/octet-stream' }, body });
  return { siteId: site.id, url: (site.ssl_url || site.url) };
}

export const isDomain = d => /^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$/.test(d);

// Relie un nom de domaine au site Netlify ; renvoie les enregistrements DNS à créer chez le registrar.
export async function linkDomain(siteId, domain) {
  need();
  const bare = domain.replace(/^www\./, '');
  const site = await call(`/sites/${siteId}`, { method: 'PATCH', headers: json, body: JSON.stringify({ custom_domain: bare, domain_aliases: [`www.${bare}`] }) });
  // Valeurs de la documentation Netlify "Configure external DNS".
  return { domain: bare, dns: [
    { type: 'A', nom: '(vide) ou @', valeur: '75.2.60.5' },
    { type: 'CNAME', nom: 'www', valeur: `${site.name}.netlify.app.` },
  ] };
}
