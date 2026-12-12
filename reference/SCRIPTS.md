# Scripts reference

> Spostato da `STATUS.md` (stato `4c437bf`), testo invariato. Non è un punto di ripartenza: le informazioni qui possono essere datate. Prima di fidarsi di un numero o di un percorso, rimisurare.

## Scripts reference

> Run `python3 scripts/validate.py` after any script that modifies `database.json`.
> All paths are relative to `refactoringDB/`.

### Playwright screenshots

All screenshots taken during Playwright sessions must be saved to `tmp/playwright/` (create the folder if it doesn't exist). The entire `tmp/` directory is in `.gitignore` — never commit screenshots.

### Always-safe commands

| Command | What it does | Safe to re-run? |
|---|---|---|
| `python3 scripts/validate.py` | 13-check validation (list at the top of the script) — never modifies DB | Yes |
| `python3 scripts/checks/test_validate_struttura.py` | Test of check 13 of `validate.py` (structure of the JSON, F5.7): the repo database must pass, modified copies in a temporary folder must fail with the expected message (since 2026-12-12 also `wikidata.instance_of` as text or `null`); two more copies must pass and show, or not show, the warning of the same country in two forms, which leaves out retired entities (history `entity_retired`; decision of Nelson, 2026-12-12); the repo database is not touched. Exit 1 if a case does not give the expected result. Runs in the Action `Controlli PR` | Yes |
| `python3 scripts/check_docs.py` | Confronta le PR fuse in `main` con quelle citate in piano, log e `STATUS.md`; segnala l'arretrato (exit 1); la chiusura di sessione più recente non citata è «prevista» | Yes |
| `python3 -I scripts/misura_stato.py [--senza-rete]` | Lancia tutti i controlli di stato e li confronta con il blocco `valori-attesi` di `STATUS.md`; md5 del sito vivo (exit 1 se qualcosa non coincide) | Yes |
| `python3 -I scripts/github_aperti.py [--contenuti] [--dopo AAAA-MM-GG] [--uscita FILE]`; `--leggi [FILE] [--voce N]` | PR e issue aperte dall'API pubblica di GitHub (sola lettura). Senza opzioni solo l'elenco. Con `--contenuti` (2026-12-12, lo usa l'hook di avvio) scarica anche commenti, revisioni, commenti alle righe e commit delle PR e i commenti delle issue (circa 20 richieste su un limite di 60 l'ora senza login), stampa gli eventi dopo l'ultima chiusura di sessione (ultimo commit su `STATUS.md` in `origin/main` o in un branch `origin/docs/chiusura-sessione-*`; `--dopo` per un'altra data) e salva tutto in `.git/github-aperti/aperti-AAAA-MM-GG.json`, mai committato. Una richiesta fallita (403 = limite orario) segna la voce «non letti» e lo script va avanti; senza rete esce con 0. Con `--leggi` (2026-12-12, lettura d'avvio) non usa la rete e stampa per intero il file più recente (o FILE): testo, commenti, revisioni, commenti alle righe e commit con il messaggio completo, in ordine di data, nessun testo tagliato; `--voce N` solo una voce. Alla fine «stampati X caratteri su Y nel file»; exit 1 se non coincidono, se una voce ha richieste fallite o se i commenti nel file sono meno di quelli che conta GitHub; exit 2 se il file manca | Yes |
| `python3 -B -I scripts/checks/test_github_aperti.py` | Prova (2026-12-12) di `github_aperti.py --contenuti` con un GitHub finto, senza rete: richieste per PR e issue, novità solo dopo `--dopo`, JSON salvato, richiesta fallita con 403, elenco irraggiungibile (exit 0), `--dopo` non valido (exit 2 senza rete); `--leggi`: testi di 5000 e 3000 caratteri stampati interi, `--voce`, commenti mancanti (exit 1), file mancante (exit 2). Nell'Action «Controlli PR» | Yes |
| `python3 scripts/checks/check_site_refs.py [cartella]` | Ogni file locale richiamato dalle pagine e dai moduli di `docs/` (`src`, `href`, `fetch`, `import`) esiste; exit 1 con l'elenco dei mancanti. Gira anche nell'Action `Controlli PR` (F5.1) | Yes |
| `python3 scripts/checks/check_site_clean.py [cartella]` | In `docs/` solo i file del sito (pagine e `CNAME`, i JSON ammessi in `data/`, `.js`/`.css` in `web/`, `.html` in `reports/`, niente file nascosti); un file nuovo da pubblicare si aggiunge all'elenco nello script. Exit 1 con l'elenco. Gira nell'Action `Controlli PR` (F5.2) | Yes |
| `python3 scripts/checks/check_index.py [database] [indice]` | Indice MARLA (`docs/data/mitl-index.json`) coerente con il database (F5.4). **Errori** (exit 1): JSON non valido, chiavi mancanti, `sito` diverso dall'URL di MARLA, `id` assenti dal database o doppi o nella lista sbagliata, relazioni verso `id` fuori dall'indice, tipo di relazione non ammesso (elenco letto da `validate.py`), `url` sbagliati. **Avvisi** (exit 0, anche come `::warning::` sulla PR): schede ritirate ancora nell'indice, soggetti, progetti o relazioni del database che mancano nell'indice o viceversa, `generato` più vecchio di `_updated`. Non importa `build_chat_index.py`. Nell'Action «Controlli PR». |
| `python3 -I scripts/list_retired.py [--markdown] [--db PERCORSO]` | Elenco delle schede ritirate letto dal database (sola lettura): una riga per scheda con ID, ID del vincitore (`canonical`), nome ritirato, nome del vincitore oggi, data e autore della voce `entity_retired`, ordinate per data e ID; `--markdown` stampa una tabella; il numero va su stderr. Conta solo `history[].action == "entity_retired"` (la regola di `check_index.py` e `merge_entities.py`), non la vecchia `action: retire` di aprile. Sostituisce la tabella «Retired IDs» di `UPDATE_PROTOCOL.md` (2026-12-02). Exit 0; 2 se il database non si legge | Yes |
| `python3 scripts/sync_site_data.py --check` | Nell'Action «Controlli PR» (F5.6): `docs/data/edf_calls.json` identico a `rawdata/edf_calls.json`; il filtro dei percorsi comprende `rawdata/edf_calls.json`. |
| `python3 scripts/checks/test_wikidata_scripts.py` | Prova senza rete (2026-12-09) di `enrich_wikidata.py` (`--db` inesistente, `--ids` su schede già arricchite, riga `Next:` con `--db`; dal 2026-12-11 `instance_of` `[]` senza P31 e blocco sostituito con `--force` intero in `history[].old`) e `fetch_wikidata_websites.py` (schede ritirate saltate, `--db`, `--dry-run` che non scrive), su un database finto in una cartella temporanea e con le funzioni di rete sostituite; non legge né scrive `docs/data/`. Exit 1 se una prova fallisce. Nell'Action «Controlli PR» | Yes |
| `python3 -B -I scripts/checks/test_import_investors_crunchbase.py` | Prova senza rete (2026-12-09) di `import_investors_crunchbase.py`: su un database finto con `--db`, le coppie tolte e registrate nella `history[]` (i quattro tipi di voce descritti nell'*Investor pipeline*) non vengono ricreate e sono elencate nel report; una rimozione seguita da un ripristino non conta più; una rimozione di un altro tipo di relazione non conta; le voci del 2026-03-28 con un nome breve contenuto nel nome di una scheda attiva e di una ritirata (come «HTGF»), con la tabella fissa e con un nome che non corrisponde a nessuna scheda (elencata come non risolta); una voce `relationships_moved_out` su una società poi ritirata; investitore e società ritirati senza canonica saltati; l'avviso sulle relazioni nuove verso società con investitori tolti; `--dry-run` non scrive; la seconda corsa non riscrive il file; `--db` inesistente esce con 2. Controlla che `docs/data/database.json` non cambi. Nell'Action «Controlli PR» | Yes |
| `python3 -B -I scripts/checks/test_patch_qid_removed.py` | Prova (2026-12-10) di `patch_qid_removed.py --retired-duplicate` su un database finto e un file dei candidati finto in una cartella temporanea: la ritirata col QID tolto e rimesso, uguale a quello del canonico, perde il QID, tiene il blocco `sources.wikidata`, riceve una voce di `history` e una `qid_removed` (`retired_duplicate`, `qid_kept_on`), il candidato diventa `rejected`, le altre schede non cambiano e il database passa `validate.py`; rifiuti senza scrivere (ritirata senza l'opzione, QID lasciato dall'unione, QID diverso dal canonico, `qid_restored`, ritirata senza canonico, canonico ritirato, QID messo solo prima della rimozione, `--label` diverso dal blocco, scheda attiva, opzioni incompatibili, `--apply` senza `--history-letta`); su una scheda attiva lo script fa quello che faceva prima. Etichetta del blocco null o assente (2026-12-10): scheda attiva, ritirata (confronto col canonico), blocco orfano (rifiuto). Non legge né scrive `docs/data/` né `work/qid_candidates.json`. Nell'Action «Controlli PR» | Yes |
| `python3 -B -I scripts/checks/test_fetch_edf_bulk.py` | Prova senza rete (2026-12-10) di `fetch_edf_bulk.py`, con `urlopen` che fa fallire la prova se viene chiamato e un portale finto: nuovi tentativi su HTTP 429/5xx (con `Retry-After`) e su errori di rete, non su 404; `fetch_projects` dà `None` su errore e `[]` solo su lista vuota; su errore la call tiene i progetti di prima, la data vecchia e `_projects_error`; un `ccm2Id` pieno non è sostituito da uno vuoto; un `ccm2Id` vuoto si legge da `data/topicDetails/<id>.json` (poi dalla ricerca); topic gemelli 2021: progetti sotto il topic pubblico con `ccm2Id_projects`, errore se il documento nomina un altro topic; la tabella vera ha 33 righe, ENGRT I e topic pubblici presenti in `rawdata/edf_calls.json` (solo letto); `--update` ricontrolla le call vuote anche con `status` vuoto e quelle con `status` numerico; `IncompleteRead` ritentato e poi errore della richiesta; `description`/`budget_overview` pieni non si svuotano; nel rapporto i «ccm2Id not found» separati dagli errori; senza `--output` niente `_fetch_report` in `rawdata/`; `--output` scrive a parte, non tocca il file letto e rifiuta un file che esiste; `merge_edf_calls.py` legge l'estratto come prima. Nell'Action «Controlli PR» | Yes |
| `python3 -B -I scripts/checks/test_build_edf_entities.py` | Prova (2026-12-10) di `build_edf_entities.py`, copiato in una radice finta con grezzi, database e crosswalk finti: blocco `sources.edf` diverso solo per `extracted_at` lascia la scheda identica; blocco cambiato riscritto con voce `history` e blocco di prima in `old`; due PIC sulla stessa scheda danno un blocco solo (PIC primario tenuto, importi sommati, progetti, call e progetti coordinati distinti) e una voce sola; schede nuove con «Universidad» nel nome; seconda corsa identica; file delle eccezioni (`new_entity`, `assign` con motivo e fonte nella voce `history`, avviso su PIC che puntava a una scheda inesistente, righe sbagliate che fermano lo script senza scrivere, anche in dry-run); `--dry-run` non scrive; `validate.py` passa. Non legge né scrive `docs/data/`, `rawdata/`, `scripts/data/` del repo. Nell'Action «Controlli PR» | Yes |
| `python3 -B -I scripts/checks/test_patch_edf_participation.py` | Prova (2026-12-10) di `patch_edf_participation.py` su database, `edf_orgs.json` e grezzi finti in una cartella temporanea: importi e ruoli delle relazioni esistenti portati alle righe dei grezzi; righe dello stesso PIC e di due PIC della stessa scheda sommate e arrotondate al centesimo (0,1 + 0,2 = 0,3); campi di progetto con le trasformazioni dell'import (date a 10 caratteri, importi di progetto come numeri dalla PR #200 punto 6; importo dei grezzi non numerico rifiutato; `""` sulla scheda e vuoto nei grezzi non è un cambio), differenze di solo formato o di soli spazi ignorate, `objective` assente o segnaposto lasciato stare; rifiuti elencati mentre il resto si applica (relazione senza riga come `IN-0775`, ruoli diversi, ruolo vuoto nei grezzi, riga senza importo numerico dentro una somma, scheda ritirata, progetto assente dai grezzi, valore vuoto nei grezzi); nessuna relazione creata o tolta; voci `history` (vecchio, nuovo, file, md5, call, `_projects_fetched_at`) e una `edf_participation_updated` per scheda; `--ids` per progetto e per coppia, errori sugli ID; `--apply` senza `--why`; `_fetch_report` con errori rifiutato; dry-run che non scrive; seconda corsa senza cambi; rapporto CSV con la colonna dell'archivio; `validate.py` passa. Non legge né scrive `docs/data/` né `rawdata/`. Nell'Action «Controlli PR» | Yes |
| `python3 -B -I scripts/checks/test_import_edf_projects.py` | Prova (2026-12-10) di `import_edf_projects.py` copiato in una radice finta (lo script ha percorsi fissi): righe dello stesso PIC (casi Nokia `IN-0911` e Inserm `IN-0772` dell'estrazione del 2026-12-10) e di due PIC della stessa scheda danno una relazione con la somma arrotondata al centesimo; righe della stessa scheda con ruoli diversi, con un ruolo vuoto (`""` o `None`) o con una riga senza importo numerico (`None`, «abc») dentro una somma: nessuna relazione e un avviso; una riga senza la chiave `role` resta `participant`; riga singola come prima; partecipante nuovo di un progetto esistente creato, relazione esistente non cambiata; PIC senza `db_id` o assenti saltati con avviso; dry-run che non scrive; seconda corsa senza relazioni nuove; `validate.py` passa. Con lo script di origin/main prima della correzione fallisce in quattro prove (somma, ruoli diversi, importo mancante in una somma, ruolo vuoto). Nell'Action «Controlli PR» | Yes |
| `python3 -B -I scripts/checks/test_add_validation.py` | Prova (2026-12-12) di `add_validation.py` su un database finto in una cartella temporanea: con `confirmed_no_entry` il dry-run non scrive, `--apply` senza `--history-letta` è rifiutato, `--apply` scrive una sola voce `{status, description, author, datestamp}` (la forma di `IN-1353` e `IN-1356`) con «Decisive evidence» e «Weak point», nient'altro cambia e il risultato passa `validate.py`; rifiutati senza scrivere: scheda con QID, scheda di progetto EDF, `--evidence` o `--weak-point` mancanti o di soli spazi, `--why` vuoto o di soli spazi (anche con `confirmed`), scheda ritirata o inesistente, `--wikidata-id`; le chiavi della voce sono controllate nell'ordine; `confirmed` e `qid_restored` come prima. Nell'Action «Controlli PR». | Yes |
| `python3 -B -I scripts/checks/test_search_missing_qids.py` | Prova (2026-12-12) di `search_missing_qids.py --search` con le schede già cercate senza elemento (voce `confirmed_no_entry`, anche copiata da un'unione con `from_entity`), su un database finto in una cartella temporanea, con la ricerca Wikidata sostituita da una finta e la rete bloccata: queste schede non sono cercate e non entrano nel file dei candidati, il riepilogo ne dà numero e ID; una loro voce già nel file resta com'è, nell'ordine del database; con `--include-no-entry` sono cercate come le altre; `--search --dry-run` (con `--db`, `--candidates`) elenca cosa cercherebbe senza rete e senza scrivere; `--include-no-entry` o `--dry-run` senza `--search` sono un errore, e così `--db` senza `--candidates` o il contrario; con `--include-no-entry` il riepilogo conta solo le schede davvero cercate (non quelle riprese dal file). Le prove da riga di comando partono solo se lo script ha `--dry-run` (il codice di prima ignorava `--db` e avrebbe lavorato sui file veri, anche con un `--apply`). Database e `work/qid_candidates.json` veri mai scritti (md5). Sul codice di prima falliscono 5 prove su 7 e 2 vanno in errore. Nell'Action «Controlli PR» | Yes |
| `python3 -B -I scripts/checks/test_qid_pipeline_no_entry.py` | Prova (2026-12-12) delle fasi successive della ricerca dei QID con le schede `confirmed_no_entry`: `sparql_search_qids.py` (fasi A e B) e `reprocess_skipped_qids.py` (fasi A-E), caricati come moduli e lanciati (`main()`) su un database e un file dei candidati finti, con le funzioni di rete sostituite da finte che registrano le richieste e la rete vera bloccata: nessuna richiesta porta nome, sito o QID di queste schede (le schede di controllo sì) e le loro voci nel file restano uguali; con `--include-no-entry` sono cercate di nuovo. File veri mai scritti (md5). Sul codice di prima falliscono 2 prove e 2 vanno in errore. Nell'Action «Controlli PR» | Yes |
| `python3 -B -I scripts/checks/test_merge_entities.py` | Prova (2026-12-12) di `merge_entities.py` con voci `confirmed_no_entry`, su un database finto: perdente con la voce e vincitore con un QID (suo o adottato dal perdente): il dry-run la segna `<-- SEGNALE` e stampa una riga `SEGNALE:`, `--apply` non la copia sul vincitore e la conserva in `preserved.loser_no_entry_entries_not_copied` (le altre voci del perdente sono copiate come prima, il perdente la tiene); senza QID la voce è copiata come prima, con `from_entity`; vincitore con la voce che riceve il QID del perdente: riga `SEGNALE:`, la voce resta. Il risultato passa `validate.py`. Sul codice di prima falliscono tutte e 4. Nell'Action «Controlli PR» | Yes |
| `python3 -B -I scripts/checks/test_script_sicuri.py` | Prova (2026-12-11) di `import_edf_projects.py`, `patch_edf_objectives.py`, `patch_country_from_cb_hq.py` e `patch_edf_amounts.py` (PR #200 punto 6: stringa in float, `""` in null, voci di history, seconda corsa «Nothing to do.», valori come `"1,000.50"`, `" 5"`, `"-5"` rifiutati senza scrivere) copiati in una radice finta con database, `edf_orgs.json` e grezzi finti: `--help` e `-h` escono con 0 e non cambiano nessun file; un argomento sconosciuto e `--dry-run --apply` escono con errore e non cambiano nessun file; senza argomenti e con `--dry-run` nessun file cambia; con `--apply` ciascuno scrive il suo cambio, con il file uguale a `json.dumps(..., ensure_ascii=False, indent=2)` (per `patch_edf_objectives.py`, che prima scriveva su una riga). Con gli script di main prima della correzione fallisce in 19 casi. Per `patch_country_from_cb_hq.py --apply` prova anche che un `sources.infonodes` null resti null sulle schede senza paese da scrivere e che il paese sia scritto nelle forme della PR #200 (`United States`, `Netherlands`, `Czechia`, `Russia`); con lo script di prima fallisce. Dal 2026-12-11 prova con le stesse regole anche `patch_normalize_infonodes_country.py` (schede `IV-` finte): cambiano solo le quattro grafie della tabella, sulle schede attive; ritirata, blocco `null`, blocco assente e «usa» minuscolo restano uguali; una voce di `history` per scheda, nessuna `validation`; `--apply` senza `--history-letta`, `--why` o `--author` è un errore; un file non scritto con `indent=2` è rifiutato; la seconda corsa stampa «Nothing to do.» e non riscrive. Non legge né scrive `docs/data/` né `rawdata/`. Nell'Action «Controlli PR» | Yes |
| `python3 -B -I scripts/checks/test_site_search.py` | Prova (2026-12-10) della ricerca per nome del sito che ignora punteggiatura e accenti: fa girare con `node` la funzione vera `normSearch` di `docs/web/search-normalize.js` (minuscolo, accenti tolti con NFD, ø ł đ æ œ ß ı in ASCII, ogni carattere che non è lettera o cifra come spazio, spazi ridotti). Casi: «rolls royce» → «Rolls-Royce», «d orbit» → «D-Orbit», «safran electronics defense» → «Safran Electronics & Defense», «universite de bordeaux» → «Université de Bordeaux», «cy4gate», e il contrario; testo vuoto o solo punteggiatura dà ''; un nome greco e uno cirillico restano lettere (la prova fallisce se il separatore diventa solo ASCII). Sui nomi veri di `docs/data/database.json` e `edf_orgs.json` (solo letti): ogni pezzo di nome che la ricerca di prima (solo minuscolo) trovava, la nuova lo trova ancora; funzione idempotente; nessun nome vuoto. Controlla anche che `search.html` e `networks.html` carichino il file prima del codice che lo usa e che `renderAc`/`renderAcB` di `app.js` e `renderAc` di `networks.html` lo usino, con l'ID della scheda confrontato solo in minuscolo. Serve `node` (c'è sui runner `ubuntu-latest`). Nell'Action «Controlli PR» | Yes |
| `python3 scripts/checks/check_secrets_paths.py [cartella]` | Nei file tracciati (o in una cartella, per le prove) nessun percorso personale (`/home/<utente>/`, `/Users/…/`, `C:\Users\…`), chiave privata, token noto (GitHub, `sk-`, AWS, Exa), segreto assegnato o email di provider personali; non stampa mai il valore intero. Exit 1 con l'elenco. Gira su **tutte** le PR nell'Action `Segreti e percorsi` (F5.3) | Yes |
| `python3 -I scripts/check_parte_di_branch.py` | Controlla in sola lettura che un branch abbia solo aggiunto legami `parte_di` (e le relative validation) rispetto a `origin/main`. Limite: confronta con `origin/main` di oggi, non con il punto da cui parte il branch; se main è andato avanti (altre PR di dati fuse), le schede cambiate da quelle PR risultano come errori del branch: aggiornare il branch su main o passare `--base $(git merge-base origin/main HEAD)` | Yes |
| `python3 -I scripts/check_investment_branch.py [--base REF] [--db PERCORSO]` | Controlla in sola lettura che un branch abbia solo aggiunto relazioni `investment` come le scrive `add_investment.py`, rispetto al punto da cui parte il branch (default `git merge-base origin/main HEAD`, dopo `git fetch`; un altro riferimento con `--base`): entità uguali e nello stesso ordine; relazioni di prima identiche, nuove solo in coda, `investment` senza `id` né `details.lead`, `source_ref` http(s), date vere e non future, `history` di una voce, coppia nuova, source `IV-`/`IN-` con ruolo investor e target `IN-` non ritirati; cambia solo la scheda target, e solo `history` e `validation` in coda (una voce `relationships` con `new` = la relazione e una `confirmed` con lo stesso `source_ref` per relazione); top-level solo `_updated` (data vera, non futura, non precedente alla base). Sul contenuto delle voci nuove: solo le chiavi che scrive `add_investment.py`, `source: "manual"` nella voce di history del target, stesso autore con «approved» nelle tre voci, stessa data in `created_at` e nelle tre voci, descrizioni non vuote, `source_ref` senza spazi o a capo. Il testo di `--why` va letto nel diff. Avvisa senza fallire se nella history del target non c'è una rimozione precedente della coppia o se esiste la relazione inversa. Exit 1 con l'elenco degli errori, 2 se il riferimento git o un file non si legge. `--base-file` legge il riferimento da un file (prove). Prova: `scripts/checks/test_check_investment_branch.py` (database finto, nell'Action «Controlli PR») | Yes |
| `python3 scripts/patch_set_infonodes.py ID tax_id\|website VALORE --source … --why …` | Dry-run di default: scrive `tax_id` o `website` (dal 2026-12-06) in un campo vuoto (con fonte primaria, anche in `source_ref` della voce di history; `--source-ref` è un alias di `--source`); per `website` valore e fonte devono essere URL http(s) e il controllo dei doppioni ignora `www.`, `http`/`https` e `/` finale; rifiuta se il campo ha già un valore, se la scheda è ritirata o se un'altra scheda attiva ha lo stesso valore (con `--history-letta --apply`). Il sito mostra `website` nella riga «Website» della card Infonodes (`app.js`, `infCardBody`) e in `networks.html` (prima di `crunchbase.website`), non nell'intestazione del profilo | Dry-run yes; `--apply` no (il campo si riempie una volta) |
| `python3 scripts/patch_normalize_infonodes_country.py [--history-letta --apply --why … --author …] [--db PERCORSO]` | Dry-run di default (2026-12-11, decisione della PR #200): scrive `sources.infonodes.country` in una sola forma con una tabella fissa («USA» → «United States», «Russian Federation» → «Russia», «The Netherlands» → «Netherlands», «Czech Republic» → «Czechia»; solo uguaglianza esatta). Tocca solo quel campo; salta le schede ritirate (tengono il contenuto originale) e i blocchi `infonodes` null o assenti, senza crearli. Per ogni scheda cambiata una voce in coda a `history` (`source: "manual"`, `author`, `old`, `new`, descrizione con `--why` e la PR #200); nessuna voce `validation` (stesso paese in un'altra grafia, nessuna fonte nuova; la tabella degli stati di `UPDATE_PROTOCOL.md` non ne ha una); `_updated` al giorno. Si ferma senza scrivere se il file non è nel formato `indent=2`, `ensure_ascii=False`. Attenzione: `patch_investor_countries.py` e `patch_country_from_cb_hq.py` scrivono ancora «USA» in alcuni casi; se rilanciati, rilanciare dopo anche questo. Prova: `scripts/checks/test_script_sicuri.py` | Sì: la seconda esecuzione stampa «Nothing to do.» |
| `python3 scripts/patch_remove_edf_duplicates.py ID --keep EDF-NNNN --why …` | Dry-run di default: toglie da una scheda le relazioni `edf_participation` che sono copie identiche (stesso progetto, ruolo e contributo UE) di relazioni di un'altra scheda attiva; si ferma (exit 2) se una non ha copia; le relazioni tolte restano intere nella `history` (con `--history-letta --apply` scrive). Nato dal caso Airbus Defence and Space (2026-11-19). |
| `python3 scripts/patch_remove_relationships.py ID --source-ref crunchbase_top_investors [--only IV-NNNN …] --why …` | Dry-run di default: toglie le relazioni `investment` con target `ID` e quel `source_ref` (o solo quelle dei source dati con `--only`) senza spostarle su un'altra scheda; non tocca altri tipi né le relazioni in cui la scheda è il source. Ogni relazione tolta resta intera nel campo `old` di una voce di `history` della scheda, più una voce `relationships_removed`. Rifiuta schede ritirate, ID inesistenti e un ID che è solo source di quelle relazioni (l'investitore al posto dell'azienda); `--history-letta --apply` per scrivere. Nato dalla revisione di Eolo del 2026-12-02 (relazioni nate da profili Crunchbase sbagliati, es. `IV-0113` → `IN-1163`). `check_b3_branch.py` le accetta solo se la copia nella `history` è identica alla relazione di prima | Sì: la seconda esecuzione stampa «Nulla da fare» |
| `python3 scripts/patch_qid_removed.py ID QID_TOLTO --orphan-wikidata-block --label … --is … --why … [--evidence … --weak-point …]` | Dry-run di default: per una scheda con `wikidata_id` già null che porta ancora il blocco `sources.wikidata` del QID tolto prima (`IN-1300`, `IN-1338`). Controlla che la `history` registri la rimozione di quel QID e che l'ultimo arricchimento del blocco sia per quel QID; sposta il blocco intero nel campo `old` di una voce di `history`, lo mette a null e aggiunge una voce `qid_removed` (`orphan_block: true`). Non tocca `work/qid_candidates.json`; rifiuta una scheda che ha ancora un `wikidata_id` e un `--label` diverso dall'etichetta del blocco o un blocco senza etichetta (2026-12-10). Senza l'opzione lo script si comporta come prima (dal 2026-12-10 anche con l'etichetta null: niente `TypeError`) | Sì: la seconda esecuzione stampa «Nulla da fare» |
| `python3 scripts/patch_qid_removed.py ID_RITIRATA QID --retired-duplicate --label … --is … --why … [--evidence … --weak-point …]` | Dry-run di default (2026-12-10): la sola eccezione al rifiuto delle schede ritirate. Vale per una ritirata il cui QID era stato tolto (`null_wikidata_id`, voce `wikidata_id` verso null, `qid_removed`/`qid_nulled_duplicate`) e poi rimesso dopo la rimozione, senza `qid_restored` successiva, ed è lo stesso QID del canonico attivo (`canonical` della voce `entity_retired`): i 5 casi rimessi da `search_missing_qids.py` il 2026-06-18 (`IN-0287`, `IN-0366`, `IN-0401`, `IN-1014`, `IN-1253`; sulla base del 2026-12-10 le altre 18 ritirate con QID sono rifiutate). Stampa `history` e `validation` della scheda; scrive `wikidata_id` null, una voce di `history` (field `wikidata_id`, con le date di rimozione e di rimessa e il canonico che tiene il QID) e una `qid_removed` con `retired_duplicate: true` e `qid_kept_on`; candidato `rejected` come nel caso normale; il blocco `sources.wikidata` resta (rifiuta `--clear-wikidata-block` e `--orphan-wikidata-block`, e un `--label` diverso dall'etichetta del blocco; blocco senza etichetta: confronto col blocco del canonico, 2026-12-10). Il sito cambia solo nella pagina dei paesi (`docs/reports/countries/index.html`, che non toglie le ritirate): il riquadro «entities with Wikidata QID» scende per Australia, Brasile, Italia e Svezia. `check_b3_branch.py` accetta la scheda come `qid_removed`. La seconda esecuzione si ferma (`wikidata_id` già null), senza scrivere | No: la seconda esecuzione esce con errore, senza scrivere |
| `python3 scripts/add_validation.py ID --status confirmed\|bad_crunchbase_match\|qid_restored\|share_class_variant\|confirmed_no_entry --why … [--wikidata-id QNNN] [--evidence … --weak-point …]` | Dry-run di default: aggiunge una sola voce di `validation` senza cambiare altri campi; `qid_restored` (2026-11-19) richiede `--wikidata-id` uguale al QID attuale della scheda e chiude un caso del controllo 12 (QID tolto e rimesso, verificato e tenuto); `confirmed_no_entry` (2026-12-12) registra una scheda cercata su Wikidata senza trovare un elemento: solo su schede senza `wikidata_id` e non di progetto EDF (`edf_project`), con `--evidence` (cosa si è cercato e quando) e `--weak-point` obbligatori; `--evidence` e `--weak-point`, facoltativi con gli altri stati, aggiungono «Decisive evidence: …. Weak point: ….» al testo di `--why`; un `--why` vuoto è rifiutato (dal 2026-12-12). `--history-letta --apply` per scrivere. `check_b3_branch.py`, `check_investment_branch.py` e `check_parte_di_branch.py` non accettano una scheda cambiata solo da questo script (la segnalano come cambio non previsto, come per `confirmed` e `qid_restored`): per questi commit si legge il diff. Prova: `scripts/checks/test_add_validation.py` |
| `python3 scripts/add_parte_di.py FIGLIA CAPOGRUPPO …` | Dry-run di default: aggiunge UN legame `parte_di` con `--author` (approvazione) e `--history-letta --apply` (vedi `UPDATE_PROTOCOL.md`, *Group links*) | Dry-run yes; `--apply` no (id nuovo) |
| `python3 scripts/add_investment.py INVESTITORE TARGET --source-ref URL …` | Dry-run di default: aggiunge UNA relazione `investment` con fonte primaria (URL in `source_ref`), `--author` (approvazione) e `--history-letta --apply`; avvisa se la coppia non era mai stata tolta prima o se esiste la relazione inversa (vedi `UPDATE_PROTOCOL.md`, *Adding an investment relationship*) | Dry-run yes; `--apply` no |
| `python3 scripts/parse_ishares.py <csv>` | Prints normalised rows to stdout | Yes |
| `python3 scripts/audit_quality.py --dry-run` | Audit B+C+D report only — never modifies DB; skips retired cards (`entity_retired`) in every audit, Audit D counts shared QIDs among active cards only (2026-12-06) | Yes |
| `python3 scripts/enrich_wikidata.py --dry-run [--ids ID,...] [--db PATH]` | Fetch + print Wikidata data, no DB writes (`--help`/`-h`: usage only, no network, works with `python3 -OO` too); never enriches retired cards (`entity_retired`), also with `--force` (2026-12-06). Since 2026-12-09: `--db` on a file that does not exist is an error (exit 2, no traceback; without `--db`, a missing default database is the same error naming the default path); with `--ids` and without `--force` it lists the given cards that are already enriched and says that `--force` is needed to re-enrich them; with `--db` the final `Next:` line names that file | Yes |

### Wikidata enrichment

```bash
# Populate sources.wikidata for all entities with a wikidata_id (skips already-enriched)
#   Reads: docs/data/database.json  |  API: wbgetentities (batches of 50, 2s delay)
#   Writes: docs/data/database.json (sources.wikidata + history[] + validation[wikidata_enriched])
python3 scripts/enrich_wikidata.py [--dry-run]

# Force re-enrichment of ALL entities (including already-enriched) — use after bulk QID updates
python3 scripts/enrich_wikidata.py --force [--dry-run]

# Re-enrich only some cards (e.g. after correcting their items on Wikidata); --ids can be repeated
python3 scripts/enrich_wikidata.py --ids IN-0497,IN-0673 --force --diff --dry-run
python3 scripts/enrich_wikidata.py --ids IN-0497,IN-0673 --force --diff

# Try a run on a copy of the database
python3 scripts/enrich_wikidata.py --db /path/to/copy.json [...]
python3 scripts/validate.py /path/to/copy.json

# Validate
python3 scripts/validate.py
```

Re-run safety: without `--force`, skips entities that already have `sources.wikidata` → safe to re-run after new QIDs are applied.

Opzioni aggiunte il 2026-12-05 (Brontolo 4, branch `code/enrich-wikidata-schede`):
- `--ids ID,...` (anche ripetuta): lavora solo su quelle schede, nell'ordine dato; con `--force` riscrive solo quelle (una voce `history` e una `wikidata_enriched` per scheda, nessuna sulle altre). Un ID che non esiste o senza `wikidata_id` ferma lo script con exit 2 prima di chiamare Wikidata e prima di scrivere. Non si combina con `--types`. Dal 2026-12-06 anche una scheda ritirata ferma lo script con exit 2 (vedi sotto).
- `--db PATH`: legge e scrive quel file invece di `docs/data/database.json`; stampa una riga `Database: PATH`.
- Argomenti sconosciuti, abbreviati (`--dry`) o senza valore (`--types` da solo) sono un errore (argparse, exit 2); prima venivano ignorati. `--types` ripetuta: vale l'ultima (prima valeva la prima).
- Senza le opzioni nuove l'uscita e il file scritto erano identici a quelli della versione precedente (prova del 2026-12-05 su copie: dry-run completo `--force --diff` e scrittura senza `--force`). Dal 2026-12-06 non è più vero (vedi *Schede ritirate* sotto): ogni giro senza `--ids` stampa in più la riga `Retired cards with wikidata_id (skipped): N` e con `--force` le 23 ritirate con QID non sono più riscritte (886 bersagli invece di 909); sulle schede attive bersagli e file scritto restano identici (prova del 2026-12-06 su copie, con risposta di Wikidata finta).

Schede ritirate (2026-12-06, decisione di Nelson, opzione B): lo script non arricchisce mai una scheda ritirata (`history[].action == "entity_retired"`, la regola di `list_retired.py`), in nessuna modalità, `--force` compreso; la lapide resta com'era al ritiro, `wikidata_id` e `sources` compresi. Senza `--ids` stampa `Retired cards with wikidata_id (skipped): N`, contate dopo il filtro `--types`. Con `--ids` una ritirata ferma lo script con exit 2 e il messaggio `retired card (entity_retired), never enriched`, prima della rete; il controllo viene prima di quello sul QID, quindi vale anche per una ritirata senza QID.

`instance_of` senza P31 (2026-12-11, PR #200 punto 8): lo script scrive `[]` e non più `null` quando l'elemento non ha P31 (nessuna dichiarazione o solo `novalue`/`somevalue`/deprecate); gli altri campi restano `null`, `aliases` era già sempre una lista. Prova senza rete in `scripts/checks/test_wikidata_scripts.py` (`InstanceOfList`).

Blocco sostituito conservato (2026-12-11, difetto trovato da Costacurta): con `--force` su una scheda che ha già `sources.wikidata`, la voce `history[]` scritta ha `old` = blocco precedente intero (come `patch_clear_crunchbase.py` per `sources.crunchbase`), `new` = il testo di sempre `sources.wikidata populated (QID)` e una `description` che dice la data del blocco sostituito; il dry-run lo annuncia per ogni scheda. Alla prima scrittura `old` resta `null`. Le voci scritte prima con `--force` hanno `old: null` e il blocco di allora non è recuperabile dal database (solo da git). `check_b3_branch.py` (2e) accetta una riscrittura che conserva il blocco di quel momento. Prova senza rete: `ForceKeepsOldBlock` in `scripts/checks/test_wikidata_scripts.py`.

Trappole note (non cambiate): con `--force` senza `--ids` rilegge tutte le schede attive con QID (909 il 2026-12-05 contando le 23 ritirate, 886 dal 2026-12-06) e porta dentro ogni cambiamento di Wikidata, compreso il rinvio di `IN-0808` (Q131885373 → Q131788147: paese «France», fondazione 2008 della SAS francese); fino al 2026-12-11 la voce `history` scritta aveva `old: null` anche quando sostituiva un blocco, che quindi non restava registrato (vedi sotto); `languages=en` (etichette solo in inglese); per P17 e P571 prende il primo valore tra i preferiti, altrimenti tra i normali (un valore giusto aggiunto come normale accanto a uno sbagliato normale non basta).

### Data quality audit

```bash
# Run audit (adds reconciliation_documented, field_conflict and duplicate_wikidata_id validation entries)
#   Audit B: documents cross-dataset reconciliation basis for multi-source entities
#   Audit C: flags field-level conflicts across sources (country, headquarters)
#   Audit D: flags entities whose wikidata_id is shared with another active entity
#   Retired cards (entity_retired) are skipped by every audit (2026-12-06): no entry on them,
#   and they do not count in Audit D groups. Fixed path docs/data/database.json (no --db).
#   Safe to re-run: skips entities that already have the relevant validation status
python3 scripts/audit_quality.py [--dry-run]

# Validate
python3 scripts/validate.py
```

Schede ritirate negli altri script (2026-12-06): il filtro è stato aggiunto solo agli script ancora in uso (`enrich_wikidata.py`, `audit_quality.py`, poi il 2026-12-09 `fetch_wikidata_websites.py`; lo avevano già `search_missing_qids.py`, `patch_qid_removed.py` (salvo `--retired-duplicate`, 2026-12-10), `add_validation.py`, `add_parte_di.py`, `merge_entities.py`, `patch_set_crunchbase.py`, `patch_set_infonodes.py`, `patch_rename_entity.py`, `patch_clear_infonodes.py`, `patch_remove_relationships.py`, `patch_cb_remove_investors.py`, `check_b3_branch.py`). Questi script non filtrano le ritirate e non vanno rilanciati senza aggiungerlo (quasi tutti import o patch una tantum di aprile; `import_edf_websites.py` è invece nella *Website enrichment pipeline* qui sotto): `build_database.py`, `build_edf_entities.py`, `dedup_entities.py`, `fetch_edf_bulk.py`, `import_by_wikidata.py`, `import_crunchbase_csv.py`, `import_edf_projects.py`, `import_edf_websites.py`, `import_investors_csv.py`, `import_ishares_aerospace.py`, `import_mintl_companies.py`, `import_startups.py`, `merge_edf_calls.py`, `migrate_old_db_investors.py`, `patch_country_from_cb_hq.py`, `patch_country_quality.py`, `patch_edf_objectives.py`, `patch_hq_conflicts.py`, `patch_hq_conflicts2.py`, `patch_investor_countries.py`, `patch_iv_countries_*.py`, `reprocess_skipped_qids.py`, `sparql_search_qids.py` (elenco della revisione del 2026-12-06; `parse_ishares.py` non c'è perché stampa su stdout e non scrive il database). `fetch_wikidata_websites.py` filtra le ritirate dal 2026-12-09 ed è stato tolto dall'elenco.

### Website enrichment pipeline

Run once per enrichment cycle in this order:

```bash
# 1. Import EDF web_link field → sources.infonodes.website
#    Reads: docs/data/edf_orgs.json, docs/data/database.json
#    Writes: docs/data/database.json (sources.infonodes.website + history[])
#    Skip: entities that already have crunchbase.website
python3 scripts/import_edf_websites.py [--dry-run]

# 2. Fetch official website (P856) from Wikidata for companies with wikidata_id but no website
#    Reads: docs/data/database.json  |  API: SPARQL (batches of 50, 2s delay)
#    Writes: docs/data/database.json (sources.infonodes.website + history[])
#    Skips retired cards (entity_retired) and prints how many (2026-12-09).
#    --dry-run still sends the SPARQL queries; it only skips the write.
#    --db PATH reads and writes a copy (default docs/data/database.json; a missing file is exit 2);
#    then the final "Next:" line names the copy. Unknown arguments are an error (exit 2).
python3 scripts/fetch_wikidata_websites.py [--dry-run] [--db PATH]

# 3. Validate
python3 scripts/validate.py
```

Re-run safety: both scripts skip entities that already have a website set → safe to re-run.

Attenzione (2026-12-06): `import_edf_websites.py` non salta le schede ritirate; vedi *Schede ritirate negli altri script* sopra. `fetch_wikidata_websites.py` le salta dal 2026-12-09 (sulla base del 2026-12-09: 40 bersagli invece di 41, esclusa la ritirata IN-1428). Se due bersagli hanno lo stesso QID (oggi `IN-1372` e `IN-1378`, `Q5629432`), lo script scrive il sito solo sull'ultimo dei due: comportamento di prima, non cambiato.

### QID enrichment pipeline

```bash
# Phase 1 — Wikidata Search API (resumes from checkpoint if qid_candidates.json exists)
#    Reads: docs/data/database.json  |  Writes: work/qid_candidates.json (status=proposed/skipped)
#    API: wbsearchentities REST, 1.5s delay
#    Skips cards with a validation entry status=confirmed_no_entry (2026-12-12); --include-no-entry searches them
#    No-network preview, nothing written: --search --dry-run   |   copies: --db PATH --candidates PATH
python3 scripts/search_missing_qids.py --search

# Phase 1b — SPARQL label lookup + Reconciliation API for Phase 1 skipped entries
#    Reads: work/qid_candidates.json, docs/data/database.json  |  Writes: work/qid_candidates.json (in-place)
#    Never overwrites accepted/rejected entries; skips confirmed_no_entry cards (2026-12-12; --include-no-entry)
python3 scripts/sparql_search_qids.py

# Phase 2 — Human review
# Open work/qid_candidates.json
# Change each "proposed" entry to "accepted" or "rejected"

# Phase 3 — Apply accepted QIDs to database.json
#    Reads: work/qid_candidates.json (accepted only)
#    Writes: docs/data/database.json (wikidata_id + history[] + validation[])
#    Zero API calls
python3 scripts/search_missing_qids.py --apply

# Validate
python3 scripts/validate.py
```

Re-run safety: `--search` resumes from checkpoint. `--apply` skips entities that already have a wikidata_id.

Schede già cercate senza elemento (2026-12-12, revisione di Gambaro): `--search` non cerca le schede senza QID che hanno una voce `validation` `confirmed_no_entry` (scritta da `add_validation.py`; anche copiata da un'unione, con `from_entity`: l'unione dice che le due schede sono la stessa entità) e lo dice nel riepilogo, con numero e ID (sul database del 2026-12-12: `IN-1353`, `IN-1356`). Una loro voce già in `work/qid_candidates.json` resta com'è e al suo posto. Per cercarle di nuovo di proposito (un'assenza non è mai provata e Wikidata cresce): `--search --include-no-entry`; una scheda che ha già una voce nel file non è cercata comunque (ripresa): prima si toglie la sua voce. `--search --dry-run` non usa la rete e non scrive: elenca le schede che cercherebbe (`WOULD SEARCH`) e quelle saltate. `--db` e `--candidates` per lavorare su copie, sempre insieme: uno solo è un errore (con il solo `--db` lo script avrebbe scritto il file dei candidati vero). Con `--include-no-entry` il riepilogo conta solo le schede davvero cercate. Prova: `scripts/checks/test_search_missing_qids.py`. La stessa regola vale nelle fasi successive (2026-12-12, revisione di Albertini): `sparql_search_qids.py` (fasi A e B) e `reprocess_skipped_qids.py` (tutte le fasi, A-E) non mandano richieste per queste schede e non le propongono; all'inizio stampano numero e ID; `--include-no-entry` le include. Per leggere le schede marcate leggono `docs/data/database.json` (prima `sparql_search_qids.py` leggeva solo il file dei candidati). I due script ora hanno argparse: `--help` stampa l'aiuto invece di far partire la ricerca in rete. Prova: `scripts/checks/test_qid_pipeline_no_entry.py`.

### QID second-pass pipeline (`reprocess_skipped_qids.py`)

Run after the main QID pipeline to recover skipped entries via four strategies:

```bash
# Runs all 4 phases in sequence — safe to re-run (skips already-proposed/accepted/rejected)
#    Phase A: fix disqualify false positives (0 API calls, in-memory re-evaluation)
#    Phase B: P856 website reverse SPARQL lookup (2s delay, batch=10 entities)
#    Phase C: P31 type confirmation for no-description entries (SPARQL)
#    Phase D: results[1-4] re-search for wrong-top-result entries (Wikidata API, 1.5s delay)
#    Writes: work/qid_candidates.json only — never touches database.json
python3 scripts/reprocess_skipped_qids.py

# Then review qid_candidates.json (proposed → accepted/rejected), then apply:
python3 scripts/search_missing_qids.py --apply
python3 scripts/validate.py
```

### EDF raw data fetch: `fetch_edf_bulk.py` (correzioni del 2026-12-10)

Usa la rete e, senza `--output`, riscrive `rawdata/edf_calls.json`: non si lancia senza un sì di Nelson (passo 3 del verdetto di Pisolo, `work/agenti-2026-12-10/pisolo/VERDETTO.md`). Procedura in `UPDATE_PROTOCOL.md`, *EDF data refresh pipeline*.

```bash
#   Reads:  rawdata/edf_calls.json (existing data), scripts/data/edf_twin_topics_2021.json
#   Writes: --output FILE (new file) or, without it, rawdata/edf_calls.json
python3 scripts/fetch_edf_bulk.py --output /percorso/edf_calls_fetch_AAAA-MM-GG.json
```

- Un errore di rete o HTTP non è più una lista vuota: la call tiene i progetti che aveva, prende `_projects_error` (il motivo) e la data vecchia; `--update` la ricontrolla. Nuovi tentativi su 429/5xx e su errori di rete.
- Fase 1: un `ccm2Id`, una `description` o un `budget_overview` già noti non si svuotano più (anche la ricerca di riserva scrive solo valori pieni). Un `ccm2Id` vuoto si legge da `data/topicDetails/<id>.json`, poi dalla ricerca.
- EDF 2021: il portale tiene i progetti sotto topic gemelli `<topic>-2` (`topicExists` false) con un `ccm2Id` proprio. La tabella fissa `scripts/data/edf_twin_topics_2021.json` (33 righe, fonte per ogni riga, verificate sul portale il 2026-12-10; EPW e SGNS aggiunti lo stesso giorno) li elenca; i progetti si scrivono sotto il topic pubblico e i `ccm2Id` gemelli nel campo della call `ccm2Id_projects`. Se il documento di un progetto nomina un altro topic, la call va in errore. Quattro topic pubblici 2021 non hanno gemello (`_public_2021_topics_without_twin`): i loro progetti (EU HYDEF, EPC, ARTURO, ECOBALLIFE) sono gestiti da OCCAR ed EDA e non sono sul portale (`_indirect_management_2021`).
- `--update` ricontrolla le call senza progetti con qualunque `status` (le 2021 hanno `status` vuoto), quelle con `_projects_error` e quelle con `status` numerico (il portale dà `''` o codici come `31094502`, mai parole: le parole «open»/«forthcoming» restano nel codice ma oggi non scattano). Non scopre call nuove: salta la fase 1.
- Errori di trasferimento HTTP (`http.client.IncompleteRead` e simili) sono errori della singola richiesta, con nuovi tentativi: non fermano più la corsa senza salvare.
- `--output FILE` scrive un estratto a parte (il file non deve esistere) e lascia `rawdata/edf_calls.json` com'è. L'estratto ha in più `_fetch_report`: `phase1_errors` e `calls_with_errors` (richieste fallite: devono essere vuoti), `calls_without_ccm2id` (il portale risponde ma il topic non ha `ccm2Id`: non è un errore), `calls_that_lost_projects`, `projects_per_year`. Senza `--output` il rapporto si stampa soltanto e `rawdata/edf_calls.json` non lo riceve, così nessun rapporto vecchio passa da un merge all'altro. `merge_edf_calls.py` legge l'estratto come prima.
- Le fonti della tabella dei gemelli (`source_logs`) sono registri locali in `work/agenti-2026-12-10/`, non tracciati da git; gli URL del portale nella riga restano la fonte pubblica.
- Se `test_real_table` della prova fallisce in una PR che non tocca lo script, un topic pubblico 2021 è sparito da `rawdata/edf_calls.json`: va aggiornata la tabella.
- `_projects_fetched_at` ora vuol dire «ultima lettura riuscita della lista», anche se vuota.
- Prova: `scripts/checks/test_fetch_edf_bulk.py`.

### EDF participant entities: `build_edf_entities.py` (correzioni del 2026-12-10)

Step 2 della *EDF data refresh pipeline* di `UPDATE_PROTOCOL.md`. Percorsi fissi: per le prove si copia in una radice finta (`scripts/`, `rawdata/`, `docs/data/`).

```bash
#   Reads:  rawdata/edf_calls.json, docs/data/database.json, docs/data/edf_orgs.json,
#           scripts/data/edf_pic_exceptions.json (if present)
#   Writes: docs/data/database.json, docs/data/edf_orgs.json
python3 scripts/build_edf_entities.py --dry-run [--exceptions FILE]
python3 scripts/build_edf_entities.py [--exceptions FILE]
```

- Il blocco `sources.edf` si confronta senza `extracted_at`: se non cambia altro la scheda resta identica (niente voce `history`, `extracted_at` vecchio tenuto). Prima ogni corsa scriveva una voce su ogni scheda abbinata (1.042 su 1.046 con i grezzi di origin/main, 573 su 1.054 con l'estrazione del 2026-12-10). `extracted_at` vuol dire quindi «data dell'ultimo cambiamento del contenuto del blocco», non «data dell'ultima corsa».
- La voce `history` di un blocco cambiato tiene il blocco di prima intero in `old` (principio 5 del protocollo; prima `old` era null) e dice «updated»; per una scheda che non aveva blocco `old` resta null e dice «added».
- Più PIC sulla stessa scheda (dal crosswalk, per nome esatto o per eccezione): un solo blocco, senza campi nuovi. `pic`, `eu_url`, `activity_type`, `type_code`, `sme`, `country`, `country_code`, `city`, `web_link` sono del PIC primario (quello già nel blocco della scheda, altrimenti il primo PIC incontrato nei grezzi); `total_eu_contribution` è sommato; `project_count`, `call_count` e `coordinator_count` contano progetti, call e progetti coordinati distinti (due PIC che coordinano lo stesso progetto contano 1). Ogni PIC tiene i suoi dati in `edf_orgs.json`. Il dry-run elenca le schede con più PIC. Prima restava il blocco dell'ultimo PIC e ogni corsa riscriveva due voci `history`. Oggi nessuna scheda ha due PIC; con l'estrazione del 2026-12-10 il solo caso è MB Pharma (`IN-0861`), che per decisione di Nelson andrà su una scheda nuova con il file delle eccezioni.
- Nome delle schede nuove: le parole per «università» (`UNIVERSITY`, `UNIVERSIDAD`, `UNIVERSITÀ`, `UNIVERSITÄT`, `UNIVERSITEIT`, `UNIVERSITE`) restano nel nome («Universidad De Oviedo», non «De Oviedo»); l'abbinamento per nome continua a ignorarle. Le schede esistenti col nome rovinato (36) non cambiano: sono un lotto separato. Dal 2026-12-11 `normalize_name` (chiave di abbinamento e nome mostrato) passa prima per `clean_spaces`, la stessa funzione di `import_edf_projects.py`: 7 nomi dei grezzi hanno spazi doppi (es. PIC 998627417 «LEONARDO - SOCIETA PER  AZIONI»), che già si riducevano a uno; la novità è che U+200B e U+FEFF si tolgono (oggi nessun nome li ha: il dry-run sui dati di main è identico). `organization_name` in `edf_orgs.json` resta il valore dei grezzi.
- **File delle eccezioni per PIC** `scripts/data/edf_pic_exceptions.json` (versionato; letto se c'è; `--exceptions FILE` per un altro file, che deve esistere). Una riga per PIC, decisa da una persona: `{"pic", "action", "db_id", "reason", "source"}`, `reason` e `source` obbligatori, in inglese. `action: "new_entity"`: il PIC prende una scheda nuova, senza abbinamento per nome. `action: "assign"` con `db_id` `IN-NNNN` o `IV-NNNN`: il PIC va su quella scheda, che deve esistere e non essere ritirata. In `edf_orgs.json` questi PIC hanno `match_method: "manual"`, `match_confidence: "confirmed"`; la voce `history` cita il motivo e la fonte della riga. Un PIC del crosswalk che punta a una scheda che non esiste più, con una riga di eccezione, stampa un `WARN` come nel ramo normale. Un PIC già nel crosswalk tiene il suo `db_id` (le associazioni sono permanenti): una riga che lo contraddice (`assign` verso un'altra scheda, `new_entity` per un PIC abbinato a una scheda non creata per lui) è un errore; ogni errore ferma lo script prima di scrivere, anche in dry-run. Spostare un PIC già associato resta un'unione o una decisione a parte. Il file nel repo ha `rows` vuoto e una riga d'esempio in `_example_row`.
- Resta com'era: l'indice dei nomi comprende schede ritirate, investitori, persone e progetti (vedi *Schede ritirate negli altri script*); il dry-run va letto.
- Prova: `scripts/checks/test_build_edf_entities.py`.

### EDF participation pipeline (2026-04-23; correzioni del 2026-12-10)

```bash
# Create EDF-NNNN project entities + edf_participation relationships
#   Reads: rawdata/edf_calls.json, docs/data/edf_orgs.json, docs/data/database.json
#   Writes: docs/data/database.json (+78 EDF-NNNN entities, +1657 edf_participation rels)
python3 scripts/import_edf_projects.py            # dry run (default since 2026-12-11)
python3 scripts/import_edf_projects.py --apply    # writes

# Update existing relationships (eu_contribution, role) and project fields from the raw file
#   Reads: --raw (default rawdata/edf_calls.json), --edf-orgs, --db (defaults docs/data/)
#   Writes: --db only with --apply (values + history[] + validation[edf_participation_updated])
python3 scripts/patch_edf_participation.py [--ids EDF-NNNN,CARD:EDF-NNNN] [--report FILE.csv] [--archive OLD.json]
python3 scripts/patch_edf_participation.py --why "reason, in English" --apply

# Validate
python3 scripts/validate.py
```

Re-run safety: skips existing EDF-NNNN entities (matched by project_id) and duplicate relationships.

- `import_edf_projects.py`, `patch_edf_objectives.py`, `patch_country_from_cb_hq.py` (2026-12-11): fino a questa data scrivevano `docs/data/database.json` a ogni lancio, ignorando gli argomenti (il 2026-12-05 `patch_country_from_cb_hq.py --help` e il 2026-12-10 `import_edf_projects.py --help` hanno scritto il database). Ora usano `argparse`: `--help` stampa l'aiuto ed esce senza toccare nulla, un argomento sconosciuto è un errore, senza argomenti fanno un dry-run (stampano cosa farebbero) e scrivono solo con `--apply`; `--dry-run` resta accettato e non si combina con `--apply`. Con `--apply` output e dati sono quelli di prima; `patch_edf_objectives.py` scrive il database con `indent=2` e `ensure_ascii=False` come gli altri script (prima su una riga). Prova: `scripts/checks/test_script_sicuri.py`.
- `patch_country_from_cb_hq.py` (2026-12-11, secondo fix): con `--apply` trasformava in `{}` ogni `sources.infonodes` null delle schede `IN-`, anche quelle che non cambiava (su una copia di main `9d3c688`: 747 schede cambiate, di cui 746 solo per il `{}`, per un paese scritto, `IN-1300` Canada). Ora il blocco nasce solo sulla scheda dove scrive un paese (stessa copia: 1 scheda cambiata, 0 `{}`; `IN-1300` identica a prima; dry-run con lo stesso output). Il paese preso dall'ultimo pezzo della sede Crunchbase è scritto nelle forme decise nella PR #200 (`patch_normalize_infonodes_country.py`): `United States` (già prima da `USA`/`US`), `Russia` da `Russian Federation`, `Netherlands` da `The Netherlands`, `Czechia` da `Czech Republic`. La normalizzazione di `sources.wikidata.country` (caso 2) non cambia. Lo script continua a non saltare le schede ritirate e scrive voci `history[]` senza `author` né `old`/`new` (formato di aprile). Prova: `scripts/checks/test_script_sicuri.py`.

- `patch_edf_amounts.py` (PR #200, punto 6): una tantum. Scrive come numeri (float, come `eu_contribution` delle relazioni `edf_participation` e `sources.edf.total_eu_contribution`) `sources.edf_project.eu_contribution` e `overall_budget` delle schede `EDF-NNNN`, finora stringhe del grezzo; `""` diventa `null` (`EDF-0051` RESILIENCE, vuoto anche nei grezzi). Non legge i grezzi: converte il valore della scheda, controllando con `Decimal` che il float abbia lo stesso valore. Un valore che non è un numero decimale semplice (virgole, spazi, segni, lettere) ferma lo script: elenco `REFUSED`, nulla scritto, exit 1. Una voce di `history` per campo convertito (`field`, `old`, `new`, `author`, `source`, `description`), nessuna `validation`; `_updated`. Dry-run di default, `--apply` scrive, `--db PERCORSO` per una copia; seconda corsa «Nothing to do.». Sui dati del 2026-12-11: 301 schede, 600 stringhe in numero e 2 vuoti in null, `validate.py` passa sulla copia. Da allora `import_edf_projects.py` scrive numeri per i progetti nuovi (vuoto o non numerico: null con `WARN`) e `patch_edf_participation.py` scrive numeri. Codice e dati nella stessa PR: con il solo codice il controllo 13 fallisce sui 602 campi stringa. Prova: `scripts/checks/test_script_sicuri.py`.
- `import_edf_projects.py` (2026-12-10): le righe di un progetto i cui PIC portano alla stessa scheda (lo stesso PIC due volte, o due PIC della stessa scheda in `edf_orgs.json`) danno **una** relazione con la somma di `eu_contribution`, arrotondata al centesimo (prima vinceva la prima riga: con l'estrazione del 2026-12-10 Nokia Networks France `IN-0911` in 5G COMPAD avrebbe avuto 0 € invece di 412.023,14 e Inserm `IN-0772` in COUNTERACT 83.437,64 invece di 855.612,64). Righe della stessa scheda con ruoli diversi, una riga con ruolo vuoto (`""` o `None`: prima la relazione nasceva con quel ruolo; verdetto di Gongolo), o più righe della stessa scheda di cui una senza importo numerico (non viene tolta in silenzio dalla somma; revisione di Mammolo): nessuna relazione, riga `WARN` e conteggio nel riepilogo (nei grezzi del 2026-12-10: 0 casi per tutti e tre). Una riga senza la chiave `role` vale `participant`, come prima. Una riga sola: come prima. Lo script crea anche le relazioni dei partecipanti nuovi di progetti già nel database (18 con l'estrazione del 2026-12-10), ma non cambia relazioni né campi di progetto esistenti: lo fa `patch_edf_participation.py`. Non salta le schede ritirate (vedi sopra). Prova: `scripts/checks/test_import_edf_projects.py`.
- `import_edf_projects.py` (2026-12-11): il nome di un progetto nuovo è il `title` dei grezzi con gli spazi normalizzati (`clean_spaces`: a capo, tab, U+00A0, U+202F e spazi doppi diventano uno spazio, U+200B e U+FEFF si tolgono, spazi ai lati tolti; lettere e maiuscole come nei grezzi). Prima entrava com'era: 7 titoli dei grezzi avevano questi caratteri (`EDF-0011`, `0167`, `0178`, `0184`, `0199`, `0222`, `0224`, corretti sulle schede dalla PR #248). I nomi dei progetti già nel database non si riscrivono. Prova: `scripts/checks/test_import_edf_projects.py`.
- `patch_edf_participation.py` (2026-12-10, decisione 2b di Nelson; specifica in `work/agenti-2026-12-10/dotto3/PROPOSTA.md` § 4): dry-run di default. Per ogni relazione `edf_participation` esistente (o solo quelle di `--ids`: `EDF-NNNN` = progetto con le sue relazioni e i suoi campi, `SCHEDA:EDF-NNNN` = una sola relazione) porta `eu_contribution` alla somma delle righe del progetto i cui PIC portano alla scheda (arrotondata al centesimo se le righe sono più di una) e `role` al ruolo delle righe; per le schede di progetto porta `status`, `start_date`, `end_date`, `overall_budget`, `eu_contribution`, `objective` di `sources.edf_project` al valore dei grezzi, con le trasformazioni dell'import (date tagliate a `AAAA-MM-GG`, importi di progetto come numeri, float, dalla PR #200 punto 6: prima le stringhe del grezzo; `objective` senza spazi ai lati). Un importo di progetto dei grezzi che non è un numero (per esempio `"1,000"`) è rifiutato. Non sono cambi: differenze di solo formato numerico (`100` e `100.00`) o di soli spazi, un `objective` che la scheda non ha (`patch_edf_objectives.py`) o che nei grezzi è un segnaposto. **Rifiuta**, elenca nel rapporto e prosegue con il resto (exit 0): relazione senza riga nei grezzi (`IN-0775` su `EDF-0006` dopo l'estrazione del 2026-12-10), righe con ruoli diversi, riga con ruolo vuoto (il ruolo della relazione resta), più righe da sommare di cui una senza importo numerico (nessuna riga tolta in silenzio dalla somma), scheda di partenza o di progetto ritirata, progetto assente dai grezzi (con tutte le sue relazioni), valore vuoto nei grezzi su un campo pieno. Non crea e non toglie relazioni. Si ferma senza scrivere (exit 1) su `--apply` senza `--why`, `--ids` sconosciuti, un `project_id` doppio nei grezzi, un `_fetch_report` con richieste fallite. Con `--apply`: una voce di `history` per ogni valore cambiato sulla scheda che lo porta (la scheda di partenza per la relazione, con `field: relationships.eu_contribution`/`relationships.role` e `relationship`; la scheda di progetto con `field: sources.edf_project.<campo>`), con `old`, `new`, `raw_file` (percorso nel repo, o solo il nome se il file è fuori), `raw_md5`, `call_id`, `projects_fetched_at` e il `--why`; una voce `validation` `edf_participation_updated` per scheda cambiata; `_updated`. `--report` scrive un CSV dei cambi e dei rifiuti; `--archive` aggiunge la colonna del confronto con un grezzo più vecchio (`archive=DB`, `archive=raw`, `no row in archive`, `three values`). La seconda corsa stampa «Nothing to do.». Prova sui dati del 2026-12-10 (radice finta: estrazione come grezzi, build, import corretto, strumento): 117 relazioni (119 con l'import di origin/main, più Nokia e Inserm), 35 campi di progetto, 1 rifiuto (`IN-0775`), `validate.py` passa, enti con cifra in alto diversa dalla somma delle quote da 91 a 1 (`IN-0775`). Prova: `scripts/checks/test_patch_edf_participation.py`.

### Investor pipeline (new — 2026-04-22)

```bash
# Step 1 — Create IV-NNNN entities + investment relationships from crunchbase.top_investors
#   Reads: docs/data/database.json
#   Writes: docs/data/database.json (+IV entities, +relationships)
#   Flags: --dry-run (no writes), --wikidata (SPARQL country lookup per investor, ~2s each),
#          --db PATH (another database file, e.g. a copy for a trial; missing file -> exit 2)
#   Skips the pairs whose investment relationship was removed and recorded in history[]
#   (since 2026-12-09, see below)
python3 scripts/import_investors_crunchbase.py [--dry-run] [--wikidata] [--db PATH]

# Step 2 — Assign known countries to well-known investors (curated lookup table)
#   ~90 entries covering major VC firms, EU institutions, US agencies, large banks
#   Writes: sources.infonodes.country on matching IV-* entities
python3 scripts/patch_investor_countries.py [--dry-run]

# Validate
python3 scripts/validate.py
```

Re-run safety: both scripts are idempotent — no duplicate entities or relationships created.

**Relazioni tolte (2026-12-09).** Fino al 2026-12-09 `import_investors_crunchbase.py`, rilanciato, ricreava le relazioni `investment` tolte apposta, perché i `top_investors` di Crunchbase delle società le nominano ancora (sulla base di quel giorno 7: Sekunjalo, AEEI, AYO verso BT `IN-0059` e Saab `IN-1329`; Mirae Asset e IMM verso POSCO `IN-0289`). Ora salta la coppia (investitore, società) se la `history[]` delle schede registra la rimozione di una relazione `investment` di quella coppia, e nel report stampa «Skipped, removed earlier (recorded in history[]): N» con una riga per coppia (data, autore e scheda della voce). Voci lette: (a) `field: "relationships"`, `new: null`, `old` = relazione o lista di relazioni (`patch_remove_relationships.py`, `relationships_removed` di `patch_move_relationships.py`), solo quelle di tipo `investment`; (b) `action: "relationships_moved_out"` (`patch_move_relationships.py`), gli ID di `relationship_sources` verso la scheda; (c) `action: "relationship_removed"` sulla scheda dell'investitore con `target` (`patch_orange_cb.py`, 2026-10-19); (d) le voci del 2026-03-28 con `old` = ID del vecchio database («REL-0009»; oggi quegli ID sono altre relazioni): le tre conosciute sono nella tabella fissa `LEGACY_REMOVALS` dello script, con chiave (ID vecchio, nome nella descrizione) e valore la scheda investitore; la società è la scheda che porta la voce (HTGF `IV-0630` → `IN-1227`, Entropy Industrial Capital `IV-0625` → `IN-1233`, European Investment Fund `IV-0196` → `IN-1235`; la quarta, Amazon → Amazon, è un cappio e non conta); per altre voci della stessa forma l'investitore si ricava dalla frase «Removed spurious relationship: <nome> not found» e dalle schede `IV-` il cui nome contiene `<nome>` come parole intere; se le schede (canoniche) sono zero o più di una, la voce è stampata come non risolta e non si salta nulla. Gli ID si risolvono sulla scheda canonica (fusioni). Una rimozione seguita più avanti nella `history` da una voce che rimette la stessa coppia (come la scrive `add_investment.py`) non conta più; a parità di data vince la voce letta dopo (schede nell'ordine del database), quindi una voce (c) sulla scheda dell'investitore vince su un ripristino dello stesso giorno. Il report elenca anche: le coppie saltate perché l'investitore o la società è una scheda ritirata senza una canonica attiva (per esempio `IV-0388`, `IV-0391`, `IV-0487`), che non diventa mai sorgente né target; le relazioni nuove verso una società che ha investitori tolti, con i loro nomi, perché un investitore tolto scritto in un'altra grafia diventa una `IV-` nuova e sfugge al confronto per ID (solo un avviso: le grafie non si normalizzano). Se non c'è nulla di nuovo il file non viene riscritto e `_updated` non cambia. Le voci `relationships_removed` di `validation[]` non si leggono: ripetono quelle di `history[]`. Il ripristino deliberato di una coppia tolta si fa con `add_investment.py` (fonte primaria), mai con questo import, che non lo impedisce. Prova: `scripts/checks/test_import_investors_crunchbase.py`.
To get more investor countries: either extend `KNOWN` dict in `patch_investor_countries.py`,
or run `import_investors_crunchbase.py --wikidata` (slow: ~610 SPARQL queries × 2s each).

### Crunchbase enrichment pipeline

> **Full process documentation:** `work/crunchbase/CRUNCHBASE.md`

```
work/crunchbase/
  companies_export.csv                        ← full list (1149 rows: name + website)
  matches.csv                                 ← 812 rows — uploaded to Crunchbase (Cycle 1)
  non_matches.csv                             ← 337 rows — Crunchbase could not match
  crunchbase-export-matches-csv-4-13-2026.csv ← 724 rows returned by Crunchbase (Cycle 1)
  unresolved_2026-04-13.csv                   ← 21 rows CB returned but not matched to DB
  CRUNCHBASE.md                               ← process + reconciliation log
```

```bash
# Regenerate export (run at start of each new cycle)
python3 scripts/regenerate_export.py

# Import (dry-run first — always)
python3 scripts/import_crunchbase_csv.py \
    work/crunchbase/crunchbase-export-<label>-MM-DD-YYYY.csv \
    --dry-run

# Apply
python3 scripts/import_crunchbase_csv.py \
    work/crunchbase/crunchbase-export-<label>-MM-DD-YYYY.csv

# Validate
python3 scripts/validate.py
```

**Cycle 1 state (2026-04-14):** real import complete — 601 new + 121 updated = **731 entities** now have `sources.crunchbase`. 21 unresolved documented in `work/crunchbase/CRUNCHBASE.md`.

### SEC ownership import (B5, Release 1; reference/S3-S7, UPDATE_PROTOCOL.md *SEC relationships*)

| Command | What it does | Safe to re-run? |
|---|---|---|
| `python3 scripts/import_sec_ownership.py [--out DIR]` | Dry-run (default): reads `rawdata/sec-edgar/<release>/`, the reviewed tables in `work/b5-release1/` (`proposta-aziende.csv`, `proposta-classi.csv`, `proposta-gestori.csv`, `proposta-ruoli.csv`) and prints the reconciliation (571 rows = 546 importable + 25 discarded), new `PER-`/`IV-` cards, `ownership` and `role` relationships, changed and vanished rows. Writes only the reports (`--out`, default `work/b5-release1/dry-run/`) | Yes |
| `python3 scripts/import_sec_ownership.py --db COPY.json --out DIR --apply` | Writes into the database file given by `--db`: new cards (first free IDs, alphabetical), `ownership` and `role` relationships, `history[]` for changed values, `current: false` for vanished rows. Stops if a row is blocked, a key is duplicated or `proposta-ruoli.csv` has a row without `revisione_nelson`. **On the real database it needs `--database-reale` (decision of Nelson); always try on a copy outside the repo first** | Yes: the second run changes nothing |
| `python3 work/b5-release1/proponi_ruoli.py --db COPY.json [--riscrivi]` | Proposes `proposta-ruoli.csv` (wording → role codes) for the persons already created; refuses to overwrite a reviewed table without `--riscrivi` | Yes (does not touch the database) |
| `python3 work/b5-release1/verifica_tabelle.py` | Mechanical check of the three matching tables | Yes |

State at 2026-11-17: tried on a clean copy of the database only (150 new cards, 546 `ownership`, 47 `role`), not run on the real one.

### One-time build scripts (do not re-run — they regenerate IDs from scratch)

| Script | Purpose | Status |
|---|---|---|
| `scripts/build_database.py` | Initial iShares ETF import → database.json | Done 2026-04-01 |
| `scripts/build_edf_entities.py` | EDF org import → 792 new entities | Done 2026-04-01 |
| `scripts/import_startups.py` | Migrates 17 startups from old DB | Done 2026-04-01 |
| `scripts/import_by_wikidata.py` | Migrates 107 companies from old DB via QID match | Done 2026-04-01 |

> **Warning:** Re-running any of these scripts will attempt to create duplicate entities. Never re-run without modifying them to skip existing IDs first.

## Spostato da `STATUS.md` (2026-11-29, F6.3): strumenti, guardia sui QID tolti, trabocchetti e rischi

> Testo spostato senza modifiche dalla versione di `STATUS.md` precedente a F6.3 (la versione resta nella storia di git). Le date e le misure sono quelle di allora.

7. **Strumenti:** `patch_move_relationships.py` (solo `investment`; `--merge-duplicates` per le copie, 2026-11-21), `patch_rename_entity.py` (PR #89); `patch_remove_edf_duplicates.py` (PR #92); `add_validation.py` con `qid_restored` (PR #94) e `share_class_variant` (PR #105); `merge_entities.py` per le unioni di B3 (lotto 6, PR #103).

### QID tolti e rimessi: la guardia

La guardia in `search_missing_qids.py` (`is_retired`, `removed_qid_dates`, `qid_is_blocked`) impedisce che un QID tolto rientri (`--apply` stampa BLOCKED; per ripristinare di proposito serve una validation `status=qid_restored` con `wikidata_id`). Il controllo 12 di `validate.py` fallisce su un caso nuovo; la baseline `work/qid-rimessi-noti.json` (41 casi del 2026-11-13) è tutta risolta. Il controllo non vede i QID tolti senza voce `qid_removed` (caso Helsing; proposta di estensione in «Ripartenza», punto 2).

**Trabocchetti incontrati (2026-11-12):** (a) `tmp/` è in `.gitignore` ma i file di `tmp/sec-test/` sono tracciati (aggiunti con `-f`): `git add <file di tmp/…>` può dare un avviso/errore e, in una catena `&&`, far saltare il commit successivo; controllare sempre con `git status` e `git diff --cached --name-only` cosa è in stage prima di committare. (b) I file di `tmp/sec-test/` sono un banco di prova con il **modello vecchio** (`board_membership`, `executive_officer`, `shareholder_5pct`, senza soglia S4): non sono il modello di B5. (c) Tutti gli script lavorano dalla radice del repo e il database sta in `docs/data/database.json`. (d) I messaggi di commit finiscono con la riga `Co-Authored-By` richiesta dal sistema; i testi per PR e messaggi a terzi si danno in testo semplice, tra «TESTO DA INCOLLARE» e «FINE TESTO DA INCOLLARE» (richiesta di Nelson).

Gli script si lanciano **dalla radice** del repo; `import_crunchbase_csv.py --dry-run` scrive comunque file di report; il sito è `docs/` (server locale: `cd docs && python3 -m http.server 8001`); transcript della call ed email di Andrea sono in `reference/meetings/` (locale, non su git); i dati SEC grezzi sono nel branch `v.2026-c` in `rawdata/sec-edgar/2026-10-17/` (git show origin/v.2026-c:… per leggerli senza fare checkout); i conteggi di S3-S7 sono ricalcolabili dai CSV di quella release.

**Rischio da ricordare:** `search_missing_qids.py` ha rimesso il 2026-06-18 un QID su un'entità già dichiarata duplicata (`IN-0366`), ricreando il QID doppio. Una scheda ritirata non protegge da un nuovo lancio dello script. Non lanciarlo senza prima controllare le schede ritirate. Lo stesso giorno lo ha rimesso su altre quattro schede dichiarate duplicate, poi ritirate come `IN-0366` (`IN-0287`, `IN-0401`, `IN-1014`, `IN-1253`); per toglierlo di nuovo dalle cinque: `patch_qid_removed.py --retired-duplicate` (2026-12-10).
