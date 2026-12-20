/* Idea 5: quattro pezzi di un sistema immaginario, e chi finanzia le aziende che li fanno. Numeri calcolati da db e note.js. */
(function () {
  const N = window.MITL_NOTE, V = window.MITL_VERIFICATI, esc = MITL.esc;
  const PEZZI = [
    { k: 'mezzo', nome: 'Il mezzo', cosa: 'Si muove senza nessuno a bordo, in aria o a terra.', az: ['IN-1239', 'IN-1241', 'IN-1230', 'IN-0876'] },
    { k: 'occhi', nome: 'Gli occhi', cosa: 'Raccolgono immagini e segnali.', az: ['IN-1235', 'IN-1289'] },
    { k: 'cervello', nome: 'Il cervello', cosa: 'Mette insieme i dati e propone cosa fare.', az: ['IN-0723', 'IN-1232'] },
    { k: 'simulazione', nome: 'La simulazione', cosa: 'Serve ad addestrare i soldati o a progettare i mezzi.', az: ['IN-1455', 'IN-1461'] }
  ];
  const FA = {
    'IN-1239': 'Fa droni con software di intelligenza artificiale.',
    'IN-1241': 'Fa droni di grandi dimensioni per la sorveglianza.',
    'IN-1230': 'Fa veicoli terrestri senza pilota.',
    'IN-0876': 'Fa veicoli cingolati senza pilota.',
    'IN-1235': 'Gestisce satelliti radar, che vedono anche di notte e con le nuvole.',
    'IN-1289': 'Fa radar e sensori.',
    'IN-0723': 'Fa droni e software che riunisce i dati del campo di battaglia.',
    'IN-1232': 'Fa software che aiuta i comandi militari a pianificare le missioni.',
    'IN-1455': 'Costruisce ambienti virtuali per addestrare i soldati.',
    'IN-1461': 'Fa software che prova materiali e componenti al computer.'
  };
  const ACCORDI = [
    { tra: ['IN-0723', 'IN-1230'], data: '2025-09-09', testo: 'Helsing e ARX Robotics hanno annunciato una collaborazione.', fonte: 'https://helsing.ai/newsroom/helsing-and-arx-robotics-announce-strategic-partnership' },
    { tra: ['IN-0723', 'IN-1289'], data: '2026-02-12', testo: 'Helsing e Hensoldt hanno firmato un accordo per un aereo senza pilota.', fonte: 'https://helsing.ai/newsroom/hensoldt-and-helsing-join-forces-for-autonomous-combat-aircraft-ca-1-europa' },
    { tra: ['IN-1239', 'IN-1289'], data: '2025-05-06', testo: 'Quantum Systems e Hensoldt collaborano, e Hensoldt ha anche investito in Quantum Systems: qui un pezzo finanzia l’altro. L’accordo è citato nell’episodio.', fonte: 'https://www.hensoldt.net/news/hensoldt-and-quantum-systems-forge-strategic-partnership-to-drive-innovation-in-software-defined-defence' },
    { tra: ['IN-1230', 'IN-1289'], data: '2025-05-27', testo: 'ARX Robotics e Hensoldt hanno mostrato insieme, a una fiera, sensori montati su robot.', fonte: 'https://www.linkedin.com/posts/arx-robotics_arx-robotics-at-afcea-bonn-2025-twice-the-activity-7333054391223996416-fXlm' },
    { tra: ['IN-0876', 'IN-1289'], data: '2022-05-25', testo: 'Milrem Robotics ha presentato una versione del suo robot con una telecamera di Hensoldt.', fonte: 'https://milremrobotics.com/milrem-robotics-launches-an-autonomous-isr-ugv-the-themis-observe/' }
  ];
  const SOCI_HENSOLDT = { testo: 'Hensoldt è quotata in Borsa. A fine 2025 lo Stato tedesco aveva il 25,1% e l’italiana Leonardo il 22,8%.', fonte: 'https://investors.hensoldt.net/media/document/e97977da-9a36-49e9-9359-4c1d50332679/assets/Hensoldt_AG_Annual_Report_EN_2025.pdf' };
  const HELSING_UE = { testo: 'Helsing dichiara di essere in prevalenza di proprietà europea: contare i nomi non dice chi possiede di più.', fonte: 'https://helsing.ai/newsroom/helsing-raises-1-8bn-in-series-e' };
  const USA = 'Stati Uniti', PIU = 'più Paesi';
  const EUROPA = new Set(['Regno Unito', 'Germania', 'Francia', 'Italia', 'Spagna', 'Portogallo', 'Finlandia', 'Svezia', 'Danimarca', 'Norvegia', 'Estonia', 'Lettonia', 'Lituania', 'Polonia', 'Austria', 'Belgio', 'Paesi Bassi', 'Lussemburgo', 'Irlanda', 'Svizzera', 'Grecia', 'Romania', 'Bulgaria', 'Cechia', 'Slovacchia', 'Slovenia', 'Croazia', 'Ungheria', 'Cipro']);
  const NATURE = [['pubblico', 'Pubblici', 'Stati, banche e fondi pubblici'], ['privato', 'Fondi e banche private', 'raccolgono soldi e li investono'], ['azienda', 'Grandi aziende', 'investono in altre aziende'], ['non classificato', 'Non classificati', '']];
  const ETICHETTA = { pubblico: 'pubblico', privato: 'privato', azienda: 'azienda', 'non classificato': 'non classificato' };
  const FORMA = { prestito: 'prestito', contributo: 'contributo', incerta: 'legame incerto' };
  const MESI = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre'];
  const mese = d => MESI[+d.slice(5, 7) - 1] + ' ' + d.slice(0, 4);
  const zona = p => p === USA ? 'usa' : EUROPA.has(p) ? 'europa' : 'altro';
  const link = (u, t) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t || 'fonte')}</a>`;
  const q = (n, uno, tanti) => n + ' ' + (n === 1 ? uno : tanti);
  const elenco = a => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' e ' + a[a.length - 1];
  const conta = (ids, f) => { const m = new Map(); ids.forEach(i => { const k = f(i); m.set(k, (m.get(k) || 0) + 1); }); return [...m].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])); };

  /* Calcolo puro: lo usano la pagina e le prove. */
  function calcola(db, scelta) {
    const paese = i => N.paeseDi(db, i).paese || 'Paese ignoto', dietro = new Map();
    scelta.forEach(a => N.finanziatoriDi(db, a).forEach(i => { if (!dietro.has(i)) dietro.set(i, []); dietro.get(i).push(a); }));
    const ids = [...dietro.keys()], paesi = conta(ids, paese);
    return {
      ids, paesi, paese,
      nPaesi: paesi.filter(([p]) => p !== PIU && p !== 'Paese ignoto').length,
      usa: (paesi.find(([p]) => p === USA) || [0, 0])[1],
      nature: conta(ids, i => N.naturaDi(i).natura),
      tornano: [...dietro].filter(([, a]) => a.length > 1),
      accordi: ACCORDI.filter(x => x.tra.every(a => scelta.includes(a)))
    };
  }
  const tutte = () => PEZZI.reduce((l, p) => l.flatMap(c => p.az.map(a => [...c, a])), [[]]);
  window.MITL_IDEA5 = { calcola, tutte };

  function monta(el, db) {
    const scelta = [null, null, null, null]; let passo = 0, aperta = false;
    const nome = a => db.nome(a), paeseAz = a => N.paeseDi(db, a).paese || 'Paese ignoto';
    const esiti = tutte().map(c => ({ c, n: calcola(db, c).usa })), minimo = Math.min(...esiti.map(x => x.n));
    const migliori = esiti.filter(x => x.n === minimo).map(x => x.c);

    el.innerHTML = `<header class="testa"><h2>Chi c’è dietro ogni pezzo</h2>
      <p class="guida">Scegli quattro aziende che lavorano per gli eserciti. Poi scopri <strong>chi le finanzia</strong> e da quali Paesi.</p>
      <p class="avviso"><b>Combinazione immaginaria.</b> Il sistema che componi non esiste: il database non dice chi fornisce cosa a chi.</p></header>
      <div class="corpo"></div>`;
    const corpo = el.querySelector('.corpo');
    const fuoco = s => { const x = el.querySelector(s); if (x) x.focus(); };

    function disegnaScelta() {
      el.classList.remove('finito');
      const p = PEZZI[passo];
      corpo.innerHTML = `<ol class="riquadri" aria-label="I quattro pezzi">${PEZZI.map((x, i) => `<li class="${i === passo ? 'ora' : ''} ${scelta[i] ? 'pieno' : ''}">${scelta[i]
        ? `<button type="button" data-passo="${i}"><small>${x.nome}</small><b>${esc(nome(scelta[i]))}</b><span class="nv">, cambia</span></button>`
        : `<div><small>${x.nome}</small><b>${i === passo ? 'scegli ora' : '…'}</b></div>`}</li>`).join('')}</ol>
        <h3 tabindex="-1" class="domanda"><small>Pezzo ${passo + 1} di ${PEZZI.length}</small>${p.nome}: chi lo fa?</h3><p class="cosa">${p.cosa}</p>
        <div class="carte">${p.az.map(a => `<button type="button" class="carta" data-az="${a}" aria-pressed="${scelta[passo] === a}"><b>${esc(nome(a))}</b><small>${esc(paeseAz(a))}</small><span>${FA[a]}</span></button>`).join('')}</div>
        ${passo === 0 && !scelta[0] ? '<p class="contesto">Alcuni prodotti di queste aziende sono usati nella guerra in Ucraina. Sono tutte citate nell’episodio di CRASH.</p>' : ''}`;
    }

    function disegnaRisultato() {
      el.classList.add('finito');
      corpo.innerHTML = `<section class="pannello comandi" aria-label="Cambia un pezzo"><h3>Cambia un pezzo e guarda cosa succede</h3>
        <div class="griglia-comandi">${PEZZI.map((p, i) => `<div role="group" aria-label="${p.nome}"><small>${p.nome}</small>${p.az.map(a => `<button type="button" data-pezzo="${i}" data-az="${a}">${esc(nome(a))}</button>`).join('')}</div>`).join('')}</div></section>
        <p class="differenza" role="status"></p><div class="esito"></div><div class="dettagli"></div>`;
      aggiorna(null);
    }

    function aggiorna(prima) {
      const r = calcola(db, scelta), max = Math.max(...r.paesi.map(x => x[1]), 1);
      corpo.querySelectorAll('.comandi button').forEach(b => b.setAttribute('aria-pressed', scelta[+b.dataset.pezzo] === b.dataset.az));
      const extra = r.paesi.find(([p]) => p === PIU);
      corpo.querySelector('.esito').innerHTML = `<h3 class="titolone" tabindex="-1">Dietro questi quattro pezzi risultano <em>${q(r.ids.length, 'finanziatore', 'finanziatori')}</em> di <em>${q(r.nPaesi, 'Paese', 'Paesi')}</em></h3>
        <p class="spiega">Un finanziatore compra una parte dell’azienda, le presta soldi o le dà un contributo.</p>
        <div class="due"><section class="pannello"><h4>Da dove vengono</h4><ul class="barre">${r.paesi.map(([p, n]) => `<li class="${p === PIU ? 'piu' : zona(p)}"><span>${p === PIU ? 'Di più Paesi insieme' : esc(p)}</span><i><u style="width:${n / max * 100}%"></u></i><b>${n}</b></li>`).join('')}</ul>
        <p class="legenda"><span class="usa">Stati Uniti</span><span class="europa">Europa</span><span class="altro">Altri</span>${extra ? '<span class="piu">Più Paesi</span>' : ''}</p></section>
        <section class="pannello"><h4>Che soldi sono</h4><ul class="nature">${NATURE.map(([k, t, d]) => { const n = (r.nature.find(x => x[0] === k) || [0, 0])[1]; return n || k !== 'non classificato' ? `<li class="n-${k.split(' ')[0]}"><b>${n}</b><span><strong>${t}</strong>${d ? `<small>${d}</small>` : ''}</span></li>` : ''; }).join('')}</ul></section></div>
        <p class="limite"><b>Ogni nome vale uno.</b> Il database non dice quanto ha messo ciascuno, né quando.</p>`;
      if (prima) {
        const d = corpo.querySelector('.differenza'), rp = calcola(db, prima), via = rp.ids.filter(i => !r.ids.includes(i)), dentro = r.ids.filter(i => !rp.ids.includes(i));
        const det = l => l.length ? ` (${conta(l, r.paese).map(([p, n]) => esc(p) + ' ' + n).join(', ')})` : '';
        const k = scelta.findIndex((a, i) => a !== prima[i]);
        const resta = N.finanziatoriDi(db, prima[k]).filter(i => r.ids.includes(i) && !N.finanziatoriDi(db, scelta[k]).includes(i));
        d.innerHTML = `<b>${esc(nome(prima[k]))} → ${esc(nome(scelta[k]))}.</b> ${via.length ? `${via.length === 1 ? 'Esce' : 'Escono'} ${q(via.length, 'nome', 'nomi')}${det(via)}.` : 'Non esce nessun nome.'} ${dentro.length ? `${dentro.length === 1 ? 'Entra' : 'Entrano'} ${q(dentro.length, 'nome', 'nomi')}${det(dentro)}.` : 'Non entra nessun nome.'}${resta.length ? ` ${elenco(resta.map(i => esc(nome(i))))} ${resta.length === 1 ? 'resta: è' : 'restano: sono'} anche dietro un altro pezzo.` : ''}`;
        d.classList.add('piena');
      }
      corpo.querySelector('.dettagli').innerHTML = sfida(r) + `<section><h3>I nomi, pezzo per pezzo</h3><p class="chiave"><span class="dalDb">Dal database</span><span class="dalWeb">Verificato sul web, non ancora nel database</span></p><div class="schede">${PEZZI.map((p, i) => scheda(p, scelta[i], r)).join('')}</div></section>` + ritorni(r) + accordi(r) + '<p class="fine"><button type="button" data-ricomincia>Ricomincia da capo</button></p>';
    }

    function sfida(r) {
      const senza = PEZZI.flatMap(p => p.az).filter(a => !N.finanziatoriDi(db, a).some(i => r.paese(i) === USA));
      const sim = PEZZI[3].az, arrivato = r.usa === minimo, mostra = arrivato || aperta;
      const qs = N.tuttiRound().find(x => x.id === 'IN-1239' && x.data === '2026-07-02');
      const varia = i => [...new Set(migliori.map(c => c[i]))].map(a => esc(nome(a)));
      return `<section class="pannello sfida"><h3>Qual è la combinazione con meno finanziatori statunitensi?</h3>
        <p>La tua ne ha <b class="conto">${r.usa}</b>.${arrivato ? ' È il numero più basso possibile con queste dieci aziende.' : ' Prova a scendere.'}</p>
        ${mostra ? `<div class="risposta">${arrivato ? '' : `<p>Il minimo è ${minimo}. Si ottiene scegliendo:</p>`}<ul>${PEZZI.map((p, i) => `<li><small>${p.nome}</small> ${varia(i).join(' oppure ')}</li>`).join('')}</ul>
          <p>${senza.length} aziende su ${PEZZI.flatMap(p => p.az).length} non hanno finanziatori statunitensi nel database: ${elenco(senza.map(a => esc(nome(a))))}. Qui a zero non si arriva${sim.every(a => !senza.includes(a)) ? `, perché per la simulazione si può scegliere solo tra ${elenco(sim.map(a => esc(nome(a))))}, e tutte e due ne hanno` : ''}.</p>
          ${qs && senza.includes('IN-1239') ? `<p class="web"><b>Zero nel database non vuol dire zero.</b> A ${mese(qs.data)} hanno messo soldi in Quantum Systems anche gli statunitensi Blackstone e Advent. Il database non li ha ancora. ${link(qs.fonte)}</p>` : ''}</div>`
          : ''}<p class="azioni"><button type="button" data-comandi>Cambia i pezzi</button>${mostra ? '' : '<button type="button" data-risposta>Mostra la risposta</button>'}</p></section>`;
    }

    function riga(i, a) {
      const l = N.legame(i, a), p = N.paeseDi(db, i), n = N.naturaDi(i), seg = [];
      if (l && FORMA[l.forma]) seg.push(FORMA[l.forma] + (l.anche ? ' e ' + l.anche : ''));
      if (l && l.stessoGruppo) seg.push('stesso gruppo di ' + nome(l.stessoGruppo));
      if (l && i === 'IN-0375') seg.push('uscita non confermata');
      if (p.stato === 'diverso') seg.push('Paese rivisto');
      const note = [];
      if (n.nota) note.push(esc(n.nota) + '. ' + (n.fonte ? link(n.fonte) : ''));
      if (l) note.push(esc(l.nota) + ' ' + link(l.fonte));
      if (p.stato === 'diverso') note.push(`Nel database il Paese è ${esc(N.paesiIt[p.valoreDb] || N.paesiIt[db.paese(i)] || db.paese(i))}. ${esc(p.nota)}. ${link(p.fonte)}`);
      if (p.stato === 'manca') note.push(`Il Paese manca nel database: ${esc(p.paese)} è verificato sul web. ${link(p.fonte)}`);
      note.push(link(db.scheda(i), 'Scheda su Man in the Loop'));
      return `<li><details><summary><span class="chi">${esc(N.nomeDi(db, i, a))}</span><span class="dati"><span class="p ${p.paese === PIU ? 'piu' : zona(p.paese)}">${esc(p.paese || 'Paese ignoto')}${p.stato === 'manca' || p.stato === 'diverso' ? '<sup title="verificato sul web">web</sup>' : ''}</span><span class="n n-${n.natura.split(' ')[0]}">${ETICHETTA[n.natura]}</span>${seg.map(s => `<span class="segno">${esc(s)}</span>`).join('')}</span></summary>${note.map(x => `<p>${x}</p>`).join('')}</details></li>`;
    }

    function scheda(p, a, r) {
      const fin = N.finanziatoriDi(db, a), esclusi = N.esclusiDi(db, a), usa = fin.filter(i => r.paese(i) === USA).length, web = [];
      const ordine = { pubblico: 0, privato: 1, azienda: 2 };
      fin.sort((x, y) => (ordine[N.naturaDi(x).natura] ?? 3) - (ordine[N.naturaDi(y).natura] ?? 3) || nome(x).localeCompare(nome(y)));
      (V.proprieta || []).filter(x => x.id === a).forEach(x => web.push(`La ${esc(x.quota)} di ${esc(x.azienda)} è di ${esc(x.proprietario)} (${esc(x.paese)}) dal ${x.data.slice(0, 4)}. ${link(x.fonte)}`));
      if (a === 'IN-1289') web.push(SOCI_HENSOLDT.testo + ' ' + link(SOCI_HENSOLDT.fonte));
      if (a === 'IN-0723') web.push(HELSING_UE.testo + ' ' + link(HELSING_UE.fonte));
      const giri = N.tuttiRound().filter(x => x.id === a), nuovi = new Set();
      giri.forEach(x => [...x.capofila, ...x.altri].forEach(n => { if (!fin.includes(N.nomi[n])) nuovi.add(n); }));
      const vis = fin.length > 6 ? 5 : fin.length, euro = db.edfEuro(a), nEdf = db.edfDi(a).length;
      return `<article class="scheda"><header><small>${p.nome}</small><h4>${esc(nome(a))}</h4><p>${fin.length ? `<b>${fin.length}</b> nel database${usa ? `, di cui <b>${usa}</b> ${usa === 1 ? 'statunitense' : 'statunitensi'}` : ', nessuno statunitense'}${nuovi.size ? `; altri <b>${nuovi.size}</b> sul web` : ''}` : 'Nessun finanziatore nel database. Può voler dire solo che il dato manca.'}</p></header>
        ${web.map(x => `<p class="web">${x}</p>`).join('')}
        ${fin.length ? `<ul class="nomi">${fin.slice(0, vis).map(i => riga(i, a)).join('')}</ul>${vis < fin.length ? `<details class="altri"><summary>Altri ${fin.length - vis} nomi dal database</summary><ul class="nomi">${fin.slice(vis).map(i => riga(i, a)).join('')}</ul></details>` : ''}` : ''}
        ${esclusi.map(i => `<p class="cliente"><b>Non contato: ${esc(nome(i))}.</b> ${esc(N.legame(i, a).nota)} ${link(N.legame(i, a).fonte)}</p>`).join('')}
        ${nEdf ? `<p class="edf"><b>Fondo europeo per la difesa:</b> ${q(nEdf, 'progetto', 'progetti')}, ${(euro / 1e6).toLocaleString('it-IT', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} milioni di euro dall’Unione europea, secondo il database.</p>` : ''}
        ${nuovi.size ? `<details class="web"><summary>${nuovi.size === 1 ? 'Il nome' : `I ${nuovi.size} nomi`} in più sul web</summary>${giri.map(x => { const l = [...x.capofila, ...x.altri].filter(n => nuovi.has(n)); return l.length ? `<p><b>${mese(x.data)[0].toUpperCase() + mese(x.data).slice(1)}:</b> ${l.map(esc).join(', ')}. ${link(x.fonte)}</p>` : ''; }).join('')}<p class="piccolo">Fuori dal conteggio: non abbiamo verificato il Paese di tutti.</p></details>` : ''}</article>`;
    }

    const ritorni = r => r.tornano.length ? `<section class="pannello"><h3>${r.tornano.length === 1 ? 'Un nome torna' : 'Alcuni nomi tornano'} in più pezzi</h3>${r.tornano.map(([i, az]) => `<p><b>${esc(nome(i))}</b> (${esc(r.paese(i))}) finanzia ${elenco(az.map(a => esc(nome(a))))}.</p>`).join('')}<p class="piccolo">Nei totali conta una volta sola.</p></section>` : '';
    const accordi = r => `<section class="pannello"><h3>Queste aziende collaborano davvero?</h3>${r.accordi.length ? r.accordi.map(x => `<p class="web"><b>${mese(x.data)[0].toUpperCase() + mese(x.data).slice(1)}.</b> ${x.testo} ${link(x.fonte)}</p>`).join('') + '<p class="piccolo">Per le altre coppie non abbiamo trovato collaborazioni annunciate. Ricerca sul web del dicembre 2026, di certo non completa.</p>' : '<p>Tra le quattro che hai scelto non abbiamo trovato collaborazioni annunciate. Possono esisterne: la ricerca sul web, del dicembre 2026, non è completa.</p>'}</section>`;

    function clic(e) {
      const b = e.target.closest('button'); if (!b || !el.contains(b)) return; const d = b.dataset;
      const lato = document.getElementById('lato'); /* sul telefono la cornice sta in alto e la sua altezza cambia */
      el.style.setProperty('--alto', (innerWidth <= 800 && lato ? lato.offsetHeight : 0) + 'px');
      if (d.ricomincia !== undefined) { scelta.fill(null); passo = 0; aperta = false; disegnaScelta(); fuoco('.domanda'); }
      else if (d.comandi !== undefined) { const c = el.querySelector('.comandi'); c.querySelector('[aria-pressed=true]').focus({ preventScroll: true }); c.scrollIntoView({ block: 'start' }); }
      else if (d.risposta !== undefined) { aperta = true; const x = el.querySelector('.sfida'); x.outerHTML = sfida(calcola(db, scelta)); const t = el.querySelector('.risposta'); t.tabIndex = -1; t.focus(); }
      else if (d.pezzo !== undefined) { if (scelta[+d.pezzo] === d.az) return; const prima = [...scelta]; scelta[+d.pezzo] = d.az; aggiorna(prima); }
      else if (d.passo !== undefined) { passo = +d.passo; disegnaScelta(); fuoco('.domanda'); }
      else if (d.az) {
        scelta[passo] = d.az; const v = scelta.indexOf(null);
        if (v < 0) { disegnaRisultato(); fuoco('.titolone'); if (innerWidth <= 800) el.querySelector('.titolone').scrollIntoView({ block: 'start' }); } else { passo = v; disegnaScelta(); fuoco('.domanda'); }
      }
    }
    el.addEventListener('click', clic); disegnaScelta();
    return () => el.removeEventListener('click', clic);
  }
  MITL.idea({ n: 5, titolo: 'Chi c’è dietro ogni pezzo', verbo: 'Componi', monta });
})();
