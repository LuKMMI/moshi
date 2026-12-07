'use strict';

/* ---------- Stockage ---------- */
const STORE_KEY = 'moshi-data-v1';
let data = load();

function load() {
  try {
    const d = JSON.parse(localStorage.getItem(STORE_KEY));
    if (d && Array.isArray(d.tx)) return withDefaults(d);
  } catch (e) { /* données corrompues : on repart de zéro */ }
  return withDefaults({ tx: [] });
}
function withDefaults(d) {
  d = { version: 3, ...d };
  if (!Array.isArray(d.goals)) d.goals = [
    { id: 'g-precaution', icon: '🛟', name: 'Épargne de précaution', target: 0, deadline: '', initial: 0, invest: false },
    { id: 'g-invest', icon: '📈', name: 'Investissement', target: 0, deadline: '', initial: 0, invest: true },
    { id: 'g-voyage', icon: '✈️', name: 'Voyage', target: 0, deadline: '', initial: 0, invest: false }
  ];
  if (!Array.isArray(d.budgets)) d.budgets = [
    { cat: 'Alimentation', limit: 300 },
    { cat: 'Restaurant', limit: 100 },
    { cat: 'Loisirs', limit: 100 },
    { cat: 'Shopping', limit: 100 }
  ];
  if (!Array.isArray(d.accounts) || !d.accounts.length) {
    d.accounts = [{ id: 'acc-main', name: 'Compte courant', start: d.startBalance || 0, anchor: null }];
  }
  if (!d.rules || typeof d.rules !== 'object') d.rules = {};
  const first = d.accounts[0].id;
  d.tx.forEach(t => { if (!t.account || !d.accounts.some(a => a.id === t.account)) t.account = first; });
  delete d.startBalance;
  return d;
}
function save() { localStorage.setItem(STORE_KEY, JSON.stringify(data)); }
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);

/* ---------- Utilitaires dates / montants ---------- */
const pad = n => String(n).padStart(2, '0');
const toKey = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const fromKey = k => { const [y, m, d] = k.split('-').map(Number); return new Date(y, m - 1, d); };
const monthKey = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
const eur = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' });
const money = n => eur.format(n);
const signed = t => (value(t) >= 0 ? '+' : '−') + money(t.amount);
const fmtMonth = d => d.toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' });
const fmtDay = k => fromKey(k).toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
const value = t => (t.type === 'deposit' || (t.type === 'saving' && t.withdraw) ? t.amount : -t.amount);
const saveValue = t => (t.type !== 'saving' ? 0 : t.withdraw ? -t.amount : t.amount); // + = mis de côté
const goalById = id => data.goals.find(g => g.id === id);
const goalLabel = id => { const g = goalById(id); return g ? `${g.icon || '🏦'} ${g.name}` : '(objectif supprimé)'; };
const sumBy = (list, f) => list.reduce((s, t) => s + f(t), 0);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

function addMonths(date, n, day) {
  const y = date.getFullYear(), m = date.getMonth() + n;
  const last = new Date(y, m + 1, 0).getDate();
  return new Date(y, m, Math.min(day, last));
}

/* ---------- État de l'interface ---------- */
const $ = s => document.querySelector(s);
const today = new Date();
let viewMonth = new Date(today.getFullYear(), today.getMonth(), 1);
let statsMonth = new Date(today.getFullYear(), today.getMonth(), 1);
let budMonth = new Date(today.getFullYear(), today.getMonth(), 1);
let selectedDay = toKey(today);
let editingId = null;

