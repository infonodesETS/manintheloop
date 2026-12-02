# refactoringDB — Project Status

> Punto di ripartenza per il lavoro assistito da AI. Si **riscrive**, non si accumula: quando un lavoro finisce, una riga nel log, una in [`CHANGELOG.md`](CHANGELOG.md), e la voce sparisce da qui.
> Ridotto il 2026-11-29 con F6.3: le parti storiche e i dettagli sono stati spostati senza modifiche in `ROADMAP.md`, `reference/SCHEMA.md`, `reference/SCRIPTS.md`, `reference/B3-METODO.md`, `reference/METODO-AGENTICO.md`, `reference/METODO-VERIFICA-WEB.md` (sezioni «Spostato da `STATUS.md`»). Fonte di verità sullo stato: tabella «Stato di avanzamento» di [`reference/PIANO-RIORGANIZZAZIONE.md`](reference/PIANO-RIORGANIZZAZIONE.md).

## Avvio della sessione (regole di Nelson del 2026-11-21, riviste il 2026-12-01)

Questa è l'unica descrizione dell'avvio: il piano (§0.1) rimanda qui. La chiusura è descritta solo nel piano, §0.5.

**0. Cosa fa già l'hook** (`.claude/session-status.sh`, parte da solo): `git fetch`, stato di git, righe ◐ del piano, PR e issue aperte su GitHub (`scripts/github_aperti.py`, API pubblica, sola lettura) e l'avviso **«CHIUSURA DI SESSIONE NON FUSA»**. Se compare quell'avviso, la «Ripartenza» da usare è quella del branch indicato (`git show origin/<branch>:STATUS.md`), non quella qui sotto; lo si dice a Nelson e gli si propone di fondere quella PR per prima.

**1. Misura:** `python3 -I scripts/misura_stato.py`. Lancia i controlli di «Come si misura lo stato» e confronta i risultati con il blocco `valori-attesi` della Ripartenza (della Ripartenza da usare, vedi punto 0: con `--status` si passa il file estratto dal branch). Stampa coincide / NON coincide per ogni valore e misura anche il sito vivo.

**2. Letture d'avvio**, solo queste: questo file per intero; del piano la tabella «Stato di avanzamento» e la §2 (decisioni aperte O1-O10), cercandole con `grep -n` e leggendole con `offset`; del log l'ultima giornata. Il piano per intero si legge quando si lavora a una sua fase (vedi «Letture obbligatorie»).

