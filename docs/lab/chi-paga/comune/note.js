/* Decisioni comuni alle cinque idee (20/12/2026). Va caricato dopo mitl.js e verificati.js.
   Principio: in pagina si mostra il valore corretto, con una nota visibile e il link alla fonte. Il database non si tocca.
   Le correzioni portano il valore che il database aveva il 13/12/2026 (valoreDb): se nel database cambia, vince il database. */
(function () {
  const U = {
    qsBanche: 'https://www.eib.org/en/press/all/2026-057-quantum-systems-secures-new-european-financing-package-to-scale-the-future-of-unmanned-technologies',
    qsC: 'https://quantum-systems.com/us/news/quantum-systems-raises-euro160m/',
    qsD: 'https://quantum-systems.com/us/news/quantum-systems-raises-1-2bn-series-d-to-accelerate-growth-and-scale-software-defined-autonomous-systems-across-air-land-and-sea/',
    apfit: 'https://quantum-systems.com/news/quantum-systems-inc-receives-funding-from-us-dod/',
    iceyeE: 'https://www.iceye.com/newsroom/press-releases/iceye-and-general-catalyst-partner-to-redefine-space-based-intelligence-in-europe',
    bgk: 'https://vincizasi.pl/en/',
    nif: 'https://www.nif.fund/about/',
    bei: 'https://www.eib.org/en/about/governance-and-structure/shareholders/index',
    nssif: 'https://www.nssif.gov.uk/about-us/your-questions-answered',
    nventures: 'https://www.physicsx.ai/resources/physicsx-announces-extension-to-series-b-round',
    tcapital: 'https://www.bvkap.de/the-bvk/members/member-details/user/deutsche-telekom-capital-partners-management-gmbh',
    esg: 'https://multiples.vc/private-comps/quantum-systems',
    temasek: 'https://www.temasek.com.sg/en/about-us/faqs'
  };
  const pub = (nota, fonte) => ({ natura: 'pubblico', nota, fonte });
  const pri = (nota, fonte) => ({ natura: 'privato', nota: nota || null, fonte: fonte || null });
  const az = (nota, fonte) => ({ natura: 'azienda', nota: nota || null, fonte: fonte || null });
  const manca = (paese, fonte) => ({ paese, motivo: 'manca', valoreDb: null, fonte });
  const diverso = (paese, valoreDb, nota, fonte) => ({ paese, motivo: 'diverso', valoreDb, nota, fonte });

  const N = window.MITL_NOTE = {
    verificatoIl: '2026-12-20',

    /* Chi e' l'investitore. Senza fonte: fondo di investimento o impresa la cui natura e' evidente.
       'misto' e' previsto ma oggi nessuno lo usa. Un ID che manca e' 'non classificato': si scrive cosi', non si indovina. */
    natura: {
      // pubblici
      'IV-0405': pub('Fondo con i soldi di oltre venti governi della NATO', U.nif),
      'IV-0195': pub('Banca di proprietà dei 27 Stati dell\'Unione europea', U.bei),
      'IV-0632': pub('Banca pubblica tedesca: 80% dello Stato federale, 20% dei Länder', 'https://www.kfw.de/About-KfW/Newsroom/Press-Material/Zahlen-und-Fakten/Fact-and-figures.html'),
      'IV-0061': pub('Fondo del Land della Baviera, tramite la banca pubblica LfA', 'https://bayernkapital.de/en/bayern-kapital/history-bayern-kapital/'),
      'IV-0086': pub('Banca pubblica francese, controllata dallo Stato e dalla Caisse des Dépôts', 'https://www.bpifrance.fr/investor-relation'),
      'IV-0092': pub('Agenzia dello Stato finlandese', 'https://www.businessfinland.fi/en/connection-and-support/frequently-asked-questions/business-finland/who-owns-business-finland/'),
      'IV-0649': pub('Società interamente dello Stato finlandese', 'https://www.solidium.fi/en/company/'),
      'IV-0665': pub('Fondo del gruppo BGK, la banca pubblica polacca di sviluppo (vedi legami)', U.bgk),
      'IV-0401': pub('Fondo del governo britannico', U.nssif),
      'IV-0688': pub('Banca di sviluppo del governo britannico', 'https://www.british-business-bank.co.uk/about/who-we-are/corporate-structure'),
      'IV-0748': pub('Società di investimento del governo di Singapore', U.temasek),
      'IV-0567': pub('Ministero: qui come cliente, non come investitore (vedi legami)', U.apfit),
      'IV-0140': pub('Società pubblica canadese che investe i contributi per le pensioni', 'https://www.cppinvestments.com/faqs/'),
      'IV-0105': pub('Società di Cassa Depositi e Prestiti (70%) e Invitalia (30%)', 'https://www.cdpventurecapital.it/it/chi_siamo.page'),
      'IV-0457': pub('Fondo sovrano del Qatar', 'https://www.qia.qa/en/Careers/Pages/default.aspx'),
      // grandi imprese e loro bracci di investimento
      'IV-0641': az('Holding tedesca di partecipazioni', 'https://www.porsche-se.com/en/media/press-releases/detail/porsche-se-acquires-stake-in-quantum-systems'),
      'IV-0653': az('Braccio di investimento di Deutsche Telekom', U.tcapital),
      'IV-0626': az('Azienda tedesca di elettronica per la difesa', U.esg),
      'IV-0349': az('Gruppo quotato; il ministero dell\'Economia italiano ha il 30,2%', 'https://www.leonardo.com/en/investors/stock-info/shareholders-base'),
      'IV-0734': az('Braccio di investimento di Nvidia', U.nventures),
      'IN-0375': az(), 'IV-0699': az(), 'IN-0271': az(), 'IV-0744': az(),
      'IN-0461': az(), 'IN-0263': az(), 'IN-1329': az(), 'IN-1289': az(),
      // privati
      'IV-0162': pri('Banca quotata in Borsa. Nel database è registrata come fondo pubblico', 'https://investor-relations.db.com/share/shareholder-structure'),
      'IV-0642': pri('Società di investimento fondata da Daniel Ek', 'https://helsing.ai/newsroom/helsing-raises-euro209m-series-b-to-bolster-defence-ai-capabilities-for-democracies'),
      'IV-0363': pri('Fondo di venture capital', 'https://www.luxcapital.com/contact'),
      'IV-0006': pri(), 'IV-0228': pri(), 'IV-0354': pri(), 'IV-0064': pri(), 'IV-0246': pri(), 'IV-0053': pri(),
      'IV-0265': pri(), 'IV-0168': pri(), 'IV-0611': pri(), 'IV-0636': pri(), 'IV-0077': pri(), 'IV-0352': pri(),
      'IV-0167': pri(), 'IV-0501': pri(), 'IV-0622': pri(), 'IV-0661': pri(), 'IV-0051': pri(), 'IV-0268': pri(),
      'IV-0144': pri(), 'IV-0664': pri(), 'IV-0519': pri(), 'IV-0473': pri(), 'IV-0431': pri(), 'IV-0452': pri(),
      'IV-0205': pri(), 'IV-0334': pri(), 'IV-0225': pri(), 'IV-0191': pri(), 'IV-0506': pri(), 'IV-0674': pri(),
      'IV-0698': pri(), 'IV-0276': pri(), 'IV-0227': pri(), 'IV-0078': pri(), 'IV-0672': pri(), 'IV-0545': pri(),
      'IV-0271': pri(), 'IV-0738': pri(), 'IV-0529': pri(), 'IV-0324': pri(), 'IV-0685': az('Braccio di investimento di Booz Allen Hamilton', 'https://www.washingtontechnology.com/companies/2026/03/booz-allens-venture-arm-goes-across-pond-its-newest-investment/412045/')
    },
    /* Solo per nomi dei round senza ID nel database. */
    naturaNomi: {
      'Tesi': pub('Società di investimento dello Stato finlandese', 'https://tesi.fi/en/about-tesi/'),
      'Keva': pub('Ente pubblico finlandese per le pensioni dei dipendenti pubblici', 'https://www.keva.fi/en/this-is-keva/administration/'),
      'UC Investments': pub('Ufficio che investe i fondi dell\'Università della California', 'https://www.ucop.edu/investment-office/index.html'),
      'Ilmarinen': pri('Assicurazione pensionistica finlandese, di proprietà dei clienti', 'https://www.ilmarinen.fi/en/about-ilmarinen/'),
      'Noteus': pri('Fondo di investimento con sede a Parigi', 'https://pitchbook.com/profiles/investor/572475-34'),
      'Blossom Capital': pri('Fondo di venture capital', 'https://www.comand.ai/news/comand-ai-raises-%E2%82%AC32-million-series-a-to-scale-ai-native-command-and-control-platform-across-nato'),
      'Earlybird': pri('Fondo di venture capital', 'https://earlybird.com/'),
      'Armira': pri('Fondo di investimento', 'https://www.tytan-technologies.com/blog-posts/tytan-raises-30-mio'),
      'Bullhound Capital': pri('Società di investimento del gruppo GP Bullhound', 'https://quantum-systems.com/us/partners-and-investors/'),
      'Peter Thiel': pri('Una persona, non un fondo', U.qsC),
      'Peter Sarlin': pri('Una persona, non un fondo', U.iceyeE)
    },

    /* 'più Paesi' non e' un Paese: si mostra a parte e non si conta tra i Paesi. */
    paesi: {
      'IV-0405': diverso('più Paesi', 'Belgium', 'Fondo di oltre venti Paesi della NATO, con sede nei Paesi Bassi', U.nif),
      'IV-0195': diverso('più Paesi', 'Luxembourg', 'Ha sede in Lussemburgo, ma appartiene ai 27 Stati dell\'Unione europea', U.bei),
      'IV-0401': diverso('Regno Unito', 'Australia', 'È un fondo del governo britannico', U.nssif),
      'IV-0268': diverso('Portogallo', 'Spain', 'Ha sede a Lisbona', 'https://iberiscapital.com/'),
      'IV-0664': diverso('Regno Unito', 'United States', 'Ha sede a Londra e un ufficio negli Emirati', 'https://pitchbook.com/profiles/investor/222269-59'),
      'IV-0665': diverso('Polonia', 'France', 'In ICEYE ha investito Vinci del gruppo polacco BGK, non il gruppo francese delle costruzioni', U.iceyeE),
      'IV-0642': manca('Svezia', 'https://primamateria.com/privacy-policy/'),
      'IV-0053': manca('Regno Unito', 'https://www.balderton.com/contact/'),
      'IV-0168': manca('Germania', 'https://www.dtcp.capital/legal-notice'),
      'IV-0611': manca('Germania', 'https://www.suasnews.com/2021/05/quantum-systems-raises-growth-funding-from-10x-group/'),
      'IV-0626': manca('Germania', U.esg),
      'IV-0653': manca('Germania', 'https://www.t.capital/imprint/'),
      'IV-0167': manca('Stati Uniti', 'https://www.draper.vc/contact'),
      'IV-0622': manca('Stati Uniti', 'https://pitchbook.com/profiles/investor/54079-75'),
      'IV-0144': manca('Stati Uniti', 'https://crescentcove.com/about/'),
      'IV-0519': manca('Austria', 'https://www.speedinvest.com/legal/imprint'),
      'IV-0473': manca('Germania', 'https://robincap.com/robinerichaak'),
      'IV-0205': manca('Polonia', 'https://expeditionsfund.com/about'),
      'IV-0506': manca('Polonia', 'https://www.cbinsights.com/investor/shape-vc'),
      'IV-0674': manca('Stati Uniti', 'https://www.av.vc/about'),
      'IV-0698': manca('Regno Unito', 'https://www.joinef.com/contact/'),
      'IV-0699': manca('Stati Uniti', 'https://www.epicgames.com/site/about'),
      'IV-0363': manca('Stati Uniti', 'https://www.luxcapital.com/contact'),
      'IV-0672': manca('Stati Uniti', 'https://www.adventinternational.com/contact-us/'),
      'IV-0748': manca('Singapore', U.temasek),
      'IV-0734': manca('Stati Uniti', 'https://pitchbook.com/profiles/investor/530775-73'),
      'IV-0349': manca('Italia', 'https://www.leonardo.com/en/investors/stock-info/shareholders-base')
    },

    /* uso 'escludi': non si conta tra i finanziatori e non entra negli incroci; si mostra a parte con la nota.
       uso 'nota': si conta, ma la nota sta accanto al nome. forma: acquisto, prestito, contributo, quota, incerta.
       anche: seconda forma, se lo stesso finanziatore ha pagato in due modi. */
    legami: [
      { da: 'IV-0567', a: 'IN-1239', uso: 'escludi', forma: 'acquisto', nota: 'Il ministero della Difesa statunitense ha finanziato nel 2023 l\'acquisto dei droni dell\'azienda (programma APFIT). È un cliente: non risulta che abbia comprato quote.', fonte: U.apfit },
      { da: 'IV-0665', a: 'IN-1235', uso: 'nota', forma: 'quota', mostraCome: 'Vinci (gruppo BGK)', nota: 'Nel database è collegato il gruppo francese delle costruzioni. Il comunicato di ICEYE indica invece Vinci del gruppo BGK, la banca pubblica polacca di sviluppo.', fonte: U.iceyeE },
      { da: 'IV-0195', a: 'IN-1239', uso: 'nota', forma: 'prestito', nota: 'Prestiti, non quote: fino a 10 milioni di euro nel 2021 e 70 milioni nel febbraio 2026.', fonte: U.qsBanche },
      { da: 'IV-0632', a: 'IN-1239', uso: 'nota', forma: 'prestito', anche: 'quota', nota: 'Ha fatto due cose: ha partecipato al prestito da 150 milioni di euro del febbraio 2026 e, con la controllata KfW Capital, ha comprato quote.', fonte: U.qsBanche },
      { da: 'IV-0162', a: 'IN-1239', uso: 'nota', forma: 'prestito', nota: 'Ha partecipato al prestito da 150 milioni di euro del febbraio 2026, con la BEI, Commerzbank e KfW. Non abbiamo trovato quote.', fonte: U.qsBanche },
      { da: 'IV-0092', a: 'IN-1235', uso: 'nota', forma: 'prestito', anche: 'contributo', nota: 'Finanziamento pubblico per ricerca e sviluppo, annunciato nel 2025: 35,4 milioni di euro di prestiti e 5,7 di contributi. Non è l\'acquisto di una quota.', fonte: 'https://www.businessfinland.fi/en/whats-new/press-releases/2025/business-finland-grants-funding-to-iceye/' },
      { da: 'IN-0375', a: 'IN-1455', uso: 'nota', forma: 'quota', nota: 'Nel gennaio 2025 aveva il 5% e Hadean cercava investitori per sostituirla. Non abbiamo trovato conferma dell\'uscita.', fonte: 'https://www.telegraph.co.uk/business/2025/01/11/chinese-tech-giant-tencent-divest-stake-british-defence/' },
      { da: 'IV-0734', a: 'IN-1461', uso: 'nota', forma: 'quota', stessoGruppo: 'IN-0271', nota: 'È il braccio di investimento di Nvidia, che il database elenca anche a parte: due nomi, un solo gruppo.', fonte: U.nventures },
      { da: 'IV-0276', a: 'IN-1289', uso: 'nota', forma: 'incerta', nota: 'L\'unica traccia che abbiamo trovato è un prestito per l\'acquisto di Hensoldt da parte del fondo KKR, prima della quotazione in Borsa.', fonte: 'https://www.unquote.com/dach/official-record/3023661/kkr-sells-minority-stake-in-hensoldt' }
    ],

    /* Round verificati in piu' rispetto a verificati.js, stesso formato. */
    round: [
      { azienda: 'PhysicsX', id: 'IN-1461', data: '2026-06-08', importo: '300 milioni di dollari', valutazione: 'circa 2,4 miliardi di dollari', capofila: ['Temasek'], altri: ['M&G Investments', 'Intrepid Growth Partners', 'Applied Materials', 'Atomico', 'General Catalyst', 'July Fund', 'NGP', 'NVIDIA', 'Radius', 'Siemens'], fonte: 'https://www.physicsx.ai/resources/physicsx-announces-300m-series-c-to-accelerate-physics-ai-for-industrial-engineering' },
      { azienda: 'ARX Robotics', id: 'IN-1230', data: '2025-07-31', importo: '11 milioni di euro', valutazione: null, capofila: ['Speedinvest'], altri: ['HV Capital', 'Heliad'], fonte: 'https://www.arx-robotics.com/article/arx-robotics-extends-series-a-by-eu11m' },
      { azienda: 'Tekever', id: 'IN-1241', data: '2026-09-23', importo: '580 milioni di dollari (raccolta ancora aperta, incassata in gran parte)', valutazione: '6,4 miliardi di dollari', capofila: ['UC Investments', 'Baillie Gifford'], altri: ['Merlyn Advisors', 'Crescent Cove', 'Ventura Capital', 'Iberis Capital'], fonte: 'https://www.tekever.com/news/tekever-raises-us580-million-reaching-us6-4-billion-valuation-in-series-d-round-led-by-uc-investments-and-baillie-gifford/' },
      { azienda: 'Comand AI', id: 'IN-1232', data: '2026-06-17', importo: '32 milioni di euro', valutazione: null, capofila: ['Blossom Capital'], altri: ['Saab', 'Expeditions'], fonte: 'https://www.comand.ai/news/comand-ai-raises-%E2%82%AC32-million-series-a-to-scale-ai-native-command-and-control-platform-across-nato' },
      { azienda: 'Hadean', id: 'IN-1455', data: '2026-03-11', importo: 'importo non dichiarato', valutazione: null, capofila: [], altri: ['Booz Allen Ventures', 'British Business Bank', 'Twin Track Ventures', 'Entrepreneurs First'], fonte: 'https://hadean.com/news/hadean-secures-acceleration-funding-to-fuel-ambitions-as-the-uks-next-defence-dual-use-tech-unicorn/' },
      { azienda: 'ICEYE', id: 'IN-1235', data: '2025-12-05', importo: '200 milioni di euro, di cui 150 milioni di capitale nuovo', valutazione: '2,4 miliardi di euro', capofila: ['General Catalyst'], altri: ['A.P. Moller Holding', 'Bpifrance', 'Vinci (gruppo BGK)', 'RiO Family Office', 'Solidium', 'Ilmarinen', 'European Tech Collective', 'Keva', 'Lifeline Ventures', 'Tesi', 'Varma', 'Peter Sarlin'], fonte: U.iceyeE },
      { azienda: 'Helsing', id: 'IN-0723', data: '2025-06-17', importo: '600 milioni di euro', valutazione: null, capofila: ['Prima Materia'], altri: ['Lightspeed', 'Accel', 'Plural', 'General Catalyst', 'Saab', 'BDT & MSD Partners'], fonte: 'https://helsing.ai/newsroom/helsing-raises-eur600m-to-invest-in-european-technological-sovereignty' },
      { azienda: 'Quantum Systems', id: 'IN-1239', data: '2025-05-06', importo: '160 milioni di euro', valutazione: null, capofila: ['Balderton'], altri: ['Hensoldt', 'Airbus', 'Bullhound Capital', 'LP&E', 'HV Capital', 'Project A', 'Peter Thiel', 'DTCP', 'Omnes Capital', 'Airbus Ventures', 'Porsche SE', 'Notion Capital'], fonte: U.qsC }
    ],
    /* Nomi che mancano in due round di verificati.js. Chiave: azienda|data. */
    integrazioni: {
      'Quantum Systems|2026-07-02': { altri: ['BOND', 'Fidelity Management & Research Company', 'Wellington Management', 'A.P. Moller Holding', 'Elephant Lake Ventures', 'Balderton', 'HV Capital'], fonte: U.qsD },
      'Portal Biotech|2025-06-30': { altri: ['SCVC', 'Pillar VC', '8VC', 'Amino Collective', 'Outsized', 'We Venture Capital', 'British Business Bank', 'WS Investment Company'], fonte: 'https://www.globenewswire.com/news-release/2025/06/30/3107673/0/en/portal-biotech-raises-35-million-series-a-leveraging-ai-to-deliver-the-world-s-first-full-length-single-molecule-protein-sequencer.html' }
    },

    /* Nome usato nei round -> ID. Un nome che manca qui resta senza collegamento. */
    nomi: {
      'General Atlantic': 'IV-0227', 'Solidium': 'IV-0649', 'Lifeline Ventures': 'IV-0352', 'Nokia': 'IN-0263',
      'Qatar Investment Authority': 'IV-0457', 'TCV': 'IV-0545', 'Blackstone': 'IV-0078', 'Airbus': 'IN-0461',
      'Temasek': 'IV-0748', 'NVIDIA': 'IN-0271', 'Siemens': 'IV-0744', 'Speedinvest': 'IV-0519', 'Advent': 'IV-0672', 'Lightspeed': 'IV-0354', 'Iconiq': 'IV-0271',
      'JPMorganChase': 'IV-0324', 'CPP Investments': 'IV-0140', 'General Catalyst': 'IV-0228', 'Plural': 'IV-0738',
      'StepStone': 'IV-0529', 'NATO Innovation Fund': 'IV-0405', '10x Group': 'IV-0611', 'Project A': 'IV-0452',
      'Expeditions Fund': 'IV-0205', 'Expeditions': 'IV-0205', 'Baillie Gifford': 'IV-0051', 'Crescent Cove': 'IV-0144',
      'Ventura Capital': 'IV-0664', 'Iberis Capital': 'IV-0268', 'Saab': 'IN-1329', 'Booz Allen Ventures': 'IV-0685',
      'British Business Bank': 'IV-0688', 'Entrepreneurs First': 'IV-0698', 'Bpifrance': 'IV-0086',
      'Vinci (gruppo BGK)': 'IV-0665', 'Prima Materia': 'IV-0642', 'Accel': 'IV-0006', 'BDT & MSD Partners': 'IV-0064',
      'Balderton': 'IV-0053', 'Hensoldt': 'IN-1289', 'HV Capital': 'IV-0265', 'DTCP': 'IV-0168', 'Omnes Capital': 'IV-0431',
      'Porsche SE': 'IV-0641', 'Notion Capital': 'IV-0636', '8VC': 'IV-0003',
      'Fidelity Management & Research Company': 'IV-0795', 'Wellington Management': 'IV-0757'
    },
    /* Somiglianze da NON collegare. */
    nomiDaNonCollegare: {
      'Disruptive': 'IV-0165 è «Disruptive Technologies Innovation Fund»: nome diverso, identità non provata',
      'D3': 'IN-1787 è «D3 Applied Tech Sl», un\'azienda e non un fondo',
      'AlbionVC': 'IV-0762 è Albion River, altra società',
      'A.P. Moller Holding': 'IV-0727 è Maersk, società distinta dello stesso gruppo',
      'Goldman Sachs Alternatives': 'il database ha due schede Goldman Sachs e nessuna corrisponde con certezza',
      'BOND': 'IV-0083 «Bond» non ha dati che provino che sia lo stesso fondo',
      'Peter Thiel': 'PER-0041 è una persona, non un investitore registrato'
    },

    /* db.paese() restituisce nomi inglesi: qui la versione italiana. */
    paesiIt: {
      'United States': 'Stati Uniti', 'United Kingdom': 'Regno Unito', 'Germany': 'Germania', 'France': 'Francia', 'Italy': 'Italia',
      'Spain': 'Spagna', 'Portugal': 'Portogallo', 'Finland': 'Finlandia', 'Sweden': 'Svezia', 'Denmark': 'Danimarca', 'Norway': 'Norvegia',
      'Estonia': 'Estonia', 'Latvia': 'Lettonia', 'Lithuania': 'Lituania', 'Poland': 'Polonia', 'Austria': 'Austria', 'Belgium': 'Belgio',
      'Netherlands': 'Paesi Bassi', 'The Netherlands': 'Paesi Bassi', 'Luxembourg': 'Lussemburgo', 'Ireland': 'Irlanda', 'Switzerland': 'Svizzera',
      'Greece': 'Grecia', 'Romania': 'Romania', 'Bulgaria': 'Bulgaria', 'Czechia': 'Cechia', 'Slovakia': 'Slovacchia', 'Slovenia': 'Slovenia',
      'Croatia': 'Croazia', 'Hungary': 'Ungheria', 'Cyprus': 'Cipro', 'Ukraine': 'Ucraina', 'Turkey': 'Turchia', 'Israel': 'Israele',
      'China': 'Cina', 'People\'s Republic of China': 'Cina', 'Hong Kong': 'Hong Kong', 'Taiwan': 'Taiwan', 'Japan': 'Giappone', 'South Korea': 'Corea del Sud',
      'India': 'India', 'Singapore': 'Singapore', 'Australia': 'Australia', 'New Zealand': 'Nuova Zelanda', 'Canada': 'Canada', 'Brazil': 'Brasile',
      'South Africa': 'Sudafrica', 'Qatar': 'Qatar', 'Saudi Arabia': 'Arabia Saudita', 'United Arab Emirates': 'Emirati Arabi Uniti'
    },

    /* ---- Funzioni: le idee usano queste, cosi' i numeri coincidono ---- */
    /* {paese, stato: 'database'|'manca'|'diverso'|'ignoto', nota, fonte}. paese e' null se ignoto. */
    paeseDi(db, id) {
      const grezzo = db.paese(id) || null, c = N.paesi[id];
      if (c && grezzo === c.valoreDb) return { paese: c.paese, stato: c.motivo, nota: c.nota || null, fonte: c.fonte };
      return { paese: grezzo ? (N.paesiIt[grezzo] || grezzo) : null, stato: grezzo ? 'database' : 'ignoto', nota: null, fonte: null };
    },
    naturaDi: id => N.natura[id] || { natura: 'non classificato', nota: null, fonte: null },
    legame: (da, a) => N.legami.find(l => l.da === da && l.a === a) || null,
    /* Finanziatori di un'azienda nel database, senza i legami esclusi (quelli: esclusiDi). */
    finanziatoriDi: (db, id) => db.investitoriDi(id).filter(i => (N.legame(i, id) || {}).uso !== 'escludi'),
    esclusiDi: (db, id) => db.investitoriDi(id).filter(i => (N.legame(i, id) || {}).uso === 'escludi'),
    /* Cos'altro finanzia, senza i legami esclusi. */
    finanziatiDa: (db, id) => db.investimentiDi(id).filter(a => (N.legame(id, a) || {}).uso !== 'escludi'),
    nomeDi: (db, da, a) => (N.legame(da, a) || {}).mostraCome || db.nome(da),
    /* Tutti i round verificati, integrati, dal piu' recente. Non modifica MITL_VERIFICATI. */
    tuttiRound() {
      const base = ((window.MITL_VERIFICATI || {}).round || []).map(r => {
        const i = N.integrazioni[r.azienda + '|' + r.data];
        return i ? { ...r, altri: [...new Set([...r.altri, ...i.altri])], fonteAltri: i.fonte } : r;
      });
      return [...base, ...N.round].sort((x, y) => y.data.localeCompare(x.data));
    }
  };
})();
