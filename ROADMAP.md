# Man in the Loop — Roadmap & To-do

Documento condiviso per tracciare le funzionalità da sviluppare, migliorare o rimuovere.
Aggiornalo dopo ogni sessione di lavoro. Per ogni voce: breve descrizione + priorità.

**Priorità**: 🔴 Alta · 🟡 Media · 🟢 Bassa · ✅ Fatto

---

## In lavorazione

> ✅ **Merge fatto (settembre 2026):** la ristrutturazione EU Funding / Global
> Investments è stata mergiata in `main`, che è ora la **versione online stabile**.
> Il nuovo sviluppo prosegue sul branch **`v.2026-c`** — si lavora lì, non su `main`.

### 🚧 v.2026-c — Espansione del database con dati SEC  *(branch `v.2026-c`)*

Nuove fonti (portale **SEC / EDGAR**) e nuovi tipi di dati. **Spec completa e schema:
[`reference/dev-v2026c-sec.md`](reference/dev-v2026c-sec.md).**

| Release | Cosa | Scadenza | Priorità |
|---|---|---|---|
| **Release 1** | Quote di partecipazione **> 5%** detenute da **Fondi / Società / Persone** nelle **aziende quotate già nel DB**. Nuova relazione `ownership`. | **entro 15 nov 2026** | 🔴 |
| **Release 2** | **Persone con ruoli apicali** (founder, presidenti, direttori, CEO, board…) in aziende, fondi, università e tutti i soggetti mappati. Nuovo tipo entità `person` + relazione `role`. | **dal 15 nov 2026** | 🔴 |

> Decisione da prendere insieme prima dell'import di massa: schema delle persone
> (id, deduplica via CIK), vocabolario dei ruoli, storicità delle quote. Dettagli
> nel documento di spec.

---

## Altre voci in lavorazione

| # | Funzionalità | Note | Priorità |
|---|---|---|---|
| — | **BUG — etichette Rete illeggibili in tema light** | In **tema chiaro**, nella vista **Rete** di Finanziamenti EU: cliccando un **progetto EDF** la rete mostra i nomi degli enti coperti da un'**etichetta rettangolare nera** che li rende illeggibili (testo nascosto dietro il box). Probabile sfondo/colore etichetta hardcoded per il tema scuro in `docs/networks.html`. Segnalato dall'utente il 2026-08-31. Vedi anche il bug affine dei nodi rosa "bianco-su-bianco". | 🔴 |
| — | **Check manuale aziende defence tech** | Il selettore "Perimetro" in Numeri chiave (Investimenti globali) classifica 165 aziende su 378 come defence tech, ma la classificazione è **provvisoria**: si appoggia in gran parte alle industries Crunchbase, che sono generiche. Alcune aziende chiaramente del settore hanno etichette come "Information Technology" e rientrano solo grazie ai segnali strutturali (di norma la partecipazione a progetti EDF): un'azienda analoga senza fondi europei sfuggirebbe del tutto. Serve una revisione a mano dell'elenco, correggendo i casi singoli con le liste `include` / `exclude` in `docs/data/defence_criteria.json` (`exclude` vince su tutto). Da decidere anche se allargare il perimetro alle etichette scartate di proposito — `Robotics`, `Sensor`, `Autonomous Vehicles`, `Cyber Security` — elencate con le motivazioni nello stesso file. | 🔴 |
| — | Report per Paese | Webapp dinamica in `reports/countries/`. Da collegare alla navigazione del sito e da rifinire (i18n, tema chiaro, mobile). | 🟡 |

---

## Da fare — Frontend / UX

| # | Funzionalità | Note | Priorità |
|---|---|---|---|
| 1 | **Espansione progressiva del grafo** (Networks) | Ogni click su un nodo aggiunge le connessioni invece di sostituire la vista. Feature complessa, pianificata per release futura. Tentato breadcrumb come alternativa leggera ma accantonato — meglio affrontare l'espansione completa in una sessione dedicata. | 🟡 |
| 2 | **Classifiche / "Sfoglia"** (Search) | Top 20 beneficiari EDF, per Paese, per settore. Calcolabile client-side dal JSON esistente. | 🟡 |
| 3 | **Filtri avanzati** (Search) | Filtrare per Paese, settore, fonte dati, "ha finanziamenti EDF sì/no". | 🟡 |
| 4 | **Pagina "Scarica i dati / Come citare"** | I dati sono già pubblici ma non presentati come risorsa. CSV/JSON + licenza CC + istruzioni di citazione. | 🟡 |
| 5 | **Revisione sistematica tema chiaro** | Il design è nato dark-first. Verificare ogni pagina in modalità chiara e correggere i punti problematici rimasti. | 🟢 |
| 6 | **Accessibilità colore** (Networks) | Il tipo di nodo è codificato solo col colore. Aggiungere forma/icona per chi è daltonico (~8% degli uomini). | 🟢 |
| 7 | **Mobile** | Garantire che testi, Search e futuri dossier siano usabili da telefono. Mappa e grafi restano "best on desktop". | 🟢 |
| 8 | **Viste preimpostate** (Networks) | Es. "Mostrami i 20 maggiori beneficiari EDF", per ridurre il "gomitolo" iniziale. | 🟢 |

---

## Da fare — Contenuti

| # | Funzionalità | Note | Priorità |
|---|---|---|---|
| 9 | **Dossier pilota** | Una storia breve con mini-rete curata (dati → racconto). Il vero salto editoriale della piattaforma. | 🔴 |
| 10 | **Pagina "Perché"** | 4–5 frasi forti in homepage o About che spiegano perché mappare i finanziamenti alle armi autonome. Già parzialmente in About > Chi siamo. | 🟡 |
| 11 | **Popolare Publications** | La pagina ora legge da `docs/data/publications.json`. Aggiungere le altre ricerche, articoli e inchieste del team o di chi ha usato la piattaforma. | 🟡 |

