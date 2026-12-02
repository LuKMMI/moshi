// Trafic des sites clients avec Cloudflare Web Analytics : gratuit, sans cookie (pas de bandeau à afficher).
const API = 'https://api.cloudflare.com/client/v4';
const { CLOUDFLARE_API_TOKEN: TOKEN, CLOUDFLARE_ACCOUNT_ID: ACCOUNT } = process.env;
export const enabled = !!(TOKEN && ACCOUNT);

async function cf(path, body) {
  const r = await fetch(API + path, { method: 'POST', headers: { Authorization: `Bearer ${TOKEN}`, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const j = await r.json();
  if (!r.ok || j.success === false || j.errors?.length) throw new Error(`Cloudflare : ${JSON.stringify(j.errors || r.status)}`);
  return j;
}

// Crée la mesure d'audience d'un site ; renvoie { tag, token } à garder dans le suivi.
export async function registerSite(host) {
  const { result } = await cf(`/accounts/${ACCOUNT}/rum/site_info`, { host, auto_install: false });
  return { tag: result.site_tag, token: result.site_token };
}

export const beacon = token => `<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{"token": "${token.replace(/[^\w-]/g, '')}"}'></script>`;

const cache = new Map();
// Visites et pages vues par jour sur les 30 derniers jours (mis en cache 1 h).
export async function traffic(tag, days = 30) {
  const hit = cache.get(tag);
  if (hit && Date.now() - hit.at < 36e5) return hit.data;
  const since = new Date(Date.now() - days * 864e5).toISOString().slice(0, 10);
  const query = `query($a:String!,$t:String!,$s:Date!){viewer{accounts(filter:{accountTag:$a}){rumPageloadEventsAdaptiveGroups(limit:100,filter:{siteTag:$t,date_geq:$s},orderBy:[date_ASC]){count sum{visits} dimensions{date}}}}}`;
  const j = await cf('/graphql', { query, variables: { a: ACCOUNT, t: tag, s: since } });
  const rows = j.data.viewer.accounts[0]?.rumPageloadEventsAdaptiveGroups || [];
  const byDate = new Map(rows.map(r => [r.dimensions.date, { visites: r.sum.visits, pages: r.count }]));
  // Une valeur par jour, zéro compris, pour une courbe continue.
  const data = Array.from({ length: days + 1 }, (_, i) => {
    const date = new Date(Date.parse(since) + i * 864e5).toISOString().slice(0, 10);
    return { date, ...(byDate.get(date) || { visites: 0, pages: 0 }) };
  });
  cache.set(tag, { at: Date.now(), data });
  return data;
}
