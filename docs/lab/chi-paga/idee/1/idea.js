/* Idea 1, «L'episodio che si accende»: ascolti, un nome viene detto, si accende la scheda di chi lo finanzia e cresce la mappa.
   Numeri ed elenchi si calcolano da db e da note.js. I tempi sono in secondi nel file ../episodio.mp3, pubblicità compresa. */
(function () {
  const esc = MITL.esc, N = window.MITL_NOTE;
  const AUDIO = null /* online senza audio: serve il permesso degli autori */, EPISODIO = 'https://open.spotify.com/episode/7dBJNa2woALB855dga6tU7';
  const INIZIO = 39.4, FINE = 1098.4; // prima e dopo c'è la pubblicità
  const NIF = 'IV-0405', CDP = 'IV-0105', LS = 'IV-0354', LUX = 'IV-0363', GC = 'IV-0228', PM = 'IV-0642', AIRBUS = 'IN-0461', HENS = 'IN-1289', BEI = 'IV-0195', NSSIF = 'IV-0401', SOLIDIUM = 'IV-0649', BF = 'IV-0092', BBB = 'IV-0688', TENCENT = 'IN-0375', EPIC = 'IV-0699', TEMASEK = 'IV-0748', NVIDIA = 'IN-0271', SIEMENS = 'IV-0744';
  const F = {
    edf: 'https://defence-industry-space.ec.europa.eu/eu-defence-industry/european-defence-fund-edf-official-webpage-european-commission_en',
    edge: 'https://www.defensenews.com/global/europe/2026/09/29/estonia-blames-russia-in-arson-attack-on-military-robotics-firm-milrem/'
  };
  const NAT = { pubblico: ['pubblico', 'pubblici'], privato: ['privato', 'privati'], azienda: ['azienda', 'aziende'], 'non classificato': ['non classificato', 'non classificati'] };
  const ORDINE = Object.keys(NAT);
  // Le startup dell'episodio, nell'ordine in cui se ne parla. s = scena.
  const STARTUP = [
    { s: 'helsing', id: 'IN-0723', nome: 'Helsing' }, { s: 'monaco', id: 'IN-1230', nome: 'ARX Robotics' }, { s: 'monaco', id: null, nome: 'Tytan Technologies' },
    { s: 'quantum', id: 'IN-1239', nome: 'Quantum Systems' }, { s: 'iceye', id: 'IN-1235', nome: 'ICEYE' }, { s: 'tekever', id: 'IN-1241', nome: 'Tekever' },
    { s: 'comand', id: 'IN-1232', nome: 'Comand AI' }, { s: 'labrys', id: null, nome: 'Labrys Technologies' }, { s: 'hadean', id: 'IN-1455', nome: 'Hadean' },
    { s: 'portal', id: null, nome: 'Portal Biotech' }, { s: 'milrem', id: 'IN-0876', nome: 'Milrem Robotics' }, { s: 'physicsx', id: 'IN-1461', nome: 'PhysicsX' }
  ];
  // Chi paga ed è nominato nell'episodio, nell'ordine in cui compare.
  const NOMINATI = [
    { k: NIF, s: 'nif' }, { k: 'EDF', s: 'ue' }, { k: CDP, s: 'ue' }, { k: LS, s: 'usa' }, { k: LUX, s: 'usa' }, { k: GC, s: 'usa' }, { k: PM, s: 'prima' },
    { k: AIRBUS, s: 'quantum', partner: true }, { k: HENS, s: 'quantum', partner: true }
  ];
  const CAPITOLI = ['Chi paga', 'Le startup più grandi', 'Le altre startup'];

  const NUM = ['zero', 'una', 'due', 'tre', 'quattro', 'cinque', 'sei', 'sette', 'otto', 'nove', 'dieci', 'undici', 'dodici'];
  const num = n => NUM[n] || String(n), maiu = t => t.charAt(0).toUpperCase() + t.slice(1);
  const elenco = a => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' e ' + a[a.length - 1];
  const mil = v => (v / 1e6).toLocaleString('it-IT', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + ' milioni di euro';
  const min = t => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0');
  const link = (u, t) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t || 'Fonte')}</a>`;

  function modello(db) {
    const round = N.tuttiRound();
    const rd = (nome, data) => round.find(r => r.azienda === nome && r.data.startsWith(data)) || { capofila: [], altri: [], importo: '', fonte: '#' };
    const chiave = n => N.nomi[n] || 'n:' + n;
    const S = STARTUP.map(s => {
      const dentro = !!(s.id && db.byId.has(s.id)), fin = dentro ? N.finanziatoriDi(db, s.id) : [];
      const web = [...new Set(round.filter(r => r.azienda === s.nome).flatMap(r => [...r.capofila, ...r.altri].map(chiave)))].filter(k => !fin.includes(k));
      return { ...s, dentro, fin, web, edf: dentro ? db.edfEuro(s.id) : 0, progetti: dentro ? db.edfDi(s.id).length : 0 };
    });
    const M = {
      S, rd, dentro: S.filter(s => s.dentro), per: nome => S.find(s => s.nome === nome),
      nome: k => k === 'EDF' ? 'Fondo europeo per la difesa' : db.nome(k),
      natura: k => k === 'EDF' ? { natura: 'pubblico' } : N.naturaDi(k),
      paese: k => k === 'EDF' ? 'Unione europea' : k === NIF ? 'Paesi della NATO' : N.paeseDi(db, k).paese,
      conta: ks => ORDINE.map(n => [n, ks.filter(k => M.natura(k).natura === n).length]).filter(x => x[1]),
      usa: s => s.fin.filter(k => N.paeseDi(db, k).paese === 'Stati Uniti'),
      pubblici: s => s.fin.filter(k => M.natura(k).natura === 'pubblico'),
      legami: k => ({ db: S.filter(s => k === 'EDF' ? s.edf > 0 : s.fin.includes(k)), web: S.filter(s => k !== 'EDF' && s.web.includes(k)) })
    };
    return M;
  }

  /* Le scene. da = inizio della frase, nome = quando il nome viene detto (la scheda si accende qui), brevi = passaggi della versione breve.
     fatto() dà titolo e paragrafi: o = 'db' (calcolato) oppure 'web' (verificato, non ancora nel database). */
  function scene(db, M) {
    const ha = (s, k) => M.per(s).fin.includes(k), n = s => M.per(s).fin.length, scheda = s => [db.scheda(M.per(s).id), 'Scheda nel database'];
    const uno = (c, t, altro) => c ? t : altro;
    const generico = s => `${n(s)} finanziatori nel database`;
    const DB = (t, ...f) => ({ o: 'db', t, f }), WEB = (t, ...f) => ({ o: 'web', t, f });
    return [
      { id: 'nif', cap: 0, da: 320.2, nome: 327.5, brevi: [[320.2, 352.35]], voce: 'NATO Innovation Fund',
        dice: 'A finanziare questa corsa tecnobellica sono in primo luogo soggetti pubblici.',
        breve: 'Il primo nome è un fondo della NATO da un miliardo di euro.',
        fatto: () => { const l = M.legami(NIF); return { h: 'Pagano anche gli Stati', k: [NIF], p: [
          WEB('Nel NATO Innovation Fund ci sono i soldi di oltre venti governi.', [M.natura(NIF).fonte]),
          DB(`Finanzia ${num(l.db.length)} startup di questo episodio.${l.web.length ? ` Dal web ne risultano altre ${num(l.web.length)}.` : ''}`, l.db.length ? [db.scheda(NIF), 'Scheda nel database'] : null)],
          parola: ['Fondo di venture capital', 'raccoglie denaro e compra quote di aziende giovani. Se una cresce molto, la sua quota vale molto di più.'] }; } },
      { id: 'ue', cap: 0, da: 352.4, nome: 357.2, brevi: [[352.4, 388.6]], voce: 'Unione europea e Stati',
        dice: 'Accanto al NIF ci sono gli strumenti pensati dall\'Unione Europea, come lo European Defence Fund',
        breve: 'Poi ci sono i soldi dell\'Unione europea e dei singoli Stati. Per l\'Italia, CDP Venture Capital.',
        fatto: () => { const E = M.legami('EDF').db, tot = E.reduce((t, s) => t + s.edf, 0), c = N.finanziatiDa(db, CDP), dentro = M.legami(CDP).db; return { h: 'L\'Unione europea paga progetti', k: ['EDF', CDP], p: [
          DB(`Il Fondo europeo per la difesa ha assegnato ${mil(tot)} a ${num(E.length)} delle ${num(M.dentro.length)} startup dell'episodio presenti nel database.`),
          WEB('È un contributo: non si restituisce e non dà quote dell\'azienda a chi paga.', [F.edf]),
          DB(`CDP Venture Capital finanzia ${num(c.length)} aziende nel database${dentro.length ? `, tra cui ${elenco(dentro.map(s => s.nome))}` : '. Nessuna è tra quelle dell\'episodio'}.`, [db.scheda(CDP), 'Scheda nel database'])] }; } },
      { id: 'usa', cap: 0, da: 388.7, nome: 396, brevi: [[388.7, 410.15]], voce: 'Tre fondi statunitensi',
        dice: 'tra i nomi più importanti attivi in Europa, troviamo gli statunitensi Lightspeed, Lux Capital e General Catalyst',
        breve: 'Sono fondi privati: usano il denaro dei loro investitori.',
        fatto: () => { const [g, l, x] = [GC, LS, LUX].map(k => M.legami(k).db.length), u = M.dentro.filter(s => M.usa(s).length).length; return { h: 'Tra i privati ci sono fondi statunitensi', k: [LS, LUX, GC], p: [
          DB(`General Catalyst finanzia ${num(g)} startup dell'episodio, Lightspeed ${num(l)}. Per Lux Capital ${x ? `ne risult${x > 1 ? 'ano' : 'a'} ${num(x)}` : 'non ne risultano'}.`, [db.scheda(GC), 'Scheda di General Catalyst']),
          DB(`In tutto ${num(u)} startup su ${num(M.dentro.length)} hanno almeno un finanziatore statunitense.`)] }; } },
      { id: 'prima', cap: 0, da: 410.25, nome: 414.1, brevi: [[410.25, 420.85]], voce: 'Prima Materia',
        dice: 'Prima Materia, la società co-fondata da Daniel Ek, il fondatore di Spotify e Shakil Khan',
        breve: 'È il nome europeo citato accanto ai fondi statunitensi.',
        fatto: () => { const a = N.finanziatiDa(db, PM), r = M.rd('Helsing', '2025-06'); return { h: 'Un fondo privato europeo', k: [PM], p: [
          DB(a.length === 1 ? `Nel database ha un solo investimento: ${db.nome(a[0])}, la startup della prossima scheda.` : `Nel database ha ${a.length} investimenti: ${elenco(a.map(db.nome))}.`, [db.scheda(PM), 'Scheda nel database']),
          WEB(`Nel giugno 2025 ha guidato per Helsing un round da ${r.importo}.`, [r.fonte])],
          parola: ['Round', 'una raccolta di denaro in cui più finanziatori entrano insieme nella stessa azienda.'] }; } },
      { id: 'helsing', cap: 1, da: 444.2, nome: 449.75, brevi: [[444.2, 462.75]], voce: 'Helsing', su: 'Helsing',
        dice: 'oggi la startup Defense Tech europea che ha raccolto più capitali in assoluto',
        breve: 'Helsing è tedesca: fa droni d\'attacco e software militare.',
        fatto: () => { const u = M.usa(M.per('Helsing')).length, r = M.rd('Helsing', '2026-07'); return { h: uno(M.conta(M.per('Helsing').fin).length === 1 && !M.pubblici(M.per('Helsing')).length, `${maiu(num(n('Helsing')))} finanziatori, tutti privati`, generico('Helsing')), k: [PM, LS, GC], p: [
          DB(`${u} finanziatori su ${n('Helsing')} sono statunitensi.`, scheda('Helsing')),
          WEB('Contare i nomi non dice chi possiede di più: Helsing si dichiara in prevalenza di proprietà europea.', [r.fonte]),
          WEB(`Nel luglio 2026 ha raccolto ${r.importo}.`, [r.fonte])],
          parola: ['Valutazione', 'il prezzo attribuito a tutta l\'azienda quando entrano nuovi soldi. I 18 miliardi dell\'episodio sono questo, e l\'azienda non li ha in cassa.'] }; } },
      { id: 'monaco', cap: 1, da: 622.4, nome: 625.4, voce: 'ARX Robotics e Tytan', su: 'ARX Robotics',
        dice: 'altre realtà del settore tra cui Tytan Technologies, ARX Robotics o Quantum Systems',
        breve: 'Hanno sede a Monaco di Baviera, come Helsing. ARX fa robot di terra, Tytan difesa aerea.',
        fatto: () => { const r = M.rd('Tytan Technologies', '2026-02'); return { h: uno(ha('ARX Robotics', NIF), 'Il fondo della NATO è in tutte e due', generico('ARX Robotics')), k: [NIF], p: [
          DB(`ARX Robotics ha ${n('ARX Robotics')} finanziatori registrati${uno(ha('ARX Robotics', NIF), ', e uno è il NATO Innovation Fund', '')}.`, scheda('ARX Robotics')),
          WEB(`Tytan non è ancora nel database. Nel febbraio 2026 ha raccolto ${r.importo}: guidavano ${elenco(r.capofila)}.`, [r.fonte])] }; } },
      { id: 'quantum', cap: 1, da: 659.95, nome: 660.6, brevi: [[659.95, 683.05], [706.6, 723.4]], voce: 'Quantum Systems', su: 'Quantum Systems',
        dice: 'Quantum Systems ha stretto accordi strategici con Airbus', quando: 706.7,
        breve: 'È tedesca e fa droni. Nell\'episodio Airbus e Hensoldt sono suoi partner industriali.',
        fatto: () => { const a = M.rd('Quantum Systems', '2026-07'), b = M.rd('Quantum Systems', '2025-05'), l = N.legame(BEI, 'IN-1239'); return { h: 'I due partner sono anche finanziatori', k: [AIRBUS, HENS], p: [
          WEB(`Airbus ha guidato con altri tre il round da ${a.importo} del luglio 2026. Hensoldt era in quello del maggio 2025.`, [a.fonte, 'Round 2026'], [b.fonte, 'Round 2025']),
          DB(`Il database registra altri ${n('Quantum Systems')} finanziatori, tra privati, aziende e soggetti pubblici.`, scheda('Quantum Systems')),
          ...(ha('Quantum Systems', BEI) && l ? [WEB('Tra questi la Banca europea per gli investimenti, che ha prestato denaro. Un prestito va restituito e non dà quote.', [l.fonte])] : [])] }; } },
      { id: 'iceye', cap: 1, da: 723.5, nome: 728.75, brevi: [[723.5, 743.4]], voce: 'ICEYE', su: 'ICEYE',
        dice: 'in seguito a un\'operazione da 1 miliardo di euro, ICEYE ha raggiunto una valutazione superiore ai 10 miliardi',
        breve: 'È finlandese. Ha satelliti radar usati da civili e da eserciti: in gergo, «dual use».',
        fatto: () => { const r = M.rd('ICEYE', '2026-06'), p = M.pubblici(M.per('ICEYE')).length, s = ha('ICEYE', SOLIDIUM), f = ha('ICEYE', BF); return { h: p ? 'Insieme ai privati ci sono gli Stati' : generico('ICEYE'), k: [GC], p: [
          DB(`Su ${n('ICEYE')} finanziatori, ${num(p).replace('una', 'uno')} ${p === 1 ? 'è pubblico' : 'sono pubblici'}.${s && f ? ' Due sono dello Stato finlandese: Solidium ha comprato quote, Business Finland ha dato soprattutto prestiti, più un contributo.' : ''}`, scheda('ICEYE'), f && [N.legame(BF, 'IN-1235').fonte, 'Fonte sul prestito']),
          WEB('Del miliardo di giugno 2026, 450 milioni sono soldi nuovi per l\'azienda. Il resto è andato a chi ha venduto le proprie quote.', [r.fonte])] }; } },
      { id: 'tekever', cap: 1, da: 807.8, nome: 808.7, brevi: [[807.8, 820.45]], voce: 'Tekever', su: 'Tekever',
        dice: 'Fondata nel 2001, Tekever è sostenuta anche dal NATO Innovation Fund',
        breve: 'È portoghese e fa droni da sorveglianza.',
        fatto: () => { const r = M.rd('Tekever', '2026-09'), s = ha('Tekever', NSSIF); return { h: s ? 'C\'è anche il governo britannico' : generico('Tekever'), k: [NIF], p: [
          DB(`${s ? 'Oltre al fondo della NATO risulta NSSIF, il fondo britannico per la sicurezza nazionale. ' : ''}I finanziatori registrati sono ${n('Tekever')}.`, scheda('Tekever'), s && [M.natura(NSSIF).fonte, 'Chi è NSSIF']),
          WEB(`Nel settembre 2026 ha annunciato un round da 580 milioni di dollari, ancora aperto, guidato da ${elenco(r.capofila.map(x => x === 'UC Investments' ? 'UC Investments (Università della California)' : x))}.`, [r.fonte])] }; } },
      { id: 'comand', cap: 2, da: 864.2, nome: 864.95, voce: 'Comand AI', su: 'Comand AI',
        dice: 'La francese Comand AI, fondata nel 2023, lavora proprio in questa direzione',
        breve: 'Fa software che aiuta i comandi militari a decidere.',
        fatto: () => { const r = M.rd('Comand AI', '2026-06'); return { h: uno(M.conta(M.per('Comand AI').fin).length === 1, `${maiu(num(n('Comand AI')))} fondi privati nel database`, generico('Comand AI')), k: [], p: [
          DB(M.per('Comand AI').fin.some(k => NOMINATI.some(x => x.k === k)) ? `I finanziatori registrati sono ${n('Comand AI')}.` : `Nessuno dei ${n('Comand AI')} è tra quelli nominati nell'episodio.`, scheda('Comand AI')),
          WEB(`Nel giugno 2026 ha raccolto ${r.importo}. Guidava il fondo ${elenco(r.capofila)}; c'era anche Saab, industria svedese della difesa.`, [r.fonte])] }; } },
      { id: 'labrys', cap: 2, da: 882.9, nome: 886.2, voce: 'Labrys Technologies', su: 'Labrys Technologies',
        dice: 'In questo campo, tra le altre, opera anche la britannica Labrys Technologies',
        breve: 'Fa software per coordinare squadre nelle operazioni militari e umanitarie.',
        fatto: () => { const r = M.rd('Labrys Technologies', '2025-06'); return { h: 'Non è ancora nel database', k: [], p: [
          WEB(`Nel giugno 2025 ha raccolto ${r.importo}. Guidava il fondo ${elenco(r.capofila)}, con altri ${num(r.altri.length)} finanziatori.`, [r.fonte])] }; } },
      { id: 'hadean', cap: 2, da: 902.6, nome: 906.9, voce: 'Hadean', su: 'Hadean',
        dice: 'Il nome più significativo in questo ambito è quello della britannica Hadean',
        breve: 'Costruisce mondi virtuali per addestrare i soldati.',
        fatto: () => { const t = ha('Hadean', TENCENT) && ha('Hadean', EPIC), l = N.legame(TENCENT, 'IN-1455'); return { h: t ? 'Ci sono due aziende dei videogiochi' : generico('Hadean'), k: [], p: [
          DB(`${t ? 'Sono Tencent, cinese, ed Epic Games, statunitense. ' : ''}${ha('Hadean', BBB) ? 'C\'è anche la British Business Bank, la banca di sviluppo del governo britannico.' : ''}`, scheda('Hadean')),
          ...(t && l ? [WEB(l.nota.replace('Nel gennaio 2025 aveva', 'Nel gennaio 2025 Tencent aveva'), [l.fonte])] : [])] }; } },
      { id: 'portal', cap: 2, da: 938.3, nome: 942.2, voce: 'Portal Biotech', su: 'Portal Biotech',
        dice: 'il NATO Innovation Fund ha scelto proprio Portal Biotech per il suo primo investimento in questo settore',
        quando: 960, breve: 'Analizza le proteine per riconoscere minacce biologiche.',
        fatto: () => { const r = M.rd('Portal Biotech', '2025-06'); return { h: 'Torna il fondo della NATO', k: [NIF], p: [
          WEB(`Nel giugno 2025 ha guidato con ${elenco(r.capofila.filter(x => x !== 'NATO Innovation Fund'))} un round da ${r.importo}. Portal Biotech non è ancora nel database.`, [r.fonte])] }; } },
      { id: 'milrem', cap: 2, da: 967.9, nome: 971.35, brevi: [[967.9, 976.7]], voce: 'Milrem Robotics', su: 'Milrem Robotics',
        dice: 'Nel campo della robotica terrestre, c\'è invece l\'estone Milrem Robotics',
        breve: 'Fa veicoli cingolati senza pilota.',
        fatto: () => { const s = M.per('Milrem Robotics'), p = MITL_VERIFICATI.proprieta.find(x => x.id === s.id); return { h: 'Il proprietario è negli Emirati', k: ['EDF'], p: [
          WEB(`Dal 2023 la maggioranza dell'azienda è di ${p.proprietario}, un gruppo statale degli ${p.paese}.`, [p.fonte], [F.edge, 'Seconda fonte']),
          DB(`${s.fin.length ? `Ha ${s.fin.length} finanziatori registrati` : 'Non ha finanziatori registrati'}${s.edf ? `, ma ha ${mil(s.edf)} di contributi europei per ${num(s.progetti).replace('una', 'un')} progetti` : ''}.`, scheda('Milrem Robotics'))] }; } },
      { id: 'physicsx', cap: 2, da: 1013.8, nome: 1014.55, voce: 'PhysicsX', su: 'PhysicsX',
        dice: 'La britannica PhysicsX, fondata da due ex ingegneri di Formula 1',
        breve: 'Fa software per progettare più in fretta velivoli e armi.',
        fatto: () => { const t = ha('PhysicsX', TEMASEK), r = M.rd('PhysicsX', '2026-06'), z = [NVIDIA, SIEMENS].filter(k => ha('PhysicsX', k)).map(M.nome); return { h: t ? 'C\'è la società di investimento di Singapore' : generico('PhysicsX'), k: [GC], p: [
          DB(`${t ? 'Temasek è del governo di Singapore. ' : ''}${z.length ? `Ci sono anche aziende come ${elenco(z)}.` : `I finanziatori registrati sono ${n('PhysicsX')}.`}`, scheda('PhysicsX'), t && [M.natura(TEMASEK).fonte, 'Chi è Temasek']),
          WEB(`Nel giugno 2026 Temasek ha guidato un round da ${r.importo}.`, [r.fonte])] }; } }
    ];
  }

  function monta(el, db) {
    const M = modello(db), SC = scene(db, M), BREVE = SC.filter(s => s.brevi).map(s => s.id), TUTTE = SC.map(s => s.id), per = id => SC.find(s => s.id === id);
    const durata = BREVE.reduce((t, id) => t + per(id).brevi.reduce((a, [x, y]) => a + y - x, 0), 0);
    const via = new AbortController(), su = { signal: via.signal };
    // modo: 'breve' | 'intero' | 'leggi'. i = -1: prima della prima scheda (solo 'intero'). viste = schede già incontrate nei giri precedenti.
    const st = { vista: 'inizio', modo: null, lista: BREVE, i: 0, acceso: false, seg: 0, finito: false, audio: 'controllo', forza: null, viste: new Set(), avviso: '' };
    const audio = new Audio(); let blob = null, orologio = 0, attesa = 0;
    audio.preload = 'metadata';

    const tag = k => { const n = M.natura(k).natura; return `<span class="nat nat-${n.replace(' ', '-')}">${NAT[n][0]}</span>`; };
    const conteggio = ks => `<span class="punti" aria-hidden="true">${M.conta(ks).map(([n, c]) => `<i class="nat-${n.replace(' ', '-')}"></i>`.repeat(c)).join('')}</span><span class="conti">${M.conta(ks).map(([n, c]) => `<span class="nat-${n.replace(' ', '-')}">${c} ${NAT[n][c > 1 ? 1 : 0]}</span>`).join(', ')}</span>`;
    const diritti = `<p class="diritti">Audio di <a href="${EPISODIO}" target="_blank" rel="noopener">CRASH</a>, di Andrea Daniele Signorelli e VOIS, usato solo per una prova interna. Prima di pubblicare o condividere questa pagina serve il loro permesso.</p>`;
    const lit = () => st.acceso, corrente = () => per(st.lista[st.i]);
    const $ = s => el.querySelector(s);

    /* ---- Schermata iniziale ---- */
    function inizio() {
      const h = M.per('Helsing');
      el.innerHTML = `<div class="inizio"><div class="apre"><h2>L'episodio che si accende</h2>
        <p class="domanda">Nuove aziende europee fanno droni e software per la guerra. Chi le paga?</p>
        <p class="come">${AUDIO ? 'Ascolta un podcast. Quando senti un nome, si accende' : 'Scorri un episodio di podcast in nove schede. A ogni nome si accende'} una scheda con chi ci mette i soldi.</p>
        <div class="scelte" aria-live="polite"></div></div>
        <div class="esempio" aria-hidden="true"><p class="senti"><span class="onda">${[9, 18, 30, 14, 24, 34, 20, 11, 27, 16].map(v => `<i style="height:${v}px"></i>`).join('')}</span><span>«…è la tedesca <mark>Helsing</mark>»</span></p>
          <div class="lampo"><b>Helsing</b><span>${h.fin.length} finanziatori nel database</span>${conteggio(h.fin)}</div></div></div>`;
      scelte();
    }
    function scelte() {
      const q = $('.scelte'); if (!q) return;
      if (st.audio === 'controllo') q.innerHTML = '<p class="tenue">Cerco l\'audio…</p>';
      else if (st.audio === 'manca') q.innerHTML = `<button type="button" class="forte" data-fai="leggi"><b>Comincia</b><span>${BREVE.length} schede da leggere</span></button><button type="button" class="lieve" data-fai="leggi-tutte"><b>Tutte le schede</b><span>${TUTTE.length} schede</span></button><p class="tenue">Le schede riassumono cosa dice l'episodio di <a href="${EPISODIO}" target="_blank" rel="noopener">CRASH</a>, di Andrea Daniele Signorelli.</p>`;
      else q.innerHTML = `<button type="button" class="forte" data-fai="breve"><b>Ascolta i passaggi sui soldi</b><span>${BREVE.length} schede, ${min(durata)} minuti di audio</span></button>
        <div class="seconde"><button type="button" class="lieve" data-fai="leggi"><b>Leggi senza audio</b><span>${BREVE.length} schede</span></button><button type="button" class="lieve" data-fai="intero"><b>Ascolta l'episodio intero</b><span>${TUTTE.length} schede, ${Math.round((FINE - INIZIO) / 60)} minuti</span></button></div>${diritti}`;
    }

    /* ---- Le schede ---- */
    function impalca() {
      const a = st.modo !== 'leggi';
      el.innerHTML = `<h2 class="piccolo">L'episodio che si accende</h2><div class="palco"><div class="sinistra"><article class="scheda" aria-live="polite"></article>
        ${a ? diritti.replace('</p>', ' I minuti sono quelli del nostro file; la pubblicità all\'inizio e alla fine è saltata.</p>') : `<p class="diritti">Le schede sono una sintesi. Il testo completo è nell'<a href="${EPISODIO}" target="_blank" rel="noopener">episodio</a>.</p>`}
        <div class="lettore" role="group" aria-label="Comandi">${a ? '<div class="riga-audio"><button type="button" class="suona" data-fai="suona"></button><div class="avanza"></div><span class="tempo"></span></div>' : ''}
          <div class="passi"><button type="button" class="lieve" data-fai="indietro">Indietro</button><span class="dove"></span><button type="button" class="forte" data-fai="avanti"></button></div></div>
        <details class="indice"><summary>Tutte le schede di questo giro</summary><div></div></details></div>
        <section class="destra" aria-labelledby="i1-m"><h3 id="i1-m">La mappa dei nomi ${AUDIO ? 'sentiti' : 'incontrati'}</h3><div class="mappa"></div></section></div>`;
      if (st.modo === 'intero') $('.avanza').innerHTML = `<input type="range" min="${INIZIO}" max="${FINE}" step="1" aria-label="Punto dell'episodio">`;
      else if (a) $('.avanza').innerHTML = '<span class="binario"><i></i></span>';
      $('.indice div').innerHTML = CAPITOLI.map((c, q) => { const v = st.lista.map(per).filter(s => s.cap === q); return v.length ? `<h4>${c}</h4><ol>${v.map(s => `<li><button type="button" data-vai="${s.id}">${esc(s.voce)}</button></li>`).join('')}</ol>` : ''; }).join('');
    }
    const par = p => `<p class="dato"><span class="o-${p.o}">${p.o === 'db' ? 'dal database' : 'dal web'}</span> ${esc(p.t)}${(p.f || []).filter(f => f && f[0]).map(f => ' ' + link(f[0], f[1])).join(',')}</p>`;
    function scheda() {
      const q = $('.scheda'); q.classList.toggle('accesa', lit());
      if (st.i < 0) {
        q.innerHTML = `<p class="capitolo">Prima dei soldi</p><h3>Signorelli racconta perché il settore cresce</h3><p class="breve">La prima scheda si accende a ${min(SC[0].nome)}, quando comincia a dire chi paga. «Avanti» ti porta subito lì.</p><p class="parola"><b>Startup:</b> un'azienda giovane che cresce in fretta con i soldi di altri.</p>`;
        return;
      }
      const s = corrente();
      if (!lit()) {
        q.innerHTML = `<p class="capitolo">${CAPITOLI[s.cap]}</p><div class="buio"><span class="onda" aria-hidden="true">${'<i></i>'.repeat(9)}</span><p>${st.avviso ? esc(st.avviso) : 'Ascolta: tra poco senti un nome'}</p></div>`;
        return;
      }
      const f = s.fatto(), z = s.su && M.per(s.su);
      q.innerHTML = `<p class="capitolo">${CAPITOLI[s.cap]}<span> / ${esc(s.voce)}</span></p>
        <blockquote>«${esc(s.dice)}»${st.modo === 'leggi' && st.audio !== 'pronto' ? '' : ` <cite>${min(s.quando || s.da)}</cite>`}</blockquote><p class="breve">${esc(s.breve)}</p>
        <div class="luce"><h3>${esc(f.h)}</h3>
        ${z && z.fin.length ? `<p class="conto"><small>${s.id === 'monaco' ? 'ARX Robotics nel database' : 'Nel database'}</small>${conteggio(z.fin)}</p>` : ''}${f.p.map(par).join('')}
        ${f.parola ? `<p class="parola"><b>${esc(f.parola[0])}:</b> ${esc(f.parola[1])}</p>` : ''}</div>`;
    }

    /* ---- La mappa: a sinistra chi paga (solo i nominati), a destra le startup incontrate ---- */
    const incontrate = () => new Set([...st.viste, ...(st.vista === 'fine' ? st.lista : st.lista.slice(0, st.i + (lit() ? 1 : 0)))]);
    function mappa(fine) {
      const q = $('.mappa'); if (!q) return;
      const v = incontrate(), P = NOMINATI.filter(x => v.has(x.s)), R = M.S.filter(s => v.has(s.s)), qui = st.vista === 'scene' && lit() && st.i >= 0 ? corrente().id : null;
      if (!P.length) { q.innerHTML = '<p class="tenue">I nomi compaiono qui man mano che li senti.</p>'; return; }
      q.innerHTML = `<svg aria-hidden="true"></svg><div class="colonna"><h4>Chi paga</h4><ul class="paga">${P.map(x => {
        const l = M.legami(x.k), a = l.db.filter(s => R.includes(s)), b = l.web.filter(s => R.includes(s)), altre = l.db.length + l.web.length - a.length - b.length, zero = !l.db.length && !l.web.length;
        const testo = [a.length && elenco(a.map(s => s.nome)), b.length && `${elenco(b.map(s => s.nome))} (dal web)`].filter(Boolean).join('; ');
        const nota = zero ? 'nessun legame registrato con queste startup' : fine && altre ? (testo ? `finanzia anche ${altre > 1 ? 'altre ' + num(altre) + ' startup' : 'un\'altra startup'} dell'episodio` : `finanzia ${num(altre)} startup che non hai incontrato`) : fine && x.partner ? 'nell\'episodio è citato come partner' : '';
        return `<li data-k="${x.k}" class="${x.s === qui ? 'nuovo' : ''}"><b>${esc(M.nome(x.k))}</b><small>${tag(x.k)}${M.paese(x.k) ? ', ' + esc(M.paese(x.k)) : ''}</small>${testo ? `<span class="fili">finanzia ${esc(testo)}</span>` : ''}${nota ? `<small class="nota">${esc(nota)}</small>` : ''}</li>`;
      }).join('')}</ul></div><div class="colonna riceve"><h4>Startup</h4>${R.length ? `<ul>${R.map(s => `<li data-s="${esc(s.nome)}" class="${s.s === qui ? 'nuovo' : ''}"><b>${esc(s.nome)}</b>${fine ? (s.fin.length ? `<small>${conteggio(s.fin)}</small>` : `<small>${s.dentro ? `nessun finanziatore nel database${s.edf ? `, ${mil(s.edf)} di contributi europei` : ''}` : 'non è ancora nel database'}</small>`) : ''}</li>`).join('')}</ul>` : '<p class="tenue">Arrivano tra poco.</p>'}</div>`;
      fili();
    }
    function fili() {
      const q = $('.mappa'), svg = q && q.querySelector('svg'); if (!svg) return;
      const o = q.getBoundingClientRect(); let h = '';
      svg.setAttribute('viewBox', `0 0 ${o.width} ${o.height}`);
      q.querySelectorAll('[data-k]').forEach(a => {
        const k = a.dataset.k, l = M.legami(k), A = a.getBoundingClientRect(), n = M.natura(k).natura.replace(' ', '-');
        [[l.db, ''], [l.web, 'web']].forEach(([v, c]) => v.forEach(s => {
          const b = q.querySelector(`[data-s="${CSS.escape(s.nome)}"]`); if (!b) return;
          const B = b.getBoundingClientRect(), x1 = A.right - o.left, y1 = A.top + A.height / 2 - o.top, x2 = B.left - o.left, y2 = B.top + B.height / 2 - o.top, m = (x1 + x2) / 2;
          h += `<path class="nat-${n} ${c} ${a.classList.contains('nuovo') || b.classList.contains('nuovo') ? 'vivo' : ''}" d="M${x1} ${y1}C${m} ${y1} ${m} ${y2} ${x2} ${y2}"/>`;
        }));
      });
      svg.innerHTML = h;
    }

    /* ---- Comandi ---- */
    function comandi() {
      const L = $('.lettore'); if (!L) return;
      const ultimo = st.i === st.lista.length - 1, av = L.querySelector('[data-fai=avanti]');
      av.textContent = ultimo ? 'Vedi chi paga' : 'Avanti'; av.classList.toggle('chiama', st.modo === 'leggi' || st.finito);
      L.querySelector('[data-fai=indietro]').disabled = st.i <= 0;
      $('.dove').textContent = st.i < 0 ? '' : `${st.i + 1} di ${st.lista.length}`;
      const b = $('.suona'); if (b) { b.textContent = st.finito ? 'Riascolta' : audio.paused ? 'Ascolta' : 'Pausa'; b.disabled = !!st.avviso; }
      el.querySelectorAll('[data-vai]').forEach(x => st.i >= 0 && x.dataset.vai === st.lista[st.i] ? x.setAttribute('aria-current', 'true') : x.removeAttribute('aria-current'));
      tempo();
    }
    function tempo() {
      const t = audio.currentTime, q = $('.tempo'); if (!q) return;
      if (st.modo === 'intero') { q.textContent = min(t); const r = $('.avanza input'); if (r && document.activeElement !== r || !audio.paused) { r.value = t; r.setAttribute('aria-valuetext', min(t)); } return; }
      const B = corrente().brevi; let fatto = 0, tot = 0;
      B.forEach(([a, b], j) => { tot += b - a; fatto += j < st.seg ? b - a : j === st.seg ? Math.max(0, Math.min(b - a, t - a)) : 0; });
      $('.binario i').style.width = (st.finito ? 100 : fatto / tot * 100) + '%';
      q.textContent = min(Math.max(0, tot - (st.finito ? tot : fatto)));
    }
    const tutto = () => { scheda(); mappa(); comandi(); };
    function accendi() { if (!st.acceso) { st.acceso = true; scheda(); mappa(); } }
    function suona() { const p = audio.play(); if (p) p.catch(() => { if (!via.signal.aborted && st.modo !== 'leggi') { accendi(); comandi(); } }); }

    function batti() {
      if (audio.paused || audio.seeking || st.vista !== 'scene' || st.modo === 'leggi') return;
      const t = audio.currentTime;
      if (st.modo === 'breve') {
        const s = corrente(), [, b] = s.brevi[st.seg];
        if (t >= s.nome) accendi();
        if (t >= b) {
          if (st.seg < s.brevi.length - 1) { st.seg++; audio.currentTime = s.brevi[st.seg][0]; }
          else { st.finito = true; audio.pause(); accendi(); comandi(); }
        }
      } else {
        if (t >= FINE) { audio.pause(); return fine(); }
        let i = -1; SC.forEach((s, j) => { if (t >= s.nome) i = j; });
        if (st.forza !== null) { if (t >= SC[st.forza].da - 1 && t < SC[st.forza].nome) i = st.forza; else st.forza = null; }
        if (i !== st.i) { st.i = i; st.acceso = i >= 0; tutto(); }
      }
      tempo();
    }

    /* Alcuni server semplici non permettono di saltare dentro un file: in quel caso lo si scarica intero, una volta. */
    async function prepara() {
      const s = audio.seekable; if (s.length && s.end(s.length - 1) >= FINE) return true;
      st.avviso = 'Scarico l\'audio (23 MB)…'; tutto();
      try {
        const r = await fetch(AUDIO, su); if (!r.ok) throw new Error('HTTP ' + r.status);
        blob = URL.createObjectURL(await r.blob()); if (via.signal.aborted) { URL.revokeObjectURL(blob); return false; }
        await new Promise((ok, no) => { audio.addEventListener('loadedmetadata', ok, { once: true }); audio.addEventListener('error', no, { once: true }); audio.src = blob; });
        st.avviso = ''; return true;
      } catch (e) { st.avviso = ''; if (!via.signal.aborted) senzaAudio(); return false; }
    }
    function senzaAudio() {
      st.audio = 'manca';
      if (st.vista === 'inizio') return scelte();
      if (st.vista !== 'scene' || st.modo === 'leggi') return;
      audio.pause(); st.modo = 'leggi'; st.i = Math.max(0, st.i); st.acceso = true; st.finito = false; impalca(); tutto();
    }

    async function parti(modo, lista) {
      Object.assign(st, { vista: 'scene', modo, lista, i: modo === 'intero' ? -1 : 0, acceso: modo === 'leggi', seg: 0, finito: false, forza: null, avviso: '' });
      impalca(); tutto(); inAlto(true);
      if (modo === 'leggi') return;
      if (!await prepara() || st.modo !== modo || st.vista !== 'scene') return;
      audio.currentTime = modo === 'breve' ? corrente().brevi[0][0] : INIZIO; suona(); tutto();
    }
    function vaiA(i) {
      st.i = i; st.seg = 0; st.finito = false; st.acceso = st.modo !== 'breve';
      if (st.modo === 'breve') audio.currentTime = corrente().brevi[0][0];
      if (st.modo === 'intero') { st.forza = i; audio.currentTime = corrente().da; }
      tutto(); inAlto(); if (st.modo !== 'leggi' && !st.avviso) suona();
    }
    // La scheda torna in vista se è uscita dallo schermo.
    function inAlto(fuoco) {
      const q = $('.scheda') || $('.testa'); if (fuoco) { q.tabIndex = -1; q.focus({ preventScroll: true }); }
      const y = q.getBoundingClientRect().top, m = parseFloat(getComputedStyle(q).scrollMarginTop) || 0;
      if (y < m || y > innerHeight * .5) q.scrollIntoView({ block: 'start' });
    }

    /* ---- Finale ---- */
    function fine() {
      audio.pause(); st.vista = 'fine'; st.lista.forEach(i => st.viste.add(i));
      const D = M.dentro, v = st.viste, R = D.filter(s => v.has(s.s)), pub = D.filter(s => M.pubblici(s).length), usa = D.filter(s => M.usa(s).length), altre = TUTTE.filter(i => !v.has(i)), nonViste = M.S.filter(s => !v.has(s.s));
      const tra = a => { const x = a.filter(s => R.includes(s)); return !x.length ? '' : altre.length ? ` Tra quelle che hai incontrato: ${elenco(x.map(s => s.nome))}.` : ` Sono ${elenco(x.map(s => s.nome))}.`; };
      const l = N.legame(BEI, 'IN-1239'), mr = M.per('Milrem Robotics');
      const modi = [M.per('Helsing').fin.includes(GC) && ['Quota', 'General Catalyst ha comprato una parte di Helsing.'], l && M.per('Quantum Systems').fin.includes(BEI) && ['Prestito', 'La Banca europea per gli investimenti ha dato a Quantum Systems soldi da restituire.'], mr.edf && ['Contributo', 'L\'Unione europea paga progetti di Milrem, senza averne quote.']].filter(Boolean);
      el.innerHTML = `<div class="fine"><h2 class="piccolo">L'episodio che si accende</h2><h3 class="testa">Quindi, chi paga?</h3>
        <ol class="frasi"><li><h4>Pagano privati e Stati</h4><p>${maiu(num(pub.length))} startup su ${num(D.length)} hanno almeno un finanziatore pubblico nel database.${esc(tra(pub))}</p></li>
          <li><h4>Alcuni finanziatori vengono dagli Stati Uniti</h4><p>${maiu(num(usa.length))} startup su ${num(D.length)} ne hanno almeno uno nel database.${esc(tra(usa))}</p></li>
          <li><h4>Si paga in modi diversi</h4><dl>${modi.map(([a, b]) => `<div><dt>${a}</dt><dd>${esc(b)}</dd></div>`).join('')}</dl></li></ol>
        <section class="nomi"><h3>Chi hai ${AUDIO ? 'sentito nominare' : 'incontrato'}</h3><p class="guida">Nell'ordine dell'episodio. <span class="chiave">Linea piena: dal database.</span> <span class="chiave web">Linea tratteggiata: dal web, non ancora nel database.</span> I quadratini e i punti contano i finanziatori di ogni startup nel database.</p><div class="mappa"></div>
        ${nonViste.length ? `<p class="altre"><b>Le altre dell'episodio:</b> ${esc(elenco(nonViste.map(s => s.nome)))}.</p>` : ''}</section>
        <p class="limite"><b>Cosa non sappiamo:</b> quanto ha messo ciascuno e quando. Il database registra chi paga, e un legame che manca può esistere lo stesso. Le ${num(D.length)} startup del conteggio sono quelle dell'episodio già presenti nel database.</p>
        <div class="uscite"><a class="forte" href="#2"><b>Segui i soldi</b><span>Scegli una startup e vedi tutti i suoi finanziatori</span></a>${altre.length ? `<button type="button" class="lieve" data-fai="altre"><b>Leggi le altre ${num(altre.length)} schede</b><span>Le startup che mancano</span></button>` : ''}<button type="button" class="lieve" data-fai="capo"><b>Ricomincia</b></button></div></div>`;
      mappa(true); const t = $('.testa'); t.tabIndex = -1; t.focus({ preventScroll: true }); inAlto();
      scrollTo(0, 0);
    }

    function clic(e) {
      const b = e.target.closest('button'); if (!b || b.disabled) return;
      if (b.dataset.vai) { $('.indice').open = false; return vaiA(st.lista.indexOf(b.dataset.vai)); }
      switch (b.dataset.fai) {
        case 'breve': return void parti('breve', BREVE);
        case 'intero': return void parti('intero', TUTTE);
        case 'leggi': return void parti('leggi', BREVE);
        case 'leggi-tutte': return void parti('leggi', TUTTE);
        case 'altre': return void parti('leggi', TUTTE.filter(i => !st.viste.has(i)));
        case 'capo': st.viste.clear(); st.vista = 'inizio'; inizio(); scrollTo(0, 0); { const f = $('.scelte button'); if (f) f.focus({ preventScroll: true }); } return;
        case 'avanti': return st.i === st.lista.length - 1 ? fine() : vaiA(st.i + 1);
        case 'indietro': return vaiA(Math.max(0, st.i - 1));
        case 'suona':
          if (!audio.paused) { audio.pause(); accendi(); return; }
          if (st.finito) return vaiA(st.i);
          return suona();
      }
    }
    el.addEventListener('click', clic, su);
    el.addEventListener('input', e => { if (e.target.type === 'range') { st.forza = null; audio.currentTime = +e.target.value; let i = -1; SC.forEach((s, j) => { if (+e.target.value >= s.nome) i = j; }); if (i !== st.i) { st.i = i; st.acceso = i >= 0; tutto(); } $('.tempo').textContent = min(+e.target.value); } }, su);
    ['play', 'pause'].forEach(x => audio.addEventListener(x, () => { if (st.vista === 'scene') comandi(); }, su));
    audio.addEventListener('loadedmetadata', () => { if (st.audio !== 'pronto') { st.audio = 'pronto'; scelte(); } }, su);
    audio.addEventListener('error', () => { if (!st.avviso) senzaAudio(); }, su);
    attesa = setTimeout(() => { if (st.audio === 'controllo') { st.audio = 'manca'; scelte(); } }, 6000);
    orologio = setInterval(batti, 50);
    const ro = new ResizeObserver(fili); ro.observe(el);
    inizio(); if (AUDIO) audio.src = AUDIO; else senzaAudio();

    return () => { via.abort(); clearInterval(orologio); clearTimeout(attesa); ro.disconnect(); audio.pause(); audio.removeAttribute('src'); audio.load(); if (blob) URL.revokeObjectURL(blob); };
  }
  MITL.idea({ n: 1, titolo: 'L\'episodio che si accende', verbo: AUDIO ? 'Ascolti' : 'Scorri', monta });
})();