function toast(msg) {
  const t = $('#toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => t.classList.remove('show'), 2200);
}

/* ---------- Comptes ---------- */
const APP_VERSION = '5 (déc. 2026)';
const accById = id => data.accounts.find(a => a.id === id);
const isSavingsAcc = a => !!a && /livret|\bpel\b|\bcel\b|\bldds?\b|\blep\b|epargne|épargne/i.test(a.name);
// Épargne du mois : versements vers les objectifs + virements internes vers un livret
const monthSaved = list => sumBy(list, saveValue) + sumBy(list.filter(t => t.internal && isSavingsAcc(accById(t.account))), value);

// Repère les virements entre deux comptes de l'utilisateur (même montant, sens opposé, à ±4 jours)
function pairInternalTransfers() {
  const cands = data.tx.filter(t => t.imported && !t.internal && /^Virement/.test(t.name));
  let n = 0;
  cands.forEach(t => {
    if (t.internal) return;
    const m = cands.find(x => !x.internal && x !== t && x.account !== t.account && x.type !== t.type &&
      x.amount === t.amount && Math.abs(fromKey(x.date) - fromKey(t.date)) <= 4 * 864e5);
    if (m) { [t, m].forEach(x => { x.internal = true; x.category = 'Virement interne'; }); n++; }
  });
  return n;
}
function accBalance(a, upTo = toKey(new Date())) {
  const txs = data.tx.filter(t => t.account === a.id && t.date <= upTo);
  if (a.anchor && a.anchor.date <= upTo) {
    return a.anchor.amount + sumBy(txs.filter(t => t.date > a.anchor.date), value);
  }
  if (a.anchor) { // solde connu plus tard : on remonte le temps
    return a.anchor.amount - sumBy(data.tx.filter(t => t.account === a.id && t.date > upTo && t.date <= a.anchor.date), value);
  }
  return (a.start || 0) + sumBy(txs, value);
}
function setAccountBalance(a, amount, date) {
  a.anchor = { amount: Math.round(amount * 100) / 100, date };
}

/* ---------- Rendu général ---------- */
function renderAll() {
  const todayKey = toKey(new Date());
  const total = sumBy(data.accounts, a => accBalance(a, todayKey));
  const future = data.tx.filter(t => t.date > todayKey).reduce((s, t) => s + value(t), 0);
  const tb = $('#totalBalance');
  tb.textContent = money(total);
  tb.style.color = total < 0 ? 'var(--out)' : 'var(--text)';
  $('#futureBalance').textContent = future ? `à venir : ${future > 0 ? '+' : ''}${money(future)}` : '';
  renderCalendar();
  renderDay();
  renderList();
  renderStats();
  renderBudgets();
  renderAccounts();
  renderDatalists();
}

function txOfMonth(d) {
  const mk = monthKey(d);
  return data.tx.filter(t => t.date.startsWith(mk));
}

/* ---------- Calendrier ---------- */
function renderCalendar() {
  $('#monthTitle').textContent = fmtMonth(viewMonth);
  const monthTx = txOfMonth(viewMonth);
  const inSum = monthTx.filter(t => t.type === 'deposit' && !t.internal).reduce((s, t) => s + t.amount, 0);
  const outSum = monthTx.filter(t => t.type === 'expense' && !t.internal).reduce((s, t) => s + t.amount, 0);
  $('#monthIn').textContent = money(inSum);
  $('#monthOut').textContent = money(outSum);
  const saved = monthSaved(monthTx);
  $('#monthSave').textContent = money(saved);
  const net = inSum - outSum - saved;
  $('#monthNet').textContent = money(net);
  $('#monthNet').style.color = net < 0 ? 'var(--out)' : 'var(--in)';

  const byDay = {};
  data.tx.forEach(t => (byDay[t.date] ||= []).push(t));

  const grid = $('#calendarGrid');
  grid.innerHTML = '';
  const first = new Date(viewMonth);
  const offset = (first.getDay() + 6) % 7; // lundi = 0
  const start = new Date(first.getFullYear(), first.getMonth(), 1 - offset);
  const todayKey = toKey(today);

  for (let i = 0; i < 42; i++) {
    const d = new Date(start.getFullYear(), start.getMonth(), start.getDate() + i);
    if (i === 35 && d.getMonth() !== viewMonth.getMonth()) break;
    const key = toKey(d);
    const list = byDay[key] || [];
    const out = list.filter(t => t.type === 'expense').reduce((s, t) => s + t.amount, 0);
    const inn = list.filter(t => t.type === 'deposit').reduce((s, t) => s + t.amount, 0);
    const sav = sumBy(list, saveValue);

    const cell = document.createElement('div');
    cell.className = 'day' +
      (d.getMonth() !== viewMonth.getMonth() ? ' other' : '') +
      (key === todayKey ? ' today' : '') +
      (key === selectedDay ? ' selected' : '');
    cell.innerHTML =
      `<span class="num">${d.getDate()}</span>` +
      (out ? `<span class="amt out">−${compact(out)}</span>` : '') +
      (inn ? `<span class="amt in">+${compact(inn)}</span>` : '') +
      (sav ? `<span class="amt save">🏦${compact(Math.abs(sav))}</span>` : '') +
      (list.length > 0 ? `<span class="dots">${list.slice(0, 6).map(t => `<i class="dot ${t.type === 'deposit' ? 'in' : t.type === 'saving' ? 'save' : ''}"></i>`).join('')}</span>` : '');
    cell.addEventListener('click', () => {
      if (selectedDay === key && list.length === 0) { openAdd(key); return; }
      selectedDay = key;
      if (d.getMonth() !== viewMonth.getMonth()) viewMonth = new Date(d.getFullYear(), d.getMonth(), 1);
      renderCalendar();
      renderDay();
    });
    cell.addEventListener('dblclick', () => openAdd(key));
    grid.appendChild(cell);
  }
}
function compact(n) {
  return n >= 1000 ? (n / 1000).toLocaleString('fr-FR', { maximumFractionDigits: 1 }) + 'k€'
                   : n.toLocaleString('fr-FR', { maximumFractionDigits: n < 100 ? 2 : 0 }) + '€';
}

function txItem(t, showDate = false) {
  const li = document.createElement('li');
  li.className = 'tx ' + t.type;
  const sub = [t.type === 'saving' ? (t.withdraw ? 'Retrait de ' : 'Vers ') + goalLabel(t.goal) : t.company, t.category,
    data.accounts.length > 1 ? accById(t.account)?.name : null, showDate ? fromKey(t.date).toLocaleDateString('fr-FR') : null, t.imported ? null : t.note]
    .filter(Boolean).map(esc).join(' · ');
  li.innerHTML = `
    <span class="ico">${t.type === 'saving' ? '🏦' : t.type === 'deposit' ? '+' : '−'}</span>
    <div class="info"><div class="name">${esc(t.name)}</div><div class="sub">${sub || '&nbsp;'}</div></div>
    <span class="price">${signed(t)}</span>`;
  li.addEventListener('click', () => openEdit(t.id));
  return li;
}

function renderDay() {
  $('#dayTitle').textContent = fmtDay(selectedDay);
  const list = data.tx.filter(t => t.date === selectedDay).sort((a, b) => a.created - b.created);
  const ul = $('#dayList');
  ul.innerHTML = '';
  if (!list.length) {
    ul.innerHTML = `<li class="empty">Aucune opération ce jour-là.<br><button class="link-btn" id="addHere">＋ Ajouter pour ce jour</button></li>`;
    $('#addHere').addEventListener('click', () => openAdd(selectedDay));
  }
  list.forEach(t => ul.appendChild(txItem(t)));
  const net = list.reduce((s, t) => s + value(t), 0);
  const dt = $('#dayTotal');
  dt.textContent = list.length ? (net >= 0 ? '+' : '') + money(net) : '';
  dt.style.color = net < 0 ? 'var(--out)' : 'var(--in)';
}

/* ---------- Liste ---------- */
function renderList() {
  const sel = $('#filterMonth');
  const months = [...new Set(data.tx.map(t => t.date.slice(0, 7)))].sort().reverse();
  const prev = sel.value || 'all';
  sel.innerHTML = '<option value="all">Tous les mois</option>' +
    months.map(m => `<option value="${m}">${fmtMonth(fromKey(m + '-01'))}</option>`).join('');
  sel.value = months.includes(prev) ? prev : 'all';

  const fa = $('#filterAccount');
  fa.hidden = data.accounts.length < 2;
  const prevAcc = fa.value || 'all';
  fa.innerHTML = '<option value="all">Tous les comptes</option>' +
    data.accounts.map(a => `<option value="${a.id}">${esc(a.name)}</option>`).join('');
  fa.value = data.accounts.some(a => a.id === prevAcc) ? prevAcc : 'all';

  const q = $('#search').value.trim().toLowerCase();
  const type = $('#filterType').value;
  const month = sel.value;
  const acc = fa.value;
  const list = data.tx.filter(t =>
    (acc === 'all' || t.account === acc) &&
    (type === 'all' || t.type === type) &&
    (month === 'all' || t.date.startsWith(month)) &&
    (!q || [t.name, t.company, t.category, t.note].some(v => (v || '').toLowerCase().includes(q)))
  ).sort((a, b) => b.date.localeCompare(a.date) || b.created - a.created);

  const out = list.filter(t => t.type === 'expense' && !t.internal).reduce((s, t) => s + t.amount, 0);
  const inn = list.filter(t => t.type === 'deposit' && !t.internal).reduce((s, t) => s + t.amount, 0);
  const sav = sumBy(list, saveValue);
  $('#listSummary').textContent = `${list.length} opération(s) · dépenses ${money(out)} · dépôts ${money(inn)}` + (sav ? ` · épargne ${money(sav)}` : '');

  const box = $('#fullList');
  box.innerHTML = '';
  if (!list.length) { box.innerHTML = '<p class="empty">Rien à afficher.</p>'; return; }
  const dayNets = {};
  list.forEach(t => { dayNets[t.date] = (dayNets[t.date] || 0) + value(t); });
  let group = null, ul = null;
  list.slice(0, listLimit).forEach(t => {
    if (t.date !== group) {
      group = t.date;
      const dayNet = dayNets[group];
      const h = document.createElement('div');
      h.className = 'group-title';
      h.innerHTML = `<span>${fmtDay(group)}</span><span>${(dayNet >= 0 ? '+' : '') + money(dayNet)}</span>`;
      box.appendChild(h);
      ul = document.createElement('ul');
      ul.className = 'tx-list';
      box.appendChild(ul);
    }
    ul.appendChild(txItem(t));
  });
  if (list.length > listLimit) {
    const more = document.createElement('button');
    more.className = 'btn ghost more-btn';
    more.textContent = `Afficher plus (${list.length - listLimit} restantes)`;
    more.addEventListener('click', () => { listLimit += 300; renderList(); });
    box.appendChild(more);
  }
}
let listLimit = 300;

/* ---------- Bilan ---------- */
function bars(el, entries) {
  el.innerHTML = '';
  if (!entries.length) { el.innerHTML = '<p class="empty">Aucune dépense ce mois-ci.</p>'; return; }
  const max = entries[0][1];
  entries.slice(0, 12).forEach(([label, amt]) => {
    const row = document.createElement('div');
    row.className = 'bar-row';
    row.innerHTML = `<span class="lbl" title="${esc(label)}">${esc(label)}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${(amt / max) * 100}%"></div></div>
      <span>${money(amt)}</span>`;
    el.appendChild(row);
  });
}
function groupSum(list, key) {
  const m = {};
  list.forEach(t => { const k = (t[key] || '').trim() || 'Non précisé'; m[k] = (m[k] || 0) + t.amount; });
  return Object.entries(m).sort((a, b) => b[1] - a[1]);
}
function renderStats() {
  $('#statsTitle').textContent = fmtMonth(statsMonth);
  const exp = txOfMonth(statsMonth).filter(t => t.type === 'expense' && !t.internal);
  bars($('#byCompany'), groupSum(exp, 'company'));
  bars($('#byCategory'), groupSum(exp, 'category'));

  const tbl = $('#byMonth');
  let html = '<span class="h">Mois</span><span class="h r">Dépôts</span><span class="h r">Dépenses</span><span class="h r">Reste</span>';
  for (let i = 0; i < 12; i++) {
    const d = new Date(today.getFullYear(), today.getMonth() - i, 1);
    const l = txOfMonth(d);
    const inn = l.filter(t => t.type === 'deposit' && !t.internal).reduce((s, t) => s + t.amount, 0);
    const out = l.filter(t => t.type === 'expense' && !t.internal).reduce((s, t) => s + t.amount, 0);
    const net = inn - out - sumBy(l, saveValue);
    html += `<span class="cap">${d.toLocaleDateString('fr-FR', { month: 'short', year: '2-digit' })}</span>
      <span class="r" style="color:var(--in)">${money(inn)}</span>
      <span class="r" style="color:var(--out)">${money(out)}</span>
      <span class="r" style="color:${net < 0 ? 'var(--out)' : 'var(--in)'}">${money(net)}</span>`;
  }
  tbl.innerHTML = html;
}

function renderDatalists() {
  const uniq = k => [...new Set(data.tx.map(t => (t[k] || '').trim()).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'fr'));
  const defaultsCat = ['Alimentation', 'Restaurant', 'Loisirs', 'Voyage', 'Shopping', 'Logement', 'Transport', 'Santé', 'Abonnements', 'Cadeaux', 'Salaire'];
  $('#companies').innerHTML = uniq('company').map(v => `<option value="${esc(v)}">`).join('');
  $('#categories').innerHTML = [...new Set([...uniq('category'), ...defaultsCat])].map(v => `<option value="${esc(v)}">`).join('');
}

/* ---------- Ajout (plusieurs lignes) ---------- */
const addDialog = $('#addDialog');

function goalOptions() {
  return data.goals.map(g =>
    `<option value="${g.id}|in">Verser vers ${esc(goalLabel(g.id))}</option>` +
    `<option value="${g.id}|out">Retirer de ${esc(goalLabel(g.id))}</option>`).join('');
}
function setRowType(node, type) {
  node.dataset.type = type;
  node.querySelectorAll('.seg').forEach(x => x.classList.toggle('active', x.dataset.type === type));
  const isSave = type === 'saving';
  node.querySelector('.r-goal').hidden = !isSave;
  node.querySelector('.r-company').hidden = isSave;
  node.querySelector('.r-category').hidden = isSave;
  node.querySelector('.r-name').placeholder = isSave ? 'Nom (facultatif)' : 'Nom (ex : Courses)';
}
function newRow(type = 'expense', goalValue) {
  const node = $('#rowTpl').content.firstElementChild.cloneNode(true);
  const sel = node.querySelector('.r-goal');
  sel.innerHTML = goalOptions();
  if (goalValue) sel.value = goalValue;
  setRowType(node, type);
  node.querySelectorAll('.seg').forEach(b => {
    b.addEventListener('click', () => {
      if (b.dataset.type === 'saving' && !data.goals.length) { toast("Crée d'abord un objectif dans l'onglet Budgets"); return; }
      setRowType(node, b.dataset.type);
      updateAddTotal();
    });
  });
  sel.addEventListener('change', updateAddTotal);
  node.querySelector('.remove').addEventListener('click', () => {
    if ($('#rows').children.length > 1) node.remove(); else node.querySelectorAll('input').forEach(i => (i.value = ''));
    updateAddTotal();
  });
  node.querySelector('.r-amount').addEventListener('input', updateAddTotal);
  // Remplissage automatique de la catégorie quand l'entreprise est déjà connue
  node.querySelector('.r-company').addEventListener('change', e => {
    const cat = node.querySelector('.r-category');
    if (cat.value) return;
    const prev = [...data.tx].reverse().find(t => t.company && t.company.toLowerCase() === e.target.value.trim().toLowerCase() && t.category);
    if (prev) cat.value = prev.category;
  });
  $('#rows').appendChild(node);
  return node;
}

function updateAddTotal() {
  let out = 0, inn = 0, sav = 0;
  $('#rows').querySelectorAll('.row').forEach(r => {
    const a = parseFloat(r.querySelector('.r-amount').value) || 0;
    if (r.dataset.type === 'deposit') inn += a;
    else if (r.dataset.type === 'saving') sav += r.querySelector('.r-goal').value.endsWith('|out') ? -a : a;
    else out += a;
  });
  const reps = $('#repeat').value === '1' ? 1 : (parseInt($('#repeatCount').value, 10) || 1);
  $('#addTotal').textContent = (out || inn || sav)
    ? `Total : dépenses ${money(out)} · dépôts ${money(inn)}` + (sav ? ` · épargne ${money(sav)}` : '') + (reps > 1 ? ` (× ${reps} fois)` : '')
    : '';
}

function openAdd(dateKey = selectedDay, preset = null) {
  $('#rows').innerHTML = '';
  const row = preset ? newRow('saving', preset.goal) : newRow();
  if (preset?.amount) row.querySelector('.r-amount').value = preset.amount;
  $('#addDate').value = dateKey;
  $('#repeat').value = '1';
  $('#repeatCountWrap').hidden = true;
  fillAccountSelect($('#addAccount'), $('#addAccount').value);
  $('#addAccountWrap').hidden = data.accounts.length < 2;
  updateAddTotal();
  addDialog.showModal();
  setTimeout(() => $('#rows .r-name')?.focus(), 50);
}

$('#fab').addEventListener('click', () => openAdd());
$('#addRow').addEventListener('click', () => {
  const last = $('#rows').lastElementChild;
  newRow(last ? last.dataset.type : 'expense').querySelector('.r-name').focus();
});
$('#repeat').addEventListener('change', e => {
  $('#repeatCountWrap').hidden = e.target.value === '1';
  updateAddTotal();
});
$('#repeatCount').addEventListener('input', updateAddTotal);

$('#addForm').addEventListener('submit', e => {
  if (e.submitter?.value !== 'save') return;
  const base = fromKey($('#addDate').value);
  const mode = $('#repeat').value;
  const reps = mode === '1' ? 1 : Math.min(120, Math.max(1, parseInt($('#repeatCount').value, 10) || 1));
  const dates = [];
  for (let i = 0; i < reps; i++) {
    dates.push(mode === 'weekly'
      ? new Date(base.getFullYear(), base.getMonth(), base.getDate() + 7 * i)
      : addMonths(base, i, base.getDate()));
  }
  let count = 0;
  const now = Date.now();
  $('#rows').querySelectorAll('.row').forEach((r, idx) => {
    const isSave = r.dataset.type === 'saving';
    const [goal, dir] = isSave ? r.querySelector('.r-goal').value.split('|') : [];
    const name = r.querySelector('.r-name').value.trim() ||
      (isSave ? (dir === 'out' ? 'Retrait – ' : 'Épargne – ') + (goalById(goal)?.name || '') : '');
    const amount = Math.abs(parseFloat(r.querySelector('.r-amount').value));
    if (!name || !amount || (isSave && !goal)) return;
    const series = reps > 1 ? uid() : undefined;
    dates.forEach((d, i) => {
      const t = {
        id: uid(), type: r.dataset.type, name,
        company: isSave ? '' : r.querySelector('.r-company').value.trim(),
        category: isSave ? '' : r.querySelector('.r-category').value.trim(),
        amount: Math.round(amount * 100) / 100,
        date: toKey(d), note: '', created: now + idx + i / 1000, series,
        account: $('#addAccount').value || data.accounts[0].id
      };
      if (isSave) { t.goal = goal; if (dir === 'out') t.withdraw = true; }
      data.tx.push(t);
      count++;
    });
  });
  if (!count) { e.preventDefault(); toast('Remplis au moins un nom et un prix'); return; }
  save();
  selectedDay = toKey(base);
  viewMonth = new Date(base.getFullYear(), base.getMonth(), 1);
  renderAll();
  toast(`${count} opération(s) ajoutée(s)`);
});

/* ---------- Modification ---------- */
const editDialog = $('#editDialog');
function openEdit(id) {
  const t = data.tx.find(x => x.id === id);
  if (!t) return;
  editingId = id;
  editDialog.querySelector(`input[name="etype"][value="${t.type}"]`).checked = true;
  $('#eGoal').innerHTML = data.goals.map(g => `<option value="${g.id}">${esc(goalLabel(g.id))}</option>`).join('');
  if (t.goal && !goalById(t.goal)) $('#eGoal').insertAdjacentHTML('beforeend', `<option value="${t.goal}">(objectif supprimé)</option>`);
  $('#eGoal').value = t.goal || data.goals[0]?.id || '';
  $('#eDir').value = t.withdraw ? 'out' : 'in';
  syncEditType();
  $('#eName').value = t.name;
  $('#eCompany').value = t.company || '';
  $('#eAmount').value = t.amount;
  $('#eDate').value = t.date;
  $('#eCategory').value = t.category || '';
  $('#eNote').value = t.note || '';
  fillAccountSelect($('#eAccount'), t.account);
  $('#eAccountWrap').hidden = data.accounts.length < 2;
  editDialog.showModal();
}
$('#editForm').addEventListener('submit', e => {
  if (e.submitter?.value !== 'save') return;
  const t = data.tx.find(x => x.id === editingId);
  if (!t) return;
  const type = editDialog.querySelector('input[name="etype"]:checked').value;
  if (type === 'saving' && !$('#eGoal').value) { e.preventDefault(); toast("Crée d'abord un objectif d'épargne"); return; }
  delete t.goal; delete t.withdraw;
  if (type === 'saving') { t.goal = $('#eGoal').value; if ($('#eDir').value === 'out') t.withdraw = true; }
  const oldCat = t.category || '', oldCompany = t.company || '';
  Object.assign(t, {
    type,
    account: $('#eAccount').value || t.account,
    name: $('#eName').value.trim(),
    company: $('#eCompany').value.trim(),
    amount: Math.round(Math.abs(parseFloat($('#eAmount').value)) * 100) / 100,
    date: $('#eDate').value,
    category: $('#eCategory').value.trim(),
    note: $('#eNote').value.trim()
  });
  // Opération importée : on retient la correction et on l'applique aux opérations du même commerçant
  let others = 0;
  if (t.mkey && type !== 'saving' && (t.category !== oldCat || t.company !== oldCompany)) {
    data.rules[t.mkey] = { category: t.category, company: t.company };
    data.tx.forEach(x => {
      if (x !== t && x.mkey === t.mkey && x.type !== 'saving') {
        if (t.category !== oldCat && (x.category || '') === oldCat) { x.category = t.category; others++; }
        if (t.company !== oldCompany && (x.company || '') === oldCompany) x.company = t.company;
      }
    });
  }
  save(); renderAll(); toast(others ? `Modifié (+ ${others} opération(s) du même commerçant)` : 'Modifié');
});
function syncEditType() {
  const isSave = editDialog.querySelector('input[name="etype"]:checked')?.value === 'saving';
  editDialog.querySelectorAll('.e-goal').forEach(el => (el.hidden = !isSave));
  editDialog.querySelectorAll('.e-std').forEach(el => (el.hidden = isSave));
}
editDialog.querySelectorAll('input[name="etype"]').forEach(r => r.addEventListener('change', syncEditType));

$('#deleteTx').addEventListener('click', () => {
  const t = data.tx.find(x => x.id === editingId);
  if (!t) return;
  let ids = [t.id];
  if (t.series) {
    const later = data.tx.filter(x => x.series === t.series && x.date >= t.date);
    if (later.length > 1 && confirm(`Cette opération est répétée. Supprimer aussi les ${later.length - 1} suivante(s) ?\n(Annuler = supprimer seulement celle-ci)`)) {
      ids = later.map(x => x.id);
    }
  } else if (!confirm(`Supprimer « ${t.name} » ?`)) return;
  data.tx = data.tx.filter(x => !ids.includes(x.id));
  save(); editDialog.close(); renderAll(); toast(`${ids.length} supprimée(s)`);
});

document.querySelectorAll('[data-close]').forEach(b => b.addEventListener('click', () => b.closest('dialog').close()));

/* ---------- Budgets & épargne ---------- */
function goalSaved(g) {
  return (g.initial || 0) + sumBy(data.tx.filter(t => t.type === 'saving' && t.goal === g.id), saveValue);
}
function monthsUntil(key) {
  const d = fromKey(key);
  return Math.max(1, (d.getFullYear() - today.getFullYear()) * 12 + d.getMonth() - today.getMonth() + (d.getDate() >= today.getDate() ? 1 : 0));
}
function catSpent(list, cat) {
  const c = cat.trim().toLowerCase();
  return sumBy(list.filter(t => t.type === 'expense' && (t.category || '').trim().toLowerCase() === c), t => t.amount);
}

let lastCan = 0;
function renderBudgets() {
  $('#budTitle').textContent = fmtMonth(budMonth);
  const list = txOfMonth(budMonth);
  const inn = sumBy(list.filter(t => t.type === 'deposit' && !t.internal), t => t.amount);
  const out = sumBy(list.filter(t => t.type === 'expense' && !t.internal), t => t.amount);
  const saved = monthSaved(list);
  const isPast = monthKey(budMonth) < monthKey(today);
  const remainingBudgets = isPast ? 0 : sumBy(data.budgets, b => Math.max(0, b.limit - catSpent(list, b.cat)));
  const can = inn - out - saved - remainingBudgets;
  lastCan = can;

  const el = $('#canInvest');
  el.textContent = money(can);
  el.style.color = can < 0 ? 'var(--out)' : 'var(--in)';
  const line = (l, v) => `<span>${l}</span><span class="v">${v}</span>`;
  $('#investDetail').innerHTML =
    line('Dépôts du mois', '+' + money(inn)) +
    line('Dépenses du mois', '−' + money(out)) +
    line('Déjà mis de côté ce mois', (saved >= 0 ? '−' : '+') + money(Math.abs(saved))) +
    (isPast ? '' : line('Budgets pas encore dépensés', '−' + money(remainingBudgets)));
  const goal20 = inn * 0.2;
  $('#ruleHint').textContent = inn
    ? `Repère : mettre de côté 20 % de ses revenus, soit ${money(goal20)} ce mois-ci. Tu en es à ${money(saved)} (${Math.round(saved / inn * 100)} %).`
    : 'Ajoute tes dépôts (salaire…) pour voir ce que tu peux mettre de côté.';
  $('#ruleHint').insertAdjacentHTML('beforeend', can < 0 && inn ? '<br>⚠️ Tes dépenses + budgets prévus dépassent tes rentrées ce mois-ci.' : '');
  $('#investBtn').hidden = isPast || !data.goals.length;

  // Objectifs
  const box = $('#goals');
  box.innerHTML = '';
  let total = 0;
  if (!data.goals.length) box.innerHTML = '<p class="empty">Aucun objectif. Crée-en un avec « ＋ Objectif ».</p>';
  data.goals.forEach(g => {
    const s = goalSaved(g);
    total += s;
    const thisMonth = sumBy(list.filter(t => t.goal === g.id), saveValue);
    const pct = g.target ? Math.min(100, Math.max(0, s / g.target * 100)) : 0;
    let hint = '';
    if (g.target) {
      const rest = g.target - s;
      if (rest <= 0) hint = '🎉 Objectif atteint !';
      else if (g.deadline) {
        const m = monthsUntil(g.deadline);
        hint = `Encore ${money(rest)} · ${money(rest / m)}/mois pendant ${m} mois`;
      } else hint = `Encore ${money(rest)} pour atteindre l'objectif`;
    }
    if (thisMonth) hint += (hint ? ' · ' : '') + `ce mois-ci : ${thisMonth > 0 ? '+' : ''}${money(thisMonth)}`;
    const div = document.createElement('div');
    div.className = 'goal';
    div.innerHTML = `
      <div class="goal-top"><span class="gi">${esc(g.icon || '🏦')}</span><span class="gn">${esc(g.name)}</span>
        ${g.invest ? '<span class="tag">INVEST.</span>' : ''}<span class="muted">✎</span></div>
      <div class="amount">${money(s)}${g.target ? ` <small>/ ${money(g.target)}</small>` : ''}</div>
      ${g.target ? `<div class="progress"><div style="width:${pct}%"></div></div>` : ''}
      ${hint ? `<div class="hint">${hint}</div>` : ''}
      <div class="actions">
        <button class="btn small" data-act="in">＋ Verser</button>
        <button class="btn ghost small" data-act="out">− Retirer</button>
      </div>`;
    div.querySelector('.goal-top').addEventListener('click', () => openGoal(g.id));
    div.querySelectorAll('[data-act]').forEach(b => b.addEventListener('click', () =>
      openAdd(toKey(today), { goal: `${g.id}|${b.dataset.act}` })));
    box.appendChild(div);
  });
  $('#goalsTotal').textContent = money(total);

  // Budgets
  const bb = $('#budgets');
  bb.innerHTML = '';
  if (!data.budgets.length) bb.innerHTML = '<p class="empty">Aucun budget. Ajoutes-en un avec « ＋ Budget ».</p>';
  [...data.budgets].sort((a, b) => a.cat.localeCompare(b.cat, 'fr')).forEach(b => {
    const spent = catSpent(list, b.cat);
    const ratio = b.limit ? spent / b.limit : 0;
    const div = document.createElement('div');
    div.className = 'budget' + (ratio > 1 ? ' over' : ratio >= 0.8 ? ' warn' : '');
    div.innerHTML = `
      <div class="budget-top"><b>${esc(b.cat)}</b><span>${money(spent)} / ${money(b.limit)}</span></div>
      <div class="progress"><div style="width:${Math.min(100, ratio * 100)}%"></div></div>
      <div class="left">${ratio > 1 ? `Dépassé de ${money(spent - b.limit)}` : `Reste ${money(b.limit - spent)}`}</div>`;
    div.addEventListener('click', () => openBudget(b.cat));
    bb.appendChild(div);
  });
  const budgeted = new Set(data.budgets.map(b => b.cat.trim().toLowerCase()));
  const other = sumBy(list.filter(t => t.type === 'expense' && !t.internal && !budgeted.has((t.category || '').trim().toLowerCase())), t => t.amount);
  if (other) bb.insertAdjacentHTML('beforeend', `<p class="muted small-text">Autres dépenses (sans budget) ce mois-ci : ${money(other)}</p>`);
}

$('#investBtn').addEventListener('click', () => {
  const can = lastCan;
  const g = data.goals.find(x => x.invest) || data.goals[0];
  openAdd(toKey(today), { goal: `${g.id}|in`, amount: can > 0 ? Math.floor(can * 100) / 100 : '' });
});

const goalDialog = $('#goalDialog');
let editingGoal = null;
function openGoal(id = null) {
  const g = id ? goalById(id) : null;
  editingGoal = id;
  $('#goalTitle').textContent = g ? "Modifier l'objectif" : "Nouvel objectif d'épargne";
  $('#gIcon').value = g?.icon || '';
  $('#gName').value = g?.name || '';
  $('#gTarget').value = g?.target || '';
  $('#gDeadline').value = g?.deadline || '';
  $('#gInitial').value = g?.initial || '';
  $('#gInvest').checked = !!g?.invest;
  $('#deleteGoal').hidden = !g;
  goalDialog.showModal();
}
$('#addGoal').addEventListener('click', () => openGoal());
$('#goalForm').addEventListener('submit', e => {
  if (e.submitter?.value !== 'save') return;
  const vals = {
    icon: $('#gIcon').value.trim() || '🏦',
    name: $('#gName').value.trim(),
    target: Math.max(0, parseFloat($('#gTarget').value) || 0),
    deadline: $('#gDeadline').value,
    initial: Math.max(0, parseFloat($('#gInitial').value) || 0),
    invest: $('#gInvest').checked
  };
  if (editingGoal) Object.assign(goalById(editingGoal), vals);
  else data.goals.push({ id: 'g-' + uid(), ...vals });
  save(); renderAll(); toast('Objectif enregistré');
});
$('#deleteGoal').addEventListener('click', () => {
  const g = goalById(editingGoal);
  const n = data.tx.filter(t => t.goal === g.id).length;
  if (!confirm(`Supprimer l'objectif « ${g.name} » ?` + (n ? `\nSes ${n} versement(s) resteront dans l'historique.` : ''))) return;
  data.goals = data.goals.filter(x => x.id !== g.id);
  save(); goalDialog.close(); renderAll(); toast('Objectif supprimé');
});

const budgetDialog = $('#budgetDialog');
let editingBudget = null;
function openBudget(cat = null) {
  const b = cat ? data.budgets.find(x => x.cat === cat) : null;
  editingBudget = cat;
  $('#bCat').value = b?.cat || '';
  $('#bLimit').value = b?.limit || '';
  $('#deleteBudget').hidden = !b;
  budgetDialog.showModal();
}
$('#addBudget').addEventListener('click', () => openBudget());
$('#budgetForm').addEventListener('submit', e => {
  if (e.submitter?.value !== 'save') return;
  const cat = $('#bCat').value.trim();
  const limit = Math.max(0, parseFloat($('#bLimit').value) || 0);
  data.budgets = data.budgets.filter(x => x.cat !== editingBudget && x.cat.toLowerCase() !== cat.toLowerCase());
  data.budgets.push({ cat, limit });
  save(); renderAll(); toast('Budget enregistré');
});
$('#deleteBudget').addEventListener('click', () => {
  data.budgets = data.budgets.filter(x => x.cat !== editingBudget);
  save(); budgetDialog.close(); renderAll(); toast('Budget supprimé');
});

/* ---------- Navigation ---------- */
document.querySelectorAll('.tab').forEach(tab => tab.addEventListener('click', () => {
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t === tab));
  document.querySelectorAll('.view').forEach(v => v.classList.toggle('active', v.id === 'view-' + tab.dataset.view));
  $('#fab').hidden = tab.dataset.view === 'settings';
}));
$('#prevMonth').addEventListener('click', () => { viewMonth = new Date(viewMonth.getFullYear(), viewMonth.getMonth() - 1, 1); renderCalendar(); });
$('#nextMonth').addEventListener('click', () => { viewMonth = new Date(viewMonth.getFullYear(), viewMonth.getMonth() + 1, 1); renderCalendar(); });
$('#todayBtn').addEventListener('click', () => {
  viewMonth = new Date(today.getFullYear(), today.getMonth(), 1);
  selectedDay = toKey(today); renderCalendar(); renderDay();
});
$('#budPrev').addEventListener('click', () => { budMonth = new Date(budMonth.getFullYear(), budMonth.getMonth() - 1, 1); renderBudgets(); });
$('#budNext').addEventListener('click', () => { budMonth = new Date(budMonth.getFullYear(), budMonth.getMonth() + 1, 1); renderBudgets(); });
$('#statsPrev').addEventListener('click', () => { statsMonth = new Date(statsMonth.getFullYear(), statsMonth.getMonth() - 1, 1); renderStats(); });
$('#statsNext').addEventListener('click', () => { statsMonth = new Date(statsMonth.getFullYear(), statsMonth.getMonth() + 1, 1); renderStats(); });
['#search', '#filterType', '#filterMonth', '#filterAccount'].forEach(s => $(s).addEventListener('input', () => { listLimit = 300; renderList(); }));

