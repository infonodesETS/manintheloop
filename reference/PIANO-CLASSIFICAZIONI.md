# Piano: classificazioni manuali di investitori e aziende (issue #290 e #291)

> **Stato (2026-12-22):** PR 1, 2 e 4 fuse. Il 2026-12-21 Davide ha risposto di nuovo nella #292 (sezione 1 bis): classifichiamo noi gli investitori senza categoria, a lotti per Paese, con sei categorie definite da lui; le aziende mancanti le valutiamo noi con la definizione di Jon, in modo stretto. Le proposte che ne derivano (sezione 1 bis, «Proposte») sono confermate da Nelson il 2026-12-22.
>
> **Stato (2026-12-20): PR 1 scritta (strumenti e regole, nessun dato).** Davide ha risposto nella [#292](https://github.com/infonodesETS/manintheloop/issues/292) (testo nella sezione 1): definizione di defence tech e categoria per gli enti pubblici sono decise. Nelson ha chiuso D1 e D6. Lo script importa insieme i giudizi del foglio e gli enti pubblici (PR 2). Restano aperte D4, D5, D7 e i quattro punti in fondo alla sezione 2: ogni PR aspetta quelli che la riguardano.
> Scritto da Rossi, rivisto da Tassotti (agenti). Tutti i numeri sono del 2026-12-20, su `main` a `c5c4d0a`: prima di lavorare si rimisurano (sezione 4).

## 1. Cosa sblocca ogni risposta alla #292

Risposta di Davide ([commento del 2026-12-20](https://github.com/infonodesETS/manintheloop/issues/292#issuecomment-7886949208), account `infonodesETS`; Nelson conferma che è sua). Le sue parole, senza le citazioni della issue:

> Utilizziamo questa definizione di Defence Tech, segnalando sul sito che è una nostra definizione operativa che abbiamo deciso di darci: […]
>
> Per gli investitori, dove non c'è una categoria esplicita, manteniamo la voce generica "investor".
>
> Per organizzazioni pubbliche (ministeri, autorità, università pubbliche, etc) utilizziamo "ente pubblico"

Al posto di […] è ricopiata la definizione di Jon della #291. Davide non usa le lettere della issue. Come la leggiamo:
- **Definizione:** quella di Jon, cioè (a). Non dice se Numeri chiave aspetta le aziende non ancora valutate.
- **(e):** sì, con il nome «ente pubblico». `public_body` è il nome scelto da noi per il database.
- **(d):** non risponde in modo esplicito. Pubblicare subito la divisione è una nostra lettura, ricavata dalla voce generica «investor»: va confermata prima della PR 5.

La tabella resta come memoria delle alternative.

| Risposta | Cosa si fa | Cosa cade o cambia |
|---|---|---|
| **(a)** definizione di Jon | tutte le PR; la PR 8 porta Numeri chiave ai soli `yes`, dopo il lotto di 55 righe (PR 7) | `defence_criteria.json` non serve più: si toglie nella PR 8 |
| **(b)** quella di oggi, più larga | PR 1, 2, 4, 5. Numeri chiave resta com'è | PR 7 e 8 cadono. PR 3 e 6 si fermano: Nelson decide se registrare lo stesso i giudizi, con un altro nome di campo, e come riscrivere la #291, che chiede di filtrare gli YES |
| **(c)** tutte e due, con nomi diversi | tutte le PR; nella PR 8 il selettore di Numeri chiave ha tre viste: larga, di Jon, tutte | i due nomi vanno fissati prima della PR 3. La #292 propone «difesa» e «defence tech» |
| **(d)** divisione subito | PR 5 con la voce «non classificati» | |
| **(d)** si aspetta | PR 5 ferma; la PR 4 (scheda di ricerca) può partire | serve una soglia: quante righe classificate bastano |
| **(e)** sì | valore in più nella PR 1 (nome da decidere, per esempio `public_body`) e righe da riclassificare | nella rete va deciso il rapporto con «Gov Agencies», che è già una voce a parte (17 schede) |
| **(e)** no | restano quattro categorie | gli enti pubblici senza categoria stanno tra i «non classificati» |

## 1 bis. Seconda risposta di Davide (2026-12-21)

[Commento del 2026-12-21](https://github.com/infonodesETS/manintheloop/issues/292), account `infonodesETS`, in risposta al commento di Nelson dello stesso giorno. Arrivato alle 14:35, prima della chiusura della sessione del 2026-12-21, ma non registrato quel giorno. Le sue parole, senza le citazioni:

> Sì, perché per rendere fattibile la classificazione a mano, se ricordi, ci siamo dati il criterio di classificare solo le entità con almeno due investimenti / finanziamenti registrati, quindi le realtà escluse sono quelle che ne hanno solo uno.
> Procediamo pure con "classifichiamo noi i 497, a lotti per Paese, con le stesse regole usate per gli enti pubblici" ma senza "infonodes editorial review" che è inutile... tutte le categorizzazioni sono di info.nodes, non c'è nulla in questo esercizio che sia preso da fonti esterne […]
> La voce "investors" deve scomparire, o meglio, diventare la categoria "madre" da cui discendono le altre […]
> L'ideale è valutare le società mancanti, ma la categorizzazione deve essere stringente rispetto alla definizione che ha utilizzato Jon

Le sei categorie, con le sue definizioni (testo esatto in inglese, esempi suoi):

| Categoria | Definizione | Esempi |
|---|---|---|
| investment fund | A private firm that pools and manages capital from investors and invests it in mostly established companies, listed or not (asset managers, private equity, hedge funds, holding vehicles). | BlackRock, The Vanguard |
| venture capital | A firm or fund that invests in startups and early or growth-stage companies in exchange for equity, accepting high risk for high returns. | Founders Fund, Sequoia, General Catalyst |
| bank | A licensed financial institution that takes deposits, lends or provides investment banking services, and may also hold stakes in companies. | BNP Paribas, Goldman Sachs, Deutsche Bank |
| company | A business whose core activity is producing goods or services, which invests in other companies on the side, often for strategic reasons. | NVIDIA, Tencent, Palantir |
| public fund | An investment vehicle owned or capitalised by a state or public body that invests public money, usually in exchange for equity or returns (sovereign wealth funds, state investment funds). | Abu Dhabi Investment Authority, European Investment Bank |
| government agency | A public body that finances companies or projects through grants, contracts or programmes as part of its policy mandate, not mainly to earn a return. | US Department of Defense, US Department of Energy, EISMEA |

**Come la leggiamo:**
- **Investitori:** strada (2) del commento del 2026-12-21, classificazione nostra a lotti per Paese. «investor» resta come categoria madre (il sito la mostra già così dalla PR 4: «investor | venture capital»); alla fine dei lotti nessun investitore resta con la sola voce generica.
- **Enti pubblici:** «ente pubblico» (`public_body`) si divide in `public_fund` e `government_agency`. Misura del 2026-12-22: i 54 enti pubblici attivi sono quasi tutti agenzie, ministeri e programmi (DARPA, NASA, EISMEA, ministeri della difesa); nessuno dei due esempi di «public fund» di Davide (ADIA, BEI) è tra loro.
- **Firma:** Davide non vuole «Infonodes editorial review». Le voci di `history` e `validation` sono append-only: le 172 scritte il 2026-12-20 restano come sono.
- **Defence tech:** lotto delle 55 aziende (PR 7) valutato da noi, con la definizione di Jon letta in modo stretto. Non dice nulla sulle 196 partecipate né segnalate né scelte, né sui tempi di Numeri chiave.
- **Il «Sì» iniziale** spiega perché tanti investitori sono senza categoria (Jon classificava solo chi ha almeno due finanziamenti). Non dice se la divisione nella rete si pubblica subito o alla fine dei lotti.

**Misura del 2026-12-22** (`node work/classificazioni/misura_rete.js --da-db`, `main` a `482a913`): nella rete 652 investitori, 497 senza categoria (Italia 26 e 20, Francia 75 e 51, Germania 66 e 43, Regno Unito 66 e 41, Stati Uniti 274 e 176). La voce «Gov Agencies» della rete conta le schede di `type` `government_agency` (17 nella vista di tutti i Paesi): il tipo viene da Crunchbase e da EDF e contiene errori (`IV-0639` Panasonic, `IV-0658` Toyota Motor, `IV-0619` China Merchants Bank, `IV-0632` KfW).

**Proposte, confermate da Nelson il 2026-12-22** (risposta a Davide nella #292 lo stesso giorno; lavori avviati: PR 1 bis, agente Baresi; riclassificazione dei 54 enti, agenti Costacurta e Albertini):
- **P1, firma:** dal prossimo import `--author "info.nodes"`; le 172 voci del 2026-12-20 non si toccano.
- **P2, vocabolario:** `public_body` sostituito da `public_fund` e `government_agency` in `validate.py`, `import_classifications.py`, `i18n.js` e `SCHEMA.md` (PR 1 bis, codice); i 54 enti riclassificati con un import (PR 2 bis), con un esito scritto per i casi incerti (per esempio `IV-0104` Cardiff Capital Region, `IV-0134` CDFI Fund, `IV-0159` Office of Strategic Capital, `IV-0468` Riksgälden).
- **P3, rete:** la voce «Investor / Fund» diventa «Investor» con le sei categorie sotto, più «non ancora classificati» finché i lotti non sono finiti. «Gov Agencies» resta per le schede che non sono investitori (ministeri ed enti dei progetti EDF); gli investitori di `type` `government_agency` passano sotto «Investor» con la loro categoria.
- **P4, lotti:** classificazione dei 497 a lotti per Paese, cominciando dall'Italia (20), poi Francia, Germania, Regno Unito, Stati Uniti e il resto; un agente propone, un secondo rifà, la regola di autonomia del 2026-12-04 decide cosa si applica.
- **P5, tempi (chiusa da Davide il 2026-12-22, [#292](https://github.com/infonodesETS/manintheloop/issues/292#issuecomment-7944773307): «A questo punto direi che è meglio pubblicare tutto insieme»):** la divisione nella rete (PR 5) si pubblica una volta sola, dopo tutti i lotti dei 497. La voce provvisoria «non ancora classificati» di P3 non serve più. Proposta di prima: pubblicare dopo il primo lotto.
- **Connect Maryland (2026-12-22, Nelson):** `IV-0136` si unisce in `IV-0371` (Maryland DHCD), dopo aver riaperto la fonte.
- **P6, defence tech:** prima la PR 3 (giudizi di Jon), poi il lotto delle 55 (PR 7) valutato da noi, poi Numeri chiave (PR 8). Le 196 restano «non valutate» salvo una richiesta di Davide.

## 2. Decisioni

| | Domanda | Chi | Parere | Serve per |
|---|---|---|---|---|
| **D1** | Dove vivono i campi | Nelson | **Chiusa il 2026-12-20 (Nelson):** `sources.infonodes` (sezione 5) | PR 1 |
| **D2** | Quale definizione usa il sito: #292 (a), (b), (c) | Davide, Nelson | **Definizione chiusa il 2026-12-20 (Davide, #292):** quella di Jon, dichiarata sul sito come nostra definizione operativa. I tempi no: punto aperto 1. Parere di prima, di Rossi e Tassotti: (a), solo dopo il lotto. Sono due perimetri legittimi: chi lavora per la difesa (149) e chi fa difesa con AI propria (43). (c) non è stata confrontata dagli agenti | PR 3, 6, 7, 8 |
| **D3** | Divisione subito o dopo: #292 (d); categoria per gli enti pubblici: #292 (e) | Davide, Nelson | **(e) chiusa il 2026-12-20 (Davide, #292):** sì, «ente pubblico», nel database `public_body`; chi non ha una categoria esplicita resta nella voce generica «investor». **(d) da confermare:** Davide non l'ha detto in modo esplicito, punto aperto 4. Parere di prima: subito con «non classificati»; sì alla categoria (Tassotti), perché la colonna «IF PUBLIC, WHICH KIND?» mostra che era prevista | PR 1, 5 |
| **D4** | Le 43 aziende guardate senza sì né no si scrivono `unclear`? | Nelson | **Chiusa il 2026-12-22 (Nelson): sì, `unclear`** (non `null`, che vuol dire giudizio tolto). Parere di prima: sì: la #291 le definisce già («unclear or it is a company linked to another»); va confermato solo il modo di scriverle | PR 3 |
| **D5** | In quali pagine va il filtro | Nelson | ricerca e rete subito, mappa dopo. Da mobile la home porterà alla ricerca | PR 6 |
| **D6** | Il nome di Jon può comparire nei dati pubblici? | Jon, Nelson | **Chiusa il 2026-12-20 (Nelson):** no. La firma (`--author`) è «Infonodes editorial review»; il nome non compare in nessun testo del database, nome di file o argomento | PR 1, 2, 3 |
| **D7** | I NO da rileggere si pubblicano subito o dopo la rilettura? | Nelson | **Chiusa il 2026-12-22 (Nelson): subito**, con gli altri giudizi. Parere di prima: dopo, sono tre schede | PR 3 |

**Cosa ne ricaviamo per le PR (2026-12-20):**
- **PR 4 e 5:** un investitore senza categoria si mostra come «investor», non come «non classificato». Nel database il campo è assente e non si scrive nessun valore. La PR 5 aspetta il punto aperto 4.
- **PR 4 e 5:** c'è una categoria in più, «ente pubblico» (`public_body`): ministeri, autorità, università pubbliche e simili. Nella rete resta da fissare il rapporto con «Gov Agencies», che è già una voce a parte.
- **PR 6 e 8:** accanto a «defence tech» il sito dice che è la nostra definizione operativa. Le viste con due nomi della risposta (c) cadono.
- **PR 8:** `defence_criteria.json` non serve più e si toglie, come previsto per (a).

**Punti aperti dopo la risposta:**
1. **Numeri chiave aspetta il lotto delle aziende mai valutate (PR 7)?** La risposta non lo dice. Finché Nelson non decide, la PR 8 resta dopo la PR 7, come nel piano.
2. **Chiuso il 2026-12-20:** `public_body` si assegna agli investitori senza categoria che rientrano nella regola di Davide (ministeri, autorità, agenzie, università pubbliche). I giudizi di Jon restano come li ha scritti, anche su banche e fondi pubblici; chi non rientra in modo chiaro resta «investor». Gli enti non stanno nel foglio: sono in `enti-pubblici.csv`, importato insieme al foglio (PR 2).
3. **Chiuso il 2026-12-20: lo strumento che svuota i due campi c'è**, `scripts/clear_classifications.py` (`UPDATE_PROTOCOL.md`, *Manual classifications*). Per annullare un import il giudizio va tolto anche dal foglio, altrimenti l'import successivo lo riscrive.
4. **Chiuso il 2026-12-22 (Davide, #292):** la divisione degli investitori si pubblica tutta insieme, dopo i lotti (sezione 1 bis, P5).

**2026-12-21 (Nelson):** il foglio non verrà più ampliato: non arriveranno altri giudizi su investitori e aziende. Le parti di questo piano che aspettano altri giudizi (righe da rileggere, lotto delle 55 aziende, 196 non valutate) restano ferme finché non si decide se classificare noi. Domande a Davide nella #292 (commento del 2026-12-21): strada per i 497 investitori senza categoria (divisione subito, classificazione nostra, o tutte e due a lotti), rapporto fra «ente pubblico» e «Gov Agencies», Numeri chiave con 43 aziende o dopo una nostra valutazione delle 55.

**Dove sarebbe entrato il nome di Jon (D6, chiusa: non entra).** In `author` e `description` di `history[]` e `validation[]` di 511 schede. La scheda di ricerca mostra entrambi i testi in «Change History» e «Validation», e le voci sono append-only: il testo si fissa prima della PR 2. Inoltre nei CSV sotto `rawdata/` (note e link suoi). Gli strumenti di `work/classificazioni/` non lo scrivono: l'autore è un argomento obbligatorio.

**Da chiedere a Jon:**
1. Ha usato la definizione scritta nella #291? Il commento è successivo all'ultima modifica del foglio delle aziende (2026-12-16). La risposta entra nella descrizione di ogni voce (PR 3).
2. Le celle con «.» vogliono dire «non chiaro» o «controllata»?
3. Le righe da rileggere (sezione 3), il lotto di 55 righe e una data.

## 3. Situazione al 2026-12-20

**Rimisura su `main` a `d1435c7` (2026-12-20, per la PR 1), stessi fogli.** Gli investitori attivi con giudizio sono **123** (117 `IV-`, 6 `IN-`), non 124: `IV-0748` Temasek è stata unita a `IV-0549` Temasek Holdings (commit `866d272`) e le due righe avevano lo stesso giudizio. Le righe con giudizio su schede ritirate sono 8, non 7. Le aziende sono invariate (388). Nella rete cambiano Francia (88, 69 senza categoria), Stati Uniti (285, 212 senza categoria) e tutti i Paesi (697, 582 senza categoria). In Italia gli investitori sono invariati (27); le società sono 16, non 14. Numeri chiave è invariato: 355 partecipate, 149 con la regola di oggi, 43 `yes`, lotto di 55 righe. Le tabelle qui sotto restano quelle misurate a `c5c4d0a`; i valori attesi delle sezioni 4 e 7 sono aggiornati.

**Rimisura su `main` a `7ea4937` (2026-12-20, per la PR 2), foglio investitori riscaricato: invariato.** I giudizi del foglio restano 123; due righe sono escluse dall'import per decisione di Nelson, `IV-0604` e `IV-0700` (entrambe «Investment Fund»), quindi dal foglio entrano **121** schede (115 `IV-`, 6 `IN-`): 46 venture capital, 33 investment fund, 29 bank, 13 company. A queste si aggiungono gli enti pubblici di `enti-pubblici.csv`. Rete, prima degli enti pubblici e con le due escluse ancora contate: Italia 26 (20 senza categoria), Francia 76 (57), Stati Uniti 275 (202), tutti i Paesi 653 (539). I totali sono scesi perché nel frattempo sono stati tolti legami d'investimento sbagliati; le società in Italia sono 15.

**Import della PR 2 (2026-12-20).** Nel foglio sono stati corretti tre link: `IV-0177` (tolto « ??»), `IV-0322` (Wikipedia inglese al posto della catalana) e `IV-0500` (mancava); md5 `1fe77a3e6d83746dbb47e630a5a74234`, nessun'altra riga cambiata. Le righe escluse sono sei: oltre a `IV-0604` e `IV-0700`, anche `IV-0136` Connect Maryland e `IV-0185` Enova, perché il link del foglio parla di un altro soggetto, e `IV-0481` SACE e `IV-0097` Canaccord Genuity, perché la pagina collegata smentisce «Investment Fund». Schede scritte: **172**, cioè 117 dal foglio (46 venture capital, 31 investment fund, 29 bank, 11 company) e 55 enti pubblici; 165 `IV-` e 7 `IN-`. In `investitori.csv` la colonna `notes` è vuota: conteneva due appunti di lavoro. Rete dal database, investitori e senza categoria: Italia 26 (20), Francia 76 (51), Stati Uniti 275 (176), tutti i Paesi 653 (497). Enti pubblici nella rete: Italia 1, Francia 6, Stati Uniti 28, tutti i Paesi 48.

**Unione dopo l'import (2026-12-20):** `IV-0291` è unita in `IV-0158`, rinominata «Department for Science, Innovation and Technology» (stesso ministero, nome spezzato sulla virgola dall'import Crunchbase). Al prossimo import, nella cartella nuova, la riga `IV-0291` di `enti-pubblici.csv` va tolta: altrimenti lo script si ferma («scheda ritirata, va indicata la canonica IV-0158»). Il file del 2026-12-20 resta com'è, perché documenta l'import fatto. Enti pubblici attivi: 54.

**Enti lasciati «investor»** (non rientrano in modo chiaro nella regola della #292, decisione di Nelson): `IV-0745` SPRIN-D, `IV-0294` Innovation Norway, `IV-0033` Argonne National Laboratory.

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
   I CSV contengono i giudizi: `aziende.csv` non va nel commit prima di D7, `investitori.csv` entra con la PR 2. Fino ad allora stanno fuori dal repo e si indicano con la variabile `CLASSIFICAZIONI=<cartella>`.
   Nella stessa cartella vanno, per gli investitori, `enti-pubblici.csv` (`id,name,type,source,reason`) e `esclusi.csv` (`id,name,reason`): regole in `UPDATE_PROTOCOL.md`, *Public bodies and excluded rows*. Servono anche a ogni import successivo.
4. **Rimisurare** e confrontare con la sezione 3:
   ```
   python3 work/classificazioni/misura_fogli.py
   node work/classificazioni/misura_defence.js --lotto /percorso/fuori/dal/repo/lotto.csv
   node work/classificazioni/misura_rete.js
   ```
   I due script `.js` eseguono il codice vero delle pagine: se `key-figures.html` o `networks.html` sono cambiate e danno errore, si aggiornano i segnaposto.
5. **Provare** l'import su una copia: `bash work/classificazioni/prova_import.sh <cartella fuori dal repo>`.
   Usa i due file se ci sono. Atteso: 121 schede dal foglio più le righe di `enti-pubblici.csv` (senza i due file: 123), 388 aziende, secondo giro con file identico, `VALIDATION PASSED`, `CONTROLLO B3 SUPERATO`, indice MARLA identico.
6. Se i numeri sono diversi, si aggiornano la sezione 3 e i valori attesi della sezione 7 nella stessa PR, con la nuova data.

## 5. Schema (D1, chiusa il 2026-12-20)

| Alternativa | A favore | Contro |
|---|---|---|
| **Due campi in `sources.infonodes`** (parere) | è il blocco delle verifiche della redazione; `check_b3_branch.py` li accetta già (provato su copia); `merge_entities.py` unisce campo per campo | la provenienza si legge nella storia della scheda |
| Blocco nuovo con valore, autore, data e fonte | provenienza accanto al valore | nuovo blocco in `validate.py` e `check_b3_branch.py`; nelle unioni si tratta come un pezzo unico |
| Liste `include` / `exclude` di `defence_criteria.json` | già previste da `ROADMAP.md` | nessun posto per «non chiaro», fonte e storia; non copre gli investitori |
| Riscrivere `type` | nessun campo nuovo | perde la differenza tra Venture Capital e Investment Fund; cambia colori e «Top 5 investitori pubblici» |

- `investor_category`: `venture_capital`, `investment_fund`, `bank`, `company`, `public_body` (#292 (e)). Solo su schede con ruolo `investor`. `type` non cambia.
- `defence_tech`: `yes`, `no`, `unclear`. Solo su schede `IN-` di tipo `company`.
- **Campo assente = mai valutata**; per un investitore è la voce generica «investor». `null` = giudizio tolto. `unclear` è il NULL della #291: in JSON `null` non si distinguerebbe da «mai valutata».
- **Schede ritirate:** l'import scrive solo sulle schede attive. Se però due schede già classificate vengono unite dopo, `merge_entities.py` lascia il perdente com'era: la ritirata tiene il campo, e `validate.py` lo accetta con le stesse regole delle attive.
- **Provenienza:** `source_ref` è la riga del CSV (`classificazioni/<data>/aziende.csv#IN-0461`); `evidence_url` è il link del foglio, solo se è un URL valido; la descrizione, in inglese, cita il testo originale della cella e, per `defence_tech`, il criterio confermato da Jon.

## 6. Sequenza delle PR

Ogni PR parte da `main` aggiornato, su un branch suo. Le PR di sito partono dopo la fusione dei branch `sito/mobile` e `sito/scheda-285`, se sono ancora aperti.

### PR 1: strumenti e regole (nessun dato)
- **Dipende da:** definizione ed (e) nella #292, D1: arrivate il 2026-12-20.
- **File:**
  - `scripts/import_classifications.py`: spostare la bozza da `work/classificazioni/` e rivederla;
  - `scripts/validate.py`: i due campi in `SOURCE_BLOCKS["infonodes"]` e un controllo su valori ammessi, ruolo, prefisso e tipo della scheda;
  - `scripts/merge_entities.py`: nel blocco che unisce `infonodes`, riga «DA DECIDERE a mano» quando uno dei due campi è diverso. Oggi tiene il valore del vincitore con una riga generica;
  - prove: `scripts/checks/test_import_classifications.py` (nuova), casi in `test_validate_struttura.py` e `test_merge_entities.py`, passo in `.github/workflows/check-pr.yml`;
  - `reference/SCHEMA.md`, `UPDATE_PROTOCOL.md` (`infonodes_field_set` vale anche per un giudizio della redazione), `SCRIPTS.md`.
- **Come è fatta (2026-12-20):** con una riga ferma `--apply` non scrive niente, nemmeno le righe buone. Il rapporto contiene i testi pubblici di ogni scheda. Se due righe danno lo stesso giudizio alla stessa scheda, la prova e `source_ref` vengono dalla prima riga con un link valido; l'altra riga, con il suo link, sta nella descrizione. Se il vincitore di un'unione non può avere un campo del perdente, il campo non si copia e il dry-run lo dice.
- **Casi della prova nuova:** ogni valore; ritirata senza conflitto e con conflitto; valore ignoto; cella svuotata dopo un import; valore cambiato senza e con `--update`; md5 del rapporto sbagliato; secondo giro vuoto; nessuna scrittura senza `--apply`.
- **Rollback:** revert, solo finché i campi non sono nel database. Senza i due campi `validate.py` dà 511 errori sul database importato.

### PR 2: dati, categoria degli investitori
- **Dipende da:** PR 1, D6 e punto aperto 2 (chiusi), elenco definitivo degli enti pubblici.
- **Un solo import** per i giudizi del foglio e per gli enti pubblici: due import separati si fermerebbero a vicenda, perché ogni giudizio del database deve stare nei file che si passano allo script.
- **Da fare prima dell'import:**
  - correggere nel foglio i link che non sono URL (fatto il 2026-12-20 per `IV-0177`) e controllare che ogni link parli dell'investitore della scheda. Dopo non basta: se cambia solo il link, la scheda risulta «uguale» e non si scrive niente.
- **Passi:** sezione 4; commit di `investitori.csv`, `enti-pubblici.csv` ed `esclusi.csv` in `rawdata/classificazioni/<data>/`; poi
  ```
  python3 scripts/import_classifications.py --campo investor_category --csv rawdata/classificazioni/<data>/investitori.csv \
      --integrazioni rawdata/classificazioni/<data>/enti-pubblici.csv --esclusi rawdata/classificazioni/<data>/esclusi.csv \
      --author "Infonodes editorial review" --rapporto <file fuori dal repo>
  ```
  Un revisore legge il rapporto e comunica il suo md5. Lo stesso comando con `--apply --rapporto-md5 <md5>` scrive solo se il rapporto non è cambiato.
  Infine `python3 scripts/validate.py` e, dopo `git fetch`, `python3 -I scripts/check_b3_branch.py`.
- **Effetto pubblico immediato:** valore, autore e descrizione compaiono nella cronologia di 121 schede più gli enti pubblici. Per questi la descrizione dice che il giudizio è della redazione secondo la regola della #292, non preso dal foglio, e riporta il motivo.
- **Rollback:** revert solo subito dopo il merge e senza altre PR di dati in mezzo. Dopo, si svuota il campo con una voce di `history[]` (`infonodes_field_removed`): le voci non si cancellano. Serve lo strumento del punto aperto 3.

### PR 3: dati, defence tech
- **Dipende da:** PR 1, D4, D6, D7, criterio confermato da Jon, strumento del punto aperto 3 (definizione di D2 chiusa).
- **Passi:** come la PR 2, con `--campo defence_tech`, `aziende.csv` e `--criterio "<frase in inglese>"`.
  Se D7 rimanda i NO da rileggere, non si tocca il CSV: si elencano in un file per `--esclusi`.
- **Attenzione:** 227 pagine pubbliche mostreranno `no` nella cronologia. Finché non c'è la PR 8, Numeri chiave conta 62 di queste aziende nel perimetro «defence tech».
- Riscrivere la riga 37 di `ROADMAP.md` (dice 165 su 378; oggi 149 su 355).
- **Rollback:** come la PR 2.

### PR 4: sito, categoria nella scheda di ricerca (#290, prima parte)
- **Dipende da:** PR 2.
- **File:** `docs/web/app.js` (`renderInvestorProfile`, `renderProfile`, `buildProfileColHtml`, suggerimenti di `renderAc`, testo cercato `_key`), `docs/web/i18n.js` (it, en, fr, es).
- **Risultato:** su `IV-0228` General Catalyst si legge `investor`, `venture capital`. Sulle schede `IN-` con una categoria (7 dopo la PR 2, compresa `IN-0812`, di tipo `government_agency`) il badge dice «investor: …», per non confonderlo con il tipo.
- **Rollback:** revert; i dati restano.
- **Fatta il 2026-12-20 (branch `sito/categoria-investitori`, da fondere).** Cosa si vede:
  - un badge con la categoria accanto al tipo, nell'intestazione della scheda (`renderInvestorProfile`, `renderProfile`), nel confronto tra schede (`buildProfileColHtml`) e nei suggerimenti della ricerca e della casella «Compare with» (`renderAc`, `renderAcB`, `renderSuggestions`); il tipo (`type`) resta com'è;
  - testi in `web/i18n.js` (`org.inv_cat.*`, `org.inv_cat_prefix`): it «venture capital», «fondo d'investimento», «banca», «azienda», «ente pubblico»; en «venture capital», «investment fund», «bank», «company», «public body»; fr «capital-risque», «fonds d'investissement», «banque», «entreprise», «organisme public»; es «capital riesgo», «fondo de inversión», «banco», «empresa», «organismo público». Prefisso delle `IN-`: «investitore: », «investor: », «investisseur : », «inversor: ». Al cambio di lingua il badge si aggiorna (`tx`);
  - campo assente, `null` o valore non ammesso: nessun badge, resta solo il tipo («investor»).
  - **sulle `IV-` con una categoria il primo badge dice «investor», non il tipo** (`investorType` in `app.js`; decisione di Nelson, 2026-12-20). Il tipo importato da Crunchbase contraddiceva la categoria su 15 schede, per esempio «public fund | banca» su Bank of America `IV-0057`; ora si legge «investor | banca». Il campo `type` nel database non cambia. Sulle `IN-` resta il tipo («company | investitore: …»).
  - **Non fatto: la ricerca per categoria** (cercare «venture capital» o «ente pubblico»). Aggiungere le categorie al testo cercato `_key` ha un effetto collaterale misurato: i suggerimenti mostrano al massimo 6 investitori in ordine alfabetico, e su 18.755 ricerche provate (pezzi dei nomi degli `IV-`; stima con una copia in Python della logica di `renderAc`, ordine alfabetico approssimato) 75 non mostrerebbero più l'investitore cercato (34 schede; per esempio «capital» non mostrerebbe più Affirma Capital e Air Street Capital); limitandola alle sole etichette intere, 7 (per esempio «bank» non mostrerebbe più China Merchants Bank). Se serve, si decide a parte come: per esempio mostrare tutti i risultati quando il testo cercato è il nome intero di una categoria, come già avviene per un Paese.
  - Prova: `scripts/checks/test_site_search.py`, classe `InvestorCategory` (testi nelle 4 lingue, badge in tutti i punti, tipo mostrato con e senza categoria).
  - Revisione di Fuser: 12 schede, 1280 e 390 px, tema chiaro e scuro, 4 lingue, confronto, suggerimenti e stampa; altre pagine uguali a `main`. In tema chiaro i badge hanno poco contrasto, tutti, non solo questo (`ROADMAP.md`).

### PR 5: sito, categorie nella rete (#290, seconda parte)
- **Dipende da:** PR 2 e tutti i lotti dei 497 investitori senza categoria (Davide, 2026-12-22: sezione 1 bis, P5).
- **File:** `docs/networks.html` (`buildElements`, `updateStats`, `updateFocusStats`, legenda, pannello di dettaglio), `docs/web/i18n.js`.
- **Risultato:** «Investor / Fund» resta come totale, con le categorie sotto, «ente pubblico» compresa, e per ultima la voce generica «investor» per chi non ne ha una. `updateFocusStats` oggi non conta il tipo `bank`, `buildElements` sì: si allinea qui.
- **Rollback:** revert. Con la PR 5 fusa e verificata si chiude la #290.

### PR 6: sito, defence tech nelle schede e filtro (#291)
- **Dipende da:** PR 3, D5.
- **File:** `docs/web/app.js`, `docs/search.html`, `docs/networks.html`, `docs/web/i18n.js`; `docs/index.html` in una PR successiva.
- **Risultato:**
  - scheda: badge solo con `yes`, e una riga con il valore scritto per esteso («sì», «no», «non chiaro o controllata di un'altra società», «non valutata»), la definizione e il link alla prova;
  - filtro sui soli `yes` nelle pagine di D5, con il parametro nell'URL e `pushState` (`reference/CONVENZIONI-SITO.md`);
  - nota in Numeri chiave: la pagina usa ancora un criterio diverso, finché non c'è la PR 8.
- **Rollback:** revert. La #291 si chiude quando il filtro è nelle pagine decise.

### PR 7: dati, lotto di 55 righe
- **Dipende da:** PR 3, giudizi di Jon nel foglio.
- **Passi:** come la PR 3, con una nuova cartella per data. Le righe che cambiano valore richiedono `--update`, che scrive due voci.
- **Rollback:** come la PR 2.

### PR 8: sito, Numeri chiave
- **Dipende da:** PR 3; se anche dalla PR 7 è il punto aperto 1. Conviene una issue propria: cambia classifiche pubblicate.
- **File:** `docs/key-figures.html` (`isDefenceTech`, selettore, testi), `docs/web/i18n.js` (`kf.scope_*`, `kf.caveat_scope` nelle 4 lingue). Il selettore passa da `replaceState` a `pushState`.
- **Con (a):** il perimetro sono i `yes`; si tolgono `docs/data/defence_criteria.json`, la sua riga in `scripts/checks/check_site_clean.py` e il suo uso in `scripts/export_labelling_sheets.py`. Il testo dice che è la nostra definizione operativa.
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
| 1 | Import su copia | `bash work/classificazioni/prova_import.sh <cartella>` | 121 schede dal foglio più gli enti pubblici, e 388; secondo giro identico; validate e B3 superati; indice identico | tutto come atteso e `git status` pulito |
| 1 | Conflitti yes/no nelle unioni | su una copia importata: `python3 -I scripts/merge_entities.py IN-0347 IN-0488 --why test --db <copia> --edf-orgs <copia>` | il dry-run stampa «DA DECIDERE» per `defence_tech` | la riga c'è e la prova in CI la copre |
| 1 | Casi d'errore | `python3 -B -I scripts/checks/test_import_classifications.py` | tutti i casi della sezione 6 | passa, e fallisce se si toglie un controllo dallo script |
| 2, 3, 7 | Secondo giro | stesso comando dell'import, senza `--apply` | «valori da scrivere: {}», nessuna riga FERMA | zero modifiche |
| 2, 3, 7 | Solo le modifiche previste | prima del merge: `python3 -I scripts/check_b3_branch.py` | superato; schede cambiate = schede scritte nel rapporto | nessuna scheda o relazione in più |
| 2 | Conteggi dal database | `node work/classificazioni/misura_rete.js --da-db` | 172 schede: 165 `IV-` e 7 `IN-`; totali della rete come in «Import della PR 2» (sezione 3) | uguali ai CSV: foglio senza le righe escluse, più `enti-pubblici.csv` (senza `--da-db` lo script conta solo il foglio, escluse comprese) |
| 3 | Conteggi dal database | `node work/classificazioni/misura_defence.js --da-db` | 118 yes, 227 no, 43 unclear | uguali a quelli dal CSV |
| 2, 3 | Schede ritirate | comando R, sotto | nessuna ritirata con i due campi, salvo i perdenti di unioni fatte dopo un import; valore presente sulle 8 schede attive elencate in sezione 3 | 0 ritirate, 8 su 8 |
| 2, 3, 7 | Campione contro il foglio vivo | comando C, sotto; poi confronto a vista con il foglio riaperto | 20 su 20: valore, testo originale nella descrizione, riga in `source_ref` | una sola differenza riapre la PR |
| 4 | Esempio della #290 | `search.html?lang=en&organization=IV-0228` | `investor`, `venture capital`, `IV-0228` | anche nel confronto tra schede e nei suggerimenti |
| 4 | Ritirata passata all'attiva; scheda senza categoria | `IN-0339`; `IV-0329` (vuota nel foglio del 2026-12-20: se riceve una categoria si cambia esempio) | badge «investor: investment fund»; solo «investor» | come atteso |
| 5 | Esempio della #290 | `networks.html?edf=0&inv=1&lang=en&country=Italy` | 15 società; 26 investitori = 1 venture capital + 3 investment fund + 1 bank + 0 company + 1 ente pubblico + 20 «investor» | la somma delle categorie, con la voce generica «investor», dà il totale in Italia, Francia, Stati Uniti e «tutti» |
| 5 | Conteggio sul nodo scelto | clic su una società finanziata da una scheda di tipo `bank` | l'investitore è contato | prima e dopo il clic stesso criterio |
| 6 | Quattro stati | `IN-1318` (yes), un NO, un `unclear` e `IN-1235` (non valutata, finché non c'è la PR 7) | badge solo sul primo; quattro testi diversi | nessuno legge «no» dove manca il giudizio |
| 6 | Filtro | pagine di D5: attivare, ricaricare, tasto Indietro, condividere l'URL; ripetere da mobile | restano solo `yes` (118 in tutto, 51 con progetti EDF); Indietro lo toglie | funziona in ogni pagina decisa |
| 7 | Lotto completo | `node work/classificazioni/misura_defence.js --da-db --lotto <file>` | righe 1 e 3 del lotto a zero; restano solo quelle lasciate `unclear` da Jon | ogni riga ha un esito |
| 8 | Perimetro | `key-figures.html?mode=investment&scope=defence&lang=it` contro `misura_defence.js --da-db`, regola R2 | 43, più i nuovi yes del lotto se la PR 7 viene prima, su 355 | pagina e script danno gli stessi numeri e le stesse cinque classifiche |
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
| Sito incoerente tra PR 3 e PR 8 | nota in Numeri chiave (PR 6) |
| Testo sbagliato in 511 cronologie | testo deciso prima (D6, criterio), letto nel dry-run da un revisore |
| Foglio cambiato durante il lavoro | CSV con data e md5; sezione 4 prima di ogni PR di dati |
| Altra PR di dati in corso | una alla volta; se `main` cambia si rilancia l'import |

## 9. Limiti di ciò che è stato verificato
- Provati su copia del database: import, secondo giro, riga cambiata con `--update`, conflitto con una ritirata, valore ignoto, cella svuotata, `validate.py`, `check_b3_branch.py`, indice MARLA, dry-run di un'unione con giudizi diversi.
- PR 4 provata nel browser su una copia di `docs/` (Chromium headless, 2026-12-20): `IV-0228`, `IV-0173`, `IN-0339`, `IV-0329`, `IN-0001`, confronto e suggerimenti; 1280 e 390 px, tema chiaro e scuro, it ed en con screenshot, fr ed es sul testo; nessun errore in console. Non provate ancora le PR 5-8.
- I link del foglio non sono stati aperti uno per uno. Tassotti ha riletto 14 casi sugli estratti delle pagine, non sulle pagine intere.
- Non sono stati cercati commenti alle celle dei fogli.
- Le controllate sono contate per nome, non da un registro.
