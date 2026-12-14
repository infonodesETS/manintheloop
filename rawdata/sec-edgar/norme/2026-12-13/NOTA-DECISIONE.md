# Dati delle persone nei grezzi SEC: nota per la decisione (bozza del 2026-12-14)

Bozza locale, non committata. Non è un parere legale. Serve a decidere cosa contiene la release che Andrea ripubblica per la Release 2. Andrea la prepara in un paio di giorni da quando c'è la decisione (#25, commento del 13 dicembre).

Fonti: [`CONFRONTO.md`](CONFRONTO.md) (file per file, con le norme SEC), issue #281 (risposte di Andrea del 13 dicembre), analisi dell'agente Massaro del 12 dicembre (`work/agenti-2026-12-12-c/massaro/DATI-PERSONALI.md`, non tracciata), `ROADMAP.md`, sezione «Dati personali».

## Cosa è già deciso

1. La release ripubblicata esce senza `transazioni-insider.csv` (Nelson, #25, 13 dicembre). La copia in `rawdata/sec-edgar/2026-11-21/` resta dov'è fino alla decisione.
2. Nelson accetta la proposta di Andrea nella #281 (14 dicembre):
   - `persone-verifica.csv` e `controlli-manuali.csv` servono solo al lavoro di estrazione;
   - `warnings.csv` serve anche a chi usa la release (il README dice di leggerlo prima di trarre conclusioni su un'azienda);
   - cosa tenere nella release dipende dalla valutazione legale della domanda (a): le regole SEC bastano quando a ripubblicare è un'associazione italiana soggetta al GDPR?
3. Il database e il sito non hanno età, indirizzi né transazioni (regole S4 e S7). L'import non usa nessuno di questi dati, né i tre file di controllo.

## Il problema di tempi

Il parere legale non ha una data: la domanda a Davide (se info.nodes ha un legale) è ancora senza risposta. La release di Andrea invece è pronta a partire. Se si aspetta il legale, si ferma la Release 2. Se non si aspetta, bisogna decidere cosa mettere in una copia nuova prima di avere il parere.

Togliere un dato da una release nuova e aggiungerlo dopo costa poco. Una volta pubblicato, invece, il dato resta nella storia del repo, nei tag e nei cloni. Per questo la scelta prudente in attesa del parere è non mettere nella copia nuova quello che l'import non usa.

## Dove stanno oggi i dati delle persone

| Dove | Cosa c'è | Si può togliere? |
|---|---|---|
| `main`, `rawdata/sec-edgar/2026-10-17/` | età, indirizzi, `persone-verifica.csv`, `controlli-manuali.csv`, `warnings.csv`, JSON | sì, con una PR; resta nella storia |
| `main`, `rawdata/sec-edgar/2026-11-21/` | come sopra, più `transazioni-insider.csv` e `righe-cambiate.csv` (righe intere, comprese quelle delle persone) | sì, con una PR; resta nella storia |
| storia del repo e tag `sec-2026-10-17`, `sec-2026-11-21`, `sec-2026-11-21-cik`, `sec-2026-11-21-import`, `sec-2026-11-21-transazioni` | tutto | solo riscrivendo la storia (vietato da D5) |
| Google Sheet linkato nel README della release 2026-10-17 | 16 schede, con età, indirizzi, `persone-verifica`, `controlli-manuali`, `warnings`; leggibile da chi ha il link | sì, cambiando la condivisione; chi è il titolare va chiesto ad Andrea |
| database e sito | 59 persone: nome, CIK, quote, ruoli | non serve: niente età, indirizzi, transazioni |
| indice MARLA (`mitl-index.json`) | relazioni senza quote e ruoli; con il branch `code/indice-marla-quote` arriverebbero quote e ruoli | non serve oggi |

## Opzioni per la release ripubblicata

**A. Come quella del 21 novembre, senza le transazioni.**
Andrea non cambia altro. Costo: si pubblica una terza copia di età, indirizzi e file di controllo prima del parere. Se il legale dirà di toglierli, le copie diventano tre invece di due.

**B. Solo quello che serve all'import, più `warnings.csv` (consigliata).**
Fuori dalla copia nuova:
- l'età in `dirigenti.csv` e nei JSON;
- l'indirizzo delle persone fisiche in `detentori-oltre-5.csv` e nei JSON (quello delle società può restare);
- `persone-verifica.csv` e `controlli-manuali.csv`;
- le stesse colonne in `righe-cambiate.csv`.

Andrea tiene tutto in locale, come i documenti di origine, e il README dice cosa manca e perché. Costo: un po' di lavoro in più per Andrea sulla preparazione della release; chi usa la release perde età e indirizzi (che sono comunque nei documenti SEC). Si possono aggiungere dopo, se il parere lo permette. Non cambia le release già pubblicate e non tocca la regola «i rawdata non si modificano»: è una release nuova.

**C. B, più il Google Sheet ristretto subito alle persone del progetto.**
Il foglio è la copia più facile da trovare: un link che gira basta per leggerlo, senza sapere cos'è un repo. Costo: chi ha il link e non è invitato non lo apre più; se serve a qualcuno fuori dal progetto, va invitato. Si annulla in un clic.

**D. C, più le release vecchie tolte da `main`.**
Da decidere dopo il parere. Le copie restano nella storia e nei tag, quindi il guadagno è parziale. Cambia D11 e O6 del piano e richiede l'accordo di Andrea.

## Fuori dalla release, prima che la Release 2 vada nel sito

Con la Release 2 le persone nel database passano da 59 a circa 2.300 (stima di Massaro). L'analisi di Massaro indica due lavori che non dipendono dalla release:
1. un avviso sui dati personali nel sito e nei README, con un contatto per chiedere correzioni o cancellazione. Il testo è pronto (sezione 6 dell'analisi); mancano l'indirizzo della sede di info.nodes e il fornitore del modello di MARLA;
2. un bilanciamento scritto del legittimo interesse (art. 6(1)(f) GDPR), categoria per categoria, da far rileggere al legale.

## Consiglio

B e C adesso: la Release 2 riparte e, in attesa del parere, non si pubblicano copie nuove di dati che l'import non usa. D, l'avviso e il bilanciamento dopo il parere legale. Per la Release 2 nel sito l'avviso andrebbe messo prima.

## Da chiedere

- Ad Andrea: se B gli va bene e quanto lavoro aggiunge; chi è il titolare del Google Sheet e se si può restringere.
- A Davide (mercoledì 16): il legale; indirizzo della sede per l'avviso; fornitore del modello di MARLA.
