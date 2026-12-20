/* Pagina /lab/frontex-emsa/: gli appalti vengono da appalti.js (avvisi TED), i fondi europei dal database letto dal vivo. */
(function () {
  const $ = i => document.getElementById(i), A = window.FRONTEX_EMSA, esc = MITL.esc;
  const TIPI = { aerei: 'Aerei ed elicotteri', droni: 'Droni e palloni', satelliti: 'Satelliti' };
  const STATI = { si: 'Riceve fondi europei per la difesa', gruppo: 'Li riceve il suo gruppo o un socio', no: 'Non ne abbiamo trovati' };
  const POSTI = ['Prima in graduatoria', 'Seconda', 'Terza'], PRIMI = 8;
  const num = (n, d) => n.toLocaleString('it-IT', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' });
  const euro = v => v >= 1e6 ? (x => `${x.replace(/,0$/, '')} ${x === '1,0' ? 'milione' : 'milioni'} di euro`)(num(v / 1e6, 1)) : `${num(Math.round(v))} euro`;
  const n1 = (n, uno, tanti) => `${num(n)} ${n === 1 ? uno : tanti}`;
  const data = s => String(s || '').split('-').reverse().join('/');
  const ted = a => `<a href="https://ted.europa.eu/en/notice/-/detail/${a}">${a}</a>`;
  const fonte = f => f ? ` <small>Fonte: <a href="${esc(f.url)}">${esc(f.titolo)}</a></small>` : '';
  const nome = k => A.fornitori[k].nome, breve = k => A.fornitori[k].breve || nome(k);
  const anno = c => +c.avvisi[0].slice(-4);
  const haVinto = (c, k) => c.lotti.some(l => l.offerte.some(o => o.includes(k)));

  function avvia(db) {
    /* I fondi: solo i bandi del Fondo europeo per la difesa. ASAP ed EDIRPA, nel database, hanno codici EDF-ASAP ed EDF-EDIRPA. */
    const eEdf = r => { const e = db.byId.get(r.target), p = e && e.sources.edf_project; return !!p && /^EDF-20\d\d-/.test(p.call_id || ''); };
    const ritirata = i => { const e = db.byId.get(i); return !e || (e.history || []).some(h => h.action === 'entity_retired'); };
    const fondi = ids => {
      const r = ids.filter(i => !ritirata(i)).flatMap(i => db.edfDi(i)).filter(eEdf);
      return { euro: r.reduce((s, x) => s + (x.eu_contribution || 0), 0), progetti: new Set(r.map(x => x.target)) };
    };
    const V = {};
    Object.entries(A.fornitori).forEach(([k, f]) => {
      const miei = A.contratti.filter(c => haVinto(c, k)).sort((a, b) => b.tetto - a.tetto);
      const ids = f.id ? [f.id] : f.gruppo ? f.gruppo.ids : [], m = fondi(ids);
      ids.filter(ritirata).forEach(i => console.warn('Scheda assente o ritirata: ' + i + ' (' + f.nome + ')'));
      V[k] = { k, f, miei, ids, m, tipo: miei[0].cosa, anche: Object.keys(TIPI).filter(t => t !== miei[0].cosa && miei.some(c => c.cosa === t)), stato: m.euro > 0 ? (f.id ? 'si' : 'gruppo') : 'no' };
    });
    const tutti = Object.values(V).sort((a, b) => breve(a.k).localeCompare(breve(b.k), 'it'));

    /* Stato della pagina nell'indirizzo */
    const leggi = () => { const q = new URLSearchParams(location.search), a = q.get('agenzia'), k = q.get('azienda'); return { agenzia: ['Frontex', 'EMSA'].includes(a) ? a : '', azienda: Object.hasOwn(V, k || '') ? k : '', tutti: false }; };
    const st = leggi();
    if (st.azienda && st.agenzia && !V[st.azienda].miei.some(c => c.agenzia === st.agenzia)) st.agenzia = '';
    const salva = () => { const q = new URLSearchParams(); if (st.agenzia) q.set('agenzia', st.agenzia); if (st.azienda) q.set('azienda', st.azienda); const s = q.toString(); history.pushState(null, '', location.pathname + (s ? '?' + s : '')); };

    /* Chi ha vinto un lotto, scritto come lo dice TED */
    const gruppo = (o, k) => o.map(x => x === k ? `<b>${esc(breve(x))}</b>` : esc(breve(x))).join(' + ');
    function chi(l, k) {
      const o = l.offerte;
      if (o.length === 1) return o[0].length === 1 ? (k ? 'Unica azienda scelta' : esc(nome(o[0][0]))) : `In gruppo: ${gruppo(o[0], k)}`;
      return l.posti ? 'In graduatoria: ' + o.map((x, i) => `${i + 1}. ${gruppo(x, k)}`).join('; ') : 'Più vincitori: ' + o.map(x => gruppo(x, k)).join('; ');
    }
    function quanto(c) { return (c.stima ? 'valore stimato ' : 'fino a ') + euro(c.tetto) + (c.prima ? `; all'inizio ${euro(c.prima)}` : ''); }
    function corpo(c, k) {
      const unico = c.lotti.length > 1, miei = c.lotti.filter(l => !k || l.offerte.some(o => o.includes(k)));
      return `${unico ? `<ul class="lotti">${miei.map(l => `<li class="chi">${esc(l.titolo)}. <span class="d">${chi(l, k)}</span></li>`).join('')}</ul><p class="piccolo">La gara ha ${c.lotti.length} lotti con vincitori e un solo tetto per tutti.</p>`
        : `<p class="chi d">${chi(c.lotti[0], k)}</p>`}
        ${c.nota ? `<p class="piccolo">${esc(c.nota)}</p>` : ''}${c.rettifica ? `<p class="avviso">${esc(c.rettifica)}</p>` : ''}
        <p class="piccolo">${c.avvisi.length > 1 ? 'Avvisi' : 'Avviso'} TED: ${c.avvisi.map(ted).join(', ')}</p>`;
    }

    /* 1. La parete */
    const F = $('fornitori'); F.hidden = false;
    F.innerHTML = `<h2 id="t-fornitori">Sono le stesse aziende che ricevono fondi europei per la difesa?</h2>
      <p class="risposta" id="risposta" aria-live="polite"></p>
      <p class="diversi"><b>Sono soldi diversi.</b> Il Fondo europeo per la difesa paga ricerca e sviluppo militare, non questi servizi.</p>
      <div class="comandi"><div class="filtro" role="group" aria-label="Per quale agenzia lavorano">${[['', 'Tutte'], ['Frontex', 'Frontex'], ['EMSA', 'EMSA']].map(([v, t]) => `<button type="button" data-agenzia="${v}">${t}</button>`).join('')}</div>
      <ul class="legenda">${Object.entries(STATI).map(([s, t]) => `<li><i class="${s}" aria-hidden="true"></i>${t}</li>`).join('')}</ul></div>
      <p class="diversi">Tocca un nome per vedere che cosa ha vinto.</p><div id="parete"></div>`;
    const visti = () => tutti.filter(v => !st.agenzia || v.miei.some(c => c.agenzia === st.agenzia));
    function frase() {
      const r = visti(), n = s => r.filter(v => v.stato === s).length, si = n('si'), g = n('gruppo');
      const quota = si / r.length, inizio = quota < .3 ? 'In gran parte no' : quota < .5 ? 'Più no che sì' : 'In buona parte sì';
      return `${inizio}: <b>${si} su ${r.length}</b>${st.agenzia ? ' tra chi lavora per ' + st.agenzia : ''}. ${g ? `${g === 1 ? 'Un\'altra ha' : `Altre ${g} hanno`} un gruppo o un socio che li riceve.` : ''}`;
    }
    function dettaglio(v) {
      const f = v.f, g = f.gruppo, link = v.ids.filter(i => !ritirata(i)).map(i => `<a href="${esc(db.scheda(i))}">${esc(db.nome(i))}</a>`).join(', ');
      const cifra = `${euro(v.m.euro)}<small>per ${n1(v.m.progetti.size, 'progetto', 'progetti')} del Fondo europeo per la difesa</small>`;
      const testo = v.stato === 'no' ? `<p>Non abbiamo trovato contributi del Fondo europeo per la difesa${g ? ' per il suo gruppo' : ''}.</p>` : `<p class="cifra">${cifra}</p>${g ? `<p>Li riceve ${g.tipo === 'socio' ? 'chi possiede l\'azienda' : 'il suo gruppo'}, non l'azienda che ha vinto l'appalto.</p>` : ''}`;
      return `<div class="dettaglio" id="dettaglio" role="region" aria-label="${esc(f.nome)}"><header><div><h4>${esc(f.nome)}</h4><p>${esc(f.paese)}</p></div><button type="button" class="chiudi">Chiudi</button></header>
        <div><h5>Che cosa ha vinto</h5><ul class="lista">${v.miei.map(c => `<li><p class="t">${esc(c.titolo)}</p><p class="d">${c.agenzia}, ${anno(c)}: ${quanto(c)}</p>${corpo(c, v.k)}</li>`).join('')}</ul></div>
        <div class="fondi"><h5>Fondi europei per la difesa</h5>${testo}${link ? `<p class="piccolo">Dal database di Man in the Loop: ${link}</p>` : ''}
        ${g ? `<p><span class="dal-web">Dal web</span> ${esc(g.testo)}${fonte(g.fonte)}${fonte(g.fonte2)}</p>` : ''}${f.nota ? `<p>${f.fonte ? '<span class="dal-web">Dal web</span> ' : ''}${esc(f.nota)}${fonte(f.fonte)}</p>` : ''}</div></div>`;
    }
    function disegna() {
      const r = visti();
      $('risposta').innerHTML = frase();
      F.querySelectorAll('[data-agenzia]').forEach(b => b.setAttribute('aria-pressed', b.dataset.agenzia === st.agenzia));
      $('parete').innerHTML = Object.entries(TIPI).map(([t, titolo]) => {
        const x = r.filter(v => v.tipo === t); if (!x.length) return '';
        return `<h3>${titolo}<small>${num(x.length)}</small></h3><div class="caselle">${x.map(v => { const su = st.azienda === v.k;
          return `<button type="button" class="c ${v.stato}" data-azienda="${v.k}" aria-expanded="${su}" ${su ? 'aria-controls="dettaglio"' : ''} aria-label="${esc(v.f.nome)}. ${STATI[v.stato]}${v.anche.length ? '. Anche ' + v.anche.join(' e ') : ''}"><span>${esc(breve(v.k))}${v.anche.length ? `<small>anche ${v.anche.join(' e ')}</small>` : ''}</span></button>${su ? dettaglio(v) : ''}`; }).join('')}</div>`;
      }).join('');
      elencoContratti();
    }
    const cambia = o => { Object.assign(st, o); salva(); disegna(); };
    const casella = k => F.querySelector(`[data-azienda="${CSS.escape(k)}"]`);
    function scegli(k) { cambia({ azienda: st.azienda === k ? '' : k }); casella(k).focus({ preventScroll: true }); if (st.azienda) $('dettaglio').scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); }
    F.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.classList.contains('chiudi')) scegli(st.azienda);
      else if (b.dataset.azienda) scegli(b.dataset.azienda);
      else if (b.dataset.agenzia !== undefined) { const a = b.dataset.agenzia, v = V[st.azienda]; cambia({ agenzia: a, azienda: v && (!a || v.miei.some(c => c.agenzia === a)) ? st.azienda : '', tutti: false }); }
    });
    F.addEventListener('keydown', e => { if (e.key === 'Escape' && st.azienda) scegli(st.azienda); });
    addEventListener('popstate', () => { Object.assign(st, leggi()); disegna(); });

    /* 2. Il contratto più grande. Il testo vale solo per questa gara: se non è più la prima, la sezione resta nascosta. */
    const top = A.contratti.filter(c => !c.stima).reduce((a, b) => b.tetto > a.tetto ? b : a), o = top.lotti[0].offerte;
    const AIRBUS_DE = 'IN-0464', LEO = 'IN-0841';
    if (top.gara === 'FRONTEX/2024/OP/0009' && top.lotti[0].posti) {
      const a = fondi([AIRBUS_DE]).progetti, comuni = [...fondi([LEO]).progetti].filter(p => a.has(p)).length;
      $('grande').hidden = false;
      $('grande').innerHTML = `<h2 id="t-grande">Il contratto più grande: droni sul mare, fino a ${euro(top.tetto)}</h2>
        <ol class="podio">${o.map((x, i) => `<li><span>${POSTI[i]}</span><b>${x.map(k => esc(nome(k))).join(' + ')}</b></li>`).join('')}</ol>
        <p>Frontex ha firmato con tutte e due, con contratti separati. Non hanno vinto insieme: c'è una graduatoria. <small>Avviso TED: ${top.avvisi.map(ted).join(', ')}</small></p>
        ${comuni ? `<p>Nel Fondo europeo per la difesa, invece, lavorano anche insieme: Leonardo e Airbus Defence and Space GmbH, la società tedesca dello stesso gruppo, partecipano entrambe a ${n1(comuni, 'progetto', 'progetti')}. <small>Dal database di Man in the Loop</small></p>` : ''}`;
    }

    /* 3. Tutti i contratti */
    const K = $('contratti'); K.hidden = false;
    K.innerHTML = `<h2 id="t-contratti"></h2><p class="guida">Dal tetto più alto al più basso. Il tetto è il massimo che l'agenzia può spendere. Se le aziende sono più di una, è lo stesso tetto per tutte. Il segno + unisce chi ha vinto in gruppo.</p><ol class="lista" id="righe"></ol><button type="button" id="tutti"></button>`;
    function elencoContratti() {
      const r = A.contratti.filter(c => !st.agenzia || c.agenzia === st.agenzia).sort((a, b) => b.tetto - a.tetto), x = st.tutti ? r : r.slice(0, PRIMI);
      $('t-contratti').textContent = `I ${num(r.length)} contratti${st.agenzia ? ' di ' + st.agenzia : ''}`;
      $('righe').innerHTML = x.map(c => `<li tabindex="-1"><p class="euro">${euro(c.tetto).replace(' di euro', '')}<small>${c.stima ? 'valore stimato' : c.prima ? 'erano ' + euro(c.prima).replace(' di euro', '') : ''}</small></p><div><p class="t">${esc(c.titolo)}</p><p class="d">${c.agenzia}, ${anno(c)}</p>${corpo(c)}</div></li>`).join('');
      $('tutti').hidden = x.length === r.length; $('tutti').textContent = `Mostra tutti (${num(r.length)})`;
    }
    $('tutti').addEventListener('click', () => { st.tutti = true; elencoContratti(); $('righe').children[PRIMI].focus({ preventScroll: true }); });

    /* 4. Come leggere */
    const tot = a => A.contratti.filter(c => c.agenzia === a && !c.stima).reduce((s, c) => s + c.tetto, 0), stime = A.contratti.filter(c => c.stima);
    $('note').hidden = false;
    $('note').innerHTML = `<h2 id="t-note">Come leggere questa pagina</h2><ul>
      <li><b>Quali contratti.</b> Gli avvisi di aggiudicazione pubblicati dal 2016 al 2026 per voli, droni, palloni e dati satellitari di sorveglianza. Restano fuori i sistemi a terra e i voli di rimpatrio. Un avviso con un titolo che non nomina questi servizi può esserci sfuggito.</li>
      <li><b>I tetti non sono spese.</b> Sommati, sono ${euro(tot('Frontex'))} per Frontex e ${euro(tot('EMSA'))} per EMSA${stime.length ? `, più ${euro(stime.reduce((s, c) => s + c.tetto, 0))} di valore solo stimato` : ''}. Quanto è stato speso davvero negli avvisi non c'è.</li>
      <li><b>Un appalto di sorveglianza non prova un uso militare</b>, né l'uso di intelligenza artificiale. Ricevere fondi per la difesa è legale e pubblico.</li>
      <li><b>«Non ne abbiamo trovati»</b> vuol dire che nel nostro database non ci sono contributi del Fondo europeo per la difesa a quell'azienda o al gruppo che conosciamo. Può lavorare per la difesa in altri modi.</li>
      <li><b>I gruppi cambiano.</b> Alcune aziende hanno cambiato proprietario dopo aver vinto: dove lo sappiamo, c'è la data.</li>
      <li><b>Le due agenzie e il Fondo.</b> Frontex aiuta i Paesi dell'Unione europea e dell'area Schengen a gestire le frontiere esterne. EMSA si occupa di sicurezza in mare e inquinamento delle navi. Il Fondo europeo per la difesa finanzia ricerca e sviluppo militare.${fonte({ titolo: 'Frontex', url: 'https://www.frontex.europa.eu/about-frontex/who-we-are/tasks-mission/' })}${fonte({ titolo: 'Unione europea, scheda di EMSA', url: 'https://european-union.europa.eu/institutions-law-budget/institutions-and-bodies/search-all-eu-institutions-and-bodies/european-maritime-safety-agency-emsa_en' })}${fonte({ titolo: 'Commissione europea', url: 'https://defence-industry-space.ec.europa.eu/eu-defence-industry/european-defence-fund-edf-official-webpage-european-commission_en' })}</li>
      <li><b>Le aziende sono divise</b> per quello che vendono nel loro contratto con il tetto più alto. Se hanno vinto anche altro, è scritto nella casella.</li>
      <li><b>Fonti.</b> Appalti: elaborazione su avvisi <a href="https://ted.europa.eu/">TED</a>, la gazzetta europea degli appalti. Fondi per la difesa: database di <a href="https://mitl.infonodes.org/">Man in the Loop</a>, letto dal vivo. Le frasi con la scritta «Dal web» vengono dalla fonte indicata. Avvisi e siti letti il ${data(A.lettoIl)}.</li></ul>`;
    $('intro').textContent = `Due agenzie dell'Unione europea pagano aziende private ed enti per farlo, con aerei, droni e satelliti. Ne abbiamo contati ${num(tutti.length)}.`;
    $('stato').textContent = 'Database aggiornato il ' + data(db.aggiornato);
    disegna(); if (st.azienda) casella(st.azienda).scrollIntoView({ block: 'start' });
  }
  MITL.dati().then(avvia).catch(e => {
    console.error(e); $('stato').textContent = 'Dati non disponibili'; ['fornitori', 'grande', 'contratti', 'note'].forEach(i => { $(i).hidden = true; });
    $('errore').hidden = false; $('errore').textContent = 'Non riesco a caricare i dati. Controlla la connessione e ricarica la pagina.';
  });
})();
