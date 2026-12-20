/* Idea 3, «Indovina chi paga»: quiz di dieci domande che riempie il quadro «Chi paga, e come». */
(function () {
  const esc = MITL.esc, N = window.MITL_NOTE;
  const HELSING = 'IN-0723', QUANTUM = 'IN-1239', MILREM = 'IN-0876', LEONARDO = 'IN-0841',
    GC = 'IV-0228', NIF = 'IV-0405', BEI = 'IV-0195', PRIMA = 'IV-0642', AIRBUS = 'IN-0461';
  const U = {
    helsing: 'https://helsing.ai/newsroom/helsing-raises-1-8bn-in-series-e',
    cnbc: 'https://www.cnbc.com/2025/06/17/spotifys-daniel-ek-leads-investment-in-defense-startup-helsing.html',
    borsa: 'https://www.borsaitaliana.it/borsa/glossario/venture-capital.html',
    gcH: 'https://www.generalcatalyst.com/stories/our-investment-in-helsing', gcI: 'https://www.generalcatalyst.com/stories/our-investment-in-iceye',
    gcP: 'https://www.physicsx.ai/resources/physicsx-raises-135m-series-b-to-usher-in-a-new-era-of-ai-native-engineering-and-manufacturing',
    nato: 'https://www.nato.int/en/news-and-events/articles/news/2026/11/04/allies-discuss-the-importance-of-the-nato-innovation-fund',
    nif: 'https://www.nif.fund/about/',
    bei: 'https://www.eib.org/en/press/all/2026-057-quantum-systems-secures-new-european-financing-package-to-scale-the-future-of-unmanned-technologies',
    beiSoci: 'https://www.eib.org/en/about/governance-and-structure/shareholders/index',
    edf: 'https://defence-industry-space.ec.europa.eu/eu-defence-industry/european-defence-fund-edf-official-webpage-european-commission_en',
    quantum: 'https://quantum-systems.com/us/news/quantum-systems-raises-1-2bn-series-d-to-accelerate-growth-and-scale-software-defined-autonomous-systems-across-air-land-and-sea/',
    milrem: 'https://milremrobotics.com/edge-acquires-majority-stake-in-milrem-robotics-europes-leading-developer-of-robotics-and-autonomous-systems/',
    defnews: 'https://www.defensenews.com/global/europe/2026/09/29/estonia-blames-russia-in-arson-attack-on-military-robotics-firm-milrem/',
    iceye: 'https://www.iceye.com/newsroom/press-releases/iceye-leads-a-new-era-of-sovereign-intelligence-from-space-with-1b-funding-round'
  };
  const milioni = n => (n / 1e6).toLocaleString('it-IT', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const lista = a => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' e ' + a[a.length - 1];
  const web = (t, u, stato) => ({ t, u, tipo: stato || 'web' });
  const dal = (db, t, id) => ({ t, u: db.scheda(id), tipo: 'db' });
  const collegato = (db, da, a) => db.investitoriDi(a).includes(da) || db.azionistiDi(a).some(r => r.source === da);
  const sedi = db => N.finanziatoriDi(db, HELSING).map(id => ({ id, ...N.paeseDi(db, id) }));

  /* ---- Il quadro: una tessera per ogni tipo di finanziatore, rivelata dalla domanda indicata ---- */
  const TESSERE = [
    { k: 'ek', chi: 'Un imprenditore', natura: ['privato'], come: 'quota', es: 'Daniel Ek (Spotify) in Helsing' },
    { k: 'vc', chi: 'Fondi di investimento', natura: ['privato'], come: 'quota', es: 'General Catalyst in Helsing, ICEYE e PhysicsX' },
    { k: 'nif', chi: 'Governi alleati, con un fondo comune', natura: ['pubblico'], come: 'quota', es: 'NATO Innovation Fund in Tekever' },
    { k: 'banche', chi: 'Banche, pubbliche e private', natura: ['pubblico', 'privato'], come: 'prestito', es: 'Banca europea per gli investimenti e altre tre a Quantum Systems' },
    { k: 'ue', chi: 'L’Unione europea', natura: ['pubblico'], come: 'contributo', es: 'Fondo europeo per la difesa a Leonardo' },
    { k: 'industria', chi: 'Grandi aziende', natura: ['azienda'], come: 'quota', es: 'Airbus in Quantum Systems' },
    { k: 'stato', chi: 'Uno Stato fuori dall’Europa', natura: ['pubblico'], come: 'quota', comeNota: 'di maggioranza', es: 'Emirati Arabi Uniti, con il gruppo EDGE, in Milrem Robotics' }
  ];

  /* ---- Domande. giusta = indice in opzioni; l'ordine a video si decide a ogni partita. ---- */
  const DOMANDE = [
    { k: 1, tessera: 'ek', tema: 'Un nome che conosci',
      d: 'Helsing, in Germania, fa droni e software militari. Uno dei suoi due copresidenti ha fondato un’app famosa. Quale?',
      o: ['Spotify', 'Telegram', 'Revolut'],
      r: db => ({ num: '600 milioni di euro', di: 'la raccolta del 2025 guidata dalla sua società',
        testo: 'È Daniel Ek. Ha investito in Helsing con la sua società, Prima Materia.',
        fonti: [web('CNBC, 17/06/2025', U.cnbc), web('Helsing, 13/07/2026', U.helsing), ...(collegato(db, PRIMA, HELSING) ? [dal(db, 'scheda di Helsing', HELSING)] : [])] }) },
    { k: 2, tema: 'La parola da sapere',
      d: 'Un fondo di «venture capital» dà soldi a un’azienda appena nata. Che cosa ottiene in cambio?',
      o: ['Una quota dell’azienda', 'I soldi indietro, con gli interessi', 'Niente: è un contributo'],
      r: () => ({ testo: 'Compra un pezzo di aziende giovani e rischiose, e spera di rivenderlo a un prezzo più alto. Le altre due risposte sono il prestito e il contributo: li incontri tra poco.',
        fonti: [web('Borsa Italiana, glossario', U.borsa)] }) },
    { k: 3, tema: 'Da dove arrivano', live: true,
      vale: db => { const n = sedi(db).filter(s => s.paese), us = n.filter(s => s.paese === 'Stati Uniti').length; return n.length >= 3 && us * 2 > n.length; },
      d: 'Helsing è tedesca. Da quale Paese viene la maggior parte dei suoi finanziatori nel database?',
      o: ['Stati Uniti', 'Germania', 'Francia'],
      r: db => {
        const s = sedi(db), us = s.filter(x => x.paese === 'Stati Uniti'), altri = s.filter(x => x.paese && x.paese !== 'Stati Uniti'), ignoti = s.length - us.length - altri.length;
        const resto = altri.map(x => `${N.nomeDi(db, x.id, HELSING)} (${x.paese}${x.stato === 'database' ? '' : ', sede verificata sul web'})`);
        return { num: `${us.length} su ${s.length}`, di: 'finanziatori con sede negli Stati Uniti',
          punti: s.map(x => ({ si: x.paese === 'Stati Uniti', t: `${N.nomeDi(db, x.id, HELSING)}, ${x.paese || 'Paese non noto'}` })).sort((a, b) => b.si - a.si),
          testo: (resto.length ? `${resto.length === 1 ? 'L’altro è' : 'Gli altri sono'} ${lista(resto)}. ` : '') + (ignoti ? `Di ${ignoti} non conosciamo il Paese. ` : '') + 'Contare i nomi non dice chi possiede di più: Helsing si dichiara in prevalenza di proprietà europea.',
          fonti: [dal(db, 'scheda di Helsing', HELSING), web('Helsing, 13/07/2026', U.helsing),
            ...altri.filter(x => x.fonte).map(x => web(`sede di ${N.nomeDi(db, x.id, HELSING)}`, x.fonte))] };
      } },
    { k: 4, tessera: 'vc', tema: 'Lo stesso nome',
      d: 'Helsing (Germania), ICEYE (Finlandia) e PhysicsX (Regno Unito) hanno una cosa in comune. Quale?',
      o: ['Un finanziatore', 'Il fondatore', 'La città'],
      r: db => { const us = N.finanziatiDa(db, GC).some(i => db.nome(i).startsWith('Anduril'));
        return { num: '1 fondo, 3 startup', di: 'General Catalyst, statunitense',
          testo: 'Ha investito in tutte e tre.' + (us ? ' Nel database risulta anche in Anduril, azienda militare statunitense.' : ''),
          fonti: [...(N.finanziatiDa(db, GC).length ? [dal(db, 'scheda di General Catalyst', GC)] : []), web('su Helsing', U.gcH), web('su ICEYE', U.gcI), web('PhysicsX', U.gcP)] }; } },
    { k: 5, tessera: 'nif', tema: 'Il fondo della NATO',
      d: 'Il NATO Innovation Fund investe in startup. Chi ci ha messo i soldi?',
      o: ['I governi di oltre venti Paesi alleati', 'Le grandi aziende di armi', 'Le banche private'],
      r: db => {
        const ids = N.finanziatiDa(db, NIF), nomi = ids.map(db.nome);
        const inPiu = [...new Map(N.tuttiRound().filter(r => [...r.capofila, ...r.altri].includes('NATO Innovation Fund') && !ids.includes(r.id)).map(r => [r.azienda, r])).values()];
        const a = ids.length ? `Nel database è in ${ids.length} startup (${lista(nomi)})` : '', b = inPiu.length ? `${ids.length ? 'altre ' : ''}${inPiu.length} ${ids.length ? 'sono verificate' : 'startup sono verificate'} sul web (${lista(inPiu.map(r => r.azienda))})` : '';
        const elenco = [a, b].filter(Boolean).join('; ');
        return { num: 'Più di 1 miliardo di euro', di: 'denaro pubblico',
          testo: 'Il fondo compra quote di startup, come farebbe un privato. ' + (elenco ? elenco[0].toUpperCase() + elenco.slice(1) + '.' : ''),
          fonti: [web('NATO, 04/11/2026', U.nato), web('NATO Innovation Fund', U.nif), ...(ids.length ? [dal(db, 'scheda del fondo', NIF)] : []), ...inPiu.map(r => web(r.azienda, r.fonte, 'nuovo'))] };
      } },
    { k: 6, tessera: 'banche', tema: 'Le banche',
      d: 'Nel 2026 la Banca europea per gli investimenti, che è degli Stati dell’Unione, ha dato 70 milioni di euro a Quantum Systems, che fa droni. In che forma?',
      o: ['Un prestito', 'L’acquisto di una quota', 'Un contributo da non restituire'],
      r: db => ({ num: '150 milioni di euro', di: 'il prestito totale, di quattro banche',
        testo: 'Con lei c’erano una banca pubblica tedesca (KfW) e due private (Commerzbank e Deutsche Bank). Quantum Systems deve restituire i soldi, ma un prestito non dà pezzi dell’azienda. La KfW ha comprato anche quote, a parte.',
        fonti: [web('Banca europea per gli investimenti, 12/02/2026', U.bei), web('di chi è la banca', U.beiSoci), ...(collegato(db, BEI, QUANTUM) ? [dal(db, 'scheda di Quantum Systems', QUANTUM)] : [])] }) },
    { k: 7, tessera: 'ue', tema: 'I contributi europei', live: true,
      vale: db => db.edfEuro(LEONARDO) > 0 && db.edfEuro(LEONARDO) >= 2 * Math.max(db.edfEuro(HELSING), db.edfEuro(MILREM)),
      d: 'Il Fondo europeo per la difesa dà soprattutto contributi da non restituire. Chi di questi tre ne ha di più nel database?',
      o: ['Leonardo, grande gruppo italiano', 'Helsing, startup tedesca', 'Milrem Robotics, azienda estone di robot'],
      r: db => ({ num: `${milioni(db.edfEuro(LEONARDO))} milioni di euro`, di: `a Leonardo, in ${db.edfDi(LEONARDO).length} progetti`,
        barre: [LEONARDO, MILREM, HELSING].map(i => ({ t: db.nome(i), v: db.edfEuro(i) })).sort((a, b) => b.v - a.v),
        testo: 'Leonardo è molto più grande di una startup e partecipa a molti più progetti. Il confronto vale solo fra questi tre.',
        fonti: [dal(db, 'Leonardo', LEONARDO), dal(db, 'Milrem Robotics', MILREM), dal(db, 'Helsing', HELSING), web('Commissione europea', U.edf)] }) },
    { k: 8, tessera: 'industria', tema: 'Le grandi aziende',
      d: 'Nel luglio 2026 Quantum Systems ha raccolto altri soldi. Quale costruttore di aerei era tra i quattro investitori che guidavano l’operazione?',
      o: ['Airbus', 'Boeing', 'Lockheed Martin'],
      r: db => { const c = collegato(db, AIRBUS, QUANTUM); return { num: '1,2 miliardi di dollari', di: 'raccolti da Quantum Systems',
        testo: 'Con Airbus c’erano tre investitori finanziari: Blackstone, Noteus e Advent. Airbus ha anche un accordo industriale con Quantum Systems: è partner e finanziatore insieme.',
        fonti: [web('Quantum Systems, 02/07/2026', U.quantum, c ? 'web' : 'nuovo'), ...(c ? [dal(db, 'scheda di Quantum Systems', QUANTUM)] : [])] }; } },
    { k: 9, tessera: 'stato', tema: 'Il proprietario',
      d: 'Milrem Robotics, in Estonia, fa robot cingolati usati in Ucraina. Chi ne ha la maggioranza, cioè può decidere?',
      o: ['Un gruppo statale degli Emirati Arabi Uniti', 'Lo Stato estone', 'Un fondo statunitense'],
      r: db => {
        const id = [...db.investitoriDi(MILREM), ...db.azionistiDi(MILREM).map(r => r.source)], c = id.some(i => /^EDGE\b/i.test(db.nome(i)));
        return { num: 'Dal 2023', di: 'la maggioranza è di EDGE, gruppo del governo di Abu Dhabi',
          testo: id.length ? 'Chi ha la maggioranza ha l’ultima parola sulle scelte dell’azienda.' : 'Nel database Milrem non ha nessun finanziatore registrato. Una casella vuota vuol dire che il dato manca: qualcuno paga comunque.',
          fonti: [web('Milrem Robotics, 15/02/2023', U.milrem, c ? 'web' : 'nuovo'), web('Defense News, 29/09/2026', U.defnews, c ? 'web' : 'nuovo'), dal(db, 'scheda di Milrem Robotics', MILREM)] };
      } },
    { k: 10, tema: 'Rimetti insieme i pezzi', d: 'Come paga ciascuno di questi tre?',
      righe: [['Banca europea per gli investimenti, a Quantum Systems', 'prestito'], ['Fondo europeo per la difesa, alle aziende', 'contributo'], ['General Catalyst, a Helsing', 'quota']],
      r: () => ({ testo: 'Chi compra una quota diventa comproprietario. Chi presta rivuole i soldi. Chi dà un contributo no.',
        fonti: [web('prestito', U.bei), web('contributo', U.edf), web('quota', U.gcH)] }) }
  ];
  const RISERVA = { k: 'R', tema: 'Il miliardo',
    d: 'Nel giugno 2026 ICEYE, che fa satelliti radar, ha annunciato un’operazione da oltre un miliardo di euro. Quanti erano soldi nuovi per l’azienda?',
    o: ['450 milioni', 'Tutto il miliardo', 'Nessuno'],
    r: () => ({ num: '450 milioni di euro', di: 'capitale nuovo per ICEYE', testo: 'Il resto è il passaggio di quote da un proprietario all’altro: quei soldi vanno a chi vende.', fonti: [web('ICEYE, 09/06/2026', U.iceye, 'nuovo')] }) };
  const MODI = { quota: 'diventa comproprietario', prestito: 'rivuole i soldi', contributo: 'non rivuole i soldi' };

  const mescola = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

  function nuovaPartita(db) {
    let riserva = true;
    const domande = DOMANDE.map(q => !q.vale || q.vale(db) ? q : riserva ? (riserva = false, RISERVA) : null).filter(Boolean).map(q => ({ ...q }));
    /* Posizioni della risposta giusta distribuite in modo equilibrato, poi mescolate. */
    let posti; do posti = mescola(domande.map((_, i) => i % 3)); while (posti.some((x, i) => i > 1 && x === posti[i - 1] && x === posti[i - 2]));
    domande.forEach((q, i) => { if (q.o) { const altre = mescola([1, 2]); altre.splice(posti[i], 0, 0); q.ordine = altre; } });
    /* Una tessera la cui domanda e' uscita entra con l'ultima. */
    const coperte = new Set(domande.map(q => q.tessera));
    const tessere = TESSERE.map(t => t.k === 'ue' && !(db.edfEuro(LEONARDO) > 0) ? { ...t, es: 'Fondo europeo per la difesa, alle aziende' } : t);
    domande.forEach((q, i) => { q.tessere = tessere.filter(t => t.k === q.tessera || (i === domande.length - 1 && !coperte.has(t.k))); });
    return { domande, tessere, i: 0, fase: 'inizio', esiti: [] };
  }

  const pill = t => t.natura.map(n => `<span class="natura ${n}">${n}</span>`).join(' ');
  const come = t => `<span class="come">${t.come}</span>${t.comeNota ? ' ' + t.comeNota : ''}`;
  const ETICHETTA = { db: 'Dal database', web: 'Verificato sul web', nuovo: 'Verificato sul web, non ancora nel database' };
  const fontiHtml = f => ['db', 'web', 'nuovo'].filter(t => f.some(x => x.tipo === t)).map(t =>
    `<p class="fonte ${t}"><b>${ETICHETTA[t]}:</b> ${f.filter(x => x.tipo === t).map(x => `<a href="${esc(x.u)}" target="_blank" rel="noopener">${esc(x.t)}</a>`).join(', ')}</p>`).join('');

  let partita = null;

  function monta(el, db) {
    if (!partita) partita = nuovaPartita(db);
    const quadro = () => {
      const viste = new Set(partita.domande.slice(0, partita.esiti.length).flatMap(q => q.tessere.map(t => t.k)));
      return { viste, html: `<h3>Chi paga, e come <span>${viste.size} di ${partita.tessere.length}</span></h3><ul>${partita.tessere.map(t => viste.has(t.k)
        ? `<li class="piena"><b>${esc(t.chi)}</b><span>${pill(t)} ${come(t)}</span></li>` : '<li class="vuota"><span aria-hidden="true">?</span><span class="nascosto">da scoprire</span></li>').join('')}</ul>` };
    };

    function inizio() {
      const n = partita.domande.length;
      el.innerHTML = `<div class="apertura"><div>
        <p class="occhiello">Quiz, ${n} domande</p>
        <h2 tabindex="-1">Chi paga i droni da guerra?</h2>
        <p class="guida">In Europa giovani aziende, le startup, costruiscono droni e software militari. Indovina chi le finanzia.</p>
        <button type="button" class="primario" data-a="via">Comincia</button>
        <p class="piccolo">Non serve sapere niente. Dopo ogni risposta vedi il dato e la fonte.</p></div>
        <aside class="quadro"><h3>Da scoprire: ${partita.tessere.length} tipi di finanziatore</h3><ul>${partita.tessere.map(() => '<li class="vuota"><span aria-hidden="true">?</span></li>').join('')}</ul></aside></div>`;
    }

    function domanda(risposto) {
      const q = partita.domande[partita.i], n = partita.domande.length, e = partita.esiti[partita.i], ultimo = partita.i === n - 1, qd = quadro();
      const passi = partita.domande.map((_, i) => `<i class="${partita.esiti[i] ? (partita.esiti[i].ok ? 'ok' : 'no') : i === partita.i ? 'ora' : ''}"></i>`).join('');
      let corpo;
      if (q.righe) {
        corpo = `<form class="abbina" novalidate>${q.righe.map(([nome, g], r) => `<fieldset${risposto ? ' disabled' : ''} class="${risposto ? (e.scelta[r] === g ? 'ok' : 'no') : ''}"><legend>${esc(nome)}</legend><div>${Object.keys(MODI).map(m =>
          `<label class="${risposto && m === g ? 'giusta' : ''}"><input type="radio" name="r${r}" value="${m}"${risposto && e.scelta[r] === m ? ' checked' : ''}><span>${m[0].toUpperCase() + m.slice(1)}</span></label>`).join('')}</div>${risposto && e.scelta[r] !== g ? `<p>Risposta giusta: ${g}</p>` : ''}</fieldset>`).join('')}
          ${risposto ? '' : '<button type="submit" class="primario">Controlla</button><p class="avviso" role="alert"></p>'}</form>`;
      } else {
        corpo = `<div class="opzioni">${q.ordine.map((o, p) => {
          const c = !risposto ? '' : o === 0 ? 'giusta' : o === e.scelta ? 'sbagliata' : 'spenta';
          const s = c === 'giusta' ? '<em>✓ Giusta</em>' : c === 'sbagliata' ? '<em>✗ La tua risposta</em>' : '';
          return `<button type="button" data-o="${o}" class="${c}"${risposto ? ' disabled' : ''}><b>${'ABC'[p]}</b><span>${esc(q.o[o])}</span>${s}</button>`;
        }).join('')}</div>`;
      }
      let esito = '';
      if (risposto) {
        const r = q.r(db), max = r.barre ? Math.max(...r.barre.map(b => b.v)) : 0, giuste = q.righe ? q.righe.filter(([, g], i) => e.scelta[i] === g).length : 0;
        esito = `<div class="esito ${e.ok ? 'ok' : 'no'}" tabindex="-1"><p class="verdetto">${q.righe ? (e.ok ? 'Giusto, tutti e tre' : `${giuste} su 3`) : e.ok ? 'Giusto' : `No: ${esc(q.o[0])}`}</p>
          ${r.num ? `<p class="dato"><strong>${esc(r.num)}</strong><span>${esc(r.di)}</span></p>` : ''}
          ${r.punti ? `<ul class="punti">${r.punti.map(p => `<li class="${p.si ? 'si' : ''}" title="${esc(p.t)}"><span class="nascosto">${esc(p.t)}</span></li>`).join('')}</ul>` : ''}
          ${r.barre ? `<dl class="barre">${r.barre.map(b => `<dt>${esc(b.t)}</dt><dd><i style="width:${Math.max(.6, b.v / max * 100)}%"></i><span>${milioni(b.v)} mln</span></dd>`).join('')}</dl>` : ''}
          <p class="spiega">${esc(r.testo)}</p>
          ${q.tessere.map(t => `<p class="nuova"><small>Nel quadro, ${qd.viste.size} di ${partita.tessere.length}</small><b>${esc(t.chi)}</b><span>${pill(t)} ${come(t)}</span></p>`).join('')}
          <button type="button" class="primario" data-a="avanti">${ultimo ? 'Vedi chi paga' : 'Prossima domanda'}</button>
          <div class="fonti">${fontiHtml(r.fonti)}</div></div>`;
      }
      el.innerHTML = `<div class="gioco"><div class="colonna">
        <div class="avanzamento"><span>Domanda ${partita.i + 1} di ${n}</span><div aria-hidden="true">${passi}</div></div>
        <p class="occhiello">${esc(q.tema)}</p><h2 tabindex="-1">${esc(q.d)}</h2>
        ${q.righe ? `<ul class="modi">${Object.entries(MODI).map(([m, t]) => `<li><b>${m[0].toUpperCase() + m.slice(1)}</b>: chi paga ${t}</li>`).join('')}</ul>` : ''}
        ${corpo}${esito}</div><aside class="quadro">${qd.html}</aside></div>`;
    }

    function fine() {
      const p = partita, ok = p.esiti.filter(e => e.ok).length, sb = p.domande.map((q, i) => [q, p.esiti[i]]).filter(([, e]) => !e.ok);
      el.innerHTML = `<div class="finale"><p class="occhiello">Il quadro completo</p><h2 tabindex="-1">Ecco chi paga, e come</h2>
        <p class="guida">I soldi arrivano da privati, aziende e Stati. Cambia quello che chiedono in cambio.</p>
        <ul class="modi">${Object.entries(MODI).map(([m, t]) => `<li><b>${m[0].toUpperCase() + m.slice(1)}</b>: chi paga ${t}</li>`).join('')}</ul>
        <table role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader">Chi paga</th><th role="columnheader">Di chi sono i soldi</th><th role="columnheader">Come</th><th role="columnheader">Esempio</th></tr></thead>
        <tbody role="rowgroup">${p.tessere.map(t => `<tr role="row"><th role="rowheader" scope="row">${esc(t.chi)}</th><td role="cell">${pill(t)}</td><td role="cell">${come(t)}</td><td role="cell">${esc(t.es)}</td></tr>`).join('')}</tbody></table>
        <h3>Tre cose da ricordare</h3>
        <ul class="ricorda"><li>Lo stesso fondo può stare in più startup.</li><li>Contare i finanziatori non dice chi comanda: contano le quote.</li><li>Il database è incompleto. Se un nome manca, può darsi che non sia ancora stato inserito.</li></ul>
        <p class="punteggio">Hai indovinato <b>${ok} su ${p.domande.length}</b>.</p>
        ${sb.length ? `<details><summary>Rivedi le ${sb.length === 1 ? 'risposte: 1 sbagliata' : sb.length + ' sbagliate'}</summary><ul>${sb.map(([q]) => `<li>${esc(q.d)}<b>${q.righe ? q.righe.map(([a, b]) => `${esc(a)}: ${b}`).join('<br>') : esc(q.o[0])}</b></li>`).join('')}</ul></details>` : ''}
        <p class="azioni"><a class="primario" href="#2">Esplora i finanziatori, startup per startup</a><button type="button" data-a="ancora">Rigioca</button></p></div>`;
    }

    const mostra = () => partita.fase === 'inizio' ? inizio() : partita.fase === 'fine' ? fine() : domanda(partita.fase === 'risposta');
    const inCima = () => { window.scrollTo(0, 0); el.querySelector('h2').focus({ preventScroll: true }); };
    function rispondi(scelta, ok) {
      partita.esiti[partita.i] = { scelta, ok }; partita.fase = 'risposta'; mostra();
      const e = el.querySelector('.esito'); e.focus({ preventScroll: true });
      const r = e.getBoundingClientRect();
      if (r.bottom > innerHeight) e.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' });
    }
    const clic = ev => {
      const b = ev.target.closest('button'); if (!b || !el.contains(b) || b.disabled) return;
      if (b.dataset.o != null) return rispondi(+b.dataset.o, b.dataset.o === '0');
      const a = b.dataset.a; if (!a) return;
      if (a === 'via') partita.fase = 'domanda';
      else if (a === 'avanti') { if (partita.i < partita.domande.length - 1) { partita.i++; partita.fase = 'domanda'; } else partita.fase = 'fine'; }
      else if (a === 'ancora') { partita = nuovaPartita(db); partita.fase = 'domanda'; }
      mostra(); inCima();
    };
    const invio = ev => {
      ev.preventDefault(); const q = partita.domande[partita.i], dati = new FormData(ev.target), s = q.righe.map((_, r) => dati.get('r' + r));
      if (s.some(x => !x)) { el.querySelector('.avviso').textContent = 'Scegli una risposta per ogni riga.'; return; }
      rispondi(s, s.every((x, r) => x === q.righe[r][1]));
    };
    el.addEventListener('click', clic); el.addEventListener('submit', invio); mostra();
    return () => { el.removeEventListener('click', clic); el.removeEventListener('submit', invio); };
  }

  MITL.idea({ n: 3, titolo: 'Indovina chi paga', verbo: 'Giochi', monta });
})();
