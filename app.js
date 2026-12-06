'use strict';

/* ---------- Stockage ---------- */
const STORE_KEY = 'moshi-data-v1';
let data = load();

function load() {
  try {
    const d = JSON.parse(localStorage.getItem(STORE_KEY));
    if (d && Array.isArray(d.tx)) return { startBalance: 0, ...d };
  } catch (e) { /* données corrompues : on repart de zéro */ }
  return { version: 1, startBalance: 0, tx: [] };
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
const signed = t => (t.type === 'deposit' ? '+' : '−') + money(t.amount);
const fmtMonth = d => d.toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' });
const fmtDay = k => fromKey(k).toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
const value = t => (t.type === 'deposit' ? t.amount : -t.amount);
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
let selectedDay = toKey(today);
let editingId = null;

function toast(msg) {
  const t = $('#toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => t.classList.remove('show'), 2200);
}

/* ---------- Rendu général ---------- */
function renderAll() {
  const todayKey = toKey(new Date());
  const total = data.startBalance + data.tx.filter(t => t.date <= todayKey).reduce((s, t) => s + value(t), 0);
  const future = data.tx.filter(t => t.date > todayKey).reduce((s, t) => s + value(t), 0);
  const tb = $('#totalBalance');
  tb.textContent = money(total);
  tb.style.color = total < 0 ? 'var(--out)' : 'var(--text)';
  $('#futureBalance').textContent = future ? `à venir : ${future > 0 ? '+' : ''}${money(future)}` : '';
  renderCalendar();
  renderDay();
  renderList();
  renderStats();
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
  const inSum = monthTx.filter(t => t.type === 'deposit').reduce((s, t) => s + t.amount, 0);
  const outSum = monthTx.filter(t => t.type === 'expense').reduce((s, t) => s + t.amount, 0);
  $('#monthIn').textContent = money(inSum);
  $('#monthOut').textContent = money(outSum);
  const net = inSum - outSum;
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

    const cell = document.createElement('div');
    cell.className = 'day' +
      (d.getMonth() !== viewMonth.getMonth() ? ' other' : '') +
      (key === todayKey ? ' today' : '') +
      (key === selectedDay ? ' selected' : '');
    cell.innerHTML =
      `<span class="num">${d.getDate()}</span>` +
      (out ? `<span class="amt out">−${compact(out)}</span>` : '') +
      (inn ? `<span class="amt in">+${compact(inn)}</span>` : '') +
      (list.length > 0 ? `<span class="dots">${list.slice(0, 6).map(t => `<i class="dot ${t.type === 'deposit' ? 'in' : ''}"></i>`).join('')}</span>` : '');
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
  const sub = [t.company, t.category, showDate ? fromKey(t.date).toLocaleDateString('fr-FR') : null, t.note]
    .filter(Boolean).map(esc).join(' · ');
  li.innerHTML = `
    <span class="ico">${t.type === 'deposit' ? '+' : '−'}</span>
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

  const q = $('#search').value.trim().toLowerCase();
  const type = $('#filterType').value;
  const month = sel.value;
  const list = data.tx.filter(t =>
    (type === 'all' || t.type === type) &&
    (month === 'all' || t.date.startsWith(month)) &&
    (!q || [t.name, t.company, t.category, t.note].some(v => (v || '').toLowerCase().includes(q)))
  ).sort((a, b) => b.date.localeCompare(a.date) || b.created - a.created);

  const out = list.filter(t => t.type === 'expense').reduce((s, t) => s + t.amount, 0);
  const inn = list.filter(t => t.type === 'deposit').reduce((s, t) => s + t.amount, 0);
  $('#listSummary').textContent = `${list.length} opération(s) · dépenses ${money(out)} · dépôts ${money(inn)}`;

  const box = $('#fullList');
  box.innerHTML = '';
  if (!list.length) { box.innerHTML = '<p class="empty">Rien à afficher.</p>'; return; }
  let group = null, ul = null;
  list.forEach(t => {
    if (t.date !== group) {
      group = t.date;
      const dayNet = list.filter(x => x.date === group).reduce((s, x) => s + value(x), 0);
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
}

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
  const exp = txOfMonth(statsMonth).filter(t => t.type === 'expense');
  bars($('#byCompany'), groupSum(exp, 'company'));
  bars($('#byCategory'), groupSum(exp, 'category'));

  const tbl = $('#byMonth');
  let html = '<span class="h">Mois</span><span class="h r">Dépôts</span><span class="h r">Dépenses</span><span class="h r">Solde</span>';
  for (let i = 0; i < 12; i++) {
    const d = new Date(today.getFullYear(), today.getMonth() - i, 1);
    const l = txOfMonth(d);
    const inn = l.filter(t => t.type === 'deposit').reduce((s, t) => s + t.amount, 0);
    const out = l.filter(t => t.type === 'expense').reduce((s, t) => s + t.amount, 0);
    const net = inn - out;
    html += `<span class="cap">${d.toLocaleDateString('fr-FR', { month: 'short', year: '2-digit' })}</span>
      <span class="r" style="color:var(--in)">${money(inn)}</span>
      <span class="r" style="color:var(--out)">${money(out)}</span>
      <span class="r" style="color:${net < 0 ? 'var(--out)' : 'var(--in)'}">${money(net)}</span>`;
  }
  tbl.innerHTML = html;
}

function renderDatalists() {
  const uniq = k => [...new Set(data.tx.map(t => (t[k] || '').trim()).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'fr'));
  const defaultsCat = ['Alimentation', 'Logement', 'Transport', 'Loisirs', 'Santé', 'Abonnements', 'Shopping', 'Salaire', 'Restaurant'];
  $('#companies').innerHTML = uniq('company').map(v => `<option value="${esc(v)}">`).join('');
  $('#categories').innerHTML = [...new Set([...uniq('category'), ...defaultsCat])].map(v => `<option value="${esc(v)}">`).join('');
}

/* ---------- Ajout (plusieurs lignes) ---------- */
const addDialog = $('#addDialog');

function newRow(type = 'expense') {
  const node = $('#rowTpl').content.firstElementChild.cloneNode(true);
  node.dataset.type = type;
  node.querySelectorAll('.seg').forEach(b => {
    b.classList.toggle('active', b.dataset.type === type);
    b.addEventListener('click', () => {
      node.dataset.type = b.dataset.type;
      node.querySelectorAll('.seg').forEach(x => x.classList.toggle('active', x === b));
      updateAddTotal();
    });
  });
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
  let out = 0, inn = 0;
  $('#rows').querySelectorAll('.row').forEach(r => {
    const a = parseFloat(r.querySelector('.r-amount').value) || 0;
    if (r.dataset.type === 'deposit') inn += a; else out += a;
  });
  const reps = $('#repeat').value === '1' ? 1 : (parseInt($('#repeatCount').value, 10) || 1);
  $('#addTotal').textContent = (out || inn)
    ? `Total : dépenses ${money(out)} · dépôts ${money(inn)}` + (reps > 1 ? ` (× ${reps} fois)` : '')
    : '';
}

function openAdd(dateKey = selectedDay) {
  $('#rows').innerHTML = '';
  newRow();
  $('#addDate').value = dateKey;
  $('#repeat').value = '1';
  $('#repeatCountWrap').hidden = true;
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
    const name = r.querySelector('.r-name').value.trim();
    const amount = Math.abs(parseFloat(r.querySelector('.r-amount').value));
    if (!name || !amount) return;
    const series = reps > 1 ? uid() : undefined;
    dates.forEach((d, i) => {
      data.tx.push({
        id: uid(), type: r.dataset.type, name,
        company: r.querySelector('.r-company').value.trim(),
        category: r.querySelector('.r-category').value.trim(),
        amount: Math.round(amount * 100) / 100,
        date: toKey(d), note: '', created: now + idx + i / 1000, series
      });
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
  $('#eName').value = t.name;
  $('#eCompany').value = t.company || '';
  $('#eAmount').value = t.amount;
  $('#eDate').value = t.date;
  $('#eCategory').value = t.category || '';
  $('#eNote').value = t.note || '';
  editDialog.showModal();
}
$('#editForm').addEventListener('submit', e => {
  if (e.submitter?.value !== 'save') return;
  const t = data.tx.find(x => x.id === editingId);
  if (!t) return;
  Object.assign(t, {
    type: editDialog.querySelector('input[name="etype"]:checked').value,
    name: $('#eName').value.trim(),
    company: $('#eCompany').value.trim(),
    amount: Math.round(Math.abs(parseFloat($('#eAmount').value)) * 100) / 100,
    date: $('#eDate').value,
    category: $('#eCategory').value.trim(),
    note: $('#eNote').value.trim()
  });
  save(); renderAll(); toast('Modifié');
});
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
$('#statsPrev').addEventListener('click', () => { statsMonth = new Date(statsMonth.getFullYear(), statsMonth.getMonth() - 1, 1); renderStats(); });
$('#statsNext').addEventListener('click', () => { statsMonth = new Date(statsMonth.getFullYear(), statsMonth.getMonth() + 1, 1); renderStats(); });
['#search', '#filterType', '#filterMonth'].forEach(s => $(s).addEventListener('input', renderList));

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
    fromKey(t.date).toLocaleDateString('fr-FR'), t.type === 'deposit' ? 'Dépôt' : 'Dépense',
    t.name, t.company, t.category, String(value(t)).replace('.', ','), t.note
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
      toast(`${added.length} opération(s) importée(s)`);
    } else {
      data = { version: 1, startBalance: 0, ...d };
      toast(`${data.tx.length} opération(s) chargée(s)`);
    }
    save(); renderAll(); $('#startBalance').value = data.startBalance;
  } catch (err) {
    alert("Ce fichier n'est pas une sauvegarde Moshi valide.");
  }
});
$('#startBalance').value = data.startBalance;
$('#saveStart').addEventListener('click', () => {
  data.startBalance = Math.round((parseFloat($('#startBalance').value) || 0) * 100) / 100;
  save(); renderAll(); toast('Solde de départ enregistré');
});
$('#wipe').addEventListener('click', () => {
  if (!confirm('Effacer TOUTES les opérations ? Pense à exporter une sauvegarde avant.')) return;
  if (!confirm('Vraiment sûr ? Cette action est définitive.')) return;
  data = { version: 1, startBalance: 0, tx: [] };
  save(); renderAll(); $('#startBalance').value = 0; toast('Tout a été effacé');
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
  navigator.serviceWorker.register('sw.js').catch(() => {});
}

renderAll();