---

## Da fare — Dati

| # | Funzionalità | Note | Priorità |
|---|---|---|---|
| 12 | **Aggiornamento database** | Prossimo refresh Crunchbase + nuovi EDF calls. | 🔴 |
| 13 | **Aziende mancanti** | Lista "Assenti dal database" da valutare con il Senior Data Expert. | 🟡 |
| 16 | **Correzioni qualità dati** | Emerse dall'analisi Italia: MBDA España ha country Wikidata errato (IN-0863), Idv Defence Vehicles Italia è duplicato di Iveco Defence Vehicles (IN-1431 / IN-0803, stesso PIC), Telecom Italia duplicata, Fincantieri presente sia come azienda sia come investitore. | 🔴 |
| 19 | **Traduzioni delle carte SEC** (B5, decisione di Nelson 2026-11-17) | Le carte «Shareholders ≥5% (SEC)» e «Holdings ≥5% (SEC)» sono scritte in inglese direttamente nel codice (`docs/web/app.js`), come le altre carte delle schede. Da fare: chiavi nuove (circa 10) in `docs/web/i18n.js` per EN, IT, FR, ES e revisione delle stringhe. In sospeso. | 🟢 |
| 20 | **Prossimo import Crunchbase: profili da abbinare e da controllare** (sessione al browser del 2026-12-03, `work/agenti-2026-12-03/browser/`) | (a) Blocchi tolti, profilo giusto da abbinare all'import (non a mano): RTX `IN-1324` → `rtx-corp`; Omron `IN-0275` → `omron-electronics`; OPEN TEXT `IN-0277` → `opentext` (non `open-text`); Super Micro `IN-0350` → `super-micro-computer`. Lotto del pomeriggio: Telefonica SA `IN-0369` → `telefonica` (le 4 relazioni `investment` della scheda vengono da questo profilo, commit `0049df3`, e restano); Dentsu `IN-0109` → `dentsu` (TYO:4324); Nintendo `IN-0256` → `nintendo-japan`; Avl List `IN-0514` → `avl` (Graz). `IN-1022` → `labinal-s-a` («Safran Electrical & Power», visto dal vivo il 2026-12-03; Sirene dà la sede a Blagnac, SIREN 301501391; al prossimo import la sovvenzione CINEA entrerà come investitore). Senza profilo noto: Safran Data Systems `IN-1021`, `IN-1023`-`IN-1025`. (b) Safran `IN-1330`: il 2026-04-24 l'import «companies-no-cb» ha sostituito `safran` (dal 2026-04-13, Pantin, fondazione 2005, investitore BlackRock: la relazione da `IV-0077` viene da lì) con `safran-holding` («Safran Holding», fondazione 1896; il 2026-12-03 lo slug dà 404); il profilo vivo del gruppo è `safran` (EPA:SAF, Paris). (c) `safran-electronics-and-defense` è un profilo misto: descrizione, telefono e acquisizioni di Safran Electronics & Defense (Francia, Q3461386), nome legale, sede e fondazione della sua LLC americana; candidato per `IN-1024` solo se un import futuro mostra Paris come sede. (d) Safran Aircraft Engines `IN-1020`: blocco tenuto (nome, descrizione, sito e acquisizione di CRT sono della società), ma sede, telefono e dipendenti sono dello stabilimento polacco; Sirene dà la sede legale a Paris 15e. (e) L'import del 2026-04-24 ha sostituito il profilo già presente su 12 schede (tra cui Telefónica, Airbus, Philips, Thales): elenco in `work/agenti-2026-12-03/browser/pisolo/grezzi/sovrascritture-2026-04-24.txt`, da controllare scheda per scheda. (g) Profili giusti ma misti, tenuti: dati che non sono della società della scheda tornano a ogni import. BCE `IN-0050` (`bell-canada`: fondazione 1880 di Bell Canada), Canon `IN-0064` (`canon`: sede Melville, sito usa.canon.com, descrizione di Canon Europe), Baltic Workboats `IN-0520` (blocco di aprile con sede e sito dell'ufficio USA), Elwave `IN-0643` (`elwave`: sede Delft, telefono ed email di un'altra società, ELWAVE Elliott Wave Software di Delft), Murata `IN-0243` (slug «north-america» ma profilo di Murata Manufacturing). (h) Eutelsat `IN-0669`: la scheda è Eutelsat S.A. (EDF, Q848336), il profilo `eutelsat` è della quotata Eutelsat Communications: blocco di gruppo tenuto finché non c'è una scheda della quotata (B3-METODO 4(a)). (i) Difetto di `import_investors_crunchbase.py`: divide i nomi degli investitori sulla virgola; «Department for Science, Innovation and Technology (DSIT)» è diventato due investitori (`IV-0158`, `IV-0291`) su Eutelsat `IN-0669` e Keysight `IN-0197`; possono esserci altri casi. (f) `IN-1361` «Safran SA» (iShares, senza QID, profilo `safran-passenger-innovations`) sembra un doppione di `IN-1330`: unione B3 da decidere prima dell'import. | 🟡 |
| 14 | **Incrocio con OpenSanctions** | Segnalare se un'entità è sanzionata o "di interesse". Effort medio, manutenzione periodica leggera. | 🟢 |

---

## Da fare — Dati aperti (spostati da `STATUS.md`, 2026-11-14)

> Voci riprese dal vecchio «Completed work»/«Pending work» di `STATUS.md` (ora in `reference/STORIA-LAVORI.md`). Le cifre sono del 2026-11-14 dove dichiarato; altrimenti quelle del testo originale, da rimisurare.

| Voce | Note |
|---|---|
| Wsense (`IN-1220`): acquisizione da parte di Fincantieri | Decisione di Nelson 2026-11-16: **non scritta**. Criterio: rappresentata solo se Wsense si occupa di armi autonome ed è nella filiera difesa; verifica Exa del 2026-11-14: nessuna fonte su armi, filiera difesa sì; closing non trovato, 61,95% solo di startupbusiness.it. Resta la relazione `investment` da Crunchbase. **Riaprire solo se Fincantieri comunica il closing.** |
| `IN-1352` Alcoa Warrick: perché è nell'elenco «Gallium» | La scheda è Alcoa Warrick LLC (di Kaiser Aluminum dal 2021-03-31 secondo l'8-K di Alcoa); `main_focus` «Gallium» è condiviso con altre 8 schede attive ed è un'etichetta di elenco della migrazione (ipotesi, non verificata). Da chiarire se l'elenco intendeva Alcoa (casa madre) o lo stabilimento; nessuna modifica ai dati. Il fatto che oggi sia di Kaiser va scritto con la relazione `parte_di` (vedi `STATUS.md`, parentela). |
| `patch_iv_countries_p159.py` da rilanciare | 23 investitori con QID e senza paese (misurato 2026-11-14, come nel TODO del 2026-06-18). Script di rete: prima `--dry-run`, endpoint SPARQL stabile; poi `validate.py` |
| Investitori senza paese | 319 investitori attivi senza paese (misurato 2026-11-14; il testo di aprile diceva 211). Quasi tutti senza QID: fondi regionali e persone |
| Crunchbase Cycle 3 | `python3 scripts/regenerate_export.py`, poi riupload per le aziende ancora senza dati Crunchbase (circa 237 secondo il testo di aprile, da rimisurare); 38 non risolte del Cycle 2 in `work/crunchbase/unresolved_2026-04-24.csv`; processo in `work/crunchbase/CYCLE2.md` |
| QID: 411 voci saltate | Per lo più PMI EDF assenti da Wikidata o nomi iShares troncati; opzionale rilanciare `reprocess_skipped_qids.py` |
| 7 entità nuove forse controllate di esistenti | Dal refresh EDF del 2026-10-19, non verificate: Sopra Steria Belgium (~IN-1078), E4 Defense Systems SL (~IN-1242, probabilmente sbagliato), Central Space Agency (~IV-0572, probabilmente sbagliato), Rolls-Royce Solutions GmbH (~IN-1328), Kongsberg Maritime Sweden AB (~IN-0828), Decent Cybersecurity Ireland (~IN-0614), Dassault Systèmes UAB (~IN-0105). **Messe qui come stanno, senza controllo** |
| Nuove entità EDF da arricchire | Le entità create dal refresh del 2026-10-19 non hanno ancora QID, Crunchbase, sito |
| Mappa EU Funding con i nuovi progetti | Non verificato che `docs/index.html` mostri i progetti EDF aggiunti il 2026-10-19 |
| 23 entità MINTL con `roles: ['manufacturer']` | `IN-1449`–`IN-1471` (State Street `IN-1468` già corretta a `investor`): alcune sono solo software o AI, «review needed» |

