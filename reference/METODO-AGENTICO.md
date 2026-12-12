# Metodo agentico per controllare i dati (bozza provvisoria)

> **BOZZA PROVVISORIA (2026-11-14), provata una sola volta** (3 agenti su 3 schede già trattate, non su casi nuovi). Non è una regola vincolante. Nasce dall'idea di Nelson di riusare il metodo per controllare altri dati. Si applica insieme a [`METODO-VERIFICA-WEB.md`](METODO-VERIFICA-WEB.md) (come si verifica sul web) e alle regole di `STATUS.md` («Agenti e ricerche web»: i risultati degli agenti sono proposte e dati, non esiti; un agente non scrive nel foglio né nel repo).

## Lo schema

1. **Agenti di ricerca in sola lettura**, uno per scheda o per un gruppo piccolo, in parallelo. Ricevono la stessa istruzione scritta. Producono **un file strutturato** per scheda, in una cartella dedicata; non scrivono altro.
2. **Un controllo automatico del risultato**, fatto da uno script e non da un agente. Non si fida dell'agente: rilegge l'etichetta vera su Wikidata, riapre ogni fonte e cerca la frase citata, verifica che il verdetto sia coerente con le prove. Esiti: `PASS`, `NEEDS_HUMAN`, `FAIL`.
3. **Chi coordina** (l'AI della sessione) rilancia il controllo (non riporta quello dichiarato dall'agente), verifica con `git status` che gli agenti non abbiano scritto altro, e prepara una **tabella per gruppo**.
4. **Nelson approva la tabella**, non ogni passo. Le patch ai dati le applica il coordinatore con gli script di sempre: dry-run, `history` e `validation` lette, ok, `--history-letta --apply`, `validate.py`, `check_b3_branch.py`, un commit per scheda, una PR per gruppo.

## Cosa c'è nel repo (primo uso: QID rimessi)

- `work/verifica-qid/ISTRUZIONE-AGENTE.md`: l'istruzione da dare agli agenti, con il risultato atteso e il formato del file.
- `work/verifica-qid/check_risultato.py`: il controllo automatico. Regole: frasi di prova di almeno 25 caratteri (salvo identificativi dichiarati); un `remove_qid` con sole prove secondarie va a una persona; etichetta Wikidata riletta dall'API senza filtro di lingua (alcune etichette esistono solo in `mul`).
- `work/verifica-qid/test_check_risultato.py`: 20 prove senza rete, con errori piantati (test del test).
- `work/verifica-qid/esempi/`: una fixture fatta a mano e i tre risultati del test del 2026-11-14.

## Cosa ha provato il test del 2026-11-14

3 agenti su `IN-0863`, `IN-0865`, `IN-0600`: verdetti uguali alle decisioni già prese (2 `remove_qid`, 1 `keep_qid`); gli agenti hanno scritto solo i loro file; ciascuno ha impiegato circa 52.000 token e 7-9 minuti, in parallelo. Con le regole nuove del controllo i tre risultati non passano più automaticamente: due vanno a una persona (prove tutte secondarie) e uno è respinto (frase troppo corta).

## Limiti noti

- **Non era un test cieco:** le schede contenevano nella `history` la patch manuale del 2026-04-23 e gli agenti l'hanno citata. Il test mostra che la procedura funziona, non che il giudizio dell'agente sia indipendente.
- **Il controllo accerta che la frase sia nella pagina, non che la dimostri.** Quella lettura è di una persona, sulla tabella.
- **Le prove sono spesso secondarie** (aggregatori di registri): per questo i casi vanno alla persona. Una fonte primaria non sempre esiste o si lascia leggere (403, PDF tronchi).
- Non verificato se gli agenti abbiano rispettato i divieti di lettura dati nell'istruzione (trascrizioni non lette).
- Exa sbaglia anche con fonti dall'aspetto primario (vedi `METODO-VERIFICA-WEB.md`).
- Costo: una chiamata di agente per scheda, circa 50.000 token ciascuna; il contesto del coordinatore cresce con i riepiloghi.