**3. Risposta a Nelson**, poi ci si ferma in attesa:
   (a) un riepilogo del piano in 6-10 righe: una riga per gruppo di fasi (F0-F3, B1-B2-B4, B3, B5, B6-B11, F5, F6) con stato, cosa resta e cosa aspetta altri (Andrea, Davide); se tabella del piano e git non coincidono, vince lo stato misurato;
   (b) PR e issue aperte (dall'hook), segnalando quelle nuove rispetto alla Ripartenza;
   (c) la Ripartenza, con la tabella di `misura_stato.py`;
   (d) i file letti, con le righe, e quelli non letti.

Il piano operativo è in [`reference/PIANO-RIORGANIZZAZIONE.md`](reference/PIANO-RIORGANIZZAZIONE.md) (riorganizzazione in un solo repo, linea di Andrea Borruso del 2026-11-08: `main` = sito, branch + PR sempre, nessun force-push, controlli come GitHub Action), il log di ogni task in [`reference/LOG-RIORGANIZZAZIONE.md`](reference/LOG-RIORGANIZZAZIONE.md). Nessuna azione verso l'esterno (push, tag, impostazioni GitHub, testi inviati) senza ok esplicito di Nelson nello stesso turno.

**A fine sessione** l'AI esegue la checklist del piano, §0.5, e riscrive la «Ripartenza» qui sotto: prima il blocco `valori-attesi` (le chiavi sono quelle stampate da `misura_stato.py`), poi in prosa le PR da fondere in ordine, le decisioni di Nelson, i lavori, gli aperti. Il riepilogo del piano non si salva. Qui non si scrivono conteggi del database né SHA che scadono, salvo i valori attesi. Messaggio di commit per questo file: `docs(refactoringDB): update STATUS.md`. **Il piano deve essere sempre aggiornato** (regola di Nelson, 2026-11-16).

## Ripartenza (aggiornata il 2026-12-02, chiusura della sessione del 2026-12-02; si stampa all'avvio e si riscrive a ogni fine sessione)

1. **Misurare** con `python3 -I scripts/misura_stato.py`. Valori attesi dopo il merge di questa chiusura (`docs/chiusura-sessione-2026-12-02`); se non è fusa, l'hook lo dice e la Ripartenza da usare è quella del branch. L'indice MARLA ha 4 avvisi: più vecchio del database e 3 schede ritirate ancora dentro (`IN-1310`, `IV-0240`, `IV-0840`); si rigenera solo con decisione separata e avviso a Davide (#78).

```valori-attesi
main_uguale_origin: si
validate: PASSED
entita: 2734
relazioni: 3993
qid_condivisi: 8
site_refs: 106
site_refs_mancanti: 0
site_clean_file: 28
indice_avvisi: 4
segreti_percorsi: ok
sync_site_data: ok
check_docs: in pari
sito_vivo_uguale_main: si
branch_locali: archivio/locale-2026-11-10, ci/controllo-rawdata, code/indice-marla-quote, code/vocabolario-ruoli-19, main, v.2026-c
```

   Note sui branch: `archivio/locale-2026-11-10` resta fino a dopo il 2026-12-10; `ci/controllo-rawdata` solo locale (F5.5 in attesa); `code/indice-marla-quote` solo locale, worktree `agent-ad9a69e82580f6b4d` (Pisolo); `code/vocabolario-ruoli-19` è la #138, worktree `agent-a259f3bfbb9b6592a`. Il branch di questa chiusura si cancella dopo il merge, con ok. `stash@{0}` non aperto. I file non tracciati in `work/` (risultati degli agenti, comprese le cartelle del 2026-12-02) vanno lasciati.
2. **PR aperte:** #138 (vocabolario dei ruoli a 19 codici), aspetta il parere di Andrea. Nient'altro, salvo questa chiusura.
3. **Lavori con Nelson presente (Claude in Chrome, profili Crunchbase dal vivo; regola del 2026-11-18: una diagnosi di agente si controlla sul profilo vivo prima di toccare la scheda).** (a) I 6 di prima: Boliden `IN-0055`, Delta Electronics `IN-0108`, DOWA `IN-0114`, GEN Digital `IN-0141`, NMDC `IN-0261`, Rosenbauer `IN-1008`. (b) Gli 8 di Brontolo (2026-12-02, comandi pronti in `work/agenti-2026-12-02/brontolo/dryrun-blocchi.txt`): ASE `IN-0038`, Coherent `IN-0093`, Commercial Metals `IN-0096`, Jindal `IN-0189`, Paramount `IN-0284` (l'elemento Wikidata ha una data di scioglimento: guardarla prima), REA `IN-0301`, TDK `IN-0361`, Trade Desk `IN-0388`. (c) Di Pisolo (`work/agenti-2026-12-02/pisolo/dryrun-blocchi.txt`): Rockwell Collins Deutschland `IN-1003` (Wikidata e Crunchbase del gruppo USA), Comec `IN-1354` (prima decidere quale società è), Thales Alenia Space France `IN-1133` (profilo di gruppo, condiviso con `IN-1134`: va tra i blocchi di gruppo, B3-METODO 4(a)). (d) POSCO `IN-0289` (`posco-2`), STMicroelectronics `IN-0347` (QID forse sbagliato), Yunnan Tin `IN-0433`. Dopo ogni blocco tolto, la sede di quella scheda si chiude con le voci delle cartelle di Brontolo e Pisolo.
4. **QID da sistemare (dopo il punto 3):** Coherent `IN-0093` da Q1107088 (Coherent, Inc., la controllata) a Q15109887 (Coherent Corp.), due passi come Valterra (#145, #153); Rockwell `IN-1003` e Thales Alenia `IN-1133` hanno il QID del gruppo, da togliere (`patch_qid_removed.py`).
5. **Decisioni di Nelson:** (a) **Comec `IN-1354`**: cantiere cinese (Q5613742, Pisolo) o Comec italiana (Crunchbase, Dotto 2)? (b) **Palantir `IN-1318`**: il conflitto registra Palo Alto, Wikidata oggi dice Miami; Aventura vale come Miami (regola 3)? Bozza in `work/agenti-2026-12-02/pisolo/RISULTATO.md`. (c) **Vedanta `IN-0404`**: né Goa né Hyderabad sono la sede in nessuna fonte (sede legale Mumbai, indirizzo aziendale New Delhi): chiudere dicendolo o lasciare aperto. (d) **Grupo México `IN-0151` e Samsung `IN-0313`**: consiglio dell'AI, lasciarli separati (già `share_class_variant`, #105) e toglierli dai candidati all'unione in `ROADMAP.md`. (e) **Quota Intel `REL-0243`**: la nota del proxy non ha un posto nello schema delle relazioni `ownership`; strada consigliata, una issue ad Andrea; in alternativa un campo nuovo (decisione B1-like). (f) Tabella «Retired IDs», strada A o B (`work/agenti-2026-11-29/cucciolo/`). (g) Indice MARLA da rigenerare (punto 1).
6. **Release 2 (B6):** mancano la firma delle 309 diciture nel Google Sheet «MITL Release 2 - firma delle 309 diciture dei ruoli (2026-11-30)» (id `1WGIoGHJBDPR36EKsZpK8Ue4SW_s0ONAQnfTPiQgglp0`) e il parere di Andrea sulla #138; poi rimappatura di 29 relazioni `role` su 49 (PR di dati) e import. Da tenere presente nella firma: la issue #146 di Andrea (Hugh F. Johnston presiede l'Audit Committee di Microsoft) tocca il limite noto delle regole a 19 codici.
7. **B3, altri lavori senza Nelson al browser:** formato dell'EIN senza «(EIN)» su `IN-1252`, `IN-1304`, `IN-1318`, `IN-1324` e «US 1907824» su `IN-1302`; residui: blocchi Crunchbase di gruppo (Airbus DS, Airbus Operations, ArianeGroup, Integrasys, UMS), TKMS `IN-1335`, `IN-1428` con un PIC già presente, controllo 12 esteso; note degli agenti in `ROADMAP.md` (tax_id di USC e Uralvagonzavod, rango di P159 in `enrich_wikidata.py`, Sibanye).
8. **Metodo agentico (lezioni del 2026-12-02, registro dei giri):** un revisore indipendente su ogni lavoro con effetti (ha corretto 1 voce su 1 di Valterra e 4 su 24 sedi); i PDF si leggono dal file scaricato, non dal testo di Exa (caso Petrosea); con la regola dei due agenti, per le azioni verso l'esterno (GitHub) l'ok di Nelson va raccolto nella scheda prima di avviare gli agenti.
9. **Strumenti, piccoli miglioramenti:** `check_docs.py` conta come registrata anche una PR citata solo come «da fondere»; per una PR precisa leggere `pulls/<numero>` dell'API, l'elenco può essere in cache (e subito dopo un merge anche `pulls/<numero>` può dire `merged: false` per qualche secondo); `enrich_wikidata.py` non conosce `--help` e parte; il form di GitHub tronca i titoli lunghi presi dal commit.
10. **MARLA:** aspettare Davide sulla #78; poi sul branch `code/indice-marla-quote`: `quota_capitale` → `quota_classe`, nessun valore vuoto dentro `ruoli`, push e PR.
11. **In attesa di altri:** (a) **Andrea**: #138, #146 (suo repo), F5.7, i tre punti deboli della #114; (b) **Davide**: #78, CSV iShares (F5.5, F6.4), strumento con cui lavora (`WORKFLOW.md`).
12. **Altri lavori del piano:** F6.2 (licenza: serve O7), F6.7 (Discussions), F6.8 (dopo il 2026-12-10). Facoltativo: nel README, accanto a Crunchbase, «rischio accettato da Nelson».
13. **Rischio da ricordare (Helsing):** `IN-0724` tiene il sito helsing.ai; un nuovo import Crunchbase che abbina per sito può riscrivere il profilo del gruppo sulla controllata: controllare Helsing nel dry-run del prossimo ciclo.
14. **Contesto:** si misura prima di avviare agenti, non si stima (ultima voce `usage` di tipo assistant del transcript, somma di `input_tokens`, `cache_read_input_tokens` e `cache_creation_input_tokens`, divisa per 1M). Non iniziare un gruppo oltre il 60%. Sessione del 2026-12-02, con 10 agenti: circa 35% a fine lavoro.

## Regole che valgono sempre

- **Domande → rispondere e fermarsi.** «Voglio che… + domande» è una richiesta di proposta, non un via libera. Nel dubbio è una domanda.
- **Prima di proporre lavoro su una scheda o un caso** (Nelson, 2026-11-16, dopo il caso Alcoa Warrick): cercare il suo ID in `reference/LOG-RIORGANIZZAZIONE.md`, `ROADMAP.md`, `STATUS.md` e con `git log -S"ID"`, e riferire cosa risulta già deciso; non chiedere a Nelson ciò che i documenti già dicono. `IN-1352` è chiuso (PR #41, #43, #45): non riaprirlo.
- **Mai push né modifiche su `main`** (in `main` si entra solo da un branch con PR). Il push dei branch lo fa l'AI (decisione di Nelson, 2026-11-16; mai su `main`); `gh` non c'è. Titolo, descrizione e ogni testo da inviare: testo semplice (niente markdown) tra «TESTO DA INCOLLARE» e «FINE TESTO DA INCOLLARE». **Testo di una PR (regole di Nelson, 2026-11-28):** sempre insieme all'URL della PR (o `https://github.com/infonodesETS/manintheloop/compare/main...<branch>?expand=1`); nel testo mai firme come «Generated with Claude Code» (la riga `Co-Authored-By` resta solo nei commit). **Le PR le fa l'AI con Claude in Chrome** (regola di Nelson, 2026-11-30, aggiorna quella del 2026-11-28): l'AI crea la PR, pubblica commenti su issue e PR e cancella branch remoti già fusi **quando Nelson l'ha approvato in conversazione**, anche in anticipo con un'istruzione generale (per esempio «GitHub lo aggiorni tu»), che vale per la sessione. I testi pubblicati a nome di Nelson si mostrano prima, salvo che Nelson dica di no. **Il merge resta a Nelson**, salvo sua richiesta esplicita per una PR precisa.
- **Quante PR (Nelson, 2026-11-13; Andrea ha risposto via mail il 2026-11-14; testo in piano §0.3):** documenti nella PR del lavoro a cui si riferiscono; PR di sola documentazione solo a fine giornata o se serve a un altro; dati una PR per caso o gruppo piccolo omogeneo.
- **`reference/UPDATE_PROTOCOL.md` si legge per intero prima di qualunque modifica ai dati** (regola di Nelson, 2026-11-15), anche per una sola scheda. Nel riassunto iniziale si dice se è stato letto.
- **Per ogni modifica ai dati:** dry-run, history e validation lette (di entrambe, per le unioni), mostrare, ok di Nelson, `--history-letta --apply`, `validate.py`, `check_b3_branch.py` (solo per unioni e QID: per le altre voci di `validation`, come i conflitti sulla sede, si confronta con `origin/main`), un commit per caso; prima della PR, confronto con `origin/main` (schede cambiate, relazioni, history e validation solo in coda).
- **Ogni riepilogo** con gli URL locali o del sito delle schede toccate, forma `http://localhost:8001/search.html?lang=en&organization=IN-1318&organizationName=Palantir+Technologies` (server: `cd docs && python3 -m http.server 8001`).
- **GitHub con Claude in Chrome (regola di Nelson, 2026-11-27):** l'AI può usare Claude in Chrome su GitHub con il login di Nelson (già loggato): leggere pagine e impostazioni, e anche fare azioni (per esempio cancellare un branch remoto, che da terminale è vietato dalle regole di F0.4), **solo con l'approvazione di Nelson in conversazione**, data per l'azione o in anticipo (regola delle PR, sopra). Dopo ogni azione si controlla sulla pagina che sia avvenuta una volta sola; se Chrome si scollega, prima di ripetere un clic si verifica se era partito. Limite misurato il 2026-11-27: `nelsonmau` non è Admin, in Settings vede solo «Secrets and variables»; Actions, regole su `main` e collaboratori li vede solo l'account `infonodes` (F0.7). Chiudere la scheda di Chrome quando non serve più.
- **Profili Crunchbase (Nelson, 2026-11-18):** si aprono con Claude in Chrome, con l'aiuto di Nelson se compare un CAPTCHA (finora nessuno). Le diagnosi degli agenti sui blocchi Crunchbase si controllano sul profilo vivo prima di toccare la scheda (2 su 3 del lotto del 2026-11-18, AMR e LITE, erano falsi positivi). Lo slug `rtx` è RTX A/S (Danimarca), non il gruppo RTX. Per togliere un blocco sbagliato: `scripts/patch_clear_crunchbase.py`.
- **Ricerche web sempre con Exa** (regola di Nelson, 2026-11-14): endpoint `/answer`, `/search` o `/contents` (gli agenti usano soprattutto `/search` con il testo delle pagine); sec.gov rifiuta le richieste senza un'email di contatto, che non si mette: i documenti SEC si leggono dalla copia di Exa e lo si scrive. Chiave in `~/.config/infonodes/exa.env` (mai stampata, mai nei file del repo, nei log, nei commit, nelle risposte), nella query solo dati pubblici (nomi di società, codici); esempio in `work/b3-pilota/pilota_exa.py`. Le fonti che Exa cita si riaprono prima di darle per buone. Metodo in bozza provvisoria: [`reference/METODO-VERIFICA-WEB.md`](reference/METODO-VERIFICA-WEB.md).
- **Agenti e ricerche web:** i risultati sono **proposte e dati**, non esiti. L'esito lo decide e lo firma Nelson (formula: «Nelson (proposto da agente Claude, approvato il AAAA-MM-GG)»). Un agente non scrive nel foglio, nel database né nel checkout principale: può fare commit solo in un suo worktree, senza push; scrive i risultati in `work/agenti-<data>/<nome>/` (non tracciata). Il coordinatore rifà i conteggi, riapre un campione delle fonti e lo dice; ogni lavoro con effetti ha un revisore indipendente che cerca errori.
- **Non cancellare** branch, stash o file senza ok. Risposte in italiano con gli accenti. Commit con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **I numeri sullo stato di git hanno una scadenza** (piano §0.3): si rimisurano a inizio task. **In questo file non si scrivono SHA di `main`, numeri di PR in corso né conteggi del database** (salvo i «valori attesi» della Ripartenza): per restare veri richiederebbero un'altra PR. Si scrive il comando che li misura. **Prima di operare su `main`** controllare con git cosa contiene (`git log --merges --oneline main`): la PR #32 era in `main` senza voce nel registro (errore di processo, 2026-11-12).
- **Chiudere un lavoro = cancellarlo da qui**: una riga nel log, una in `CHANGELOG.md` (e la riga del piano, se c'è), e la voce sparisce dalla «Ripartenza».
- **Criteri di Nelson per le decisioni di schema (2026-11-11):** (1) qualità dei dati; (2) nessuna perdita di informazioni, nemmeno «strada facendo»; (3) impatto sul database; (4) impatto sul sito. Prima di consigliare, verificare sui dati e sul codice (sola lettura) e mostrare i numeri.
- **Prima di ogni commit sui dati**: `python3 scripts/validate.py` deve passare. `issues.md` è ignorato da git (solo locale; scelta provvisoria).
- **A inizio sessione, controllare anche `inbox/`** (ignorata da git, solo locale): se contiene file, leggerli e proporre dove spostarli, così che `inbox/` finisca vuota. Non spostare né cancellare nulla prima dell'ok.

## ⚠️ Letture obbligatorie (per tipo di lavoro)

1. **Sempre:** `~/.claude/CLAUDE.md` e questo file **per intero**.
2. **A inizio sessione:** solo le letture d'avvio (sezione «Avvio della sessione», punto 2; regola di Nelson, 2026-12-01). **Per lavorare a una fase della riorganizzazione, a B3 o a B5:** **`reference/PIANO-RIORGANIZZAZIONE.md` per intero** (se la lettura si interrompe, continuare con `offset` fino alla fine) e **`reference/LOG-RIORGANIZZAZIONE.md` solo dalle ultime voci** (le ultime due o tre giornate, dal fondo; decisione di Nelson, 2026-11-19: l'intero log costava circa 100.000 token). Il resto del log si cerca per ID di scheda, per tema o con `git log -S` quando serve. Nel riassunto iniziale dire quali righe del log sono state lette.
3. **Per B5 (import), per intero:** `reference/S3-CLASSI-AZIONI.md`, `S4-DATI-SEC.md`, `S5-STORICITA.md`, `S6-GESTORI.md`, `S7-RUOLI-E-PERSONE.md` (regole vincolanti), poi `reference/SCHEMA.md` (sezione *Relationships* e sintesi delle decisioni di B1 in fondo) e `scripts/validate.py` (controllo 11). Un riassunto non basta: le regole precise (chiave `(source, target, type, classe)`, `as_of_origine`, niente indirizzi, soglia) stanno in quei file.
4. **Per B3 (duplicati), per intero:** **`reference/B3-METODO.md`** (metodo vincolante, regola unica sulle classi di azioni, tabella dei 10 casi, aperti in fondo), `scripts/merge_entities.py` (lo script da usare, non `dedup_entities.py --merge`), `work/b3-pilota/pilota-exa-2026-11-12.csv` (verdetti), e la sezione *Merging a duplicate entity* di `reference/UPDATE_PROTOCOL.md`, `scripts/dedup_entities.py` (merge e schede ritirate), `scripts/patch_orange_cb.py` (esempio di patch con scheda ritirata), `reference/S3-CLASSI-AZIONI.md` (regole R1-R6, casi noti), `reference/S6-GESTORI.md`, `rawdata/sec-edgar/2026-10-17/controlli-manuali.csv` e `README.md` della release, voce 16 di `ROADMAP.md`. Per i giri sui QID: `reference/METODO-AGENTICO.md` (metodo dei giri, in fondo). I casi noti del piano (AMD, MP Materials, Palantir, Alphabet, IBM, Alcoa Warrick, HII Mission Technologies) sono chiusi: cercarli nel log per ID.
5. **Per modifiche al sito (front-end), anche dentro B5:** `reference/CONVENZIONI-SITO.md` (routing con `pushState`/`replaceState`, decisioni chiave) e `reference/design-system.html`. Prima di rieseguire una pipeline di dati: `reference/SCRIPTS.md` (comandi, ripetibilità, script una tantum da non rilanciare, trabocchetti in fondo).
6. **Per una correzione di dati su una singola scheda:** **`reference/UPDATE_PROTOCOL.md` per intero (sempre, regola di Nelson 2026-11-15)**, scheda, `history` e `validation` dell'entità, lo script di patch che si usa (`patch_qid_removed.py`, `patch_clear_infonodes.py`, `merge_entities.py`); se la verifica passa dal web, anche `reference/METODO-VERIFICA-WEB.md` (bozza provvisoria); non serve il resto.
7. **Nel riassunto iniziale a Nelson elencare i file letti con le righe lette** **e dire esplicitamente cosa NON è stato letto.** Serve a Nelson per verificare che il contesto sia completo prima di dare l'ok.

## Come si misura lo stato (non scrivere i valori qui)

Tutti insieme, con il confronto con i valori attesi: `python3 -I scripts/misura_stato.py` (`--senza-rete` salta il sito vivo). Uno per uno:

```
git status; git branch --show-current; git fetch --prune; git ls-remote --heads origin
git log --oneline origin/main..HEAD; git log --merges --oneline -4 origin/main; git branch --list
python3 scripts/validate.py; python3 -I scripts/check_b3_branch.py
python3 -I scripts/checks/check_site_refs.py; python3 -I scripts/checks/check_site_clean.py
python3 -I scripts/checks/check_index.py; python3 -I scripts/checks/check_secrets_paths.py
python3 -I scripts/sync_site_data.py --check; python3 -I scripts/check_docs.py
```

- Su GitHub, oltre ai branch delle PR aperte, restano `main` e `v.2026-c` (non si tocca; tag `sec-2026-10-17`). Branch locali da non toccare senza ok: `main`, `v.2026-c`, `archivio/locale-2026-11-10` (i 2 commit del vecchio piano a due repo, mai pushato); `stash@{0}` «f03-modifiche-piano-status».
- L'hook di avvio (`.claude/session-status.sh`) fa `git fetch` e, solo se il branch ha un remoto, `git pull --ff-only`; dice se `main` locale è indietro rispetto a `origin/main`, avvisa se una chiusura di sessione (`docs/chiusura-sessione-*`) è pushata ma non fusa, stampa PR e issue aperte (`scripts/github_aperti.py`) e i task in corso del piano. «Pull non riuscito / no tracking information» su un branch non pushato è normale: non risolverlo con `git pull` o `--set-upstream`.
- Il database è `docs/data/database.json` e in `main` entra solo con una PR; contiene i dati SEC della Release 1 (i grezzi sono in `rawdata/sec-edgar/`, nel repo pubblico, non serviti dal sito). `docs/data/mitl-index.json` **non** va rigenerato senza decisione separata e avviso a Davide.

## Struttura del repo e documenti

Cartelle, fonti, documenti di riferimento e cartelle locali sono descritti in [`README.md`](README.md). Il vecchio database (`../refactoring/`) è **in sola lettura**: non si modifica mai; tutto il lavoro avviene in questo repo.
