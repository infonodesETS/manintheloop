# Man in the Loop

Man in the Loop è una piattaforma di info.nodes che ricostruisce i legami fra aziende, fondi di investimento, università ed enti pubblici nella filiera delle armi autonome, nei settori della difesa, della tecnologia e dell'estrazione mineraria. I dati sono un grafo: entità (aziende, investitori, fondi, progetti del Fondo europeo per la difesa, persone) e relazioni fra loro (partecipazioni a progetti EDF, investimenti, quote azionarie, ruoli).

Il sito è [mitl.infonodes.org](https://mitl.infonodes.org/).

Questo file dice dove sono le cose. Le regole di lavoro sono in [`WORKFLOW.md`](WORKFLOW.md), i dettagli tecnici in [`reference/`](reference/).

## Indice

1. Cosa è online
2. Da dove vengono i dati
3. Come si trasformano
4. Come si lavora
5. Vedere il sito in locale
6. Le cartelle del repository
7. Licenza
8. Come citare
9. Contatti

## 1. Cosa è online

Il sito è servito da GitHub Pages a partire dalla cartella [`docs/`](docs/) del branch `main`. Va online solo ciò che sta in `docs/`. Il sito è statico: non c'è codice che gira sul server, le pagine leggono i file JSON così come sono.

Cosa c'è in `docs/`:

- le sei pagine: [`index.html`](docs/index.html) (mappa), [`networks.html`](docs/networks.html) (reti), [`key-figures.html`](docs/key-figures.html) (numeri chiave), [`search.html`](docs/search.html) (ricerca e schede delle entità), [`publications.html`](docs/publications.html) (pubblicazioni), [`about.html`](docs/about.html) (metodo e progetto);
- [`docs/web/`](docs/web/): script e fogli di stile delle pagine;
- [`docs/data/`](docs/data/): i dati letti dal sito, a partire dal database [`docs/data/database.json`](docs/data/database.json); accanto ci sono i progetti EDF (`edf_calls.json`, `edf_orgs.json`), il glossario, i testi della pagina About, le pubblicazioni, la data dell'ultimo aggiornamento e l'indice del chatbot MARLA (`mitl-index.json`);
- [`docs/reports/`](docs/reports/): il report per Paese;
- [`docs/CNAME`](docs/CNAME): il dominio del sito.

Il repository è pubblico: anche ciò che sta fuori da `docs/` (dati grezzi, script, documentazione) si legge su GitHub, ma non è sul sito.

## 2. Da dove vengono i dati

Ogni entità del database porta con sé la provenienza dei suoi dati, nel blocco `sources`. Le fonti oggi in uso:

| Fonte | Cosa fornisce | Dati grezzi | Condizioni d'uso |
|---|---|---|---|
| iShares (ETF di BlackRock) | l'universo di partenza: le aziende di 4 ETF settoriali (aerospazio e difesa, tecnologia, servizi di comunicazione, metalli e miniere) | CSV in [`rawdata/`](rawdata/), descritti in [`rawdata/ISHARES.md`](rawdata/ISHARES.md) | termini di BlackRock: uso personale e non commerciale, copia e distribuzione vietate (nota nei CSV e termini del sito iShares); cosa fare dei file lo decide Davide (F6.4) |
| EDF, Fondo europeo per la difesa | i progetti finanziati e chi vi partecipa | [`rawdata/edf_calls.json`](rawdata/edf_calls.json), aggiornato con `scripts/merge_edf_calls.py` (non con `fetch_edf_bulk.py`, che sovrascriverebbe il file) | CC BY 4.0, Commissione europea ([legal notice](https://commission.europa.eu/legal-notice_en)): riuso con attribuzione e indicazione delle modifiche |
| SEC EDGAR | quote oltre il 5% e ruoli di consiglieri e dirigenti, dai documenti depositati da 161 aziende quotate negli Stati Uniti | [`rawdata/sec-edgar/`](rawdata/sec-edgar/), una cartella per release, ognuna con il suo README (per esempio [`rawdata/sec-edgar/2026-11-21/README.md`](rawdata/sec-edgar/2026-11-21/README.md)) | riuso libero; la SEC chiede di citarla come fonte ([sec.gov/privacy](https://www.sec.gov/privacy), «Website Dissemination») |
| Crunchbase | profili delle aziende, round di finanziamento, investitori principali | export CSV in [`work/crunchbase/`](work/crunchbase/), processo in [`work/crunchbase/CRUNCHBASE.md`](work/crunchbase/CRUNCHBASE.md); anche il CSV `mintl-update-companies-…` in `rawdata/` è un export Crunchbase | termini di Crunchbase: estratti a fini di ricerca, senza concorrenza al servizio e con attribuzione (link «Crunchbase» nelle schede); valutazione di infonodes del 2026-11-29 |
| Wikidata | identificativo univoco (QID) e dati anagrafici aperti | letti dalle API di Wikidata con gli script `enrich_wikidata.py`, `search_missing_qids.py` e simili | CC0, pubblico dominio ([Wikidata:Licensing](https://www.wikidata.org/wiki/Wikidata:Licensing)) |
| infonodes | settore, Paese, identificativo fiscale e note del team, scritti a mano | direttamente nel database | CC BY 4.0 (vedi punto 7) |

L'inventario completo delle fonti, con i conteggi, è in [`reference/DATABASE-E-DATI.md`](reference/DATABASE-E-DATI.md).

## 3. Come si trasformano

I dati grezzi diventano il database con gli script in [`scripts/`](scripts/). Si lanciano dalla radice del repository, per esempio:

```bash
python3 scripts/validate.py
```

Lo schema del database (tipi di entità, relazioni, blocchi `sources`, `history`, `validation`) è in [`reference/SCHEMA.md`](reference/SCHEMA.md). L'elenco degli script, con cosa leggono, cosa scrivono e se si possono rilanciare, è in [`reference/SCRIPTS.md`](reference/SCRIPTS.md). Le regole per cambiare i dati (identificativi permanenti, `history` che si allunga e non si riscrive, un commit per ogni cambio) sono in [`reference/UPDATE_PROTOCOL.md`](reference/UPDATE_PROTOCOL.md): vanno lette prima di toccare il database.

Alcune regole pratiche:

- gli script che scrivono nel database hanno quasi sempre un `--dry-run`: si lancia prima quello;
- dopo ogni script che modifica `docs/data/database.json` si lancia `python3 scripts/validate.py`, che controlla il database e non lo modifica;
- alcuni script della prima costruzione del database non vanno rilanciati, perché creerebbero entità doppie: sono elencati in fondo a `reference/SCRIPTS.md`.

## 4. Come si lavora

Le regole sono quattro e sono spiegate, con i disegni, in [`WORKFLOW.md`](WORKFLOW.md):

1. `main` è il sito: quello che sta in `main` è online;
2. non si lavora mai direttamente su `main` e non si fa push su `main`: ogni lavoro nasce su un branch;
3. il lavoro entra in `main` solo con una pull request;
4. la pull request la valuta il primo che la vede; se non conosce la parte toccata, chiede a chi la conosce.

Su ogni pull request verso `main` girano due controlli automatici (GitHub Actions in [`.github/workflows/`](.github/workflows/)):

- [`check-pr.yml`](.github/workflows/check-pr.yml), «Controlli PR»: parte se la pull request tocca `docs/`, `scripts/`, `rawdata/edf_calls.json`, `work/qid-rimessi-noti.json` o il workflow stesso; lancia `validate.py`, controlla che i file richiamati dalle pagine esistano, che in `docs/` ci siano solo file del sito, che `docs/data/edf_calls.json` sia uguale a `rawdata/edf_calls.json` che l'indice di MARLA sia coerente con il database e lancia le prove di `check_investment_branch.py` e di `enrich_wikidata.py` e `fetch_wikidata_websites.py` (su database finti);
- [`check-secrets.yml`](.github/workflows/check-secrets.yml), «Segreti e percorsi»: parte su tutte le pull request e cerca nei file tracciati percorsi personali, chiavi private, token ed email di provider personali del repository.

Gli script dei controlli sono in [`scripts/checks/`](scripts/checks/) e si possono lanciare anche in locale prima di aprire la pull request.

## 5. Vedere il sito in locale

Dalla radice del repository:

```bash
cd docs
python3 -m http.server 8001
```

Poi si apre `http://localhost:8001`. Su Windows il comando è `py -3 -m http.server 8001`, sempre dalla cartella `docs/`.

## 6. Le cartelle del repository

| Cartella | Cosa contiene | Online sul sito |
|---|---|---|
| [`docs/`](docs/) | il sito: pagine, script, dati | sì |
| [`rawdata/`](rawdata/) | i dati grezzi, per fonte | no |
| [`scripts/`](scripts/) | gli script che importano, correggono e controllano i dati | no |
| [`reference/`](reference/) | la documentazione tecnica: schema, script, protocollo di aggiornamento, decisioni | no |
| [`work/`](work/) | materiale di lavoro: verifiche, tabelle di controllo, cicli Crunchbase | no |

Nella radice ci sono anche [`WORKFLOW.md`](WORKFLOW.md) (come si lavora), [`CHANGELOG.md`](CHANGELOG.md) (una riga per ogni lavoro entrato in `main`), [`ROADMAP.md`](ROADMAP.md) (cose da fare) e `STATUS.md` (punto di ripartenza per il lavoro con l'assistente AI).

Alcune cartelle esistono solo in locale e sono escluse da git (`.gitignore`): `tmp/` (prove e screenshot), `IRPI-test/` (indagine IRPI sugli appalti europei), `SEC/`, `Jon_Tassonomia/` (classificazione dei tipi di investitore); in più i file di analisi del sito `status-graph.md`, `status-map.md`, `status-search.md`. Non vanno committati.

### Documenti di riferimento

| File | Cosa contiene |
|---|---|
| [`reference/SCHEMA.md`](reference/SCHEMA.md) | lo schema del database (versione 3.0): tipi di entità, prefissi degli ID, blocchi `sources`, tipi di relazione, formato di `history` e `validation` |
| [`reference/UPDATE_PROTOCOL.md`](reference/UPDATE_PROTOCOL.md) | le regole per ogni modifica al database: ID permanenti, `history` solo in aggiunta, dry-run, unioni e schede ritirate |
| [`reference/SCRIPTS.md`](reference/SCRIPTS.md) | pipeline e comandi degli script |
| [`reference/DATABASE-E-DATI.md`](reference/DATABASE-E-DATI.md) | inventario delle fonti e dei dati |
| [`reference/QID_LOOKUP_PROCESS.md`](reference/QID_LOOKUP_PROCESS.md) | come si cercano e si applicano i QID di Wikidata |
| [`reference/NETWORKS_LAYOUT.md`](reference/NETWORKS_LAYOUT.md) | parametri del layout della pagina delle reti |
| [`reference/CONVENZIONI-SITO.md`](reference/CONVENZIONI-SITO.md) e [`reference/design-system.html`](reference/design-system.html) | convenzioni delle pagine e regole tipografiche del sito |
| [`work/crunchbase/CRUNCHBASE.md`](work/crunchbase/CRUNCHBASE.md) | il ciclo di arricchimento con Crunchbase |
| [`reference/PIANO-RIORGANIZZAZIONE.md`](reference/PIANO-RIORGANIZZAZIONE.md) e [`reference/LOG-RIORGANIZZAZIONE.md`](reference/LOG-RIORGANIZZAZIONE.md) | piano operativo della riorganizzazione del 2026 e diario di ogni task |
| [`reference/STORIA-LAVORI.md`](reference/STORIA-LAVORI.md) | cronologia dei lavori fino a ottobre 2026 |

## 7. Licenza

Il codice del progetto (gli script in `scripts/`, le pagine e i file in `docs/web/`, i workflow in `.github/`) è distribuito con licenza MIT: il testo è in [`LICENSE`](LICENSE). Titolare: info.nodes ETS.

I dati prodotti dal progetto e i testi del sito sono distribuiti con licenza [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/): la struttura del database, le relazioni fra le entità, i blocchi `sources.infonodes`, `history` e `validation`, le correzioni, le pagine, il glossario e l'elenco delle pubblicazioni. Chi li riusa deve citare info.nodes e Man in the Loop, mettere il link alla licenza e dire se li ha modificati.

I dati presi dalle fonti restano sotto le condizioni delle fonti, elencate nella tabella del punto 2 e in [`LICENSE-DATA.md`](LICENSE-DATA.md). In breve:

- EDF (Commissione europea): CC BY 4.0, va citata la Commissione;
- SEC EDGAR: riuso libero, la SEC chiede di essere citata;
- Wikidata: CC0, pubblico dominio;
- Crunchbase (blocchi `sources.crunchbase` ed export CSV): non sono coperti dalla licenza del progetto. Sono pubblicati come estratti a fini di ricerca, con il link a Crunchbase. Per altri usi valgono i [termini di Crunchbase](https://about.crunchbase.com/terms-of-service);
- iShares (blocchi `sources.ishares` e CSV in `rawdata/`): non sono coperti dalla licenza del progetto e restano soggetti ai termini di BlackRock.

`docs/web/cytoscape.min.js` è una libreria di terzi (The Cytoscape Consortium) e ha la sua licenza, in testa al file.

## 8. Come citare

Per citare il progetto:

> info.nodes, *Man in the Loop*, [anno], https://mitl.infonodes.org/

Per citare i dati, aggiungere la data dell'aggiornamento (in `docs/data/last_update.json`, mostrata anche nel sito) e, se si usa una versione precisa, il commit o il tag del repository:

> info.nodes, *Man in the Loop*, dati aggiornati al [data], https://github.com/infonodesETS/manintheloop (commit [sha]), licenza CC BY 4.0.

Se si riusano dati EDF va citata anche la Commissione europea come fonte; se si riusano dati SEC, la SEC.

Se hai usato Man in the Loop per una ricerca o un'inchiesta, scrivici: la possiamo aggiungere alla pagina [Pubblicazioni](https://mitl.infonodes.org/publications.html).

## 9. Contatti

Errori nei dati, segnalazioni di società mancanti, pubblicazioni che usano il progetto: [comunicazione@infonodes.org](mailto:comunicazione@infonodes.org).

Problemi sul codice o sul sito: le [issue del repository](https://github.com/infonodesETS/manintheloop/issues).