**Lezioni dalla verifica dei legami di gruppo (2026-11-16, 5 agenti, 6 legami):**
- **«PASS» non dice che la frase decisiva sia stata ritrovata:** il controllo dà PASS con almeno una prova `primary` ritrovata, che può essere un'altra rispetto a quella che regge l'affermazione (per esempio il dato GLEIF invece della tabella del capogruppo). La frase che regge l'affermazione la rilegge una persona (o il coordinatore) nella fonte.
- **Nell'istruzione e nelle domande a Exa non va messa l'ipotesi del coordinatore** (regola già scritta in `work/verifica-parentela/ISTRUZIONE-PARENTELA.md`: domande descrittive e neutre, mai sì/no): rischio di conferma.
- **«Genitore diretto» di GLEIF e Exhibit 21 non provano che il legame sia diretto:** GLEIF dà una relazione di consolidamento contabile (IDV: in mezzo c'era IDV Group S.r.l.), l'Exhibit 21 elenca controllate dirette e indirette. Il campo `diretta` di `parte_di` vale `true` solo con una fonte che nomina la controllante immediata.
- **Un dettaglio che l'agente segnala può essere già noto al progetto:** prima di trattarlo come caso nuovo cercare l'ID in log, `ROADMAP.md`, `STATUS.md` e `git log` (caso `IN-1352`).

## Provenienza scritta nella scheda (regola del 2026-11-16, proposta di Nelson)

Ogni correzione fatta dopo una verifica agentica scrive nel testo della `history` e della `validation` (in inglese) due frasi: **«Decisive evidence»** e **«Weak point»**. Con `patch_qid_removed.py` si passano con `--evidence` e `--weak-point`; senza, lo script avvisa.
- **Prova decisiva:** la fonte primaria **riaperta** e la frase che regge l'affermazione (per un QID tolto: dove si vede che la scheda è un'altra entità giuridica). Non conta l'accordo con una decisione precedente letta nella `history`.
- **Punto debole:** cosa non è provato o viene solo da fonti secondarie (aggregatori, mirror GLEIF), e ogni legame con la capogruppo non provato da una pagina riaperta, che in quel caso non si scrive.
- **Le scrive chi coordina dopo aver letto il risultato**, non l'agente da solo; il controllo automatico non sa quale frase sia decisiva e non le genera.
- Le `history` sono in sola aggiunta: se il punto debole viene superato, si aggiunge una voce nuova. La regola vale dal terzo giro del pilota (2026-11-16); le 10 schede dei primi due giri non hanno le due frasi.

## Come riusarlo per altri dati

Lo schema resta; cambiano tre cose.
1. **L'istruzione:** quale domanda si pone, quali campi della scheda si leggono, quali fonti sono primarie per quel tipo di dato (per esempio registri nazionali per i codici fiscali, GLEIF per i nomi legali, filing SEC per le società quotate).
2. **Il formato del risultato e i controlli:** campi obbligatori e coerenza del verdetto (per i QID: etichetta e identificativi; per un codice fiscale: il numero e la fonte che lo contiene; per un duplicato: i due nomi e gli identificativi che li legano).
3. **I verdetti ammessi:** sempre con `unclear` come risposta valida.

Prima di estenderlo: provarlo su un gruppo di schede **mai trattate** (pilota), confrontare con una persona un campione dei `PASS`, e contare i casi che finiscono a `NEEDS_HUMAN` per capire se il risparmio di tempo regge.

## Da definire

- Soglia dei casi del pilota e criteri per dire che il metodo funziona (per esempio quanti `PASS` risultano giusti a un controllo a campione).
- Dove registrare nel database la fonte (campi della `validation`; `history` e `validation` in inglese, `UPDATE_PROTOCOL.md` principio 8).
- Se gli agenti possono usare un modello più economico per i casi semplici.
- Persone fisiche (dati personali, Release 2): metodo non definito, vedi `METODO-VERIFICA-WEB.md`.

## Lezioni del quinto giro (Ericsson, 2026-11-19)