// Balayage gauche/droite sur le calendrier (téléphone)
let touchX = null;
$('.calendar').addEventListener('touchstart', e => { touchX = e.touches[0].clientX; }, { passive: true });
$('.calendar').addEventListener('touchend', e => {
  if (touchX === null) return;
  const dx = e.changedTouches[0].clientX - touchX;
  touchX = null;
  if (Math.abs(dx) > 60) (dx < 0 ? $('#nextMonth') : $('#prevMonth')).click();
});

/* ---------- Données : export / import ---------- */
function download(name, content, type) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([content], { type }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
$('#exportJson').addEventListener('click', () => {
  download(`moshi-sauvegarde-${toKey(new Date())}.json`, JSON.stringify(data, null, 2), 'application/json');
});
$('#exportCsv').addEventListener('click', () => {
  const q = v => `"${String(v ?? '').replace(/"/g, '""')}"`;
  const rows = [['Date', 'Type', 'Nom', 'Entreprise', 'Catégorie', 'Montant', 'Note']];
  [...data.tx].sort((a, b) => a.date.localeCompare(b.date)).forEach(t => rows.push([
    fromKey(t.date).toLocaleDateString('fr-FR'),
    t.type === 'deposit' ? 'Dépôt' : t.type === 'saving' ? (t.withdraw ? 'Retrait épargne' : 'Épargne') : 'Dépense',
    t.name, t.type === 'saving' ? goalLabel(t.goal) : t.company, t.category, String(value(t)).replace('.', ','), t.note
  ]));
  download(`moshi-${toKey(new Date())}.csv`, '﻿' + rows.map(r => r.map(q).join(';')).join('\r\n'), 'text/csv');
});
$('#importFile').addEventListener('change', async e => {
  const file = e.target.files[0];
  e.target.value = '';
  if (!file) return;
  try {
    const d = JSON.parse(await file.text());
    if (!d || !Array.isArray(d.tx)) throw new Error('format');
    const merge = data.tx.length && confirm(
      'Fusionner avec les données actuelles ?\nOK = fusionner (sans doublons)\nAnnuler = remplacer complètement');
    if (merge) {
      const ids = new Set(data.tx.map(t => t.id));
      const added = d.tx.filter(t => !ids.has(t.id));
      data.tx.push(...added);
      (d.goals || []).forEach(g => { if (!goalById(g.id)) data.goals.push(g); });
      (d.accounts || []).forEach(a => { if (!accById(a.id)) data.accounts.push(a); });
      Object.assign(data.rules, d.rules || {}, data.rules);
      added.forEach(t => { if (!accById(t.account)) t.account = data.accounts[0].id; });
      (d.budgets || []).forEach(b => { if (!data.budgets.some(x => x.cat.toLowerCase() === b.cat.toLowerCase())) data.budgets.push(b); });
      toast(`${added.length} opération(s) importée(s)`);
    } else {
      data = withDefaults(d);
      toast(`${data.tx.length} opération(s) chargée(s)`);
    }
    save(); renderAll();
  } catch (err) {
    alert("Ce fichier n'est pas une sauvegarde Moshi valide.");
  }
});
$('#wipe').addEventListener('click', () => {
  if (!confirm('Effacer TOUTES les opérations ? Pense à exporter une sauvegarde avant.')) return;
  if (!confirm('Vraiment sûr ? Cette action est définitive.')) return;
  data = withDefaults({ tx: [] });
  save(); renderAll(); toast('Tout a été effacé');
});

/* ---------- Comptes : affichage et édition ---------- */
function fillAccountSelect(sel, value) {
  sel.innerHTML = data.accounts.map(a => `<option value="${a.id}">${esc(a.name)}</option>`).join('');
  sel.value = accById(value) ? value : data.accounts[0].id;
}
function renderAccounts() {
  const box = $('#accounts');
  box.innerHTML = '';
  data.accounts.forEach(a => {
    const bal = accBalance(a);
    const n = data.tx.filter(t => t.account === a.id).length;
    const last = data.tx.filter(t => t.account === a.id && t.imported).reduce((m, t) => (t.date > m ? t.date : m), '');
    const div = document.createElement('div');
    div.className = 'account';
    div.innerHTML = `<span class="ico">🏦</span>
      <div class="an"><b>${esc(a.name)}</b><small>${n} opération(s)` +
      (last ? ` · importé jusqu'au ${fromKey(last).toLocaleDateString('fr-FR')}` : '') +
      (a.anchor ? '' : ' · solde non vérifié') + `</small></div>
      <span class="ab" style="color:${bal < 0 ? 'var(--out)' : 'var(--text)'}">${money(bal)}</span>`;
    div.addEventListener('click', () => openAccount(a.id));
    box.appendChild(div);
  });
}
const accountDialog = $('#accountDialog');
let editingAccount = null;
function openAccount(id = null) {
  const a = id ? accById(id) : null;
  editingAccount = id;
  $('#accountTitle').textContent = a ? 'Modifier le compte' : 'Nouveau compte';
  $('#aName').value = a?.name || '';
  $('#aBalance').value = a ? Math.round(accBalance(a) * 100) / 100 : '';
  $('#deleteAccount').hidden = !a || data.accounts.length < 2;
  accountDialog.showModal();
}
$('#addAccount').addEventListener('click', () => openAccount());
$('#accountForm').addEventListener('submit', e => {
  if (e.submitter?.value !== 'save') return;
  let a = accById(editingAccount);
  if (!a) { a = { id: 'acc-' + uid(), name: '', start: 0, anchor: null }; data.accounts.push(a); }
  a.name = $('#aName').value.trim();
  const v = $('#aBalance').value;
  if (v !== '' && Math.abs(parseFloat(v) - accBalance(a)) >= 0.005) setAccountBalance(a, parseFloat(v), toKey(new Date()));
  save(); renderAll(); toast('Compte enregistré');
});
$('#deleteAccount').addEventListener('click', () => {
  const a = accById(editingAccount);
  const n = data.tx.filter(t => t.account === a.id).length;
  if (!confirm(`Supprimer le compte « ${a.name} »` + (n ? ` et ses ${n} opération(s)` : '') + ' ?')) return;
  data.tx = data.tx.filter(t => t.account !== a.id);
  data.accounts = data.accounts.filter(x => x.id !== a.id);
  save(); accountDialog.close(); renderAll(); toast('Compte supprimé');
});

/* ---------- Import de relevés bancaires ---------- */
const importDialog = $('#importDialog');
let pending = null; // { file, parsed }

$('#bankFile').addEventListener('change', async e => {
  const files = [...e.target.files];
  e.target.value = '';
  for (const file of files) {
    const buf = await file.arrayBuffer();
    const isPdf = /\.pdf$/i.test(file.name) || file.type === 'application/pdf';
    let results;
    try {
      if (isPdf) {
        toast('Lecture du PDF…');
        results = await Bank.parsePDF(buf);
      } else results = [Bank.parse(Bank.decode(buf), file.name)];
    } catch (err) {
      alert(`« ${file.name} » : ${err.message || err}`);
      continue;
    }
    results = results.filter(r => r.ops.length || r.balance);
    if (!results.length) {
      alert(`Aucune opération trouvée dans « ${file.name} ».\nVérifie que c'est bien un relevé de compte (PDF, CSV, OFX ou QIF).`);
      continue;
    }
    for (const parsed of results) {
      await new Promise(resolve => { pending = { file, parsed, resolve }; openImport(); });
    }
  }
});

function guessAccount(parsed) {
  if (parsed.accountNo) {
    const byNo = data.accounts.find(a => a.number && a.number === parsed.accountNo);
    if (byNo) return byNo.id;
    // Premier import : on utilise le compte principal s'il ne contient pas déjà un autre relevé
    const main = data.accounts[0];
    if (!main.number && !data.tx.some(t => t.account === main.id && t.imported)) return main.id;
    return 'new';
  }
  return data.accounts[0].id;
}

function openImport() {
  const { file, parsed } = pending;
  const sel = $('#impAccount');
  sel.innerHTML = data.accounts.map(a => `<option value="${a.id}">${esc(a.name)}</option>`).join('') +
    '<option value="new">＋ Nouveau compte…</option>';
  sel.value = guessAccount(parsed);
  const typeName = parsed.accountName || (/CCP|CHECK|COURANT/i.test(parsed.accountType) ? 'Compte courant'
    : /LIVRET|SAVING/i.test(parsed.accountType) ? 'Livret' : 'Compte');
  $('#impNewName').value = parsed.accountNo ? `${typeName} ${parsed.accountNo.slice(-4)}` : typeName;
  const n = parsed.ops.length;
  const range = n ? ` du ${fromKey(parsed.ops[0].date).toLocaleDateString('fr-FR')} au ${fromKey(parsed.ops[n - 1].date).toLocaleDateString('fr-FR')}` : '';
  $('#impInfo').textContent = `${file.name} · ${parsed.format}` + (parsed.accountName ? ` · ${parsed.accountName}` : '') +
    ` · ${n} opération(s)${range}` + (parsed.accountNo ? ` · compte n° …${parsed.accountNo.slice(-4)}` : '');
  const b = parsed.balance;
  $('#impBalWrap').hidden = !b;
  $('#impManualWrap').hidden = !!b;
  $('#impManual').value = '';
  if (b) {
    const cur = accById(sel.value)?.anchor;
    $('#impSetBal').checked = !(cur && b.date && cur.date > b.date); // ne pas remplacer un solde plus récent
    $('#impBalText').textContent = `Mettre le solde du compte à ${money(b.amount)}` +
      (b.date ? ` (au ${fromKey(b.date).toLocaleDateString('fr-FR')})` : '') + ', comme indiqué dans le relevé';
  }
  const chk = $('#impCheck');
  chk.className = 'imp-check';
  chk.textContent = '';
  if (parsed.opening != null && parsed.balance) {
    const calc = parsed.opening + parsed.ops.reduce((s, o) => s + o.amount, 0);
    const gap = Math.round((parsed.balance.amount - calc) * 100) / 100;
    if (Math.abs(gap) < 0.01) chk.textContent = '✔ Relevé vérifié : ancien solde + opérations = nouveau solde.';
    else { chk.textContent = `⚠️ Écart de ${money(gap)} entre les opérations lues et le solde du relevé : certaines lignes ont pu être mal lues.`; chk.classList.add('warn'); }
  }
  refreshImportPreview();
  importDialog.showModal();
}

function buildImport(accountId) {
  const existing = new Set(data.tx.filter(t => t.account === accountId && t.fp).map(t => t.fp));
  const seen = {};
  const now = Date.now();
  const fresh = [];
  let dup = 0;
  pending.parsed.ops.forEach((op, i) => {
    const base = Bank.fingerprint(op, 0);
    const n = seen[base] = (seen[base] ?? -1) + 1;
    const fp = op.fitid ? base : Bank.fingerprint(op, n);
    if (existing.has(fp)) { dup++; return; }
    const d = Bank.describe(op.label, op.amount);
    const rule = data.rules[d.mkey];
    fresh.push({
      id: uid(), type: op.amount < 0 ? 'expense' : 'deposit',
      name: d.kind, company: rule?.company || d.merchant, category: rule?.category ?? d.category,
      amount: Math.round(Math.abs(op.amount) * 100) / 100, date: op.date,
      note: op.label, created: now + i, account: accountId, fp, mkey: d.mkey, imported: true
    });
  });
  return { fresh, dup };
}

function refreshImportPreview() {
  const accId = $('#impAccount').value;
  $('#impNewWrap').hidden = accId !== 'new';
  const { fresh, dup } = buildImport(accId);
  const out = sumBy(fresh.filter(t => t.type === 'expense'), t => t.amount);
  const inn = sumBy(fresh.filter(t => t.type === 'deposit'), t => t.amount);
  $('#impCount').textContent = fresh.length
    ? `${fresh.length} nouvelle(s) opération(s) · dépenses ${money(out)} · dépôts ${money(inn)}` + (dup ? ` · ${dup} déjà présente(s), ignorée(s)` : '')
    : dup ? `Toutes les opérations (${dup}) sont déjà dans ce compte.`
      : 'Aucune opération sur ce compte dans ce relevé : seul le solde sera mis à jour.';
  const ul = $('#impPreview');
  ul.innerHTML = '';
  [...fresh].reverse().slice(0, 50).forEach(t => {
    ul.appendChild(txItem(t, true).cloneNode(true)); // aperçu seulement : pas de clic
  });
  if (fresh.length > 50) ul.insertAdjacentHTML('beforeend', `<li class="empty">… et ${fresh.length - 50} autre(s)</li>`);
  $('#impGo').textContent = fresh.length ? `Importer ${fresh.length} opération(s)` : 'Mettre à jour le solde';
}
$('#impAccount').addEventListener('change', refreshImportPreview);

$('#importForm').addEventListener('submit', e => {
  if (e.submitter?.value !== 'save' || !pending) return;
  let accId = $('#impAccount').value;
  const parsed = pending.parsed;
  if (accId === 'new') {
    const a = { id: 'acc-' + uid(), name: $('#impNewName').value.trim() || 'Compte', start: 0, anchor: null };
    data.accounts.push(a);
    accId = a.id;
  }
  const acc = accById(accId);
  if (parsed.accountNo && !acc.number) acc.number = parsed.accountNo;
  const { fresh } = buildImport(accId);
  data.tx.push(...fresh);
  const paired = pairInternalTransfers();
  const lastDate = parsed.ops.length ? parsed.ops[parsed.ops.length - 1].date : toKey(new Date());
  if (parsed.balance && $('#impSetBal').checked) {
    setAccountBalance(acc, parsed.balance.amount, parsed.balance.date || lastDate);
  } else if ($('#impManual').value !== '') {
    setAccountBalance(acc, parseFloat($('#impManual').value), toKey(new Date()));
  }
  save();
  if (fresh.length) {
    const d = fromKey(lastDate);
    viewMonth = new Date(d.getFullYear(), d.getMonth(), 1);
    selectedDay = lastDate;
  }
  renderAll();
  toast(`${fresh.length} opération(s) importée(s) dans « ${acc.name} »` + (paired ? ` · ${paired} virement(s) entre tes comptes reconnu(s)` : ''));
});
importDialog.addEventListener('close', () => {
  if (pending) { const r = pending.resolve; pending = null; r(); }
});

/* ---------- Installation (PWA) ---------- */
let installPrompt = null;
window.addEventListener('beforeinstallprompt', e => {
  e.preventDefault();
  installPrompt = e;
  $('#installBtn').hidden = false;
});
$('#installBtn').addEventListener('click', async () => {
  if (!installPrompt) return;
  installPrompt.prompt();
  await installPrompt.userChoice;
  installPrompt = null;
  $('#installBtn').hidden = true;
});
if ('serviceWorker' in navigator && location.protocol !== 'file:') {
  navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).then(r => r.update()).catch(() => {});
}
$('#appVersion').textContent = 'Moshi · version ' + APP_VERSION;

renderAll();