---

## ⚠️ PRIORITÀ — da cercare (EU Funding map)

La mappa EU Funding (`docs/index.html`, modalità EU Funding) oggi copre solo **EDF**. Gli altri strumenti di finanziamento europeo compaiono nei selettori come «work in progress»: **dobbiamo cercare i dati** (beneficiari, importi per paese ed entità) per ciascuno.

| Strumento | Stato nella mappa |
|---|---|
| EDF | attivo |
| HORIZON | work in progress → **da cercare** |
| PESCO | work in progress → **da cercare** |
| EDIP | work in progress → **da cercare** |
| EUDIS | work in progress → **da cercare** |
| EIF | work in progress → **da cercare** |
| DIANA | work in progress → **da cercare** |
| NIF | work in progress → **da cercare** |

**Search keywords** (per filtrare i bandi/progetti HORIZON che interessano):

autonomous weapons, unmanned, UAV, UAS, drone, FPV, VTOL, UGV, USV, UUV, AUV, robotic combat vehicle, unmanned ground vehicle, unmanned surface vessel, loitering munition, kamikaze drone, collaborative autonomy, MUM-T, automatic target recognition, ATR, target acquisition, targeting, kill chain, sensor-to-shooter, terminal guidance, autonomous navigation, GPS-denied, GNSS-denied, visual navigation, last-mile autonomy, fire control, weapon system, engagement, counter-UAS, C-UAS, counter-drone, interceptor, artificial intelligence, AI, machine learning, deep learning, neural network, computer vision, object detection, object recognition, image recognition, edge AI, edge computing, sensor fusion, data fusion, multi-sensor, decision support, decision advantage, surveillance, defense, defence, military, warfighter, battlefield, combat, tactical, lethality, command and control, C2, C4ISR, C5ISR, ISR, intelligence surveillance reconnaissance, situational awareness, battle management, common operating picture, mission planning, reconnaissance, persistent surveillance, wide-area, border security, border control, electronic warfare, EW, jamming, signal intelligence, SIGINT, dual-use, dual use

