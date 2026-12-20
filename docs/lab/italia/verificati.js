/* Fatti presi dal web il 20/12/2026, che nel database non ci sono. Gli importi non stanno qui: si leggono dal vivo.
   Regola dei gruppi: conta una società se il gruppo la consolida per intero nel bilancio 2025, o se l'ha comprata
   nel 2026 (c'è la data). Le società miste senza un socio che le controlla (MBDA, ArianeGroup) non contano con nessuno.
   membri: [ID nel database, nome da mostrare, fonte, nota]. */
window.MITL_ITALIA = (function () {
  const F = {
    leonardo: { titolo: 'Leonardo, bilancio integrato 2025', data: '31/12/2025', url: 'https://www.leonardo.com/documents/15646808/30043445/Integrated+Report+2025.pdf?t=1773421399076' },
    idv: { titolo: 'Leonardo, comunicato del 18/03/2026', data: '18/03/2026', url: 'https://www.leonardo.com/en/press-release-detail/-/detail/18-03-2026-leonardo-completes-the-acquisition-of-iveco-group-s-defence-business' },
    soci: { titolo: 'Leonardo, azionariato', data: '03/2025', url: 'https://www.leonardo.com/it/investors/stock-info/shareholders-base' },
    thales: { titolo: 'Thales, documento di registrazione 2025', data: '31/12/2025', url: 'https://bdif.amf-france.org/fr/details/D_26-0212' },
    thalesIt: { titolo: 'GLEIF, registro mondiale dei codici LEI', data: '14/12/2026', url: 'https://search.gleif.org/#/record/52990022LWYAPEHEZZ10' },
    indra: { titolo: 'Indra, conti consolidati 2025', data: '31/12/2025', url: 'https://www.indragroup.com/cms-content/2026/02/Memoria-Consolidado-FY-2025-2026-02-25-20-56.pdf' },
    airbus: { titolo: 'Airbus, elenco delle partecipazioni 2025', data: '31/12/2025', url: 'https://mediaassets.airbus.com/pm_38_787_787971-ot1r0sg8jc.pdf?fileName=information-on-principal-investments-2025.pdf' },
    rheinmetall: { titolo: 'Rheinmetall, bilancio 2025', data: '31/12/2025', url: 'https://www.rheinmetall.com/Rheinmetall%20Group/Investor%20Relations/Ver%C3%B6ffentlichungen/2026/GB/Rheinmetall-Annual-Report-2025.pdf' },
    nvl: { titolo: 'Rheinmetall, comunicato del 02/03/2026', data: '01/03/2026', url: 'https://www.rheinmetall.com/de/media/news-watch/news/2026/03/2026-03-02-rheinmetall-uebernimmt-nvl' },
    hensoldt: { titolo: 'Hensoldt, bilancio 2025', data: '31/12/2025', url: 'https://investors.hensoldt.net/media/document/e97977da-9a36-49e9-9359-4c1d50332679/assets/Hensoldt_AG_Annual_Report_EN_2025.pdf' },
    ge: { titolo: 'GE Aerospace', data: '20/12/2026', url: 'https://www.geaerospace.com/company/businesses/avio-aero' },
    knds: { titolo: 'KNDS', data: '20/12/2026', url: 'https://knds.com/en/subsidiaries/knds-ammo-italy' },
    csg: { titolo: 'CSG', data: '15/04/2025', url: 'https://csg.com/en/news/csg-group-becomes-100-owner-of-fiocchi' },
    northrop: { titolo: 'Northrop Grumman Italia', data: '20/12/2026', url: 'https://www.northropgrumman.it/wordpress_Z/en/about-us/' },
    edf: { titolo: 'Commissione europea, Fondo europeo per la difesa', data: '12/11/2026', url: 'https://defence-industry-space.ec.europa.eu/eu-defence-industry/european-defence-fund-edf-official-webpage-european-commission_en' }
  };
  const gruppi = [
    { nome: 'Leonardo', membri: [
      ['IN-0841', 'Leonardo', 'leonardo'], ['IN-1125', 'Telespazio', 'leonardo', '67%; il resto è di Thales'], ['IN-1126', 'Telespazio France', 'leonardo'], ['IN-1127', 'Telespazio Germany', 'leonardo'],
      ['IN-0631', 'e-GEOS', 'leonardo', '80% di Telespazio'], ['IN-0836', 'Larimart', 'leonardo', '60%'], ['IN-0699', 'GEM Elettronica', 'leonardo', '65%'], ['IN-0803', 'IDV (Iveco Defence Vehicles)', 'idv', 'dal 18/03/2026']
    ] },
    { nome: 'Thales', membri: [
      ['IN-1132', 'Thales', 'thales'], ['IN-1148', 'Thales SIX GTS France', 'thales'], ['IN-1139', 'Thales DMS France', 'thales'], ['IN-1135', 'Thales AVS France', 'thales'], ['IN-1144', 'Thales LAS France', 'thales'], ['IN-1138', 'Thales DIS France', 'thales'],
      ['IN-1133', 'Thales Alenia Space France', 'thales', '67%; il resto è di Leonardo'], ['IN-1134', 'Thales Alenia Space Italia', 'thales', '67%; il resto è di Leonardo'], ['IN-1143', 'Thales Italia', 'thalesIt'], ['IN-2163', 'Thales Deutschland', 'thales']
    ] },
    { nome: 'Indra', membri: [
      ['IN-0753', 'Indra Sistemas', 'indra'], ['IN-0752', 'Indra Espacio', 'indra'], ['IN-1907', 'Indra Factoría Tecnológica', 'indra'], ['IN-1908', 'Indra Sistemas Aéreos Autónomos', 'indra'],
      ['IN-0617', 'Deimos Engineering and Systems', 'indra'], ['IN-1420', 'Deimos Space', 'indra'], ['IN-0570', 'Clue Technologies', 'indra'], ['IN-0569', 'Clue Aerospace', 'indra'], ['IN-0496', 'Antexia Technologies', 'indra'], ['IN-0731', 'Hisdesat', 'indra', 'da dicembre 2025'], ['IN-0751', 'Indra Avitech', 'indra']
    ] },
    { nome: 'Airbus', membri: [
      ['IN-0464', 'Airbus Defence and Space GmbH', 'airbus'], ['IN-0469', 'Airbus Helicopters Deutschland', 'airbus'], ['IN-0473', 'Airbus Operations GmbH', 'airbus'], ['IN-1912', 'INFODAS', 'airbus'], ['IN-0805', 'Jena-Optronik', 'airbus'],
      ['IN-0466', 'Airbus Defence and Space SAS', 'airbus'], ['IN-0468', 'Airbus Helicopters', 'airbus'], ['IN-0463', 'Airbus CyberSecurity', 'airbus'], ['IN-0472', 'Airbus Operations SAS', 'airbus'], ['IN-0461', 'Airbus SAS', 'airbus'], ['IN-0462', 'Airbus Atlantic', 'airbus'], ['IN-2159', 'Testia', 'airbus'],
      ['IN-0465', 'Airbus Defence and Space SA', 'airbus'], ['IN-0470', 'Airbus Helicopters España', 'airbus'], ['IN-0474', 'Airbus Operations SL', 'airbus'], ['IN-0471', 'Airbus Italia', 'airbus']
    ] },
    { nome: 'Rheinmetall', membri: [
      ['IN-0982', 'Rheinmetall Electronics', 'rheinmetall'], ['IN-0992', 'Rheinmetall Waffe Munition', 'rheinmetall'], ['IN-0989', 'Rheinmetall Project Solutions', 'rheinmetall'], ['IN-0986', 'Rheinmetall Landsysteme', 'rheinmetall'], ['IN-0990', 'Rheinmetall Protection Systems', 'rheinmetall'], ['IN-0991', 'Rheinmetall Technology Center', 'rheinmetall'],
      ['IN-0534', 'blackned', 'rheinmetall', '51%'], ['IN-0985', 'Rheinmetall Italia', 'rheinmetall'], ['IN-1619', 'NVL', 'nvl', 'dal 01/03/2026']
    ] },
    { nome: 'Hensoldt', membri: [
      ['IN-0730', 'Hensoldt Sensors', 'hensoldt'], ['IN-0729', 'Hensoldt Optronics', 'hensoldt'], ['IN-0660', 'ESG Elektroniksystem- und Logistik', 'hensoldt'], ['IN-0727', 'Hensoldt Cyber', 'hensoldt'], ['IN-0728', 'Hensoldt France', 'hensoldt'], ['IN-1890', 'Hensoldt Nexeya France', 'hensoldt']
    ] }
  ];
  /* Una riga in più nella scheda: chi è, o di chi è. [testo, fonte, altra fonte]. */
  const schede = {
    'IN-0841': ['Fa elicotteri, aerei, radar ed elettronica militare. Il primo azionista è il Ministero dell\'Economia, con il 30,2%.', 'soci'],
    'IN-0641': ['Non la controlla Leonardo, che ne ha il 31,3%. Un altro 33% è di Thales.', 'leonardo', 'thales'],
    'IN-1134': ['È controllata dal gruppo francese Thales (67%). Il resto è di Leonardo.', 'thales'],
    'IN-1143': ['È del gruppo francese Thales.', 'thalesIt'],
    'IN-0865': ['È una società mista: Airbus ne ha il 37,5%, Leonardo il 25%.', 'airbus', 'leonardo'],
    'IN-0803': ['È di Leonardo dal 18 marzo 2026. Prima era del gruppo Iveco.', 'idv'],
    'IN-1125': ['È controllata da Leonardo (67%). Il resto è di Thales.', 'leonardo'],
    'IN-0631': ['È controllata da Telespazio (80%), del gruppo Leonardo.', 'leonardo'],
    'IN-0836': ['È controllata da Leonardo (60%).', 'leonardo'],
    'IN-0699': ['È controllata da Leonardo (65%).', 'leonardo'],
    'IN-0471': ['È del gruppo Airbus.', 'airbus'],
    'IN-0985': ['È del gruppo tedesco Rheinmetall.', 'rheinmetall'],
    'IN-0702': ['È del gruppo statunitense GE Aerospace, con il marchio Avio Aero.', 'ge'],
    'IN-0819': ['È del gruppo franco-tedesco KNDS.', 'knds'],
    'IN-1847': ['È del gruppo ceco CSG.', 'csg'],
    'IN-2033': ['È del gruppo statunitense Northrop Grumman.', 'northrop']
  };
  /* Mezza riga per la prima schermata, se questo ente è il primo. */
  const inBreve = { 'IN-0841': 'Leonardo fa elicotteri, aerei ed elettronica militare.' };
  return { verificatoIl: '2026-12-20', fonti: F, gruppi, schede, inBreve };
})();
