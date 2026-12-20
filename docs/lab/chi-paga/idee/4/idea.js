/* Idea 4, «Note a margine»: otto frasi dell'episodio, ognuna con una nota su chi mette i soldi. */
(function () {
  const esc = MITL.esc, N = window.MITL_NOTE;
  const EPISODIO = 'https://open.spotify.com/episode/7dBJNa2woALB855dga6tU7';
  const HELSING = 'IN-0723', ICEYE = 'IN-1235', QS = 'IN-1239', TEK = 'IN-1241', MILREM = 'IN-0876';
  const STARTUP = [HELSING, 'IN-1230', QS, ICEYE, TEK, 'IN-1232', 'IN-1455', MILREM, 'IN-1461'];
  const F = {
    helsingE: ['Helsing, 13/07/2026', 'https://helsing.ai/newsroom/helsing-raises-1-8bn-in-series-e'],
    helsingD: ['Helsing, 17/06/2025', 'https://helsing.ai/newsroom/helsing-raises-eur600m-to-invest-in-european-technological-sovereignty'],
    tesi: ['Tesi, 09/06/2026', 'https://tesi.fi/en/press-release/iceye-raises-over-one-billion-euros-at-a-eur-10-5-billion-valuation-finland-gets-its-third-decacorn/'],
    iceye: ['ICEYE, 09/06/2026', 'https://www.iceye.com/newsroom/press-releases/iceye-leads-a-new-era-of-sovereign-intelligence-from-space-with-1b-funding-round'],
    qs: ['Quantum Systems, 02/07/2026', 'https://quantum-systems.com/us/news/quantum-systems-raises-1-2bn-series-d-to-accelerate-growth-and-scale-software-defined-autonomous-systems-across-air-land-and-sea/'],
    airbus: ['Airbus, azionisti al 30/09/2026', 'https://mediaassets.airbus.com/pm_38_942_942561-n4sw4lnnhr.pdf'],
    bei: ['BEI, 12/02/2026', 'https://www.eib.org/en/press/all/2026-057-quantum-systems-secures-new-european-financing-package-to-scale-the-future-of-unmanned-technologies'],
    bei21: ['BEI, 27/07/2021', 'https://www.eib.org/en/press/all/2021-281-germany-eib-supports-drone-startup-quantum-systems-with-venture-debt'],
    kfw: ['KfW Capital, 02/07/2026', 'https://www.kfw-capital.de/Newsroom/News-details/202607-Quantum-Systems.html'],
    nif24: ['NATO Innovation Fund, 20/11/2024', 'https://www.nif.fund/news/nato-innovation-fund-invests-in-tekever-as-part-of-e70-million-funding-round-alongside-baillie-gifford/'],
    nif25: ['NATO Innovation Fund, 07/05/2025', 'https://www.nif.fund/news/nato-innovation-fund-backed-tekever-becomes-europes-newest-unicorn/'],
    tek: ['Tekever, 23/09/2026', 'https://www.tekever.com/news/tekever-raises-us580-million-reaching-us6-4-billion-valuation-in-series-d-round-led-by-uc-investments-and-baillie-gifford/'],
    edf: ['Commissione europea', 'https://defence-industry-space.ec.europa.eu/eu-defence-industry/european-defence-fund-edf-official-webpage-european-commission_en'],
    edge: ['Milrem Robotics, 15/02/2023', 'https://milremrobotics.com/edge-acquires-majority-stake-in-milrem-robotics-europes-leading-developer-of-robotics-and-autonomous-systems/'],
    registro: ['Registro estone, via Deal.ee, 30/09/2026', 'https://www.deal.ee/en/legal-entity/12494266-milrem-as'],
    edgeStato: ['Defense News, 31/03/2023', 'https://www.defensenews.com/global/europe/2023/03/31/eu-scrutinizes-emirati-takeover-of-estonian-robotics-firm/'],
    imugs: ['Defense News, 25/07/2023', 'https://www.defensenews.com/global/europe/2023/07/25/eu-issues-verdict-over-edge-groups-takeover-of-milrem-robotics/']
  };
  const GRUPPI = [
    { k: 'privato', t: 'Fondi privati', corto: 'Privati', d: 'Comprano quote, di solito per rivenderle a un prezzo più alto.' },
    { k: 'pubblico', t: 'Stati e istituzioni pubbliche', corto: 'Pubblici', d: 'Comprano quote con denaro pubblico.' },
    { k: 'azienda', t: 'Grandi aziende', corto: 'Aziende', d: 'Imprese già affermate che comprano quote di una startup.' },
    { k: 'prestito', t: 'Prestiti', corto: 'Prestiti', d: 'Soldi da restituire. Un prestito non dà quote dell\'azienda.' },
    { k: 'contributo', t: 'Contributi europei', corto: 'Contributi', d: 'Soldi pubblici per un progetto. Non si restituiscono.' }
  ];
  const NAT = { privato: 'privato', pubblico: 'pubblico', azienda: 'grande azienda' };
  const mil = v => (v / 1e6).toLocaleString('it-IT', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const lista = a => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' e ' + a[a.length - 1];
  const aperte = new Set(); // resta se si cambia idea e si torna

  /* p: paragrafi della nota. o = 'db' (calcolato dal database) o 'web'. chi = righe del quaderno: [id, startup, nome se manca l'ID, natura]. */
  function note(db) {
    const nel = (inv, az) => db.investitoriDi(az).includes(inv);
    const LS = 'IV-0354', GC = 'IV-0228', PM = 'IV-0642';
    const comuni = db.entita.filter(e => /^(Anduril Industries|Castelion|Saronic)$/.test(e.name) && nel(LS, e.id) && nel(GC, e.id)).map(e => db.nome(e.id).replace(' Industries', ''));
    const fin = N.finanziatoriDi(db, HELSING), usa = fin.filter(i => N.paeseDi(db, i).paese === 'Stati Uniti').length;
    const pm = N.finanziatiDa(db, PM);
    const edf = STARTUP.filter(i => db.byId.has(i)).map(i => ({ n: db.nome(i), v: db.edfEuro(i) })), conEdf = edf.filter(x => x.v > 0).sort((a, b) => b.v - a.v);
    const tot = conEdf.reduce((s, x) => s + x.v, 0), milrem = db.edfEuro(MILREM), nMil = db.edfDi(MILREM).length;
    const NUM = ['zero', 'una', 'due', 'tre', 'quattro', 'cinque', 'sei', 'sette', 'otto', 'nove'];
    const prest = db.investitoriDi(QS).filter(i => (N.legame(i, QS) || {}).forma === 'prestito');
    return [
      { prima: 'tra i nomi più importanti attivi in Europa, troviamo gli ', parola: 'statunitensi', dopo: ' Lightspeed, Lux Capital e General Catalyst',
        aiuto: 'Sono fondi di venture capital: raccolgono denaro e comprano quote di aziende giovani, le startup.',
        fatto: 'Due di questi fondi finanziano la difesa sia in Europa sia negli Stati Uniti',
        p: [
          comuni.length && nel(LS, HELSING) && nel(GC, HELSING)
            ? { o: 'db', t: `Lightspeed e General Catalyst risultano tra i finanziatori di Helsing, startup tedesca di droni, e di ${lista(comuni)}, aziende statunitensi della difesa.`, f: [['Scheda di Helsing', db.scheda(HELSING)]] }
            : { o: 'db', t: 'Oggi il database non riporta più tutti i legami di questa nota.', f: [['Scheda di Helsing', db.scheda(HELSING)]] },
          { o: 'db', t: `In tutto, ${usa} finanziatori di Helsing su ${fin.length} sono statunitensi.`, f: [['Scheda di Helsing', db.scheda(HELSING)]] },
          { o: 'web', t: 'Contare i nomi non dice chi possiede di più: Helsing si dichiara in prevalenza di proprietà europea.', f: [F.helsingE] }],
        no: 'quanto ha messo ogni fondo e quante quote ha.',
        chi: [[LS, HELSING], [GC, HELSING]].filter(x => nel(...x)) },
      { prima: 'Tra gli investitori europei più in vista troviamo invece Prima Materia, la società co-fondata da ', parola: 'Daniel Ek', dopo: ', il fondatore di Spotify',
        fatto: 'Daniel Ek è anche copresidente di Helsing',
        p: [
          { o: 'web', t: 'Nel 2025 Prima Materia ha guidato un round, cioè una raccolta di denaro, da 600 milioni di euro per Helsing.', f: [F.helsingD, F.helsingE] },
          { o: 'db', t: pm.length === 1 ? `Di Prima Materia risulta un solo investimento: ${db.nome(pm[0])}.` : `Di Prima Materia risultano ${pm.length} investimenti: ${lista(pm.map(db.nome))}.`, f: [['Scheda di Prima Materia', db.scheda(PM)]] }],
        no: 'quanta parte di Helsing appartiene a Prima Materia.',
        chi: [[PM, HELSING]] },
      { prima: 'un altro dei principali unicorni è la ', parola: 'finlandese', dopo: ' ICEYE',
        aiuto: 'Unicorno: startup che vale più di un miliardo. ICEYE gestisce satelliti radar.',
        fatto: 'Lo Stato finlandese possiede circa il 12% di ICEYE',
        p: [
          { o: 'web', t: 'Ha le quote attraverso due società pubbliche, Tesi e Solidium.', f: [F.tesi] },
          { o: 'web', t: 'Nel giugno 2026 ha investito anche il fondo sovrano del Qatar, che amministra i soldi di quello Stato.', f: [F.iceye] }],
        no: 'quanto ha messo il Qatar.',
        chi: [['IV-0649', ICEYE], [null, ICEYE, 'Tesi', 'pubblico'], ['IV-0457', ICEYE]] },
      { prima: 'in seguito a un\'operazione da ', parola: '1 miliardo di euro', dopo: ', ICEYE ha raggiunto una valutazione superiore ai 10 miliardi',
        aiuto: 'Valutazione: il prezzo attribuito a tutta l\'azienda.',
        fatto: '450 milioni sono soldi nuovi per l\'azienda',
        barre: [{ n: 'Soldi nuovi per ICEYE', v: 450, l: '450 milioni' }, { n: 'Quote già esistenti, vendute da chi le aveva', v: 550, l: 'oltre 550 milioni' }],
        p: [{ o: 'web', t: 'Il resto va a chi ha venduto le proprie quote. Guidava l\'operazione General Atlantic, un fondo statunitense.', f: [F.iceye] }],
        no: 'chi ha venduto le quote.',
        chi: [['IV-0227', ICEYE], ['IV-0545', ICEYE]] },
      { prima: 'Quantum Systems ha stretto accordi strategici con ', parola: 'Airbus', dopo: '',
        aiuto: 'Quantum Systems è una startup tedesca di droni.',
        fatto: 'Airbus è anche tra chi la finanzia',
        p: [
          { o: 'web', t: 'È uno dei quattro capofila, cioè di chi guida la raccolta, del round da 1,2 miliardi di dollari del luglio 2026.', f: [F.qs] },
          { o: 'web', t: 'A loro volta Francia, Germania e Spagna hanno insieme il 25,7% di Airbus.', f: [F.airbus] },
          { o: 'web', t: 'C\'è anche chi presta. La Banca europea per gli investimenti, dei 27 Stati UE, ha prestato 70 milioni di euro nel 2026, dopo un accordo fino a 10 milioni nel 2021.', f: [F.bei, F.bei21] },
          { o: 'web', t: 'La banca pubblica tedesca KfW ha fatto entrambe le cose: un prestito e, con KfW Capital, l\'acquisto di quote.', f: [F.bei, F.kfw] }],
        no: 'quanto ha messo Airbus.',
        chi: [['IN-0461', QS], ['IV-0078', QS], ['IV-0672', QS], ['IV-0632', QS], ...prest.map(i => [i, QS, null, null, 'prestito'])] },
      { prima: 'Tekever è sostenuta anche dal ', parola: 'NATO Innovation Fund', dopo: '',
        aiuto: 'Tekever è un\'azienda portoghese di droni. Il fondo NATO usa i soldi di oltre venti governi.',
        fatto: 'Tra i finanziatori c\'è anche il governo britannico',
        p: [
          { o: 'db', t: nel('IV-0401', TEK) ? `Tekever ha ${N.finanziatoriDi(db, TEK).length} finanziatori registrati. Uno è NSSIF, il fondo britannico per la sicurezza nazionale.` : 'Oggi il database non riporta più il legame con il fondo britannico NSSIF.', f: [['Scheda di Tekever', db.scheda(TEK)]] },
          { o: 'web', t: 'NSSIF e il fondo NATO hanno investito insieme nel 2024. Il fondo NATO ha partecipato anche nel 2025.', f: [F.nif24, F.nif25] },
          { o: 'web', t: 'Il round di settembre 2026, da 580 milioni di dollari, è guidato dal fondo Baillie Gifford e da quello dell\'Università della California.', f: [F.tek] }],
        no: 'quanto ha messo ciascuno.',
        chi: [['IV-0405', TEK], ['IV-0401', TEK], ['IV-0051', TEK]] },
      { prima: 'ci sono gli strumenti pensati dall\'Unione Europea, come lo ', parola: 'European Defence Fund', dopo: '',
        aiuto: 'È il fondo europeo per la difesa. Paga soprattutto con contributi a progetti di ricerca e sviluppo.',
        fatto: conEdf.length ? `${mil(tot)} milioni di euro a ${NUM[conEdf.length]} delle ${NUM[edf.length]} startup presenti nel database` : 'Nessun contributo alle startup citate risulta oggi nel database',
        barre: conEdf.map(x => ({ n: x.n, v: x.v, l: mil(x.v) + ' milioni' })),
        p: [
          { o: 'db', t: tot ? `Il ${Math.round(milrem / tot * 100)}% va a una sola azienda, Milrem Robotics. La ritrovi nella prossima frase.` : 'I dati possono cambiare con gli aggiornamenti.', f: [['Scheda di Milrem', db.scheda(MILREM)]] },
          { o: 'web', t: 'Un contributo non si restituisce e non dà quote dell\'azienda a chi lo paga.', f: [F.edf] }],
        no: 'quanta parte è già stata versata: il database registra l\'importo assegnato.',
        chi: STARTUP.filter(i => db.edfEuro(i) > 0).map(i => [null, i, 'European Defence Fund', 'pubblico', 'contributo']) },
      { prima: 'Nel campo della robotica terrestre, c\'è invece l\'', parola: 'estone', dopo: ' Milrem Robotics',
        fatto: 'La maggioranza è di un gruppo statale degli Emirati',
        p: [
          { o: 'web', t: 'Il gruppo EDGE di Abu Dhabi l\'ha comprata nel 2023. A settembre 2026 aveva il 54,1%.', f: [F.edge, F.edgeStato, F.registro] },
          { o: 'db', t: `Milrem riceve anche denaro europeo: ${mil(milrem)} milioni di euro per ${nMil} progetti.`, f: [['Scheda di Milrem', db.scheda(MILREM)]] },
          { o: 'web', t: 'Nel 2023 la Commissione europea ha esaminato il nuovo proprietario per un progetto, iMUGS, e lo ha lasciato proseguire con garanzie dell\'Estonia.', f: [F.imugs] }],
        no: 'quali garanzie valgono per i progetti registrati nel database.',
        chi: [[null, MILREM, 'EDGE Group (Emirati)', 'pubblico']] }
    ];
  }

  function riga(db, [id, az, nome, nat, forma]) {
    const n = nat || N.naturaDi(id).natura;
    return { nome: nome || N.nomeDi(db, id, az), natura: n, gruppo: forma || n, az: db.nome(az), paese: id ? N.paeseDi(db, id).paese : null };
  }

  MITL.idea({ n: 4, titolo: 'Note a margine', verbo: 'Leggi', monta(el, db) {
    const note8 = note(db).map(x => ({ ...x, righe: x.chi.map(c => riga(db, c)) }));
    const fonti = p => p.f.map(([t, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)}</a>`).join(', ');
    const chip = r => `<li class="chip n-${esc(r.natura.split(' ')[0])}">${esc(r.nome)} <small>${esc(NAT[r.natura] || r.natura)}${r.gruppo === 'prestito' ? ', prestito' : ''}</small></li>`;
    const barre = b => { const m = Math.max(...b.map(x => x.v)); return `<ul class="barre">${b.map(x => `<li><span>${esc(x.n)}</span><b>${esc(x.l)}</b><i style="width:${Math.max(1.5, x.v / m * 100).toFixed(1)}%"></i></li>`).join('')}</ul>`; };
    const unici = rr => rr.filter((r, i) => rr.findIndex(q => q.nome === r.nome && q.gruppo === r.gruppo) === i);

    el.innerHTML = `
      <header class="testa">
        <h2>Note a margine</h2>
        <p class="guida">Otto frasi di un podcast sulle startup europee della difesa. <strong>Tocca la parola evidenziata:</strong> si apre una nota su chi ci mette i soldi.</p>
        <p class="credito">Le frasi sono di Andrea Daniele Signorelli, <a href="${EPISODIO}" target="_blank" rel="noopener">CRASH, 16/12/2026</a>. Le note sono nostre.</p>
        <div class="comandi"><button type="button" class="tutte"></button>
          <p class="legenda"><span class="o-db">dal database</span> Man in the Loop <span class="o-web">dal web</span> verificato, non ancora nel database</p></div>
      </header>
      <div class="foglio">
        <ol class="frasi">${note8.map((x, i) => `
          <li class="frase" id="i4-f${i + 1}" data-i="${i}">
            <div class="detto"><span class="num" aria-hidden="true">${i + 1}</span>
              <blockquote>«${esc(x.prima)}<button type="button" class="parola" aria-expanded="false" aria-controls="i4-n${i}">${esc(x.parola)}</button>${esc(x.dopo)}»</blockquote>
              ${x.aiuto ? `<p class="aiuto">${esc(x.aiuto)}</p>` : ''}</div>
            <div class="margine">
              <p class="vuoto" aria-hidden="true">${i ? '' : 'Tocca «' + esc(x.parola) + '»: la nota compare qui'}</p>
              <div class="nota" id="i4-n${i}" hidden>
                <h3>${esc(x.fatto)}</h3>
                ${x.barre && x.barre.length ? barre(x.barre) : ''}
                ${x.p.map(p => `<p>${esc(p.t)} <span class="fonte"><span class="o-${p.o}">${p.o === 'db' ? 'dal database' : 'dal web'}</span> ${fonti(p)}</span></p>`).join('')}
                <p class="no"><b>Cosa non sappiamo:</b> ${esc(x.no)}</p>
                <div class="chi"><span>Nel quaderno:</span><ul>${unici(x.righe).map(chip).join('')}</ul></div>
              </div></div>
          </li>`).join('')}</ol>
        <a class="barra" href="#i4-quaderno"><span class="b-t">Chi paga <small></small></span>${GRUPPI.map(g => `<span class="b-g g-${g.k}" data-g="${g.k}"><b>0</b> ${g.corto}</span>`).join('')}</a>
      </div>
      <section class="quaderno" id="i4-quaderno" tabindex="-1" aria-labelledby="i4-qt">
        <h2 id="i4-qt">Il quaderno: chi paga</h2>
        <p class="stato-q" aria-live="polite"></p>
        <div class="gruppi"></div>
        <p class="limite">Sono i nomi incontrati in queste otto note, non l'elenco completo dei finanziatori.</p>
      </section>
      <section class="fine" aria-labelledby="i4-ft"><h2 id="i4-ft">Quindi, chi finanzia?</h2>
        <ol>
          <li><h3>Tanti soggetti diversi, anche nella stessa startup</h3><p>In Quantum Systems ci sono un fondo privato come Blackstone, un'azienda come Airbus e una banca pubblica europea. ${rim([5])}</p></li>
          <li><h3>La sede della startup non basta per saperlo</h3><p>Helsing è tedesca e ha fondi statunitensi. Milrem è estone e il proprietario è negli Emirati. ${rim([1, 8])}</p></li>
          <li><h3>Ci sono tre modi di mettere i soldi</h3><p>Chi compra quote diventa in parte proprietario. Chi presta li rivuole. Chi dà un contributo paga un progetto. ${rim([4, 5, 7])}</p></li>
        </ol></section>`;
    function rim(a) { return `<span class="rimandi">${a.length > 1 ? 'Note' : 'Nota'} ${a.map(n => `<a href="#i4-f${n}" data-vai="${n}" aria-label="Vai alla nota ${n}">${n}</a>`).join(' ')}</span>`; }

    const $ = s => el.querySelector(s), tutte = $('.tutte');
    function aggiorna() {
      el.querySelectorAll('.frase').forEach((li, i) => {
        const a = aperte.has(i); li.classList.toggle('aperta', a);
        li.querySelector('.parola').setAttribute('aria-expanded', a); li.querySelector('.nota').hidden = !a;
      });
      const tot = aperte.size === note8.length, rr = [];
      note8.forEach((x, i) => { if (aperte.has(i)) x.righe.forEach(r => rr.push({ ...r, i: i + 1 })); });
      tutte.textContent = tot ? 'Chiudi tutte le note' : 'Apri tutte le note';
      $('.b-t small').textContent = `note aperte: ${aperte.size} di ${note8.length}`;
      $('.stato-q').textContent = tot ? 'Hai aperto tutte le note.' : `Note aperte: ${aperte.size} su ${note8.length}. Ogni nota aggiunge dei nomi.`;
      $('.gruppi').innerHTML = GRUPPI.map(g => {
        const miei = rr.filter(r => r.gruppo === g.k), nomi = [...new Set(miei.map(r => r.nome))];
        const b = $(`.barra [data-g=${g.k}]`); b.querySelector('b').textContent = nomi.length; b.classList.toggle('pieno', nomi.length > 0);
        return `<div class="gruppo g-${g.k}"><h3>${g.t}</h3><p>${g.d}</p>${nomi.length ? `<ul>${nomi.map(n => {
          const q = miei.filter(r => r.nome === n);
          return `<li><b>${esc(n)}</b>${g.k === 'prestito' ? ` <small>${esc(NAT[q[0].natura] || q[0].natura)}</small>` : ''}<span>${g.k === 'prestito' || g.k === 'contributo' ? 'a' : 'in'} ${esc(lista([...new Set(q.map(r => r.az))]))}</span></li>`;
        }).join('')}</ul>` : '<p class="nessuno">Ancora nessun nome</p>'}</div>`;
      }).join('');
    }
    const vai = (t, fuoco) => { t.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth', block: 'start' }); fuoco.focus({ preventScroll: true }); };
    /* Sul telefono la nota si apre sotto la frase: se resta fuori vista, porto la frase in alto. */
    const mostra = li => { if (li.querySelector('.nota').getBoundingClientRect().top > innerHeight * .6) li.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth', block: 'start' }); };
    el.addEventListener('click', e => {
      const p = e.target.closest('.parola, .vuoto'), v = e.target.closest('[data-vai]');
      if (p) { const i = +p.closest('.frase').dataset.i; const apre = !aperte.has(i); apre ? aperte.add(i) : aperte.delete(i); aggiorna(); if (apre) mostra(p.closest('.frase')); }
      else if (e.target.closest('.tutte')) { if (aperte.size === note8.length) aperte.clear(); else note8.forEach((_, i) => aperte.add(i)); aggiorna(); }
      else if (e.target.closest('.barra')) { e.preventDefault(); vai($('.quaderno'), $('.quaderno')); } // l'hash serve alla cornice
      else if (v) { e.preventDefault(); const i = v.dataset.vai - 1, li = el.querySelectorAll('.frase')[i]; aperte.add(i); aggiorna(); vai(li, li.querySelector('.parola')); }
    });
    aggiorna();
    return () => {};
  } });
})();