Testo di presentazione della mappa (così com'è oggi, da tenere allineato quando i selettori si attivano):

> This map shows the European funding for weapons development granted to individual EU States and, in detail, to which of their companies, universities or other public and private entities. The diameter of each circle is proportional to the total funding received by the State. Clicking on the circle for a country opens the list of all the individual entities that have received European funding, with the amount each one received. You can click on the name of any entity to open its detail page, containing all the information we have been able to collect. Using the selectors, you can choose to view all types of European public funding (EDF, Horizon, PESCO, etc.) or only the one(s) you are interested in.

---

## Fase 2 — Chatbot

✅ **Fatto** (2026-08-21). MARLA interroga il database su `https://marlamag.vercel.app/dati/`,
accesso con codice, ad uso interno. Il codice sta nel repo MARLA: strumenti in
`api/fonti/manintheloop.js`, controllo citazioni in `api/lib/citazioni.js`, regole
comuni in `docs/CONTRATTO-FONTI.md`. Qui restano solo le due cose che ci riguardano.

| # | Funzionalità | Note | Priorità |
|---|---|---|---|
| 17 | **DOPO IL MERGE: cambiare `MITL_INDEX_URL`** | Oggi il chatbot legge l'indice dal branch: `https://raw.githubusercontent.com/infonodesETS/manintheloop/eu-funding/data/mitl-index.json`. Appena `eu-funding` è su `main`, la variabile su Vercel (progetto marlamag, Settings → Environment Variables) va cambiata in `https://infonodesets.github.io/manintheloop/data/mitl-index.json`, poi Redeploy. **Se ce ne dimentichiamo il chatbot continua a funzionare leggendo un branch fermo, quindi risponde con dati vecchi senza dare alcun segnale.** | 🔴 |
| 18 | **Rigenerare `docs/data/mitl-index.json` a ogni modifica dei dati** | L'indice del chatbot è generato da `scripts/build_chat_index.py` e va ricostruito e committato ogni volta che cambia `docs/data/database.json`, altrimenti MARLA risponde sul database vecchio. Oggi è manuale. MARLA ha già una GitHub Action che rigenera la sua `kb.json` a ogni push; qui non c'è nessuna Action. Da automatizzare allo stesso modo. | 🟡 |
| 15 | **Estendere MARLA all'archivio** | Il chatbot oggi vede solo Man in the Loop. Il passo successivo è il modulo per l'archivio info.nodes (report, inchieste), così può incrociare le due fonti in una sola risposta. La ricerca dell'archivio è per parole chiave e andrà rifatta su base semantica, altrimenti sarà la metà inaffidabile. | 🟡 |

---

## ✅ Completato

| Funzionalità | Data |
|---|---|
| Merge di `eu-funding` in `main`: la nuova versione EU Funding / Global Investments è ora quella online | 2026-09 |
| Onboarding riscritto per la nuova struttura EU Funding / Global Investments — 4 blocchi, 4 lingue (`onboard.*` in `docs/web/i18n.js`, overlay in `docs/index.html`) | 2026-08-31 |
| Fix etichette Rete illeggibili in tema light (nomi in box neri / nodi rosa bianco-su-bianco) — colori theme-aware da variabili CSS (commit `bd9233b`) | 2026-08-21 |
| Report Italia + webapp report per Paese (`reports/countries/`) | 2026-08-11 |
| Publications data-driven da `docs/data/publications.json` | 2026-08-11 |
| Hook SessionStart: git fetch+pull automatico all'apertura sessione | 2026-08-11 |
| Overlay onboarding prima visita (4 lingue) | 2026-06-30 |
| About: ristrutturazione in 4 sotto-sezioni (Chi siamo / Metodologia / Glossario / Contribuisci) | 2026-06-30 |
| About: sezione Limiti (metodologici e dei dati) | 2026-06-30 |
| Glossario data-driven da `docs/data/glossary_terms.json` | 2026-06-30 |
| Testo "Perché" data-driven da `docs/data/about_why.json` | 2026-06-30 |
| Data ultimo aggiornamento da `docs/data/last_update.json` | 2026-06-30 |
| Map: modalità EDF Funding (cerchi per finanziamento, zoom EU, panel entità) | 2026-06-23 |
| Networks: tooltip informativi su checkbox EDF / Investments | 2026-06-23 |
| Export PNG su Map e Networks, PDF one-click in Search | 2026-06-23 |
| Etichette nodi Networks colorate per tipo (leggibili in tema chiaro) | 2026-06-23 |
| Fix Search: box e autocomplete visibili in tema chiaro | 2026-06-23 |

## Spostato da `STATUS.md` (2026-11-29, F6.3): stato di B3 e B5, prossimi lavori, non verificato, aperti dopo B1, difetto della Change History

> Testo spostato senza modifiche dalla versione di `STATUS.md` precedente a F6.3 (la versione resta nella storia di git). Le date e le misure sono quelle di allora.

- **B3 (pulizia duplicati):** pilota di 10 casi in `main`; **non chiuso** (casi aperti sotto). Controlli A/B sul foglio compilati con esiti approvati da Nelson; il foglio è chiuso (11 righe con esito; B3-04 verificata su GLEIF, B3-09 Wsense, B3-10 e B3-11 chiuse il 2026-11-16, vedi il log); i residui di B3 sono tra i casi aperti qui sotto. Metodo, tabella dei casi e regola sulle classi: [`reference/B3-METODO.md`](reference/B3-METODO.md).
- **B5 (import Release 1 della SEC): fatto, in `main` e sul sito vivo (PR #77, 2026-11-18).** Import vero (`--apply --database-reale`: +57 `PER`, +93 `IV`, +546 `ownership`, +47 `role`) e patch del sito verificati dopo il merge sul sito vivo (database e `app.js` con lo stesso md5 di `main`, `mitl-index.json` invariato, BlackRock, AppLovin e `PER-0001` corrette). Lavoro preparatorio con la PR #73. **Re-import della release 2026-11-21 fatto da Andrea (PR #114-#116, 2026-11-22), issue #76 chiusa da Nelson il 2026-11-27:** posizione congiunta Liang e Liu e 7,5% di Beck rappresentati con `riga_documento` (regola di conteggio in `reference/SCHEMA.md`); CIK in `sources.sec.ciks`; controlli C144-C148 firmati da Andrea e accettati da Nelson. **Pending (nessuno blocca):** (a) i tre punti deboli della revisione della #114 (log del 2026-11-27), mandati da Nelson con un commento alla #114: risposta di Andrea attesa; (b) report per Andrea (`reference/B5-REPORT-IMPORT-RELEASE1.md`) e piano per Davide (`work/b5-release1/sito/`): inviati da Nelson il 2026-11-17 e **non si modificano più**; descrivono la situazione prima dell'import (il report è una bozza, il piano ha misure precedenti ai `role`): i numeri veri sono nel log e nella PR di import; (c) issue #78 per l'indice MARLA (su GitHub senza assegnatari): indice rigenerato il 2026-11-27 per decisione di Nelson; dopo il merge Davide lo verifica e dà un feedback.

- **Fatto:** F0 (backup in `~/Coding/infonodes/Manintheloop-backup-2026-11-10/`, freno locale su `main`, PR #28), F1 (verifiche), F2 (PR #29: tolti `beta/` e `old_version/`, tag `v.2026-b` e `archivio-2026-06`), F3 (PR #30 e #31: il sito sta in `docs/`; Pages servito da `main` `/docs`; gate G6 soddisfatto), F3.8 (fine congelamento), B1 (PR #34, schema e `validate.py`), B2 (PR #36, dati SEC in `main` ma non sul sito), B4 (PR #38, percorsi di `tmp/sec-test/`).

5. **Difetto del sito da segnalare a Davide:** nella `Change History` della scheda, le voci con `old` di tipo blocco (`patch_clear_crunchbase.py`, `patch_qid_removed.py --clear-wikidata-block`, `patch_remove_edf_duplicates.py`) mostrano «[object Object] →» invece del contenuto; non è un errore dei dati.

- **0. Dopo il re-import della release 2026-11-21 (fatto, #76 chiusa):** (a) **22 contro 21 gruppi di `pct_voti` ripetuta** (misura del 2026-11-27): database 21 gruppi (44 righe), `detentori-oltre-5.csv` 22, `quote-dirigenti-consiglieri.csv` 21; la differenza di uno non è verificata riga per riga (probabile gruppo con una riga sotto soglia); con `riga_documento` il rischio di conteggio doppio è coperto; (b) le 4 righe di `detentori-oltre-5.csv` senza `as_of` (SATS, Ergen) e le 3 con più date (CHTR 87, NWS 385 e 386): restano come prima anche nella release corretta (dry-run del 2026-11-21). **Altri lavori (da scegliere, un passo alla volta; vedi «Ripartenza», punto 2):** (1) **F5, controlli automatici come GitHub Action** (iniziata il 2026-11-27: `.github/workflows/check-pr.yml` con `validate.py`, `scripts/checks/check_site_refs.py` e `scripts/checks/check_site_clean.py` solo sulle PR che toccano `docs/**`, `scripts/**`, `work/qid-rimessi-noti.json` o il workflow; non obbligatorio per il merge; più `check-secrets.yml` con `check_secrets_paths.py` su tutte le PR; F5.4 (`check_index.py`) e F5.6 (copia di `edf_calls.json`) in `main` (#128); F5.5 e F6.4 in attesa della decisione di Davide sui CSV iShares; azioni a Node.js 24 (`checkout@v7`, `setup-python@v7`); `WORKFLOW.md` §4 è di Andrea, non toccato); (2) **B3, residui:** circa 182 `field_conflict` sulla sede; blocchi Crunchbase di gruppo sulle società nazionali; rinomina di `IN-1335`; `IN-0151` e `IN-0313`; (3) **F6, documenti e riordino** (README, licenza, `CHANGELOG.md`, `rawdata/` con README di fonte, hook di avvio). **Non iniziare B6-B11 (Release 2)** prima dell'approvazione del vocabolario dei ruoli (il re-import della release 2026-11-21 è fatto); nella release ci sono anche dati nuovi (`transazioni-insider.csv`, issue #25; CIK delle persone, issue #33) per cui serve una decisione di schema prima di importarli. **Difetto noto di `enrich_wikidata.py`** da correggere prima di un futuro `--force`: per Redwire `IN-1408` scriverebbe la sede come codice `Q16568`; i blocchi `sources.wikidata` di TE `IN-0362` e MBDA Italia `IN-0865` sono datati. **Branch locali:** `archivio/locale-2026-11-10` (vecchio piano a due repo, nel backup) tenuto fino a dopo il 2026-12-10, poi cancellabile con ok; `stash@{0}` non aperto.
- **1. Da non dimenticare di B5 (ex nota di ripartenza):** 4 righe di `detentori-oltre-5.csv` senza `as_of` (SATS, Ergen) lasciate vuote e 3 righe con più date da guardare (CHTR 87, NWS 385 e 386); `holder_type` solo `company` e `person`; schede sporche segnalate dagli agenti: chiuse (correzioni, conferme o scelte registrate nel log; il blocco Wikidata di TE `IN-0362` è datato, da aggiornare con `enrich_wikidata.py`; la scheda RTX `IN-1324` resta mista per scelta); `merge_entities.py` e `check_b3_branch.py` usano ancora `role_code` nella chiave (per le `role` nuove è `None`: due `role` sulla stessa coppia fermano l'operazione, prudente; da rivedere se serve unire schede con ruoli); le correzioni di Nelson alle scelte sui ruoli restano possibili (S7). Mappa e reti non mostrano le quote SEC; la riga «SEC release … #riga» delle carte nuove è più grande della riga di meta a 390 px (CSS, da dire a Davide); carte nuove solo in inglese (`ROADMAP.md` voce 19). **Il resto di questa sezione è lavoro separato da B5.**
- **Parentela come dato strutturato (decisione di Nelson 2026-11-15; modello fissato 2026-11-16):** il modello `parte_di` (figlia → capogruppo legale; `forma`, `current`, `as_of` obbligatorio con `current: true`, `fino_al`, `diretta` a tre valori) è in `reference/SCHEMA.md` e `reference/S6-GESTORI.md`; strumenti `scripts/add_parte_di.py` e `scripts/check_parte_di_branch.py`, `validate.py` e `merge_entities.py` estesi (provati su copie del database). **Relazioni `parte_di` nel database: 0.** **Decisione di Nelson (2026-11-16): i primi dati `parte_di` aspettano l'adattamento del sito**, che oggi mostrerebbe ogni relazione diversa da `edf_participation` come investimento (IDV risulterebbe investitore in Leonardo); l'adattamento del sito resta per ultimo. Prima dei primi dati va anche avvisato chi usa l'indice del chatbot (`build_chat_index.py` esporta `tipo: parte_di`). **Primo lotto verificato da agenti il 2026-11-16** (proposte con fonti primarie riaperte e frasi ritrovate dal controllo; risultati in `work/verifica-parentela/`, non tracciata): HII `IN-1290`→`IN-1375`, Telefonica Moviles España `IN-1122`→`IN-0369`, IDV `IN-0803`→`IN-0841` (indiretto: in mezzo IDV Group S.r.l., quindi `diretta: false`). **Non scrivibili ora:** Alcoa Warrick `IN-1352` (la scheda mescola la società e il sito di Warrick: prima decidere cosa descrive; i due legami, Kaiser attuale e Alcoa concluso al 2021-03-31, sono provati ma «attuale» è documentato solo al 2021); Nammo Raufoss `IN-0897`→`IN-1312` (legame provato, capogruppo Nammo AS 979 984 731; il `tax_id` sbagliato di `IN-1312` è stato svuotato il 2026-11-16 e il numero giusto, NO979984731 (registro di Brønnøysund), è stato scritto con `scripts/patch_set_infonodes.py`). **Da fare dopo:** altri legami caso per caso con lo stesso metodo; chiusura di un legame esistente (non scriptata); `check_b3_branch.py` non va usato per le PR di parentela (usare `check_parte_di_branch.py`). Attenzione: la scheda che tiene il QID non è sempre la proprietaria legale (`IN-0671` per `IN-0670`, `IN-1020` per `IN-1019`).
- **`field_conflict` sulla sede:** circa 182 da trattare (si contano con le voci `field_conflict` su `headquarters` nelle `validation` delle schede attive; da `audit_quality.py` del 2026-04-24, molte con nota `cb_hq_mismatch_subsidiary`). Già chiusi con una `confirmed`: IBM, SoftBank, Tencent, Vodafone, Samsung (2026-11-15) e Apple `IN-0032` (PR #56). Idea da decidere: regola «stesso luogo a livelli diversi (quartiere/città)» per chiuderne molti insieme.
- **Metodo agentico:** agenti in sola lettura, controllo automatico del risultato, tabella per Nelson; usato in 14 giri sui QID (2026-11-15/21). Nota e limiti in [`reference/METODO-AGENTICO.md`](reference/METODO-AGENTICO.md), istruzione e controllo in `work/verifica-qid/`. Resta la conferma definitiva, insieme a quella del metodo di verifica web qui sotto.
- **Metodo di verifica web con Exa:** bozza **provvisoria** in `reference/METODO-VERIFICA-WEB.md`, usata nei giri dei QID (Exa `/answer` e `/contents`, fonti riaperte); da confermare.
- **Casi aperti di B3:** `IN-0683`/`IN-1553` non toccare; Grupo México B `IN-0151` e Samsung Non Voting Pref `IN-0313` restano separati (decisione di Nelson del 2026-12-02: classi di azioni, S3 R1; già marcati `share_class_variant` con la #105), non sono più candidati all'unione; Vedanta `IN-0404`: il `field_conflict` sulla sede resta aperto (decisione di Nelson del 2026-12-02), perché né Goa (Wikidata) né Hyderabad (Crunchbase) sono la sede in una fonte primaria: GLEIF 335800XDKX9KB5EMCO07 (ISSUED, aggiornato il 2026-06-22) dà sede legale e sede a Mumbai, il BRSR 2025-26 e il modulo MGT-7 danno sede legale a Mumbai e indirizzo aziendale a New Delhi (agente Brontolo, `work/agenti-2026-12-02/brontolo/RISULTATO.md`); si chiude quando uno dei due blocchi cambia; per la stessa ragione restano aperti (decisione di Nelson del 2026-12-02) Arianespace `IN-0503` (Wikidata 'Évry-Courcouronnes' è una sede precedente, chiusa in Sirene il 2025-10-31; Crunchbase 'Singapore'; sede attuale Les Mureaux per Sirene e GLEIF dal 2025-07-01) e Tecnobit `IN-1117` (resta solo Wikidata 'Alcobendas', GLEIF dà Rivas-Vaciamadrid); prove in `work/agenti-2026-12-02/sessione2/mammolo/`, `dotto/` e `gongolo/REVISIONE.md`; chiave Exa da rigenerare a B3 finita; `search_missing_qids.py` ha la guardia sui QID tolti, ma non va lanciato senza controllare le schede ritirate.
- **Note dagli agenti del 2026-12-02 (sedi, gruppo 3; da verificare, nessuna azione fatta):** `tax_id` di United Shipbuilding Corporation `IN-1342` di un'altra società (ООО Стройинвест) e `tax_id` di Uralvagonzavod `IN-1343` non trovato in EGRUL; esiste anche il Concern UVZ (Mosca); il blocco Wikidata di AMD `IN-1249` ha preso P159 Sunnyvale (con data di fine) invece del valore `preferred` Santa Clara: `enrich_wikidata.py` non guarda il rango; l'elemento Wikidata di Sibanye `IN-0332` mescola due società (ISIN ZAE000173951 della vecchia Sibanye Gold, P159 anche Međreč, Montenegro); KoBold `IN-1302`: l'intestazione EDGAR del Form D dà Birmingham AL; Paramount `IN-0284`: l'elemento Wikidata ha una data di scioglimento (2026-10-06). Dettagli in `work/agenti-2026-12-02/` (brontolo, pisolo, gongolo).
- **Poi, nell'ordine:** B5 (sopra), finire B3 (casi aperti), F5 (GitHub Action), F6. Da verificare quando capita: se il bug delle etichette Rete in tema chiaro (riga in `ROADMAP.md`) esiste ancora.
- **Reindirizzamento dalle schede ritirate** sul sito (`docs/web/app.js`, dove si tolgono le entità con `entity_retired` al caricamento): decisione separata, è una modifica al sito.
- **Backlog dati** (patch P159, Crunchbase Cycle 3, investitori senza paese, entità forse controllate, ecc.): vedi «Da fare — Dati» in [`ROADMAP.md`](ROADMAP.md).

## Non verificato

**Non verificato al momento della scrittura:** se la nota O1 era nelle PR #39-#45 (il tipo di merge è misurabile: `git log --merges` mostra «Merge pull request #N» per #40-#45); ruolo della condivisione del foglio; menu a tendina, colori e link cliccabili del foglio dopo le mie scritture; data esatta della cessione di Alcoa Warrick a Kaiser (annuncio 2020-11-30 contro 8-K 2021-03-31: stessa operazione?); profilo Crunchbase `business-machines` di `IN-0062` (403); conversione delle azioni di risparmio TIM del 2026-05-21; cartella `.playwright-mcp/` (circa 358 file, ignorata da git, creata dall'agente).

## Aperti dopo B1

- **GDPR:** Nelson ritiene non problematico trattare dati pubblici per obbligo SEC (nome, quota, voti); gli indirizzi restano fuori «per il momento». Non è stato chiesto un parere ad Andrea e Davide né a chi cura la parte legale; la pubblicità del dato non esclude il GDPR (nota dell'AI, non parere legale).
- **Sito:** `app.js` (`REL_MAP`) e `index.html` leggono come investimento ogni relazione diversa da `edf_participation` (BlackRock avrebbe 143 archi sulla mappa); `networks.html` e `key-figures.html` filtrano per tipo e ignorerebbero le nuove. `typeBadge` non conosce `person`. **Non verificato:** se il registro di `app.js` esclude le entità `PER-` (visto solo il ciclo sui `IV-`); come mappa e reti trattano una `person` senza paese; se un link `?organization=<ID ritirato>` possa reindirizzare al vincitore (serve per B3).
- **Schema:** `parte_di` è una relazione (deciso nel diff di B1); `validate.py` controlla `history[]` solo sulle nuove relazioni. **Non verificato:** se il sito gestisce `current: false`.
- **Dati da controllare a mano:** (WBD, Vanguard «0»: spiegato da Andrea il 2026-11-18, è un trattino nel proxy dopo il 13G/A del 27 marzo 2026, nessuna riga da importare; AIR: le righe sono di AAR Corp, a posto); Alphabet Class C (DB) contro Class B (SEC); le 143 voci di `controlli-manuali.csv` (121 + 13 persone toccano la Release 2).
- **Release 2:** i ruoli delle altre persone (circa 2.300 in `persone-ruoli.csv`; Release 1 ne importa 57). Il vocabolario di 13 codici è provvisorio: da rivedere con le nuove diciture e da far approvare prima di importare; le persone in controllo manuale (121 + 13) vanno guardate prima di creare gli ID.
- **Crescita del DB:** misurata sulla copia importata (Release 1 con quote e ruoli) il 2026-11-17: circa +0,54 MB (+4%), come la stima iniziale; per la Release 2 resta la stima di +2,6 MB, da rifare.
- **Infrastruttura:** F0.7 (b) regole su `main`, (c) permessi Actions, (e) ruolo Admin (account `infonodes`; il 2026-11-27 `nelsonmau` non vede queste pagine); `MITL_INDEX_URL` (Vercel, progetto `marlamag`): Davide non può leggere la variabile ma dice «dovrebbe essere» `https://infonodesets.github.io/manintheloop/data/mitl-index.json`, l'URL risponde (301 → 200), chiuso con riserva, **l'URL non va cambiato**; termini Crunchbase: «incerto, tendente a consentito», verifica di dettaglio da fare (G2 sbloccato con riserva); indice MARLA `docs/data/mitl-index.json` rigenerato il 2026-11-27 (decisione di Nelson; Davide verifica dopo il merge); ogni nuova rigenerazione resta una decisione separata.

Ripartenza del 2026-11-28, punti 1 e 2 (testo invariato):

1. **Misurare** lo stato con i comandi di «Come si misura lo stato» e `python3 -I scripts/check_docs.py`; l'hook di avvio (nuovo, PR #127) dice anche se `main` locale è indietro rispetto a `origin/main` e stampa i task in corso del piano. **Valori attesi:** `main` = `origin/main`; ultima PR fusa quella di `docs/chiusura-sessione-2026-11-28` (se non è fusa: `main` a `5d4aec7`, PR #129, e la PR di chiusura aperta: fonderla dopo aver controllato che sia verde solo «Segreti e percorsi», PR di sola documentazione); `validate.py` PASSED con 2734 entità e 3994 relazioni; controllo 12: 0 casi noti, 41 risolti; `check_b3_branch.py` su `main`: QID condivisi tra schede attive 8; `python3 -I scripts/checks/check_site_refs.py`: 106 riferimenti, 0 mancanti; `check_site_clean.py`: 28 file ammessi; `check_index.py`: SUPERATO, 0 avvisi; `check_secrets_paths.py`: nulla da segnalare; `python3 -I scripts/sync_site_data.py --check`: OK; `check_docs.py`: piano e log in pari; sito vivo con `database.json` allo stesso md5 di `main`. **Branch attesi:** locali `main`, `v.2026-c`, `archivio/locale-2026-11-10` (tenuto fino a dopo il 2026-12-10), **`ci/controllo-rawdata`** (solo locale, mai pushato: commit `9b660a3` con `scripts/checks/check_rawdata_readme.py` di Pisolo, F5.5, in attesa); `stash@{0}` non aperto; nessun worktree in `.claude/worktrees/`. Remoti: `main`, `v.2026-c`; se ci sono ancora `chore/hook-avvio` e `docs/chiusura-sessione-2026-11-27` (già fusi), li cancella Nelson con «Delete branch» sulle PR #127 e #126 (all'AI il clic è bloccato dai permessi; `git push --delete` è vietato da F0.4). **Chiusura da fare:** registrare nel piano la PR di `docs/chiusura-sessione-2026-11-28` come fusa. I file non tracciati in `work/` (risultati degli agenti in `verifica-qid/risultati/`, e le cartelle `verifica-classi/`, `verifica-crunchbase-helsing/` salvo il file del blocco, `verifica-qid-senza-voce/`) vanno lasciati. `presentazioni/` è ignorata da git (presentazione del convegno: unica copia, backup da fare a parte).
2. **Prossimo lavoro:** **F6.3** (deciso da Nelson il 2026-11-28 su proposta motivata dell'AI): `CHANGELOG.md` (una riga per lavoro fatto) e riduzione di `STATUS.md` al solo punto di ripartenza, fatto dal coordinatore senza agente (rischio di perdere informazioni operative); output attesi: O1 `CHANGELOG.md`, O2 `STATUS.md` ridotto (le parti storiche o duplicate vanno nei file esistenti con un rimando), O3 tabella di confronto sezione per sezione (nessuna sezione senza destinazione), O4 nessun link rotto (grep, `check_docs.py`, `check_secrets_paths.py`); tabella a Nelson prima del commit; una PR. **In attesa di altri:** (a) **Davide** sui CSV iShares (condizioni d'uso che non ne permettono la ripubblicazione; email di Nelson del 2026-11-28; strade (a)-(d) nel log del 2026-11-28): **F5.5 e F6.4 ripartono dopo la risposta**, con la scelta di Nelson tra la regola (A) (un `.md` senza le tre voci non è un errore se i file sono coperti da un documento valido superiore; consigliata, i README della SEC di Andrea restano come sono) e (B); il CSV MINTL è un export Crunchbase (G2); licenze trovate: EDF CC BY 4.0, SEC riuso libero con citazione (prove nel log); (b) **Andrea, F5.7** (controllo di struttura del JSON in `validate.py`, suo secondo il piano): nel log non c'è una richiesta recente né una consegna; l'AI può preparare una riga per chiederglielo; (c) **Davide** sulla verifica dell'indice MARLA (#78) e **Andrea** sui tre punti deboli della #114. **Altri lavori:** F6.2 (README del repo e licenza: serve prima la scelta della licenza, O7), F6.1 (`WORKFLOW.md`, con Andrea), F6.7 (Discussions); **residui di B3, in una nuova sessione** (decisione di Nelson): circa 182 `field_conflict` sulla sede, blocchi Crunchbase di gruppo (punto 4 (a)), TKMS (`IN-1335`: rinomina in «TKMS AG & Co. KGaA» da proporre; la partita IVA DE811124479 tolta non è né della GmbH né della KGaA, DE455811678), `IN-1428` ricreato con un PIC già presente, `IN-0151` e `IN-0313` candidati all'unione; controllo 12 esteso e correzione di `check_risultato.py` (punto 4 (c)). **Rischio da ricordare (Helsing):** `IN-0724` tiene il sito helsing.ai; un nuovo import Crunchbase che abbina per sito può riscrivere il profilo del gruppo sulla controllata: controllare Helsing nel dry-run del prossimo ciclo. **Metodo agentico per i task del piano:** bozza provvisoria in `reference/METODO-AGENTICO.md` (consegna con output attesi, agente in worktree senza commit, controllo del coordinatore, registro dei giri: 4 giri il 2026-11-28); costo misurato 72.000-150.000 token per agente.
