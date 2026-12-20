# Piano: classificazioni manuali di investitori e aziende (issue #290 e #291)

> **Stato (2026-12-20): in attesa della risposta di Davide nella [#292](https://github.com/infonodesETS/manintheloop/issues/292).** Nessuna PR di questo piano parte prima della risposta e dell'ok di Nelson. Le decisioni D1-D7 (sezione 2) sono aperte: i consigli sono pareri, non scelte fatte.
> Scritto da Rossi, rivisto da Tassotti (agenti). Tutti i numeri sono del 2026-12-20, su `main` a `c5c4d0a`: prima di lavorare si rimisurano (sezione 4).

## 1. Cosa sblocca ogni risposta alla #292

| Risposta | Cosa si fa | Cosa cade o cambia |
|---|---|---|
| **(a)** definizione di Jon | tutte le PR; la PR 8 porta Numeri chiave ai soli `yes`, dopo il lotto di 55 righe (PR 7) | `defence_criteria.json` non serve più: si toglie nella PR 8 |
| **(b)** quella di oggi, più larga | PR 1, 2, 4, 5. Numeri chiave resta com'è | PR 7 e 8 cadono. PR 3 e 6 si fermano: Nelson decide se registrare lo stesso i giudizi, con un altro nome di campo, e come riscrivere la #291, che chiede di filtrare gli YES |
| **(c)** tutte e due, con nomi diversi | tutte le PR; nella PR 8 il selettore di Numeri chiave ha tre viste: larga, di Jon, tutte | i due nomi vanno fissati prima della PR 3. La #292 propone «difesa» e «defence tech» |
| **(d)** divisione subito | PR 5 con la voce «non classificati» | |
| **(d)** si aspetta | PR 5 ferma; la PR 4 (scheda di ricerca) può partire | serve una soglia: quante righe classificate bastano |
| **(e)** sì | valore in più nella PR 1 (nome da decidere, per esempio `public_body`) e righe da riclassificare | nella rete va deciso il rapporto con «Gov Agencies», che è già una voce a parte (17 schede) |
| **(e)** no | restano quattro categorie | gli enti pubblici senza categoria stanno tra i «non classificati» |

## 2. Decisioni aperte

| | Domanda | Chi | Parere | Serve per |
|---|---|---|---|---|
| **D1** | Dove vivono i campi | Nelson | `sources.infonodes` (sezione 5) | PR 1 |
| **D2** | Quale definizione usa il sito: #292 (a), (b), (c) | Davide, Nelson | Rossi e Tassotti: (a), solo dopo il lotto. Sono due perimetri legittimi: chi lavora per la difesa (149) e chi fa difesa con AI propria (43). (c) non è stata confrontata dagli agenti | PR 3, 6, 7, 8 |
| **D3** | Divisione subito o dopo: #292 (d); categoria per gli enti pubblici: #292 (e) | Davide, Nelson | subito con «non classificati»; sì alla categoria (Tassotti), perché la colonna «IF PUBLIC, WHICH KIND?» mostra che era prevista | PR 1, 5 |
| **D4** | Le 43 aziende guardate senza sì né no si scrivono `unclear`? | Nelson | sì: la #291 le definisce già («unclear or it is a company linked to another»); va confermato solo il modo di scriverle | PR 3 |
| **D5** | In quali pagine va il filtro | Nelson | ricerca e rete subito, mappa dopo. Da mobile la home porterà alla ricerca | PR 6 |
| **D6** | Il nome di Jon può comparire nei dati pubblici? | Jon, Nelson | chiederlo a Jon; in alternativa «Infonodes editorial review» | PR 1, 2, 3 |
| **D7** | I NO da rileggere si pubblicano subito o dopo la rilettura? | Nelson | dopo: sono tre schede | PR 3 |

**Dove entrerebbe il nome di Jon (D6).** In `author` e `description` di `history[]` e `validation[]` di 512 schede. La scheda di ricerca mostra entrambi i testi in «Change History» e «Validation», e le voci sono append-only: il testo si fissa prima della PR 2. Inoltre nei CSV sotto `rawdata/` (note e link suoi). Gli strumenti di `work/classificazioni/` non lo scrivono: l'autore è un argomento obbligatorio.

**Da chiedere a Jon, oltre a D6:**
1. Ha usato la definizione scritta nella #291? Il commento è successivo all'ultima modifica del foglio delle aziende (2026-12-16). La risposta entra nella descrizione di ogni voce (PR 3).
2. Le celle con «.» vogliono dire «non chiaro» o «controllata»?
3. Le righe da rileggere (sezione 3), il lotto di 55 righe e una data.

## 3. Situazione al 2026-12-20

### Fogli
I link sono nelle issue. Investitori modificato il 2026-10-14, aziende il 2026-12-16.

| | Investitori | Aziende |
|---|---|---|
| Righe | 759 | 392 |
| Con un giudizio | 124: Venture Capital 46, Investment Fund 36, Bank 29, Company 13 | 121 YES (uno scritto «.YES»), 227 NO, 43 guardate senza sì né no |
| Vuote | 635 | 1 (`IN-0591`, «yes» nella colonna accanto: confermare) |
| Su schede ritirate, con giudizio | 7 | 4 |
| **Schede attive con giudizio, dopo il passaggio dalle ritirate** | **124** (118 `IV-`, 6 `IN-`) | **388**: 118 yes, 227 no, 43 unclear |
| Conflitti tra ritirata e attiva | 0 | 0 |

- Schede attive che ricevono il giudizio da una ritirata. Investitori: `IN-0271`, `IN-0375`, `IN-1245`, `IN-0032`, `IN-1307`, `IN-0339`, `IV-0630`. Aziende: `IN-0753`. Per RTX, Safran e Kratos la riga attiva ha già lo stesso giudizio.
- 615 investitori attivi del foglio sono senza categoria; 35 hanno almeno 2 partecipazioni nel database. I primi: Banca europea per gli investimenti 21, EISMEA 21, Dipartimento dell'Energia USA 13, Dipartimento della Difesa USA 11.
- 93 `IV-` attive e 1.430 società attive non sono nei fogli: restano «non valutate».
- Le aziende attive del foglio sono tutte già defence tech per la regola di oggi. Il foglio può restringere il perimetro, non trovare aziende mancanti.
- La scheda «Groups» del file degli investitori (8 righe, Thales) non si importa. I legami di gruppo sono relazioni `parte_di`, che aspettano l'adattamento del sito (decisione del 2026-11-16). Il giudizio non passa dalla madre alle controllate: in più gruppi i due giudizi sono diversi.

### Numeri chiave, Investimenti globali: 355 aziende partecipate

| Regola | Perimetro | Doppio finanziamento |
|---|---|---|
| Oggi, #292 (b) | 149 | 114 |
| Vince il giudizio, dove manca vale la regola di oggi | 87 | 56 |
| Solo `yes`, #292 (a) prima del lotto | 43 | 18 |

Delle 149 di oggi: 43 yes, 62 no, 3 unclear, 41 mai valutate. ICEYE, citata come esempio nella #291, è tra le 41.
La regola intermedia non è tra le risposte della #292: giudicherebbe con un metro più largo le aziende che nessuno ha guardato.

### Rete, voce «Investor / Fund»

| Vista (solo investimenti) | Totale | Venture Capital | Investment Fund | Bank | Company | Non classificati |
|---|---|---|---|---|---|---|
| Italia | 27 | 1 | 4 | 1 | 0 | 21 |
| Francia | 89 | 11 | 3 | 5 | 0 | 70 |
| Stati Uniti | 281 | 28 | 22 | 19 | 4 | 208 |
| Tutti i Paesi | 700 | 46 | 33 | 29 | 8 | 584 |

Sono schede, non soggetti: JP Morgan ne ha tre, Temasek due.

### Righe da rileggere con Jon
Segnalazioni per una seconda lettura: i giudizi restano suoi.
- **Aziende:** `IN-0461`, `IN-1339`, `IN-1390` (le tre di D7), `IN-1319`, `IN-1020`, `IN-1013`.
- **Investitori:** `IV-0604`, `IV-0700`, `IV-0136`, `IV-0177`, `IV-0185` (fonte da completare o soggetto da confermare); `IV-0207` e `IV-0481` (due agenzie di credito all'esportazione con categorie diverse); `IV-0195` (vuota, mentre altre banche pubbliche hanno «Bank»).

### Lotto da valutare: 55 righe
41 partecipate mai valutate, 3 partecipate `unclear`, `IN-0591`, e 10 che la regola di oggi non segnala: `IN-1237`, `IN-1227`, `IN-1229` (secondo i loro siti, difesa con AI propria), `IN-1231`, `IN-1452`, `IN-1455`, `IN-1458`, `IN-1460`, `IN-1461`, `IN-1465` (scelte da nomi e descrizioni, da verificare). L'elenco si genera con `--lotto` (sezione 4).
Restano 196 partecipate né segnalate né scelte: sul sito sono «non valutate», non NO. Poiché le 10 sono state scelte a mano, conviene far scorrere a Jon anche i 196 nomi.

## 4. Prima di ogni PR di dati: riscaricare e rimisurare

I fogli possono cambiare. Strumenti in `work/classificazioni/` (servono Python 3 e node):

1. **Leggere** `reference/UPDATE_PROTOCOL.md` per intero, poi questo file.
2. **Scaricare** i valori dei due fogli con il connettore Google Sheets (`get_values`: scheda `Untitled` per gli investitori, `defence-tech-REVIEW-shortlist` per le aziende, intervallo `A1:Z1000`; se le righe superano 1.000, allargarlo). Salvare i due JSON fuori dal repo. Annotare la data di modifica dei fogli.
3. **Convertire** (toglie solo i parametri di tracciamento dai link; si ferma se le colonne sono cambiate):
   ```
   D=rawdata/classificazioni/AAAA-MM-GG; mkdir -p $D
   python3 -I work/classificazioni/converti_foglio.py investitori VALORI-INV.json $D/investitori.csv
   python3 -I work/classificazioni/converti_foglio.py aziende VALORI-AZ.json $D/aziende.csv
   ```
   Con i fogli del 2026-12-20: 759 righe, md5 `44891a857031eaf9abd13d139c9b1448`; 392 righe, 29 link ripuliti, md5 `5a7ec67e0caf784690e92d05d40b8c7d`. Md5 uguali vogliono dire fogli invariati.
   I CSV contengono i giudizi: non si fa commit prima di D6 e D7. Fino ad allora stanno fuori dal repo e si indicano con la variabile `CLASSIFICAZIONI=<cartella>`.
4. **Rimisurare** e confrontare con la sezione 3:
   ```
   python3 work/classificazioni/misura_fogli.py
   node work/classificazioni/misura_defence.js --lotto /percorso/fuori/dal/repo/lotto.csv
   node work/classificazioni/misura_rete.js
   ```
   I due script `.js` eseguono il codice vero delle pagine: se `key-figures.html` o `networks.html` sono cambiate e danno errore, si aggiornano i segnaposto.
5. **Provare** l'import su una copia: `bash work/classificazioni/prova_import.sh <cartella fuori dal repo>`.
   Atteso: 124 e 388 schede scritte, secondo giro con file identico, `VALIDATION PASSED`, `CONTROLLO B3 SUPERATO`, indice MARLA identico.
6. Se i numeri sono diversi, si aggiornano la sezione 3 e i valori attesi della sezione 7 nella stessa PR, con la nuova data.

## 5. Schema proposto (D1)

| Alternativa | A favore | Contro |
|---|---|---|
| **Due campi in `sources.infonodes`** (parere) | è il blocco delle verifiche della redazione; `check_b3_branch.py` li accetta già (provato su copia); `merge_entities.py` unisce campo per campo | la provenienza si legge nella storia della scheda |
| Blocco nuovo con valore, autore, data e fonte | provenienza accanto al valore | nuovo blocco in `validate.py` e `check_b3_branch.py`; nelle unioni si tratta come un pezzo unico |
| Liste `include` / `exclude` di `defence_criteria.json` | già previste da `ROADMAP.md` | nessun posto per «non chiaro», fonte e storia; non copre gli investitori |
| Riscrivere `type` | nessun campo nuovo | perde la differenza tra Venture Capital e Investment Fund; cambia colori e «Top 5 investitori pubblici» |

- `investor_category`: `venture_capital`, `investment_fund`, `bank`, `company`, più l'eventuale valore di #292 (e). Solo su schede con ruolo `investor`. `type` non cambia.
- `defence_tech`: `yes`, `no`, `unclear`. Solo su schede `IN-` di tipo `company`. Se la risposta è (b), il nome va cambiato prima di scrivere dati.
- **Campo assente = mai valutata.** `unclear` è il NULL della #291: in JSON `null` non si distinguerebbe da «mai valutata».
- **Provenienza:** `source_ref` è la riga del CSV (`classificazioni/<data>/aziende.csv#IN-0461`); `evidence_url` è il link del foglio, solo se è un URL valido; la descrizione, in inglese, cita il testo originale della cella e, per `defence_tech`, il criterio confermato da Jon.

## 6. Sequenza delle PR

Ogni PR parte da `main` aggiornato, su un branch suo. Le PR di sito partono dopo la fusione dei branch `sito/mobile` e `sito/scheda-285`, se sono ancora aperti.

### PR 1: strumenti e regole (nessun dato)
- **Dipende da:** risposta alla #292, D1, (e).
- **File:**
  - `scripts/import_classifications.py`: spostare la bozza da `work/classificazioni/` e rivederla;
  - `scripts/validate.py`: i due campi in `SOURCE_BLOCKS["infonodes"]` e un controllo su valori ammessi, ruolo, prefisso e tipo della scheda;
  - `scripts/merge_entities.py`: nel blocco che unisce `infonodes`, riga «DA DECIDERE a mano» quando uno dei due campi è diverso. Oggi tiene il valore del vincitore con una riga generica;
  - prove: `scripts/checks/test_import_classifications.py` (nuova), casi in `test_validate_struttura.py` e `test_merge_entities.py`, passo in `.github/workflows/check-pr.yml`;
  - `reference/SCHEMA.md`, `UPDATE_PROTOCOL.md` (`infonodes_field_set` vale anche per un giudizio della redazione), `SCRIPTS.md`.
- **Casi della prova nuova:** ogni valore; ritirata senza conflitto e con conflitto; valore ignoto; cella svuotata dopo un import; valore cambiato senza e con `--update`; md5 del rapporto sbagliato; secondo giro vuoto; nessuna scrittura senza `--apply`.
- **Rollback:** revert, solo finché i campi non sono nel database. Senza i due campi `validate.py` dà 512 errori sul database importato.

### PR 2: dati, categoria degli investitori
- **Dipende da:** PR 1, D6.
- **Passi:** sezione 4; commit di `rawdata/classificazioni/<data>/investitori.csv`; poi
  ```
  python3 scripts/import_classifications.py --campo investor_category --csv rawdata/classificazioni/<data>/investitori.csv \
      --author "<testo deciso in D6>" --rapporto <file fuori dal repo>
  ```
  Un revisore legge il rapporto e comunica il suo md5. Lo stesso comando con `--apply --rapporto-md5 <md5>` scrive solo se il rapporto non è cambiato.
  Infine `python3 scripts/validate.py` e, dopo `git fetch`, `python3 -I scripts/check_b3_branch.py`.
- **Effetto pubblico immediato:** valore, autore e descrizione compaiono nella cronologia di 124 schede.
- **Rollback:** revert solo subito dopo il merge e senza altre PR di dati in mezzo. Dopo, si svuota il campo con una voce di `history[]` (`infonodes_field_removed`): le voci non si cancellano.

### PR 3: dati, defence tech
- **Dipende da:** PR 1, D2, D4, D6, D7, criterio confermato da Jon.
- **Passi:** come la PR 2, con `--campo defence_tech`, `aziende.csv` e `--criterio "<frase in inglese>"`.
  Se D7 rimanda i NO da rileggere, non si tocca il CSV: si aggiunge allo script un'opzione che salta gli ID indicati e li elenca nel rapporto.
- **Attenzione:** 227 pagine pubbliche mostreranno `no` nella cronologia. Finché non c'è la PR 8, Numeri chiave conta 62 di queste aziende nel perimetro «defence tech».
- Riscrivere la riga 37 di `ROADMAP.md` (dice 165 su 378; oggi 149 su 355).
- **Rollback:** come la PR 2.

### PR 4: sito, categoria nella scheda di ricerca (#290, prima parte)
- **Dipende da:** PR 2.
- **File:** `docs/web/app.js` (`renderInvestorProfile`, `renderProfile`, `buildProfileColHtml`, suggerimenti di `renderAc`, testo cercato `_key`), `docs/web/i18n.js` (it, en, fr, es).
- **Risultato:** su `IV-0228` General Catalyst si legge `investor`, `venture capital`. Sulle 6 schede `IN-` il badge dice «investor: …», per non confonderlo con il tipo.
- **Rollback:** revert; i dati restano.

### PR 5: sito, categorie nella rete (#290, seconda parte)
- **Dipende da:** PR 2, risposte (d) ed (e).
- **File:** `docs/networks.html` (`buildElements`, `updateStats`, `updateFocusStats`, legenda, pannello di dettaglio), `docs/web/i18n.js`.
- **Risultato:** «Investor / Fund» resta come totale, con le categorie sotto e «non classificati» per ultimo. `updateFocusStats` oggi non conta il tipo `bank`, `buildElements` sì: si allinea qui.
- **Rollback:** revert. Con la PR 5 fusa e verificata si chiude la #290.

### PR 6: sito, defence tech nelle schede e filtro (#291)
- **Dipende da:** PR 3, D2, D5.
- **File:** `docs/web/app.js`, `docs/search.html`, `docs/networks.html`, `docs/web/i18n.js`; `docs/index.html` in una PR successiva.
- **Risultato:**
  - scheda: badge solo con `yes`, e una riga con il valore scritto per esteso («sì», «no», «non chiaro o controllata di un'altra società», «non valutata»), la definizione e il link alla prova;
  - filtro sui soli `yes` nelle pagine di D5, con il parametro nell'URL e `pushState` (`reference/CONVENZIONI-SITO.md`);
  - nota in Numeri chiave: la pagina usa ancora un criterio diverso. Con la risposta (c) bastano i due nomi.
- **Rollback:** revert. La #291 si chiude quando il filtro è nelle pagine decise.

### PR 7: dati, lotto di 55 righe
- **Dipende da:** PR 3, giudizi di Jon nel foglio.
- **Passi:** come la PR 3, con una nuova cartella per data. Le righe che cambiano valore richiedono `--update`, che scrive due voci.
- **Rollback:** come la PR 2.

### PR 8: sito, Numeri chiave
- **Dipende da:** PR 7, D2 con risposta (a) o (c). Conviene una issue propria: cambia classifiche pubblicate.
- **File:** `docs/key-figures.html` (`isDefenceTech`, selettore, testi), `docs/web/i18n.js` (`kf.scope_*`, `kf.caveat_scope` nelle 4 lingue). Il selettore passa da `replaceState` a `pushState`.
- **Con (a):** il perimetro sono i `yes`; si tolgono `docs/data/defence_criteria.json`, la sua riga in `scripts/checks/check_site_clean.py` e il suo uso in `scripts/export_labelling_sheets.py`. **Con (c):** la regola di oggi resta con il nome largo e si aggiunge la vista dei `yes`.
- **Rollback:** revert: torna la regola di oggi.

**MARLA:** l'indice non cambia con nessuna di queste PR (provato su copia) e non si rigenera qui. Portare le classificazioni nel chatbot è una decisione a parte (#241).

## 7. Verifica dopo l'implementazione

**Chi verifica:** un agente diverso da chi ha scritto la PR, che parte da questo file e dal codice, non dal resoconto dell'altro. Scrive esito, comandi e output in `work/agenti-<data>/<nome>/`. Nelson chiude.
**Quando:** prima del merge sul branch; dopo il merge sul sito vivo.
**Numeri attesi:** valori al 2026-12-20. Se la sezione 4 li ha aggiornati, valgono i nuovi. Uno scarto senza spiegazione scritta blocca la chiusura.

### Controlli comuni

| Controllo | Comando o passo | Atteso |
|---|---|---|
| Database valido | `python3 scripts/validate.py` | `VALIDATION PASSED` |
| Action della PR | pagina della PR | tutti i controlli verdi |
| Sito vivo aggiornato | `python3 -I scripts/misura_stato.py` | `sito_vivo_uguale_main: si` |
| Pagine senza errori (PR 4, 5, 6, 8) | console del browser; tema scuro e chiaro; larghezza 1280 e 390 px; 4 lingue | nessun errore, nessuna chiave di traduzione a vista |

### PR per PR

| PR | Controllo | Comando o passo | Atteso | Chiuso se |
|---|---|---|---|---|
| 1 | Import su copia | `bash work/classificazioni/prova_import.sh <cartella>` | 124 e 388 schede; secondo giro identico; validate e B3 superati; indice identico | tutto come atteso e `git status` pulito |
| 1 | Conflitti yes/no nelle unioni | su una copia importata: `python3 -I scripts/merge_entities.py IN-0347 IN-0488 --why test --db <copia> --edf-orgs <copia>` | il dry-run stampa «DA DECIDERE» per `defence_tech` | la riga c'è e la prova in CI la copre |
| 1 | Casi d'errore | `python3 -B -I scripts/checks/test_import_classifications.py` | tutti i casi della sezione 6 | passa, e fallisce se si toglie un controllo dallo script |
| 2, 3, 7 | Secondo giro | stesso comando dell'import, senza `--apply` | «valori da scrivere: {}», nessuna riga FERMA | zero modifiche |
| 2, 3, 7 | Solo le modifiche previste | prima del merge: `python3 -I scripts/check_b3_branch.py` | superato; schede cambiate = schede scritte nel rapporto | nessuna scheda o relazione in più |
| 2 | Conteggi dal database | `node work/classificazioni/misura_rete.js --da-db` | 118 `IV-` e 6 `IN-`; tabella della rete come in sezione 3 | uguali a quelli dal CSV |
| 3 | Conteggi dal database | `node work/classificazioni/misura_defence.js --da-db` | 118 yes, 227 no, 43 unclear | uguali a quelli dal CSV |
| 2, 3 | Schede ritirate | comando R, sotto | nessuna ritirata con i due campi; valore presente sulle 8 schede attive elencate in sezione 3 | 0 ritirate, 8 su 8 |
| 2, 3, 7 | Campione contro il foglio vivo | comando C, sotto; poi confronto a vista con il foglio riaperto | 20 su 20: valore, testo originale nella descrizione, riga in `source_ref` | una sola differenza riapre la PR |
| 4 | Esempio della #290 | `search.html?lang=en&organization=IV-0228` | `investor`, `venture capital`, `IV-0228` | anche nel confronto tra schede e nei suggerimenti |
| 4 | Ritirata passata all'attiva; scheda senza categoria | `IN-0339`; `IV-0173` | badge «investor: investment fund»; nessuna categoria | come atteso |
| 5 | Esempio della #290 | `networks.html?edf=0&inv=1&lang=en&country=Italy` | 14 società; 27 investitori = 1 + 4 + 1 + 0 + 21 | la somma delle categorie dà il totale in Italia, Francia, Stati Uniti e «tutti» |
| 5 | Conteggio sul nodo scelto | clic su una società finanziata da una scheda di tipo `bank` | l'investitore è contato | prima e dopo il clic stesso criterio |
| 6 | Quattro stati | `IN-1318` (yes), un NO, un `unclear` e `IN-1235` (non valutata, finché non c'è la PR 7) | badge solo sul primo; quattro testi diversi | nessuno legge «no» dove manca il giudizio |
| 6 | Filtro | pagine di D5: attivare, ricaricare, tasto Indietro, condividere l'URL; ripetere da mobile | restano solo `yes` (118 in tutto, 51 con progetti EDF); Indietro lo toglie | funziona in ogni pagina decisa |
| 7 | Lotto completo | `node work/classificazioni/misura_defence.js --da-db --lotto <file>` | righe 1 e 3 del lotto a zero; restano solo quelle lasciate `unclear` da Jon | ogni riga ha un esito |
| 8 | Perimetro | `key-figures.html?mode=investment&scope=defence&lang=it` contro `misura_defence.js --da-db`, regola R2 | con (a): 43 più i nuovi yes del lotto, su 355; con (c): anche 149 nella vista larga | pagina e script danno gli stessi numeri e le stesse cinque classifiche |
| 8 | Testo e file tolti | leggere il testo nelle 4 lingue; `python3 scripts/checks/check_site_refs.py` | descrive la regola in uso; nessun richiamo a file assenti | come atteso |

Comando R (schede ritirate con i campi: atteso `[]`; poi i valori sulle 8 schede attive):
```
python3 - <<'P'
import json
E={e['id']:e for e in json.load(open('docs/data/database.json'))['entities']}
inf=lambda e:e['sources'].get('infonodes') or {}
campi=('investor_category','defence_tech')
print([i for i,e in E.items() if any(h.get('action')=='entity_retired' for h in e['history']) and any(c in inf(e) for c in campi)])
for i in 'IN-0271 IN-0375 IN-1245 IN-0032 IN-1307 IN-0339 IV-0630 IN-0753'.split(): print(i,E[i]['name'],{c:inf(E[i]).get(c) for c in campi})
P
```

Comando C (campione di 20; il seme è la data della verifica; `CAMPO` è uno dei due campi):
```
python3 - CAMPO <<'P'
import json,random,sys,datetime
c=sys.argv[1]; D=json.load(open('docs/data/database.json'))['entities']
L=[e for e in D if (e['sources'].get('infonodes') or {}).get(c)]
random.seed(datetime.date.today().isoformat())
for e in random.sample(L,20):
    h=[h for h in e['history'] if h.get('field')=='sources.infonodes.'+c][-1]
    print(e['id'],e['name'],'|',e['sources']['infonodes'][c],'|',h['source_ref'],'|',h['description'])
P
```

### Sito vivo, dopo ogni merge
1. Aspettare la pubblicazione e controllare `sito_vivo_uguale_main: si`.
2. Rifare su `https://mitl.infonodes.org/` i passi nel browser della PR, con una ricarica senza cache.
3. Per le PR di dati, aprire 3 schede del campione e leggere «Change History»: il testo pubblico è quello deciso in D6.
4. Se un passo fallisce: rollback della PR, poi si corregge.

### Quando il lavoro è chiuso
Con tutte le PR previste dalla risposta alla #292 fuse e verificate, #290, #291 e #292 chiuse con i link agli esiti, la riga 37 di `ROADMAP.md` aggiornata, una riga in `CHANGELOG.md` e una nel log. Le aziende e gli investitori non valutati restano come voce della «Manutenzione dei dati» di `ROADMAP.md`, con il comando che li conta.

## 8. Rischi

| Rischio | Contromisura |
|---|---|
| NO letto come «non lavora per la difesa» | definizione accanto al valore; badge solo con `yes` |
| Sito incoerente tra PR 3 e PR 8 | nota in Numeri chiave (PR 6); con la risposta (c) lo risolvono i due nomi |
| Testo sbagliato in 512 cronologie | testo deciso prima (D6, criterio), letto nel dry-run da un revisore |
| Foglio cambiato durante il lavoro | CSV con data e md5; sezione 4 prima di ogni PR di dati |
| Altra PR di dati in corso | una alla volta; se `main` cambia si rilancia l'import |

## 9. Limiti di ciò che è stato verificato
- Provati su copia del database: import, secondo giro, riga cambiata con `--update`, conflitto con una ritirata, valore ignoto, cella svuotata, `validate.py`, `check_b3_branch.py`, indice MARLA, dry-run di un'unione con giudizi diversi.
- Non provato: nessuna modifica al sito, nessuna pagina nel browser.
- I link del foglio non sono stati aperti uno per uno. Tassotti ha riletto 14 casi sugli estratti delle pagine, non sulle pagine intere.
- Non sono stati cercati commenti alle celle dei fogli.
- Le controllate sono contate per nome, non da un registro.
