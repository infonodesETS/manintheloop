/* A chi vanno in Italia i soldi del Fondo europeo per la difesa (EDF). Importi, quote, nomi in classifica e conteggi
   si calcolano da database.json a ogni apertura: qui non c'è nessuna cifra scritta a mano. */
(function () {
  /* Tre scelte di Nelson, facili da cambiare. */
  const TITOLO_SU = 'societa';      // 'societa' oppure 'gruppo': su chi conta la prima schermata e l'elenco
  const SENZA_NOME = ['IN-1697'];   // schede contate nel totale ma mostrate senza nome (issue #281); elenco vuoto = tutte col nome
  const CONFRONTO = true;           // false toglie il confronto con gli altri Paesi

  const SOLO_EDF = /^EDF-20\d\d-/;  // fuori ASAP (munizioni) ed EDIRPA (acquisti in comune), che non sono ricerca e sviluppo
  const PAESI = { Italy: 'Italia', France: 'Francia', Germany: 'Germania', Spain: 'Spagna' };
  const QUANTI = 10;                // righe mostrate prima di «Mostra tutti»

  /* Nomi: il database li ha con le maiuscole e gli accenti del registro europeo. Qui quelli che una regola non sistema. */
  const NOMI = {
    'IN-0347': 'STMicroelectronics', 'IN-0457': 'ENEA', 'IN-0485': 'Università di Bologna', 'IN-0507': 'ASE', 'IN-0548': 'CIRA, Centro Italiano Ricerche Aerospaziali',
    'IN-0563': 'CETENA', 'IN-0580': 'Consiglio Nazionale delle Ricerche (CNR)', 'IN-0582': 'CNIT, consorzio interuniversitario per le telecomunicazioni', 'IN-0597': 'D&P',
    'IN-0631': 'e-GEOS', 'IN-0683': 'Fincantieri NexTech', 'IN-0689': 'Fondazione LINKS', 'IN-0690': 'Fondazione SAFE', 'IN-0702': 'GE Avio', 'IN-0741': 'IDS Ingegneria dei Sistemi',
    'IN-0799': 'Istituto Superiore di Sanità', 'IN-0803': 'IDV (Iveco Defence Vehicles)', 'IN-0819': 'KNDS Ammo Italy', 'IN-0865': 'MBDA Italia', 'IN-0867': 'MES',
    'IN-1057': 'SIEL', 'IN-1063': 'SIRA', 'IN-1092': 'STAM', 'IN-1157': 'TXT e-tech', 'IN-1169': 'Università Campus Bio-Medico di Roma', 'IN-1172': 'Università di Napoli Federico II', 'IN-1220': 'WSense',
    'IN-1445': 'WASS Submarine Systems', 'IN-1489': 'Almaviva', 'IN-1515': 'Centro Alti Studi per la Difesa (CASD)', 'IN-1539': 'eDriveLAB', 'IN-1553': 'Fincantieri SI', 'IN-1568': 'Graphene-XT',
    'IN-1592': 'Fondazione ICSA', 'IN-1595': 'IPS', 'IN-1647': 'RINA Consulting', 'IN-1648': 'RINA Consulting, Centro Sviluppo Materiali', 'IN-1711': 'AEA', 'IN-1775': 'Consorzio CREO',
    'IN-1777': 'Consorzio per l\'Innovazione e la Bioeconomia', 'IN-1799': 'E4 Computer Engineering', 'IN-1904': 'IMT', 'IN-1929': 'Istituto Italiano della Saldatura', 'IN-1968': 'LWT3', 'IN-1979': 'MEC',
    'IN-2171': 'TXT e-solutions', 'IN-2183': 'Università di Roma La Sapienza'
  };
  const CITTA = { Rome: 'Roma', Florence: 'Firenze', 'L Aquila': 'L\'Aquila' };
  const RUOLI = { coordinator: 'guida il progetto', participant: 'partecipa', thirdParty: 'partecipa come ente collegato', associatedPartner: 'partner associato' };
  const ESEMPI = ['IN-0970', 'IN-1841', 'Torino', 'Napoli'];   // ID o città; un ID che manca non si mostra

  const W = window.MITL_ITALIA, esc = MITL.esc, $ = id => document.getElementById(id);
  const num = (v, d) => v.toLocaleString('it-IT', { maximumFractionDigits: d || 0, useGrouping: 'always' });
  const euro = v => v >= 999500 ? num(v / 1e6, 1) + (num(v / 1e6, 1) === '1' ? ' milione' : ' milioni') + ' di euro' : num(v) + ' euro';
  const piatto = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  const elenco = a => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' e ' + a[a.length - 1];
  const fonte = k => `<a href="${esc(W.fonti[k].url)}" target="_blank" rel="noopener">${esc(W.fonti[k].titolo)}</a>`;
  const somma = a => a.reduce((s, r) => s + (r.eu_contribution || 0), 0);
  const n1 = (n, uno, molti) => num(n) + ' ' + (n === 1 ? uno : molti);

  const bello = s => String(s || '').replace(/\bUniversita Degli Studi Di\b/, 'Università di').replace(/\bUniversita\b/, 'Università').replace(/\bSocieta\b/, 'Società')
    .replace(/(\S) (Di|Del|Della|Delle|Dei|Degli|Per|E|Ed|In|La|Le)(?= )/g, (m, a, p) => a + ' ' + p.toLowerCase()).replace(/ Dell'/g, ' dell\'').replace(/ D'/g, ' d\'');
  function citta(s) {
    s = String(s || '').trim().toLowerCase().replace(/(^|[\s'(-])([a-zà-ù])/g, (m, a, b) => a + b.toUpperCase()).replace(/\s+\(?[A-Z][a-z]\)?$/, '').replace(/ (Di|Del|Della|Al|Val)(?= )/g, m => m.toLowerCase());
    return CITTA[s] || s;
  }

  /* Quote intere che fanno sempre 100 (resti maggiori). */
  function cento(valori) {
    const t = valori.reduce((a, b) => a + b, 0); if (!t) return valori.map(() => 0);
    const q = valori.map(v => v / t * 100), r = q.map(Math.floor); let m = 100 - r.reduce((a, b) => a + b, 0);
    q.map((v, i) => [v - r[i], i]).sort((a, b) => b[0] - a[0] || a[1] - b[1]).forEach(([, i]) => { if (m-- > 0) r[i]++; });
    return r;
  }

  function modello(db) {
    const bando = r => ((((db.byId.get(r.target) || {}).sources || {}).edf_project) || {}).call_id || '';
    const edf = id => (((db.byId.get(id) || {}).sources || {}).edf) || {};
    const gruppoDi = new Map(); W.gruppi.forEach(g => g.membri.forEach(m => gruppoDi.set(m[0], g)));
    const tutte = db.relazioni.filter(r => r.type === 'edf_participation');
    const dentro = tutte.filter(r => SOLO_EDF.test(bando(r))), fuori = tutte.filter(r => !SOLO_EDF.test(bando(r)));
    const perEnte = (rel, paese) => { const m = new Map(); rel.forEach(r => { if (edf(r.source).country !== paese) return; if (!m.has(r.source)) m.set(r.source, []); m.get(r.source).push(r); }); return m; };
    const nome = id => { const m = (gruppoDi.get(id) || { membri: [] }).membri.find(x => x[0] === id); return NOMI[id] || (m && m[1]) || bello((db.byId.get(id) || {}).name); };
    const tipo = id => { const e = edf(id); return { HES: 'Università o alta formazione', REC: 'Ricerca', PUB: 'Ente pubblico', PRC: e.sme ? 'Piccola o media impresa' : 'Azienda' }[e.type_code] || 'Altro ente'; };

    /* Voci di un Paese: una per società, o una per gruppo dove i gruppi sono noti. */
    function voci(paese, perGruppo) {
      const m = new Map();
      perEnte(dentro, paese).forEach((rel, id) => {
        const g = perGruppo && gruppoDi.get(id), k = g ? 'g-' + piatto(g.nome) : id;
        if (!m.has(k)) m.set(k, { k, ids: [], rel: [], g }); const v = m.get(k); v.ids.push(id); v.rel.push(...rel);
      });
      return [...m.values()].map(v => {
        const id = v.ids[0], solo = v.ids.length === 1;
        return { ...v, k: solo ? id : v.k, euro: somma(v.rel), nome: solo ? nome(id) : v.g.nome, gruppo: !solo, muto: v.ids.some(i => SENZA_NOME.includes(i)), citta: solo ? citta(edf(id).city) : '', tipo: solo ? tipo(id) : 'Gruppo' };
      }).sort((a, b) => b.euro - a.euro || a.nome.localeCompare(b.nome, 'it'));
    }
    const V = voci('Italy', TITOLO_SU === 'gruppo'), totale = somma(V.flatMap(v => v.rel));
    const fuoriIt = perEnte(fuori, 'Italy');
    V.forEach((v, i) => { v.posto = i; v.parte = i === 0 ? 'primo' : i < 10 ? 'nove' : 'altri'; v.fuori = v.ids.flatMap(id => fuoriIt.get(id) || []); });
    const noti = new Set(V.flatMap(v => v.ids));
    const esclusi = [...fuoriIt].filter(([id]) => !noti.has(id)).map(([id, rel]) => ({ k: id, ids: [id], rel: [], fuori: rel, euro: 0, nome: nome(id), muto: SENZA_NOME.includes(id), citta: citta(edf(id).city), tipo: tipo(id), parte: 'fuori', posto: 1e6 }));
    const parti = ['primo', 'nove', 'altri'].map(p => V.filter(v => v.parte === p));
    const anni = V.flatMap(v => v.rel).map(r => +bando(r).slice(4, 8));
    const programmi = {}; [...fuoriIt.values()].flat().forEach(r => { const p = bando(r).split('-')[1] || 'altro'; programmi[p] = (programmi[p] || 0) + (r.eu_contribution || 0); });
    return {
      V, totale, parti, quote: cento(parti.map(p => p.reduce((s, v) => s + v.euro, 0))), esclusi, programmi, nome, edf,
      enti: noti.size, dal: Math.min(...anni), al: Math.max(...anni),
      progetto: r => db.byId.get(r.target), bando, voci,
      confronto: Object.keys(PAESI).map(p => { const x = voci(p, true), t = somma(x.flatMap(v => v.rel)); return { p, t, primo: x[0], quota: t ? x[0].euro / t * 100 : 0 }; }).filter(c => c.t > 0).sort((a, b) => b.quota - a.quota)
    };
  }

  function avvia(db) {
    const M = modello(db); if (!M.totale) throw new Error('nessun contributo EDF per l\'Italia');
    const primo = M.V[0], comeSiChiama = v => v.muto ? 'Una società' : v.nome;
    const st = leggi();

    /* Lo stato sta nell'indirizzo: ogni scelta si annulla con Indietro. */
    function leggi() {
      const u = new URLSearchParams(location.search), p = u.get('parte'), e = u.get('ente');
      const v = [...M.V, ...M.esclusi].find(x => x.k === e && !x.muto);
      return { parte: ['primo', 'nove', 'altri'].includes(p) ? p : '', cerca: (u.get('cerca') || '').slice(0, 80), ente: v ? v.k : '', tutti: u.get('tutti') === '1' };
    }
    function indirizzo() {
      const u = new URLSearchParams(location.search); ['parte', 'cerca', 'ente'].forEach(k => st[k] ? u.set(k, st[k]) : u.delete(k)); st.tutti ? u.set('tutti', '1') : u.delete('tutti');
      const q = u.toString(); return location.pathname + (q ? '?' + q : '') + location.hash;
    }
    const salva = () => { if (indirizzo() !== location.pathname + location.search + location.hash) history.pushState(null, '', indirizzo()); };
    history.replaceState(null, '', indirizzo());

    /* 1. La risposta e i cento quadratini */
    const [a, b, c] = M.quote, nNove = M.parti[1].length, nAltri = M.parti[2].length;
    $('risposta').innerHTML = `<p class="risposta">Su 100 euro, <b>${a}</b> vanno a <b>${esc(comeSiChiama(primo))}</b>${primo.gruppo ? ' e alle società che controlla' : ''}.</p>
      <p class="resto">${W.inBreve[primo.k] && !primo.muto ? esc(W.inBreve[primo.k]) + ' ' : ''}Gli altri ${100 - a} euro si dividono tra ${num(M.V.length - 1)} aziende, università ed enti.</p>
      <p class="cosa">Sono i contributi assegnati dal Fondo europeo per la difesa con i bandi dal ${M.dal} al ${M.al}: in Italia <b>${euro(M.totale)}</b>.</p>`;
    const etichette = { primo: comeSiChiama(primo), nove: nNove === 9 ? 'I nove successivi' : 'I successivi', altri: `Gli altri ${num(nAltri)}` };
    const celle = M.quote.flatMap((n, i) => Array(n).fill(['primo', 'nove', 'altri'][i]));
    $('cento').innerHTML = `<p class="scala" id="scala">Ogni quadratino è 1 euro su 100</p>
      <div class="griglia" role="img" aria-label="Cento quadratini: ${a} per ${esc(etichette.primo)}, ${b} per i successivi, ${c} per tutti gli altri">${celle.map(p => `<i class="q ${p}" data-parte="${p}"></i>`).join('')}</div>
      <div class="legenda" role="group" aria-label="Scegli chi vedere nell'elenco">${['primo', 'nove', 'altri'].map((p, i) => M.parti[i].length ? `<button type="button" class="${p}" data-parte="${p}"><b>${M.quote[i]}</b><span>${esc(etichette[p])}</span></button>` : '').join('')}</div>`;

    /* 2. L'elenco */
    const L = $('elenco'); L.hidden = false;
    const esempi = ESEMPI.map(x => /^I[NV]-\d+$/.test(x) ? (M.V.find(v => v.ids.includes(x) && !v.muto) || {}).nome : x).filter(Boolean);
    L.innerHTML = `<h2 id="t-elenco">Chi riceve i soldi</h2>
      <form role="search"><label for="cerca">Cerca un'azienda, un'università o una città</label><input id="cerca" type="search" autocomplete="off" spellcheck="false" maxlength="80"></form>
      <p class="esempi">Prova con ${esempi.map(x => `<button type="button" data-esempio="${esc(x)}">${esc(x)}</button>`).join(' ')}</p>
      <div class="capo"><p id="conta" role="status"></p><button type="button" id="togli">Togli i filtri</button></div><ol id="righe"></ol><button type="button" id="altri-enti"></button>`;
    const campo = $('cerca');

    function filtrate() {
      const q = piatto(st.cerca);
      if (q) return [...M.V, ...M.esclusi].filter(v => !v.muto && q.split(' ').every(w => piatto([v.nome, v.citta, v.g ? v.ids.map(M.nome).join(' ') : M.edf(v.k).city || '', (db.byId.get(v.k) || {}).name || ''].join(' ')).includes(w)));
      return st.parte ? M.V.filter(v => v.parte === st.parte) : M.V;
    }
    function dettaglio(v) {
      const s = W.schede[v.ids.length === 1 ? v.ids[0] : ''], su100 = v.euro / M.totale * 100, righe = [];
      if (v.rel.length) righe.push(`<p>${v.euro ? (su100 < 1 ? 'Meno di 1 euro su 100' : 'Circa ' + num(su100) + ' euro su 100') + ' tra quelli assegnati in Italia.' : 'La fonte non indica nessun contributo.'}</p>`);
      if (s) righe.push(`<p class="web"><em>Dal web</em> ${esc(s[0])} <small>Fonte: ${s.slice(1).map(fonte).join(', ')}</small></p>`);
      if (v.gruppo) righe.push(`<p>Comprende ${esc(elenco(v.ids.map(M.nome)))}.</p>`);
      if (somma(v.fuori)) righe.push(`<p class="avviso">${v.rel.length ? 'Su Man in the Loop il totale è più alto' : 'Non è nel conto di questa pagina'}: ${v.rel.length ? 'comprende' : 'ha'} ${euro(somma(v.fuori))} da un altro programma europeo, per ${[...new Set(v.fuori.map(r => M.bando(r).split('-')[1]))].map(spiega).join(' e ')}.</p>`);
      const pr = v.rel.slice().sort((x, y) => (y.eu_contribution || 0) - (x.eu_contribution || 0)).map(r => {
        const e = M.progetto(r), p = e.sources.edf_project, t = `${p.acronym ? esc(p.acronym) + ': ' : ''}${esc(e.name)}`;
        return `<li><span class="p-nome" lang="en">${/^https:\/\//.test(p.url || '') ? `<a href="${esc(p.url)}" target="_blank" rel="noopener">${t}</a>` : t}</span><span class="p-dati">${r.eu_contribution ? euro(r.eu_contribution) : 'nessun contributo indicato'} · ${RUOLI[r.role] || 'partecipa'} · bando ${M.bando(r).slice(4, 8)}</span></li>`;
      });
      if (pr.length) righe.push(`<h3>${n1(new Set(v.rel.map(r => r.target)).size, 'progetto', 'progetti')}</h3><ul class="progetti">${pr.join('')}</ul>`);
      righe.push(`<p class="scheda">${v.ids.map(id => `<a href="${esc(db.scheda(id))}">${v.gruppo ? esc(M.nome(id)) + ' su' : 'Apri la scheda su'} Man in the Loop</a>`).join('<br>')}</p>`);
      return righe.join('');
    }
    function riga(v) {
      const dati = `<span class="nome">${esc(comeSiChiama(v))}</span><span class="dove">${esc([v.tipo, v.muto ? '' : v.citta].filter(Boolean).join(' · '))}</span><span class="quanto">${v.euro ? euro(v.euro) : v.rel.length ? 'nessun contributo indicato' : 'fuori dal conto'}</span><span class="barra-e ${v.parte}" aria-hidden="true"><i style="width:${(v.euro / primo.euro * 100).toFixed(2)}%"></i></span>`;
      if (v.muto) return `<li class="muto"><div class="testa">${dati}</div><p class="perche">Per ora non mostriamo il nome di questa società. Il contributo è compreso nel totale.</p></li>`;
      const su = st.ente === v.k;
      return `<li><button type="button" class="testa" data-ente="${esc(v.k)}" aria-expanded="${su}" ${su ? 'aria-controls="dettaglio"' : ''}>${dati}</button>${su ? `<div class="dettaglio" id="dettaglio">${dettaglio(v)}</div>` : ''}</li>`;
    }
    function disegna() {
      const r = filtrate(), q = st.cerca.trim(), iEnte = r.findIndex(v => v.k === st.ente);
      const visti = st.tutti ? r : r.slice(0, Math.max(QUANTI, iEnte + 1)), tot = r.reduce((s, v) => s + v.euro, 0);
      if (campo.value !== st.cerca) campo.value = st.cerca;
      $('conta').textContent = !r.length ? `Nessun risultato per «${q}». Cerchiamo solo tra chi ha contributi europei per la difesa e sede in Italia.`
        : q ? `${n1(r.length, 'risultato', 'risultati')} per «${q}»${tot ? ': ' + euro(tot) : ''}`
        : st.parte ? `${etichette[st.parte]}: ${euro(tot)}` : `${n1(M.V.length, 'nome', 'nomi')}, dal contributo più alto al più basso`;
      $('togli').hidden = !(q || st.parte);
      $('righe').innerHTML = visti.map(riga).join('');
      const b = $('altri-enti'); b.hidden = visti.length >= r.length; b.textContent = `Mostra tutti (${num(r.length)})`;
      document.querySelectorAll('.legenda button').forEach(x => x.setAttribute('aria-pressed', !q && st.parte === x.dataset.parte));
      $('cento').dataset.scelta = q ? '' : st.parte;
    }
    const cambia = o => { Object.assign(st, o); salva(); disegna(); };
    const vai = el => el.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth', block: 'start' });

    $('cento').addEventListener('click', e => {
      const x = e.target.closest('[data-parte]'); if (!x) return; const p = x.dataset.parte;
      clearTimeout(attesa); cambia({ parte: p, cerca: '', tutti: false, ente: p === 'primo' && !primo.muto ? primo.k : '' }); vai(L); L.focus({ preventScroll: true });
    });
    let attesa; campo.addEventListener('input', () => { clearTimeout(attesa); attesa = setTimeout(() => cambia({ cerca: campo.value, parte: '', ente: '', tutti: false }), 250); });
    L.querySelector('form').addEventListener('submit', e => { e.preventDefault(); clearTimeout(attesa); cambia({ cerca: campo.value, parte: '', ente: '', tutti: false }); });
    L.addEventListener('click', e => {
      const x = e.target.closest('button'); if (!x) return;
      if (x.dataset.esempio) { clearTimeout(attesa); cambia({ cerca: x.dataset.esempio, parte: '', ente: '', tutti: false }); }
      else if (x.id === 'togli') { clearTimeout(attesa); cambia({ cerca: '', parte: '', ente: '', tutti: false }); campo.focus(); }
      else if (x.id === 'altri-enti') { const n = $('righe').children.length; cambia({ tutti: true }); const t = $('righe').children[n] && $('righe').children[n].querySelector('button'); if (t) t.focus({ preventScroll: true }); }
      else if (x.dataset.ente) { const k = x.dataset.ente; cambia({ ente: st.ente === k ? '' : k }); const t = L.querySelector(`[data-ente="${k}"]`); if (t) t.focus({ preventScroll: true }); }
    });
    addEventListener('popstate', () => { clearTimeout(attesa); Object.assign(st, leggi()); disegna(); });

    /* 3. Gli altri Paesi, per gruppo */
    if (CONFRONTO && M.confronto.length > 1) {
      const C = M.confronto, it = C.find(x => x.p === 'Italy'), sec = $('paesi'), altri = C.filter(x => x !== it).map(x => PAESI[x.p]);
      const g = it && it.primo, gq = g ? Math.round(it.quota) : 0;
      sec.hidden = false;
      sec.innerHTML = `<h2 id="t-paesi">${C[0] === it ? `In Italia il primo gruppo pesa più che in ${elenco(altri)}` : `Il primo gruppo pesa di più in ${PAESI[C[0].p]}`}</h2>
        <p class="guida">Quanti euro su 100 vanno al primo gruppo di ogni Paese.</p>
        <ul class="paesi">${C.map(x => `<li class="${x === it ? 'it' : ''}"><span class="paese">${PAESI[x.p]}</span><span class="pista" aria-hidden="true"><i style="width:${x.quota.toFixed(2)}%"></i></span><span class="valore"><b>${num(x.quota)}</b> ${esc(x.primo.muto ? 'una società' : x.primo.nome)}</span></li>`).join('')}</ul>
        ${g && g.gruppo && TITOLO_SU === 'societa' && g.ids.includes(primo.k) ? `<p>Qui ${esc(g.nome)} arriva a ${gq} e non a ${a}: contiamo ${esc(g.nome)} con le società che controlla, cioè ${esc(elenco(g.ids.filter(i => i !== primo.k).map(M.nome)))}. ${g.ids.includes('IN-0803') ? 'IDV è del gruppo solo dal 18 marzo 2026: i contributi assegnati prima erano di un\'azienda di un altro proprietario.' : ''}</p>` : ''}
        <details><summary>Quali società contiamo in ogni gruppo</summary>
          <p><em class="dal-web">Dal web</em> Una società conta se il gruppo la consolida per intero nel bilancio 2025, o se l'ha comprata nel 2026. Le società miste seguono chi le controlla: Thales Alenia Space va con Thales, Telespazio con Leonardo. MBDA e ArianeGroup non vanno con nessuno, perché nessun socio le controlla da solo. Se un gruppo ha altre società che non abbiamo trovato, la sua quota vera è più alta.</p>
          ${W.gruppi.map(x => { const m = x.membri.filter(y => db.byId.has(y[0]) && PAESI[M.edf(y[0]).country]); return `<h3>${esc(x.nome)}</h3><p>${m.map(y => esc(y[1]) + ` (${PAESI[M.edf(y[0]).country]}${y[3] ? '; ' + esc(y[3]) : ''})`).join(', ')}. <small>Fonte: ${[...new Set(m.map(y => y[2]))].map(fonte).join(', ')}</small></p>`; }).join('')}
        </details>`;
    }

    /* 4. Come leggere i numeri */
    const futuri = new Set(M.V.flatMap(v => v.rel).filter(r => (M.progetto(r).sources.edf_project.start_date || '') > db.aggiornato).map(r => r.target)).size;
    const prog = Object.entries(M.programmi).filter(([, v]) => v > 0), nt = $('note'); nt.hidden = false;
    nt.innerHTML = `<h2 id="t-note">Come leggere questi numeri</h2><ul>
      <li>Il Fondo europeo per la difesa (EDF) finanzia progetti di ricerca e sviluppo militare fatti insieme da aziende ed enti di più Paesi. Per lo sviluppo, l'Europa può coprire solo una parte dei costi. <small>Fonte: ${fonte('edf')}</small></li>
      <li>I contributi sono assegnati: non sono vendite${futuri ? `. In base alle date previste, ${n1(futuri, 'progetto non era ancora cominciato', 'progetti non erano ancora cominciati')} quando abbiamo raccolto i dati` : ''}.</li>
      <li>«In Italia» vuol dire con sede in Italia. Alcune di queste aziende sono di gruppi stranieri: dove abbiamo una fonte, lo scriviamo nella loro riga.</li>
      ${prog.length ? `<li>Restano fuori ${euro(prog.reduce((s, [, v]) => s + v, 0))} di altri programmi europei: ${prog.map(([p, v]) => `${esc(p)}, per ${spiega(p)} (${euro(v)})`).join(', e ')}.</li>` : ''}
      <li>Importi e nomi vengono dal database di <a href="https://mitl.infonodes.org/">Man in the Loop</a>, che li prende dai dati della Commissione europea. Le righe con la scritta «Dal web» vengono da altre fonti, lette il ${W.verificatoIl.split('-').reverse().join('/')}.</li></ul>`;
    $('stato').textContent = 'Dati aggiornati il ' + String(db.aggiornato || '').split('-').reverse().join('/');
    disegna(); if (st.ente || st.parte || st.cerca) (L.querySelector('[aria-expanded=true]') || L).scrollIntoView();
  }
  function spiega(p) { return { ASAP: 'produrre più munizioni', EDIRPA: 'comprare armi in comune' }[p] || 'altri scopi'; }

  $('cento').innerHTML = `<div class="griglia attesa" aria-hidden="true">${'<i class="q"></i>'.repeat(100)}</div>`;
  MITL.dati().then(avvia).catch(e => {
    console.error(e); $('stato').textContent = 'Dati non disponibili'; $('cento').innerHTML = ''; ['elenco', 'paesi', 'note'].forEach(i => { $(i).hidden = true; });
    $('risposta').innerHTML = '<p class="errore">Non riesco a caricare i dati. Controlla la connessione e ricarica la pagina.</p>';
  });
})();
