/* Idea 2, «Segui i soldi»: startup, chi la finanzia, cos'altro finanzia. Numeri ed elenchi si calcolano da db e da note.js. */
(function () {
  const N = window.MITL_NOTE, esc = MITL.esc;
  // Le 12 startup dell'episodio. Testi brevi: cosa fanno.
  const STARTUP = [
    { id: 'IN-0723', nome: 'Helsing', cosa: 'Droni d\'attacco e software militare', paese: 'Germania' },
    { id: 'IN-1239', nome: 'Quantum Systems', cosa: 'Droni da ricognizione', paese: 'Germania' },
    { id: 'IN-1235', nome: 'ICEYE', cosa: 'Satelliti radar', paese: 'Finlandia' },
    { id: 'IN-1241', nome: 'Tekever', cosa: 'Droni da sorveglianza', paese: 'Portogallo' },
    { id: 'IN-0876', nome: 'Milrem Robotics', cosa: 'Robot cingolati', paese: 'Estonia' },
    { id: 'IN-1230', nome: 'ARX Robotics', cosa: 'Robot di terra', paese: 'Germania' },
    { id: null, nome: 'Tytan Technologies', cosa: 'Difesa aerea', paese: 'Germania' },
    { id: 'IN-1232', nome: 'Comand AI', cosa: 'Software per pianificare le missioni', paese: 'Francia' },
    { id: null, nome: 'Labrys Technologies', cosa: 'Software per coordinare le squadre', paese: 'Regno Unito' },
    { id: 'IN-1455', nome: 'Hadean', cosa: 'Simulazioni per addestrare i soldati', paese: 'Regno Unito' },
    { id: null, nome: 'Portal Biotech', cosa: 'Riconosce minacce biologiche', paese: 'Regno Unito' },
    { id: 'IN-1461', nome: 'PhysicsX', cosa: 'Software per progettare velivoli e armi', paese: 'Regno Unito' }
  ];
  // Aziende militari statunitensi usate nel quadro: entrano solo se nel database sono negli Stati Uniti.
  const USA = { 'IN-1252': 'sistemi militari autonomi', 'IN-1450': 'missili ipersonici', 'IN-1464': 'imbarcazioni senza pilota' };
  const HELSING = { testo: 'Contare i nomi non dice chi possiede di più: Helsing dichiara di essere in prevalenza di proprietà europea.', fonte: 'https://helsing.ai/newsroom/helsing-raises-1-8bn-in-series-e' };
  const NAT = { pubblico: ['pubblico', 'pubblici'], privato: ['privato', 'privati'], azienda: ['azienda', 'aziende'], 'non classificato': ['non classificato', 'non classificati'] };
  const ORDINE = Object.keys(NAT);

  const data = d => d.split('-').reverse().join('/');
  const elenco = a => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' e ' + a[a.length - 1];
  const corto = (a, n) => a.length <= n ? elenco(a) : a.slice(0, n).join(', ') + ' e ' + (a.length - n === 1 ? 'un\'altra' : 'altre ' + (a.length - n));
  const euro = v => v >= 1e6 ? (v / 1e6).toLocaleString('it-IT', { maximumFractionDigits: 1 }) + ' milioni di euro' : Math.round(v / 1e3).toLocaleString('it-IT') + ' mila euro';
  const link = (u, t) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)}</a>`;
  const unici = a => [...new Set(a)];

  /* Il modello: tutti i legami delle startup dell'episodio, divisi per provenienza. */
  function modello(db) {
    const round = N.tuttiRound(), chiaveNome = new Map();
    const chiave = nome => { const k = N.nomi[nome] || 'n:' + nome; if (!chiaveNome.has(k)) chiaveNome.set(k, nome); return k; };
    const S = STARTUP.map(s => {
      const dentro = !!(s.id && db.byId.has(s.id));
      const nelDb = dentro ? N.finanziatoriDi(db, s.id) : [];
      const suoi = round.filter(r => r.azienda === s.nome).map(r => {
        const dopo = ((N.integrazioni[r.azienda + '|' + r.data] || {}).altri || []).map(chiave);
        return { ...r, chi: unici([...r.capofila, ...r.altri].map(chiave)), fonteDi: k => dopo.includes(k) ? r.fonteAltri : r.fonte };
      });
      return {
        ...s, dentro, nelDb, round: suoi, web: unici(suoi.flatMap(r => r.chi)).filter(k => !nelDb.includes(k)),
        esclusi: dentro ? N.esclusiDi(db, s.id) : [], edf: dentro ? db.edfEuro(s.id) : 0, progetti: dentro ? db.edfDi(s.id).length : 0,
        proprieta: MITL_VERIFICATI.proprieta.find(p => p.azienda === s.nome)
      };
    });
    const ids = S.map(s => s.id);
    const M = {
      S, per: nome => S.find(s => s.nome === nome),
      nome: (k, s) => k === 'EDF' ? 'Unione europea' : k.startsWith('n:') ? k.slice(2) : (s && s.id && (N.legame(k, s.id) || {}).mostraCome) || (db.byId.has(k) ? db.nome(k) : chiaveNome.get(k) || k),
      natura: k => k === 'EDF' ? { natura: 'pubblico', nota: 'Fondo europeo per la difesa (EDF): soldi dell\'Unione europea per progetti di ricerca e sviluppo militare.' } : k.startsWith('n:') ? N.naturaNomi[k.slice(2)] || N.naturaDi(k) : N.naturaDi(k),
      paese: k => k === 'EDF' ? { paese: 'più Paesi' } : db.byId.has(k) ? N.paeseDi(db, k) : { paese: null },
      forma: (k, s) => { const l = s.id && N.legame(k, s.id); return k === 'EDF' ? 'contributo' : l && ['prestito', 'contributo'].includes(l.forma) ? l.forma + (l.anche ? ' e ' + l.anche : '') : ''; },
      // Cos'altro finanzia k, oltre a s
      altro: (k, s) => {
        if (k === 'EDF') return { db: S.filter(x => x !== s && x.edf > 0), web: [], altre: [] };
        return {
          db: S.filter(x => x !== s && x.nelDb.includes(k)), web: S.filter(x => x !== s && x.web.includes(k)),
          altre: db.byId.has(k) ? N.finanziatiDa(db, k).filter(a => !ids.includes(a)).sort((a, b) => db.nome(a).localeCompare(db.nome(b), 'it')) : []
        };
      }
    };
    M.prosegue = (k, s) => { const a = M.altro(k, s); return a.db.length + a.web.length + a.altre.length > 0; };
    M.ordina = (ks, s) => ks.slice().sort((a, b) => { const x = M.altro(a, s), y = M.altro(b, s); return (y.db.length + y.web.length) - (x.db.length + x.web.length) || y.altre.length - x.altre.length || M.nome(a, s).localeCompare(M.nome(b, s), 'it'); });
    M.tutti = unici(S.flatMap(s => s.nelDb));
    M.ricorrenti = unici(S.flatMap(s => [...s.nelDb, ...s.web])).map(k => ({ k, db: S.filter(s => s.nelDb.includes(k)), web: S.filter(s => s.web.includes(k)) }))
      .filter(r => r.db.length + r.web.length > 1).sort((a, b) => (b.db.length + b.web.length) - (a.db.length + a.web.length) || b.db.length - a.db.length || M.nome(a.k).localeCompare(M.nome(b.k), 'it'));
    return M;
  }

  function monta(el, db) {
    const M = modello(db);
    const st = { vista: 'giro', s: M.S[0], k: null, scegli: false, tutte: false, visti: new Set([M.S[0].nome]) };

    const tag = n => `<span class="nat nat-${n.replace(' ', '-')}">${NAT[n][0]}</span>`;
    const dati = (k, s) => [tag(M.natura(k).natura), esc(M.paese(k).paese || ''), esc(s ? M.forma(k, s) : '')].filter(Boolean).join('<span class="stacco"> / </span>');
    const conta = (ks, f) => { const c = new Map(); ks.forEach(k => c.set(f(k), (c.get(f(k)) || 0) + 1)); return [...c].sort((a, b) => b[1] - a[1]); };

    function frase() {
      const { s, k } = st;
      const b1 = `<button type="button" class="vuoto pieno" data-fai="cambia-s" aria-label="${esc(s.nome)}: cambia startup">${esc(s.nome)}</button>`;
      if (st.scegli) return '<button type="button" class="vuoto" data-fai="cambia-s">Questa startup</button> riceve soldi da…';
      if (!k) return `${b1} riceve soldi da <button type="button" class="vuoto" data-fai="vai-2">chi?</button>`;
      const a = M.altro(k, s), D = a.db.map(x => x.nome), W = a.web.map(x => x.nome);
      const fine = [D.length && corto(D, 3), W.length && `${D.length ? 'e, ' : ''}secondo fonti web, ${corto(W, 3)}`].filter(Boolean).join(' ') || (a.altre.length ? corto(a.altre.map(i => db.nome(i)), 2) : '');
      return `${b1} riceve soldi da <button type="button" class="vuoto pieno" data-fai="cambia-k" aria-label="${esc(M.nome(k, s))}: cambia finanziatore">${esc(M.nome(k, s))}${fine ? '<i>,</i>' : ''}</button>${fine ? ` che finanzia anche${D.length || !W.length ? ' ' : ', '}<strong>${esc(fine)}</strong>` : ''}`;
    }

    const passo1 = () => `<section class="passo passo-1" aria-labelledby="i2-p1"><h3 id="i2-p1" tabindex="-1"><span>1</span>Scegli una startup</h3>
      <p class="guida">Una startup è un'azienda giovane che cresce in fretta con i soldi di altri. Queste 12 sono nell'episodio.</p>
      <ul class="lista">${M.S.map(s => `<li><button type="button" class="startup" data-s="${esc(s.nome)}" ${s === st.s && !st.scegli ? 'aria-current="true"' : ''}><b>${esc(s.nome)}</b><small>${esc(s.cosa)}, ${esc(s.paese)}</small></button></li>`).join('')}</ul></section>`;

    function voce(k, s, web) {
      const a = M.altro(k, s), D = a.db.map(x => x.nome), W = a.web.map(x => x.nome);
      const perche = (k === 'EDF' ? `${s.progetti} ${s.progetti === 1 ? 'progetto' : 'progetti'}, ${euro(s.edf)}. ` : '')
        + ([D.length && `Finanzia anche ${corto(D, 3)}`, W.length && `${D.length ? 'D' : 'Finanzia anche, d'}al web${D.length ? ':' : ','} ${corto(W, 3)}`].filter(Boolean).join('. ')
        || `Finanzia ${a.altre.length === 1 ? 'un\'altra azienda' : 'altre ' + a.altre.length + ' aziende'}`);
      return `<li><button type="button" class="chi ${web ? 'web' : ''}" data-k="${esc(k)}" ${k === st.k ? 'aria-current="true"' : ''}><b>${esc(M.nome(k, s))}</b><small>${dati(k, s)}</small><span class="perche">${esc(perche)}</span></button></li>`;
    }
    const fermi = (ks, s) => ORDINE.map(n => [n, ks.filter(k => M.natura(k).natura === n)]).filter(x => x[1].length).map(([n, v]) =>
      `<p class="fermi">${`<span class="nat nat-${n.replace(' ', '-')}">${NAT[n][v.length > 1 ? 1 : 0]}</span>`} ${v.map(k => { const p = M.paese(k).paese, f = M.forma(k, s), x = [p, f].filter(Boolean).join(', '); return esc(M.nome(k, s) + (x ? ` (${x})` : '')); }).join(', ')}</p>`).join('');
    const noteDi = (ks, s) => ks.map(k => ({ k, l: s.id && N.legame(k, s.id) })).filter(x => x.l).map(({ k, l }) => `<p class="nota"><b>${esc(M.nome(k, s))}.</b> ${esc(l.nota)} ${link(l.fonte, 'Fonte')}</p>`).join('');

    function passo2() {
      const s = st.s, viviDb = M.ordina(s.nelDb.filter(k => M.prosegue(k, s)), s), mortiDb = s.nelDb.filter(k => !M.prosegue(k, s));
      const viviWeb = M.ordina(s.web.filter(k => M.prosegue(k, s)), s), mortiWeb = s.web.filter(k => !M.prosegue(k, s));
      let h = `<section class="passo passo-2" aria-labelledby="i2-p2"><h3 id="i2-p2" tabindex="-1"><span>2</span>Chi finanzia ${esc(s.nome)}</h3>
        <p class="guida">Un finanziatore compra una quota, presta denaro o dà un contributo. Scegline uno.</p>`;
      h += `<div class="blocco"><h4>${s.nelDb.length ? `${s.nelDb.length} nel database` : s.dentro ? 'Nessun finanziatore nel database' : 'Non è ancora nel database'}</h4>`;
      if (viviDb.length) h += `<ul class="lista">${viviDb.map(k => voce(k, s)).join('')}</ul>`;
      if (mortiDb.length) h += `<div class="gruppo-fermi"><p>${viviDb.length ? 'Gli altri risultano' : 'Risultano'} solo in ${esc(s.nome)}:</p>${fermi(mortiDb, s)}${noteDi(mortiDb, s)}</div>`;
      if (s.edf) h += `<h5>Soldi dell'Unione europea, per progetti</h5><ul class="lista">${voce('EDF', s)}</ul>`;
      if (s.esclusi.length) h += `<h5>Altri legami, fuori dal conteggio</h5>${noteDi(s.esclusi, s)}`;
      h += '</div>';
      if (s.web.length || s.proprieta) {
        h += `<div class="blocco blocco-web"><h4>${s.web.length ? `${s.nelDb.length ? (s.web.length === 1 ? 'Un altro' : 'Altri ' + s.web.length) : s.web.length} ${s.web.length === 1 ? 'verificato' : 'verificati'} sul web` : 'Verificato sul web'}</h4><p class="sotto">Non ancora nel database</p>`;
        if (s.proprieta) { const p = s.proprieta; h += `<p class="nota forte"><b>${esc(p.proprietario)}</b> (${esc(p.paese)}) ha la ${esc(p.quota)} dell'azienda (annuncio del ${data(p.data)}). ${link(p.fonte, 'Fonte')}</p>`; }
        const forti = viviWeb.filter(k => { const a = M.altro(k, s); return a.db.length + a.web.length; }), vista = forti.length ? forti : viviWeb.slice(0, 2), resto = viviWeb.filter(k => !vista.includes(k));
        if (vista.length) h += `<ul class="lista">${vista.map(k => voce(k, s, true)).join('')}</ul>`;
        if (resto.length) h += `<details ${resto.includes(st.k) ? 'open' : ''}><summary>${resto.length === 1 ? 'Un altro che finanzia' : `Altri ${resto.length} che finanziano`} aziende fuori dall'episodio</summary><ul class="lista">${resto.map(k => voce(k, s, true)).join('')}</ul></details>`;
        if (mortiWeb.length) h += `<details><summary>${viviWeb.length ? (mortiWeb.length === 1 ? 'Un altro nome' : `Altri ${mortiWeb.length} nomi`) : mortiWeb.length === 1 ? 'Un nome' : `${mortiWeb.length} nomi`}, per ora senza altri legami</summary>${fermi(mortiWeb, s)}</details>`;
        if (s.round.length) h += `<details><summary>Le fonti: ${s.round.length === 1 ? 'una raccolta di denaro' : s.round.length + ' raccolte di denaro'} (round)</summary><p>In un round più finanziatori entrano insieme. La cifra è quella totale: non sappiamo quanto ha messo ciascuno.</p>${s.round.map(r => {
          const gia = r.chi.filter(k => s.nelDb.includes(k));
          return `<p class="round"><b>${data(r.data)}</b>: ${esc(r.importo)}. ${link(r.fonte, 'Fonte')}${r.fonteAltri && r.fonteAltri !== r.fonte ? ' ' + link(r.fonteAltri, 'Seconda fonte') : ''}${gia.length ? `<br><small>Conferma nomi già nel database: ${esc(elenco(gia.map(k => M.nome(k, s))))}</small>` : ''}</p>`;
        }).join('')}</details>`;
        h += '</div>';
      }
      return h + '</section>';
    }

    function passo3() {
      const { s, k } = st;
      if (!k) return `<section class="passo passo-3 attende" aria-labelledby="i2-p3"><h3 id="i2-p3" tabindex="-1"><span>3</span>Cos'altro finanzia</h3><p class="guida">Scegli un finanziatore: qui compaiono le altre aziende a cui dà soldi.</p></section>`;
      const a = M.altro(k, s), n = M.natura(k), p = M.paese(k), l = s.id && k !== 'EDF' && N.legame(k, s.id), max = 6;
      const fonteWeb = x => x.round.find(r => r.chi.includes(k));
      const tasto = (x, web) => `<button type="button" class="startup ${web ? 'web' : ''}" data-s="${esc(x.nome)}"><b>${esc(x.nome)}</b><small>${esc(x.cosa)}, ${esc(x.paese)}${k === 'EDF' ? `. ${euro(x.edf)}` : ''}</small></button>`;
      let h = `<section class="passo passo-3" aria-labelledby="i2-p3"><h3 id="i2-p3" tabindex="-1"><span>3</span>Cos'altro finanzia ${esc(M.nome(k, s))}</h3>
        <p class="carta">${dati(k, s)}${n.nota ? `<br>${esc(n.nota.replace(' (vedi legami)', ''))}${n.fonte ? '. ' + link(n.fonte, 'Fonte') : ''}` : ''}${p.nota && !(n.nota && p.paese === 'più Paesi') ? `<br>${esc(p.nota)}. ${link(p.fonte, 'Fonte')}` : ''}</p>`;
      if (l) h += `<p class="nota">${esc(l.nota)} ${link(l.fonte, 'Fonte')}</p>`;
      if (a.db.length) h += `<div class="blocco"><h4>Altre startup dell'episodio, nel database</h4><ul class="lista">${a.db.map(x => `<li>${tasto(x)}</li>`).join('')}</ul></div>`;
      if (a.web.length) h += `<div class="blocco blocco-web"><h4>Startup dell'episodio, dal web</h4><p class="sotto">Non ancora nel database</p><ul class="lista">${a.web.map(x => { const r = fonteWeb(x); return `<li>${tasto(x, true)}<p class="fonte">Round del ${data(r.data)}. ${link(r.fonteDi(k), 'Fonte')}</p></li>`; }).join('')}</ul></div>`;
      if (a.altre.length) {
        const v = st.tutte || a.altre.length <= max + 2 ? a.altre : a.altre.slice(0, max);
        h += `<div class="blocco"><h4>${a.altre.length === 1 ? 'Un\'altra azienda' : `Altre ${a.altre.length} aziende`} nel database</h4><ul class="altre">${v.map(i => { const q = N.paeseDi(db, i).paese; return `<li><a href="${esc(db.scheda(i))}" target="_blank" rel="noopener">${esc(db.nome(i))}</a>${q ? ` <small>${esc(q)}</small>` : ''}</li>`; }).join('')}</ul>${v.length < a.altre.length ? `<button type="button" class="lieve" data-fai="tutte">Mostra le altre ${a.altre.length - v.length}</button>` : ''}</div>`;
      }
      if (!a.db.length && !a.web.length && !a.altre.length) h += '<p class="guida">Per ora non risultano altri legami.</p>';
      return h + '</section>';
    }

    function scoperta() {
      const { s, k } = st; if (!k) return '';
      const nat = conta(s.nelDb, x => M.natura(x).natura), pae = conta(s.nelDb, x => M.paese(x).paese || 'Paese ignoto');
      const dopo = M.S.find(x => !st.visti.has(x.nome)) || M.S.find(x => x !== s);
      const usa = s.nelDb.filter(x => M.paese(x).paese === 'Stati Uniti').length;
      let h = `<section class="scoperta" aria-labelledby="i2-sc"><h3 id="i2-sc" tabindex="-1">Cosa hai scoperto</h3>`;
      if (s.nelDb.length) {
        h += `<p>Nel database ${esc(s.nome)} ha <b>${s.nelDb.length} finanziatori</b>: ${nat.length === 1 ? (nat[0][0] === 'azienda' ? 'tutte aziende' : 'tutti ' + NAT[nat[0][0]][1]) : elenco(nat.map(([n, c]) => `${c} ${NAT[n][c > 1 ? 1 : 0]}`))}. Da dove vengono: ${pae.map(([p, c]) => `${esc(p)} ${c}`).join(', ')}.`;
        h += s.nome === 'Helsing' && usa ? ` ${esc(HELSING.testo)} ${link(HELSING.fonte, 'Fonte')}</p>` : '</p>';
      } else h += `<p>${s.dentro ? `Nel database ${esc(s.nome)} non ha finanziatori registrati` : `${esc(s.nome)} non è ancora nel database`}. ${s.edf ? `Ha però ${euro(s.edf)} di contributi europei.` : `Dalle fonti sul web risultano ${s.web.length} finanziatori.`}</p>`;
      h += `<p class="cauto">Avere un finanziatore in comune non vuol dire lavorare insieme. Il database dice chi ha messo soldi; non dice quanti né quando.</p>
        <div class="uscite"><button type="button" class="forte" data-fai="quadro">Vedi il quadro completo</button><button type="button" class="lieve" data-s="${esc(dopo.nome)}">Prova con ${esc(dopo.nome)}</button></div></section>`;
      return h;
    }

    function quadro() {
      const R = M.ricorrenti, soloDb = R.filter(r => r.db.length > 1).length, nat = new Map(conta(M.tutti, k => M.natura(k).natura)), tot = M.tutti.length;
      const apri = (s, k, testo, web) => `<button type="button" class="lieve ${web ? 'web' : ''}" data-s="${esc(s.nome)}" data-k="${esc(k)}">${esc(testo)}</button>`;
      const riga = r => `<li><div><b>${esc(M.nome(r.k, (r.db[0] || r.web[0])))}</b><small>${dati(r.k)}</small></div><div class="strade">${r.db.map(s => apri(s, r.k, s.nome)).join('')}${r.web.map(s => apri(s, r.k, s.nome, true)).join('')}</div><small class="conto">${[r.db.length && `${r.db.length} nel database`, r.web.length && `${r.web.length} ${r.web.length > 1 ? 'verificate' : 'verificata'} sul web`].filter(Boolean).join(' e ')}</small></li>`;
      let h = '<div class="quadro"><h3 id="i2-q" tabindex="-1">Chi finanzia, in tre fatti</h3><p class="guida">Premi un nome per vedere il percorso che lo dimostra. <span class="chiave">Bordo pieno: nel database.</span> <span class="chiave web">Bordo tratteggiato: verificato sul web, non ancora nel database.</span></p>';
      if (R.length) h += `<section class="fatto"><h4>Alcuni nomi tornano in più startup</h4><p>${soloDb ? `Nel database ${soloDb === 1 ? 'un finanziatore' : soloDb + ' finanziatori'} su ${tot} ${soloDb === 1 ? 'compare' : 'compaiono'} in più di una startup. ` : ''}Con i round (le raccolte di denaro) verificati sul web diventano ${R.length}.</p><ul class="tornano">${R.slice(0, 4).map(riga).join('')}</ul>${R.length > 4 ? `<details><summary>Gli altri ${R.length - 4}</summary><ul class="tornano">${R.slice(4).map(riga).join('')}</ul></details>` : ''}</section>`;
      const pub = M.tutti.filter(k => M.natura(k).natura === 'pubblico'), E = M.S.filter(s => s.edf).sort((a, b) => b.edf - a.edf);
      if (pub.length) h += `<section class="fatto"><h4>Accanto ai privati ci sono gli Stati</h4><div class="barra" aria-hidden="true">${ORDINE.filter(n => nat.get(n)).map(n => `<i class="nat-${n.replace(' ', '-')}" style="flex:${nat.get(n)}"></i>`).join('')}</div>
        <p>I ${tot} finanziatori nel database sono così divisi: ${elenco(ORDINE.filter(n => nat.get(n)).map(n => `<span class="nat nat-${n.replace(' ', '-')}">${nat.get(n)} ${NAT[n][nat.get(n) > 1 ? 1 : 0]}</span>`))}.</p>
        <details><summary>${pub.length === 1 ? 'Il finanziatore pubblico' : `${[8, 11].includes(pub.length) ? 'Gli' : 'I'} ${pub.length} pubblici`}</summary><ul class="pubblici">${pub.map(k => { const s = M.S.find(x => x.nelDb.includes(k)), n = M.natura(k), f = M.S.filter(x => x.nelDb.includes(k)); return `<li><b>${esc(M.nome(k, s))}</b>, per ${esc(elenco(f.map(x => x.nome + (M.forma(k, x) ? ` (${M.forma(k, x)})` : ''))))}. ${esc((n.nota || '').replace(' (vedi legami)', ''))} ${n.fonte ? link(n.fonte, 'Fonte') : ''}</li>`; }).join('')}</ul></details>
        ${E.length ? `<p>In più, l'Unione europea ha dato contributi a ${E.length} delle ${M.S.filter(s => s.dentro).length} startup presenti nel database: ${euro(E.reduce((t, s) => t + s.edf, 0))} in tutto.</p><div class="strade">${E.map(s => apri(s, 'EDF', `${s.nome}, ${euro(s.edf)}`)).join('')}</div>` : ''}</section>`;
      const us = Object.keys(USA).filter(i => db.byId.has(i) && N.paeseDi(db, i).paese === 'Stati Uniti').map(i => ({ i, ks: M.tutti.filter(k => N.finanziatiDa(db, k).includes(i)) })).filter(x => x.ks.length);
      if (us.length) h += `<section class="fatto"><h4>Alcuni di questi fondi hanno investito anche in aziende militari statunitensi</h4><ul class="tornano">${us.map(({ i, ks }) => { const ss = M.S.filter(s => s.nelDb.some(k => ks.includes(k))); return `<li><div><b>${esc(db.nome(i))}</b><small>${esc(USA[i])}</small></div><div class="strade">${ks.map(k => apri(M.S.find(s => s.nelDb.includes(k)), k, M.nome(k))).join('')}</div><small class="conto">in comune con ${esc(elenco(ss.map(s => s.nome)))}</small></li>`; }).join('')}</ul></section>`;
      return h + '<p class="limite">Il database non ha gli importi: un nome che torna spesso non è per forza quello che paga di più. Avere un finanziatore in comune non vuol dire lavorare insieme.</p></div>';
    }

    function disegna() {
      const q = st.vista === 'quadro';
      el.innerHTML = `<header class="testa"><div class="riga"><h2>Segui i soldi</h2><div class="viste" role="group" aria-label="Cosa guardare"><button type="button" data-fai="giro" aria-pressed="${!q}">Il percorso</button><button type="button" data-fai="quadro" aria-pressed="${q}">Il quadro</button></div></div>
        ${q ? '' : `<p class="lead">Chi paga le nuove aziende europee della difesa? Completa la frase con i dati di Man in the Loop.</p><p class="frase">${frase()}</p>`}</header>
        ${q ? quadro() : `${st.scegli ? '' : scoperta()}<div class="passi ${st.scegli ? 'ora-1' : st.k ? 'ora-3' : 'ora-2'}">${passo1()}${st.scegli ? '' : passo2() + passo3()}</div>`}`;
    }
    // Dopo un clic il fuoco va sul titolo della parte nuova. La pagina scorre solo se la frase o quella parte non si vedono.
    function vai(id) {
      disegna();
      const t = el.querySelector(id), su = el.querySelector(st.vista === 'quadro' ? '.testa' : '.frase');
      if (t) t.focus({ preventScroll: true });
      const sotto = t && (t.closest('.scoperta') || t).getBoundingClientRect().bottom;
      if (su.getBoundingClientRect().top < parseFloat(getComputedStyle(su).scrollMarginTop) || sotto > innerHeight) su.scrollIntoView({ block: 'start' });
    }
    function clic(e) {
      const b = e.target.closest('button'); if (!b || !el.contains(b)) return;
      const { s, k, fai } = b.dataset;
      if (s) { st.s = M.per(s); st.visti.add(s); st.k = k || null; st.vista = 'giro'; st.scegli = st.tutte = false; return vai(k ? '#i2-sc' : '#i2-p2'); }
      if (k) { st.k = k; st.tutte = false; return vai('#i2-sc'); }
      if (fai === 'tutte') { const n = el.querySelectorAll('.altre li').length; st.tutte = true; disegna(); const a = el.querySelectorAll('.altre a')[n]; if (a) a.focus({ preventScroll: true }); return; }
      if (fai === 'cambia-s') { st.scegli = true; st.k = null; return vai('#i2-p1'); }
      if (fai === 'cambia-k' || fai === 'vai-2') { st.k = null; return vai('#i2-p2'); }
      if (fai === 'quadro') { st.vista = 'quadro'; return vai('#i2-q'); }
      if (fai === 'giro') { st.vista = 'giro'; return vai(st.scegli ? '#i2-p1' : st.k ? '#i2-sc' : '#i2-p2'); }
    }
    el.addEventListener('click', clic); disegna();
    return () => el.removeEventListener('click', clic);
  }
  MITL.idea({ n: 2, titolo: 'Segui i soldi', verbo: 'Esplori', monta });
})();