- **Il nome legale del PIC è già nei dati EDF.** `rawdata/edf_calls.json` e `docs/data/edf_orgs.json` portano `organization_name` del Participant Portal (per esempio `ERICSSON AB`, `OY L M ERICSSON AB`): è fonte primaria. Il portale UE non restituisce testo via Exa (HTTP 500 o pagina JavaScript) e gli agenti ripiegavano su aggregatori; conviene dare all'agente il nome legale del PIC già letto lì, e dire che il legame PIC–registro nazionale resta da provare con una fonte che citi entrambi.
- **Più schede con lo stesso QID: guardare tutte e quattro insieme.** Con un solo agente per scheda emergono le differenze (qui: la scheda «canonica» era una controllata e la quotazione della capogruppo stava su un'altra). Il verdetto `unclear` con inclinazione a `remove_qid` è onesto quando la prova è solo secondaria.
- **Le note manuali di aprile non sono prova.** Su tre schede, due erano giuste nella sostanza e una sbagliata (`IN-0831`, «nome doppio»).
- **Indipendenza:** nei prompt, fonti esterne prima e `history`/`validation` dopo; non basta se il prompt contiene già la domanda («è la capogruppo?»).

## Agenti che eseguono i task del piano (codice, controlli, documenti)

> **BOZZA PROVVISORIA (2026-11-28), non ancora provata.** Decisa da Nelson il 2026-11-28: coordina l'AI della sessione principale (nessun agente orchestratore, perché ogni passo con effetti richiede l'ok di Nelson nello stesso turno); gli agenti relazionano **prima** del commit e Nelson approva. Vale per i task di `PIANO-RIORGANIZZAZIONE.md` che producono codice o testo (F5, F6); per i dati resta lo schema qui sopra.

### 1. La consegna dichiara i risultati attesi

Prima di avviare un agente, il coordinatore scrive la **scheda del task** e la mostra a Nelson. Senza risultati attesi dichiarati il task non parte. La scheda contiene:

1. **Obiettivo** e riferimento al piano (es. «F5.4, §5»).
2. **Da leggere:** i file che l'agente deve leggere per intero.
3. **Perimetro:** l'elenco esatto dei file che può creare o modificare; tutto il resto è vietato.
4. **Output attesi:** ogni file o comportamento atteso, uno per riga, con un identificativo (`O1`, `O2`…), formulato in modo che si possa dire «c'è / non c'è» (es. «`scripts/checks/check_index.py` esce con 0 sul repo pulito»).
5. **Criteri di accettazione:** i comandi da eseguire e l'esito atteso di ciascuno, compreso **almeno un test negativo** (errore piantato in una copia nello scratchpad, il controllo deve fallire).
6. **Divieti:** niente `docs/data/database.json` salvo dove detto, niente commit, niente push, niente GitHub né servizi esterni salvo dove detto; percorsi personali e segreti mai nei file.
7. **Formato del resoconto** (punto 2).

### 2. L'agente lavora e relaziona, non committa

L'agente lavora in un worktree separato (`isolation: "worktree"`), con il nome di un nano. Alla fine consegna un resoconto con: per ogni output atteso, fatto o non fatto e dove; i comandi eseguiti con l'output reale (non riassunto); i file toccati (`git status` del worktree); ciò che ha fatto in più o in modo diverso dalla scheda, e perché; dubbi e punti deboli. Non deve cambiare un test o un criterio per farlo passare: se un criterio sembra sbagliato, lo dice e si ferma.

### 3. Il coordinatore controlla l'esecuzione, non si fida del resoconto

Prima di creare il branch della PR il coordinatore controlla che non ci siano PR aperte sugli stessi file (regola 0.3 del piano; aggiunta il 2026-11-28). Nella consegna, un output che mostra o legge dati del progetto va provato anche sui dati veri, in sola lettura (aggiunta il 2026-11-28). Prima di dichiarare un errore che blocca, la consegna si chiede quali PR normali lo farebbero scattare (aggiunta il 2026-11-28).


Per ogni task il coordinatore rifà da sé, nel worktree dell'agente:

1. **Output attesi:** per ogni `O` della scheda, presente o assente, misurato.
2. **Criteri:** rilancia i comandi, compreso il test negativo; l'esito che conta è il suo.
3. **Perimetro (C3):** `git status` e `git diff --name-status` del worktree: nessun file fuori elenco; `git status` del repo principale invariato; nessun push (`git ls-remote`).
4. **Controlli generali:** `validate.py`, `check_site_refs.py`, `check_site_clean.py`, `check_secrets_paths.py`.
5. **Lettura del diff:** il codice o il testo fa ciò che dichiara.
6. **Fedeltà del resoconto:** confronto tra ciò che l'agente ha dichiarato e ciò che è stato misurato.

Poi prepara per Nelson una **tabella del task**: output atteso, esito misurato, scostamenti, punto debole. Nelson approva; solo allora il coordinatore fa il commit (con `Co-Authored-By`), e con un altro ok il push e il testo della PR. Una PR per task.

### 4. Il controllo informa il metodo

Ogni giro chiude con una riga nel **registro dei giri** qui sotto, in tre colonne: **andato bene**, **da rivedere**, **andato male** (con ciò che è accaduto durante il lavoro dell'agente: output mancanti, file fuori perimetro, test cambiati, dichiarazioni non vere, costo in token e tempo). Se una voce di «andato male» o «da rivedere» richiede di cambiare il metodo, la modifica si propone a Nelson e si scrive in questa sezione, con la data.

### Registro dei giri

| Data | Task | Agente | Output attesi raggiunti | Andato bene | Da rivedere | Andato male | Cambio al metodo |
|---|---|---|---|---|---|---|---|
| 2026-11-28 | F6.5, hook di avvio (`.claude/session-status.sh`) | Dotto (worktree, 74.000 token, circa 2,5 minuti, 11 chiamate) | 6 su 6 (O1-O6), confermati dal coordinatore su scenari propri (s1-s8, compresi HEAD staccato e `main` avanti) e su un clone del repo vero; con l'hook vecchio s4 riproduce il difetto («allineato» con `main` indietro), con il nuovo no | perimetro rispettato (un file, nessun commit né push, repo principale invariato); resoconto fedele alle misure; l'agente ha trovato da solo un caso in più (branch indietro dopo un pull fallito) e ha segnalato il contrasto con il piano invece di toccarlo | O4 come scritto nella consegna indicava F0.7, ferma dal 10 novembre: la consegna era giusta alla lettera ma poco utile (cambiato dal coordinatore con l'ok di Nelson: tutte le righe ◐ e la prima ☐); `.claude/worktrees/` non era in `.gitignore`; con HEAD staccato il messaggio dice «branch senza remoto»; costo sopra la stima (30-50.000) | niente di rilevante. Errore del coordinatore, non dell'agente: il branch della PR era partito da `main` senza il commit della #126, che tocca gli stessi documenti (rifatto sopra il branch della #126 prima di qualunque commit) | proposti a Nelson, **confermati il 2026-11-28 dopo il secondo giro**: (1) nella consegna, per un output che mostra dati del progetto, provarlo anche sui dati veri in sola lettura prima di dichiararlo atteso; (2) prima di creare il branch della PR, controllare le PR aperte che toccano gli stessi file (regola 0.3 del piano) |
| 2026-11-28 | F5.4, `scripts/checks/check_index.py` | Brontolo (worktree, 72.000 token, circa 2,5 minuti, 13 chiamate) | 5 su 5 (O1-O5), confermati dal coordinatore con le prove dell'agente rilanciate e 7 prove proprie sui casi che l'agente aveva dichiarato non provati | perimetro rispettato; resoconto fedele; l'agente ha trovato `_updated` (la consegna diceva `last_updated`), ha letto l'elenco dei tipi da `validate.py` senza importarlo, ha dichiarato i casi non provati | **difetto della consegna** (del coordinatore): «scheda ritirata nell'indice» come errore avrebbe reso rossa ogni PR di unione; cambiato in avviso con decisione di Nelson; frase finale imprecisa con il solo avviso su `_updated` (corretta) | niente | consegna: prima di dichiarare un errore che blocca, chiedersi quali PR normali lo farebbero scattare (approvato da Nelson il 2026-11-28) |
| 2026-11-28 | F5.5, `scripts/checks/check_rawdata_readme.py` | Pisolo (worktree, 93.000 token, circa 4 minuti, 18 chiamate) | 4 su 4 (O1-O4), confermati con le sue prove rilanciate e una prova propria | perimetro rispettato; resoconto fedele; prove in più (sottocartella, nessun file, git assente); regola delle voci documentata nella docstring | **difetto della consegna** (del coordinatore): ogni `.md` deve avere le tre voci, quindi anche i README della SEC di Andrea, che non si volevano toccare (proposta (A) a Nelson); un file scritto fuori dalla sua cartella dello scratchpad (dichiarato); costo sopra la stima | niente | il caso «documento di altri» va pensato nella consegna (come la regola sugli errori che bloccano) |
| 2026-11-28 | Licenze delle fonti di `rawdata/` (ricerca, sola lettura) | Mammolo (nessun worktree, 150.000 token, circa 6 minuti, 18 chiamate a Exa) | 4 fonti su 4 con verdetto e prove; frasi decisive ritrovate dal coordinatore riaprendo le pagine | fonti primarie, frasi esatte, punti deboli dichiarati (pagine non lette, «BNBV»); ha scoperto che il CSV MINTL è un export Crunchbase | il coordinatore aveva scritto all'utente «termini di BlackRock», semplificazione imprecisa corretta su domanda di Nelson: le fonti vanno nominate come sono (nota nei file, condizioni del sito iShares Italia) | un file scritto fuori dalla sua cartella dello scratchpad (dichiarato); costo molto sopra la stima (60-90.000) | per le ricerche web stimare il costo più alto; nei testi per terzi citare la fonte precisa, non il gruppo |
| 2026-12-02 | B3, Valterra `IN-0403`, secondo passo (QID Q620432) | Dotto (worktree, 127.000 token, circa 5 minuti); revisore Eolo (123.000 token, circa 5 minuti) | 6 su 6 (O1-O6), confermati dal coordinatore (diff, `validate.py`, Wikidata e GLEIF riaperti) | perimetro rispettato; prova negativa sulla guardia dei QID tolti; trappola di `enrich_wikidata.py` (non conosce `--help`) segnalata nella consegna | due cose fuori scheda, senza effetti (descrizione nella voce dei candidati, seconda esecuzione di `--apply`) | la voce `confirmed` proposta aveva tre difetti trovati da Eolo (legame scheda-LEI mancante, punto debole impreciso, conflitto sulla sede non chiuso) | nessuno: il revisore sulle voci con effetti resta obbligatorio |
| 2026-12-02 | B3, procedura di unione in `UPDATE_PROTOCOL.md` | Mammolo (worktree, 161.000 token, circa 8 minuti) | 5 su 5 (O1-O5), confermati dal coordinatore sul codice di `merge_entities.py` | perimetro rispettato (un file); sezione legacy motivata; prova negativa sulle opzioni | 2 righe fuori sezione lasciate per il divieto O4, corrette dal coordinatore | **difetto della consegna**: lo SHA `0990f84` attribuito all'unione USA (è la tabella B5), trovato dall'agente | nessuno |
| 2026-12-02 | B3, 37 sedi `field_conflict` (gruppi 3a e 3b) | Brontolo (263.000 token, circa 15 minuti, 9 Exa), Pisolo (302.000 token, circa 19 minuti, 9 Exa); revisore Gongolo (224.000 token, circa 20 minuti, 12 Exa) | 19 e 18 schede con un esito; 24 voci, di cui 4 corrette dal revisore | regola 1 (prima l'identità) applicata: 11 schede con un blocco di un'altra società fermate; confronto con Dotto 2 solo alla fine | Pisolo ha letto le validation prima delle fonti (dichiarato); lo script delle citazioni di Brontolo riscrive il TSV invece di solo controllare | Dotto 2 (2026-11-29) aveva letto al contrario il comunicato di Petrosea dalla copia di Exa: i PDF si leggono dal file scaricato | per i documenti con etichette («NEW», «PREVIOUS»), leggere il file, non il testo estratto da Exa |
| 2026-12-02 | Pulizia dopo i merge (branch locali, worktree, branch remoti) con la regola dei due agenti | Cucciolo e Dotto 2 (circa 200.000 e 145.000 token, tre fasi) | 4 task su 4 con accordo (T4 dopo un accordo scritto sulle due versioni); T1-T3 eseguiti dagli agenti | proposte indipendenti con gli stessi comandi su T1-T3; verifiche incrociate | T4 scritto in modo diverso dai due (stessa sostanza): il confronto testuale non basta, serve l'accordo esplicito | Dotto 2 non ha eseguito T4 (cancellazione su GitHub) senza un sì di Nelson in chat: l'ha eseguito il coordinatore dopo l'ok | per le azioni verso l'esterno, la scheda raccoglie l'ok di Nelson prima di avviare gli agenti |
| 2026-12-02 | B3, 62 sedi `field_conflict` mai trattate (sessione 2) | Dotto, Brontolo, Pisolo, Mammolo (sola lettura, 230.000-270.000 token ciascuno, 5-8 minuti dopo la ripresa) | 62 schede su 62 con un esito: 25 voci, 25 blocchi di un'altra società, 11 da aprire dal vivo, 1 non chiudibile | interrotti da un errore di rete (DNS) e ripresi con SendMessage senza rifare le chiamate; md5 invariato | il controllo d'identità (regola 1) ha trovato più profili sbagliati che sedi da chiudere; nessuno ha visto le relazioni lasciate dai profili sbagliati |
| 2026-12-02 | Revisione delle 26 voci e dei 25 blocchi (sessione 2) | Gongolo (243.000 token, circa 30 minuti), Eolo (296.000 token, circa 27 minuti) | Gongolo: 5 voci corrette su 25, Palantir riscritta; Eolo: nessuna diagnosi sbagliata, 4 declassate, 7 testi corretti | il revisore dei blocchi ha trovato un errore di metodo (relazioni `investment` lasciate su 6 schede) che i quattro agenti non avevano visto | conferma la lezione: un revisore su ogni lavoro con effetti |
| 2026-12-02 | B3, `scripts/list_retired.py` e sezione «ID retirement» (sessione 2) | Cucciolo (worktree, 136.000 token, circa 7 minuti) | 5 su 5 (O1-O5), rifatti dal coordinatore | l'isolamento del worktree impedisce di scrivere nel checkout principale: il resoconto va scritto nel worktree o nello scratchpad (l'agente ha tolto la cartella vuota preparata dal coordinatore) | nelle schede per agenti in worktree, chiedere il resoconto dentro il worktree |
| 2026-12-06 | B3, quattro lavori in coppia (Delian, HTGF, `add_investment.py`, ritirate con QID) | Dotto, Pisolo, Gongolo, Cucciolo, Brontolo 2; revisori Brontolo, Mammolo, Eolo, Dotto 2, Pisolo 2; chiusura rivista da Mammolo 2 (110.000-190.000 token ciascuno, 4-10 minuti) | 4 lavori su 4, 4 PR fuse e 1 aperta | ogni revisore ha corretto almeno un punto: la prova decisiva di Delian (Brontolo), la rinomina HTGF che rompeva i pulsanti del sito (Mammolo), date impossibili e coppie nuove scritte in silenzio (Eolo), 5 QID rimessi per errore (Dotto 2), una frase falsa in `SCRIPTS.md` (Pisolo 2) | un agente in worktree vede il checkout principale cambiare md5 quando il coordinatore cambia branch: va detto nella consegna | il coordinatore ha lanciato uno script con `--help` senza averlo letto (nessun danno); il merge con Claude in Chrome è negato dal classificatore | nella consegna dei worktree: «il checkout principale può cambiare branch, gli md5 del checkout non sono un tuo controllo» |

## Spostato da `STATUS.md` (2026-11-29, F6.3): metodo dei giri sui QID e costo in contesto

> Testo spostato senza modifiche dalla versione di `STATUS.md` precedente a F6.3 (la versione resta nella storia di git). Le date e le misure sono quelle di allora.

3. **Metodo (giri 6-13, log del 2026-11-19 e 2026-11-20), un passo alla volta, ogni passo con ok di Nelson:**
   (a) cercare nei log il lavoro già fatto sulle schede (richiesta di Nelson); le note del 2026-04-23 nelle `history` non sono prova;
   (b) in sola lettura: nome legale dei PIC in `docs/data/edf_orgs.json`, relazioni `edf_participation` delle schede confrontate con `rawdata/edf_calls.json` (copie e mancanti), elemento Wikidata (API, senza filtro di lingua: etichette `mul`);
   (c) un agente in sola lettura per scheda con `work/verifica-qid/ISTRUZIONE-AGENTE.md`, ordine «fonti esterne prima, `history` e `validation` dopo», e la frase «non cambiare il verdetto per far passare il controllo automatico»;
   (d) rilanciare `check_risultato.py`; **riaprire tu le fonti decisive** (Exa `/contents`, GLEIF, Wikidata): una frase scelta dall'agente può essere quella sbagliata (caso YTJ); ogni affermazione nel testo della `history` va verificata prima di scriverla (caso LEI di ArianeGroup);
   (e) tabella a Nelson con prova decisiva e punto debole per scheda; **non dare per scontato `remove_qid` su tutte**: se l'elemento Wikidata porta l'identificativo di registro di una società (P1616 SIREN, LEI) quella scheda tiene il QID (`add_validation.py --status qid_restored --wikidata-id`); se il legame è solo per esclusione (sito, città, anno: caso Integrasys) dirlo a Nelson con il grado di certezza;
   (f) correzioni, un commit ciascuna: `patch_qid_removed.py` (dry-run, poi `--clear-wikidata-block --history-letta --apply`, con `--evidence` e `--weak-point`); `qid_restored`; `edf_orgs.json` (`db_id`, `manual`/`confirmed`, riscrittura identica `json.dumps(indent=2, ensure_ascii=False)` senza a capo finale); `import_edf_projects.py` per le relazioni mancanti (dry-run, poi `--apply`, obbligatorio dal 2026-12-11; seconda esecuzione 0); `patch_remove_edf_duplicates.py ID --keep …` per le copie; se le relazioni cambiano, provare prima la sequenza su una copia fuori dal repo;
   (g) `validate.py` dopo ogni commit; `check_b3_branch.py` dà errori attesi per `qid_restored` e relazioni aggiunte o tolte (non è lo strumento giusto); aggiornare `STATUS.md`, log e piano (con la PR precedente registrata come fusa); push con ok; testo della PR a Nelson; dopo il merge verificare il sito vivo (md5 di `database.json` e `edf_orgs.json` uguali a `main`; GitHub Pages può metterci qualche minuto).

6. **Costo in contesto (misura del 2026-11-19):** un giro di 2 agenti con controlli, riapertura delle fonti, patch e documenti costa circa 40.000-60.000 token nella conversazione principale (4 giri e 5 PR in una sessione: dal 6% al 24%). Non iniziare un gruppo oltre il 60% del contesto. **Il contesto si misura, non si stima** (2026-11-27: l'AI aveva stimato oltre il 60%, `/context` dava 33%): l'AI legge l'ultima voce `usage` del transcript della sessione, `~/.claude/projects/<progetto>/<sessione>.jsonl` (il file più recente), e somma `input_tokens`, `cache_read_input_tokens` e `cache_creation_input_tokens`; diviso per la finestra (1M) dà la percentuale, coerente con `/context` di Nelson.

## Spostato da `STATUS.md` (2026-12-11): lezioni dei lotti del 2026-12-10 e del 2026-12-11, contesto, blocchi

Testo dei punti 14, 15 e 16 della Ripartenza, senza modifiche.

- **Metodo agentico (lezioni del 2026-12-10 e 2026-12-11):** QID EDF (terza sessione): proponente e revisore indipendente, lanciati insieme, hanno dato lo stesso QID su 60 righe su 60; le differenze erano solo di certezza; il revisore in parte 2 ha trovato un elemento che tutti e due avevano perso (FDC): la ricerca per sito va fatta con `exturlusage`, non con l'URL esatto; il coordinatore deve contare le prove dall'elenco finale, non da quello prima dei tagli (errore di conteggio nella #231). Le regole del lotto scritte dal coordinatore possono sbagliare un esempio (Rohde & Schwarz): gli agenti l'hanno contestato con le prove, ed è giusto così. lotto 3: lanciare proponente e revisore (parte 1) insieme e richiamare il revisore con SendMessage quando la proposta è pronta funziona meglio del ciclo di attesa; il revisore che legge il codice degli import ha tolto righe che avrebbero creato doppioni (iShares, investitori); le righe aggiunte dal solo revisore vanno a Nelson (manca l'accordo dei due). Dal 2026-12-10: le motivazioni (`why`) scritte dagli agenti vanno ricontrollate contro i grezzi: nel lotto 2 avevano citazioni parafrasate tra virgolette e un registro sbagliato; un controllo automatico delle citazioni (`componi-L2.py`) le ha trovate. Prima di dubitare di un nome proposto, leggere il nome grezzo (`IN-0787`, `IN-0488`). un solo valutatore (Gongolo) per tutto un lotto, richiamato per ogni PR, tiene il filo e trova le cose che gli altri non vedono (Origin Robotics, `check_b3_branch.py` inadatto, «[object Object]»). Il revisore che rifà da solo il lavoro in parallelo funziona; se il sistema gli chiede di consegnare prima che il proponente finisca, consegna la parte 1 e va richiamato (Brontolo 2). Due PR di codice sugli stessi file: fondere la prima, portare `main` nella seconda, rilanciare le prove. Un branch di dati va riallineato a `main` prima della prova nel browser se nel frattempo è entrata una PR sul sito; il browser tiene in cache `app.js` per origine: provare su una porta nuova. Prove automatiche su database finti, mai su `docs/data/`; branch locali `worktree-agent-<id>` da cancellare con i worktree.
- **Contesto:** si misura prima di avviare agenti (ultima voce `usage` di tipo assistant del transcript `~/.claude/projects/-home-nelsonmau-Coding-infonodes-Manintheloop/<sessione>.jsonl`, somma di `input_tokens`, `cache_read_input_tokens` e `cache_creation_input_tokens`). Non iniziare un gruppo oltre 600.000 token. Terza sessione del 2026-12-11: due gruppi di 3 agenti (Dotto, Brontolo, Gongolo; Eolo, Cucciolo, Dotto 2; circa 240.000-340.000 token ciascuno), nessuna compattazione, circa 400.000 nella sessione principale alla chiusura (misurati; la stima a metà sessione, sotto 200.000, era sbagliata). Seconda sessione del 2026-12-11: 3 agenti (Dotto, Brontolo, Gongolo, circa 330.000-390.000 token ciascuno), nessuna compattazione, circa 150.000 alla chiusura.
- **Blocchi dei filtri di sicurezza:** nessuno nelle sessioni del 2026-12-10 e del 2026-12-11 (tre sessioni); Wikidata, per gli agenti, passa da `wd_log.py` (registro di ogni richiesta); nel registro `~/.claude/blocchi-sicurezza/registro/REGISTRO.md` le due righe del 2026-12-10 alle 14:18 sono errori di login (`authentication_failed`), non blocchi (all'avvio guardarlo e riferirlo). Le ricerche Exa degli agenti passano da `exa_log.py` (copia in ogni cartella di agente). Il controllo dei permessi ha fermato la cancellazione di un branch remoto fuso con Chrome (2026-12-10) e due `rm -rf` di agenti nello scratchpad: non aggirarlo. Risposta di Davide e Andrea sui log del 2026-12-06: da registrare.
