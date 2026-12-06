'use strict';
/* Lecture des relevés bancaires (CSV, OFX, QIF) et reconnaissance des opérations.
   Tout se passe dans le navigateur : rien n'est envoyé sur Internet. */
const Bank = (() => {
  const p2 = n => String(n).padStart(2, '0');
  const noAccent = s => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '');

  function decode(buffer) {
    try { return new TextDecoder('utf-8', { fatal: true }).decode(buffer).replace(/^﻿/, ''); }
    catch (e) { return new TextDecoder('windows-1252').decode(buffer); }
  }

  function parseAmount(s) {
    if (s == null) return NaN;
    s = String(s).replace(/["'\s  €]/g, '').replace(/EUR$/i, '');
    if (!s) return NaN;
    if (s.includes(',') && s.includes('.')) {
      s = s.lastIndexOf(',') > s.lastIndexOf('.') ? s.replace(/\./g, '').replace(',', '.') : s.replace(/,/g, '');
    } else s = s.replace(',', '.');
    if (!/^[+-]?\d*\.?\d+$/.test(s)) return NaN;
    return parseFloat(s);
  }

  function parseDate(s) {
    s = String(s || '').trim().replace(/"/g, '');
    let m = s.match(/^(\d{4})-?(\d{2})-?(\d{2})/);
    if (m) return `${m[1]}-${m[2]}-${m[3]}`;
    m = s.match(/^(\d{1,2})[/.\-'](\d{1,2})[/.\-'\s]*(\d{2,4})\b/);
    if (m) {
      let y = +m[3];
      if (y < 100) y += 2000;
      if (+m[2] > 12 || +m[1] > 31) return null;
      return `${y}-${p2(m[2])}-${p2(m[1])}`;
    }
    return null;
  }

  /* ---------- CSV ---------- */
  function splitCsvLine(line, sep) {
    const out = [];
    let cur = '', q = false;
    for (let i = 0; i < line.length; i++) {
      const c = line[i];
      if (q) {
        if (c === '"' && line[i + 1] === '"') { cur += '"'; i++; }
        else if (c === '"') q = false;
        else cur += c;
      } else if (c === '"') q = true;
      else if (c === sep) { out.push(cur.trim()); cur = ''; }
      else cur += c;
    }
    out.push(cur.trim());
    return out;
  }

  function parseCSV(text) {
    const lines = text.split(/\r?\n/);
    const sample = lines.slice(0, 40).join('\n');
    const sep = [';', '\t', ','].map(c => [c, sample.split(c).length]).sort((a, b) => b[1] - a[1])[0][0];
    const norm = s => noAccent(s).toLowerCase();
    let headerIdx = -1, balance = null, balanceDate = null, accountNo = '', accountType = '';

    for (let i = 0; i < lines.length && i < 40; i++) {
      const cells = splitCsvLine(lines[i], sep);
      const lc = cells.map(norm);
      const hasDate = lc.some(c => c.includes('date'));
      const hasLabel = lc.some(c => /libell|descript|intitul|label|nature|operation|detail/.test(c));
      const hasAmount = lc.some(c => /montant|debit|credit|amount|somme/.test(c));
      if (hasDate && hasLabel && hasAmount && cells.length >= 3) { headerIdx = i; break; }
      // Lignes d'en-tête « clé ; valeur » (format Banque Postale : Numéro Compte, Type, Date, Solde…)
      if (cells.length >= 2 && cells[1]) {
        const k = lc[0];
        if (/^solde/.test(k) && !/franc/.test(k)) { const v = parseAmount(cells[1]); if (!isNaN(v)) balance = v; }
        else if (/^date/.test(k) && parseDate(cells[1])) balanceDate = parseDate(cells[1]);
        else if (/compte/.test(k) && /\d/.test(cells[1])) accountNo = cells[1].trim();
        else if (/^type/.test(k)) accountType = cells[1].trim();
      }
    }

    let dateI, labelI, amountI = -1, debitI = -1, creditI = -1, start;
    if (headerIdx >= 0) {
      const h = splitCsvLine(lines[headerIdx], sep).map(norm);
      dateI = h.findIndex(c => c.includes('date') && /operation|compta/.test(c));
      if (dateI < 0) dateI = h.findIndex(c => c.includes('date') && !/valeur/.test(c));
      if (dateI < 0) dateI = h.findIndex(c => c.includes('date'));
      labelI = h.findIndex(c => /libell|descript|intitul|label|detail/.test(c));
      if (labelI < 0) labelI = h.findIndex(c => /nature|operation/.test(c) && !c.includes('date'));
      amountI = h.findIndex(c => /montant|amount|somme/.test(c) && /eur/.test(c));
      if (amountI < 0) amountI = h.findIndex(c => /montant|amount|somme/.test(c) && !/franc/.test(c));
      debitI = h.findIndex(c => /debit/.test(c));
      creditI = h.findIndex(c => /credit/.test(c));
      start = headerIdx + 1;
    } else {
      // Pas d'en-tête : on suppose date ; libellé ; montant
      dateI = 0; labelI = 1; amountI = 2; start = 0;
    }

    const ops = [];
    for (let i = start; i < lines.length; i++) {
      if (!lines[i].trim()) continue;
      const c = splitCsvLine(lines[i], sep);
      const date = parseDate(c[dateI]);
      if (!date) continue;
      let amount;
      if (amountI >= 0) amount = parseAmount(c[amountI]);
      else {
        const d = parseAmount(c[debitI]), cr = parseAmount(c[creditI]);
        amount = (isNaN(cr) ? 0 : Math.abs(cr)) - (isNaN(d) ? 0 : Math.abs(d));
      }
      if (isNaN(amount) || amount === 0) continue;
      ops.push({ date, amount, label: (c[labelI] || '').replace(/\s+/g, ' ').trim() });
    }
    return {
      format: 'CSV', ops, accountNo, accountType,
      balance: balance != null ? { amount: balance, date: balanceDate } : null
    };
  }

  /* ---------- OFX ---------- */
  function parseOFX(text) {
    const tag = (src, name) => {
      const m = src.match(new RegExp('<' + name + '>([^<\\r\\n]*)', 'i'));
      return m ? m[1].trim() : '';
    };
    const ops = [];
    text.split(/<STMTTRN>/i).slice(1).forEach(seg => {
      seg = seg.split(/<\/STMTTRN>/i)[0];
      const date = parseDate(tag(seg, 'DTPOSTED') || tag(seg, 'DTUSER'));
      const amount = parseAmount(tag(seg, 'TRNAMT'));
      if (!date || isNaN(amount) || amount === 0) return;
      const name = tag(seg, 'NAME'), memo = tag(seg, 'MEMO');
      const label = [name, memo && memo !== name ? memo : ''].filter(Boolean).join(' ');
      ops.push({ date, amount, label: decodeEntities(label), fitid: tag(seg, 'FITID') });
    });
    let balance = null;
    const lb = text.match(/<LEDGERBAL>([\s\S]*?)(<\/LEDGERBAL>|<AVAILBAL>|<\/STMTRS>)/i);
    if (lb) {
      const a = parseAmount(tag(lb[1], 'BALAMT'));
      if (!isNaN(a)) balance = { amount: a, date: parseDate(tag(lb[1], 'DTASOF')) };
    }
    return { format: 'OFX', ops, balance, accountNo: tag(text, 'ACCTID'), accountType: tag(text, 'ACCTTYPE') };
  }
  const decodeEntities = s => s.replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&apos;/g, "'").replace(/&quot;/g, '"');

  /* ---------- QIF ---------- */
  function parseQIF(text) {
    const ops = [];
    let cur = {};
    text.split(/\r?\n/).forEach(line => {
      const k = line[0], v = line.slice(1).trim();
      if (k === '^') {
        const date = parseDate(cur.D), amount = parseAmount(cur.T || cur.U);
        if (date && !isNaN(amount) && amount !== 0) {
          ops.push({ date, amount, label: [cur.P, cur.M && cur.M !== cur.P ? cur.M : ''].filter(Boolean).join(' ') });
        }
        cur = {};
      } else if (k && k !== '!') cur[k] = v;
    });
    return { format: 'QIF', ops, balance: null, accountNo: '', accountType: '' };
  }

  function parse(text, filename = '') {
    const ext = filename.toLowerCase().split('.').pop();
    let r;
    if (ext === 'ofx' || ext === 'qfx' || /<OFX>|OFXHEADER/i.test(text.slice(0, 2000))) r = parseOFX(text);
    else if (ext === 'qif' || /^!Type:/im.test(text.slice(0, 200))) r = parseQIF(text);
    else r = parseCSV(text);
    r.ops.sort((a, b) => a.date.localeCompare(b.date));
    return r;
  }

  /* ---------- Reconnaissance du libellé ---------- */
  const KINDS = [
    [/^(RETRAIT|RET\b|DAB\b)/, () => 'Retrait espèces'],
    [/^(ACHAT|PAIEMENT|PAIEMT|CB\b|CARTE)/, a => (a > 0 ? 'Remboursement carte' : 'Paiement carte')],
    [/^(PRLV|PRELEV)/, () => 'Prélèvement'],
    [/^(VIR|VIREMENT)/, a => (a > 0 ? 'Virement reçu' : 'Virement émis')],
    [/^(CHQ|CHEQUE|REMISE CHEQUE|REM CHQ|REMISE CHQ)/, a => (a > 0 ? 'Remise de chèque' : 'Chèque')],
    [/^(COTIS|FRAIS|COMMISSION|AGIOS|INTERETS|TENUE DE COMPTE|FORFAIT)/, () => 'Frais bancaires']
  ];
  const PREFIXES = [
    /^(ACHAT|PAIEMENT|PAIEMT)\s+(PAR\s+)?(CB|CARTE)(\s+(BANCAIRE|SANS CONTACT|SC|INTERNET))*\s*/,
    /^(ACHAT|PAIEMENT)\s+/,
    /^(CB|CARTE)(\s+X*\d{2,4})?\s+/,
    /^(PRLV|PRELEVEMENT|PRELEVMT)(\s+(SEPA|EUROPEEN|EUR))*(\s+(DE|PAR))?\s+/,
    /^(VIR|VIREMENT)(\s+(SEPA|INSTANTANE|INST|PERMANENT|RECU|EMIS|EUROPEEN|INTERNE))*(\s+(DE|DU|POUR|VERS|A|EN FAVEUR DE))?\s+/,
    /^(RETRAIT|RET)(\s+(DAB|GAB|ESPECES))?\s*/,
    /^(REMISE\s+)?(CHQ|CHEQUE)\s*(N[O°]?\s*)?/
  ];

  const RULES = [
    [/CARREFOUR|LECLERC|AUCHAN|LIDL|INTERMARCHE|MONOPRIX|FRANPRIX|CASINO|SUPER ?U\b|HYPER ?U\b|SYSTEME U|\bU EXPRESS|ALDI|PICARD|NETTO|LEADER PRICE|GRAND FRAIS|BIOCOOP|NATURALIA|SPAR\b|PROXI|COCCINELLE|CORA\b|MATCH\b|BOULANG|BOUCHERIE|PRIMEUR|EPICERIE/, 'Alimentation'],
    [/MC ?DO|MCDONALD|BURGER|KFC|QUICK\b|SUBWAY|DOMINO|PIZZA|UBER ?EATS|DELIVEROO|JUST ?EAT|RESTAU|BRASSERIE|BISTRO|SUSHI|KEBAB|TACOS|STARBUCKS|COLUMBUS|PAUL\b|CAFE\b|BAR\b|O'TACOS|FIVE GUYS|BUFFALO|COURTEPAILLE|FLUNCH|HIPPOPOTAMUS|PATAPAIN|BRIOCHE DOREE/, 'Restaurant'],
    [/SNCF|OUIGO|TRAINLINE|RATP|NAVIGO|TCL\b|TISSEO|TRANSDEV|KEOLIS|UBER(?! ?EATS)|BOLT|HEETCH|BLABLACAR|TOTAL ?ENERGIES|TOTAL\b|ESSO|\bBP\b|SHELL|AVIA|STATION|CARBURANT|PEAGE|VINCI AUTOROUTE|SANEF|APRR|PARKING|INDIGO|LIME\b|DOTT\b|ULYS/, 'Transport'],
    [/NETFLIX|SPOTIFY|DEEZER|DISNEY|PRIME VIDEO|AMAZON PRIME|CANAL ?\+|CANALPLUS|APPLE\.COM|ICLOUD|GOOGLE ?(STORAGE|ONE|PLAY)|YOUTUBE|MOLOTOV|DAZN|BEIN|XBOX|PLAYSTATION PLUS|ADOBE|MICROSOFT|OPENAI|CHATGPT|BASIC.FIT|FITNESS PARK|SALLE DE SPORT|KEEP COOL|ON AIR/, 'Abonnements'],
    [/FREE ?MOBILE|FREE TELECOM|\bFREE\b|ORANGE|SOSH|SFR|RED BY SFR|BOUYGUES|B ?& ?YOU|LA POSTE MOBILE/, 'Téléphone & internet'],
    [/EDF|ENGIE|TOTALENERGIES ELEC|VEOLIA|SUEZ|EAU DE|LOYER|FONCIA|NEXITY|ORPI|CITYA|SYNDIC|ASSURANCE HAB|MAIF|MACIF|MATMUT|AXA|ALLIANZ|GROUPAMA|MMA\b|GMF|LA BANQUE POSTALE ASSURANCE/, 'Logement'],
    [/PHARMA|DOCTOLIB|MEDECIN|\bDR\b|DOCTEUR|DENTISTE|KINE|OPTIC|ALAIN AFFLELOU|KRYS|HOPITAL|CLINIQUE|LABO|MUTUELLE|HARMONIE|MGEN/, 'Santé'],
    [/AMAZON|FNAC|DARTY|BOULANGER\b|CDISCOUNT|ZARA|H ?& ?M|PRIMARK|UNIQLO|KIABI|DECATHLON|IKEA|LEROY MERLIN|CASTORAMA|BRICO|ACTION\b|GIFI|SEPHORA|NOCIBE|ZALANDO|SHEIN|VINTED|LEBONCOIN|ALIEXPRESS|TEMU|JD SPORTS|FOOT LOCKER|CELIO|JULES|BERSHKA|PULL ?& ?BEAR|NIKE|ADIDAS|APPLE STORE|LA POSTE\b/, 'Shopping'],
    [/CINEMA|UGC|PATHE|GAUMONT|MK2|STEAM|NINTENDO|PLAYSTATION|EPIC GAMES|TICKETMASTER|FNAC SPECTACLE|CONCERT|BOWLING|LASER|ESCAPE|MUSEE|\bPARC\b|DISNEYLAND|ASTERIX|FUTUROSCOPE|PISCINE|BAR A|KARAOKE/, 'Loisirs'],
    [/AIRBNB|BOOKING|HOTEL|IBIS|ACCOR|AIR ?FRANCE|EASYJET|RYANAIR|TRANSAVIA|VUELING|VOLOTEA|LUFTHANSA|EXPEDIA|OPODO|EDREAMS|LASTMINUTE|CLUB MED|FLIXBUS|BLABLACAR BUS|EUROSTAR|AEROPORT/, 'Voyage'],
    [/IMPOTS|DGFIP|TRESOR PUBLIC|AMENDE|ANTAI/, 'Impôts & taxes']
  ];
  const DEPOSIT_RULES = [
    [/SALAIRE|PAIE\b|REMUNERATION|PAYE\b/, 'Salaire'],
    [/CAF\b|ALLOC|CPAM|AMELI|ASSURANCE MALADIE|FRANCE TRAVAIL|POLE EMPLOI|MUTUELLE|REMBOURSEMENT|REMB\b|DGFIP|IMPOTS/, 'Aides & remboursements']
  ];

  const titleCase = s => s.toLowerCase().replace(/(^|[\s\-'&./])([a-zàâçéèêëîïôûùüÿ])/g, (m, a, b) => a + b.toUpperCase());

  function describe(label, amount) {
    const up = noAccent(label).toUpperCase().replace(/\s+/g, ' ').trim();
    let kind = amount > 0 ? 'Dépôt' : 'Dépense';
    for (const [re, f] of KINDS) if (re.test(up)) { kind = f(amount); break; }

    let m = up;
    for (const re of PREFIXES) m = m.replace(re, '');
    m = m
      .replace(/\bCARTE\s*(NUMERO|N°|NO)?\s*X*\d*\s*$/, '')
      .replace(/\b(REF|REFERENCE|ECH|ECHEANCE|MDT|RUM|ID EMETTEUR|NNE|MOTIF|LIBELLE|NUMERO|N°)\b[\s:.]*.*$/, '')
      .replace(/\b\d{1,2}[./]\d{1,2}([./]\d{2,4})?\b/g, '')
      .replace(/\b\d{1,2}H\d{2}\b/g, '')
      .replace(/X{2,}\d*/g, '')
      .replace(/\b\d{4,}\b/g, '')
      .replace(/[*#_]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
    const words = m.split(' ').filter(Boolean).slice(0, 4);
    const merchant = words.length ? titleCase(words.join(' ')) : '';
    const mkey = words.slice(0, 3).join(' ') || up.slice(0, 30);

    let category = '';
    if (kind === 'Retrait espèces') category = 'Retrait espèces';
    else if (kind === 'Frais bancaires') category = 'Frais bancaires';
    else if (/LIVRET|\bLDDS?\b|\bLEP\b|\bPEL\b|\bCEL\b|EPARGNE|ASSURANCE VIE|\bPEA\b/.test(up) && /^(VIR|VIREMENT)/.test(up)) category = 'Virement épargne';
    else {
      const rules = amount > 0 ? DEPOSIT_RULES : RULES;
      for (const [re, c] of rules) if (re.test(up)) { category = c; break; }
    }
    return { kind, merchant, mkey, category };
  }

  function fingerprint(op, n) {
    if (op.fitid) return 'fit:' + op.fitid;
    const lbl = noAccent(op.label).toUpperCase().replace(/[^A-Z0-9]/g, '');
    return `${op.date}|${Math.round(op.amount * 100)}|${lbl}|${n}`;
  }

  return { decode, parse, describe, fingerprint, parseAmount, parseDate };
})();
if (typeof module !== 'undefined') module.exports = Bank;
