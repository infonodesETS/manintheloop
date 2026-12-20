# Confronto: dati di persone nei grezzi SEC e regole SEC (2026-12-13)

Per ogni file della release del 21 novembre (`rawdata/sec-edgar/2026-11-21/`) che contiene dati di persone fisiche: da quale norma vengono, se li riportiamo come sono stati depositati e se entrano nel database o nel sito. Le norme citate sono nella cartella di questo file (vedi [`README.md`](README.md)). Conteggi misurati il 2026-12-13 sui CSV.

Dove la colonna «Norma SEC» ha un riferimento, la persona era obbligata a dichiarare quel dato e la SEC lo pubblica e ne permette il riuso. Dove dice «nessuna», il dato l'abbiamo prodotto noi e le regole SEC non lo coprono.

| File | Dati di persone | Norma SEC | Come lo riportiamo | Nel database e nel sito |
|---|---|---|---|---|
| `consiglieri.csv` (1.601 righe) | nome, cariche, anno di ingresso, indipendenza | Item 401 e Item 407 di Regulation S-K, tramite lo Schedule 14A | estratto dal proxy con un modello; la carica a volte è ricostruita dalla prosa del documento (#135) | ruolo (`role`) per le persone già nel database |
| `dirigenti.csv` (994 righe) | nome, cariche, età (974 righe) | Item 401: «names and ages» | estratto con un modello | ruolo sì, età no (regola S7, punto 7) |
| `comitati.csv` (2.371 righe) | appartenenza ai comitati | Item 407 | estratto con un modello | ruolo nei comitati per le persone già nel database |
| `detentori-oltre-5.csv` (92 righe di persone) | nome, azioni, percentuali, indirizzo (71 righe; 19 senza «c/o») | Item 403(a): nome e indirizzo, «business, mailing or residence address» | estratto con un modello | quota (`ownership`) sì, indirizzo no (regola S4) |
| `quote-dirigenti-consiglieri.csv` | azioni e percentuali di dirigenti e consiglieri | Item 403(b) | estratto con un modello | no (le quote nel database vengono da `detentori-oltre-5.csv`) |
| `transazioni-insider.csv` (56.275 righe di persone su 77.940) | data, operazione, azioni, prezzo, azioni dopo, natura del possesso, piano 10b5-1 | Section 16(a), Rule 16a-3, Form 4 e 5; familiari: Rule 16a-1(a)(2)(ii)(A) | copiato dagli Insider Transactions Data Sets della SEC, «as-filed», senza modello | no; esce dalla release ripubblicata per la Release 2 (#25) |
| `persone.csv` (2.294 righe) | nome, altre grafie, aziende, CIK | i dati vengono dai documenti; il CIK è l'identificativo pubblico della SEC | **costruito da noi**: unisce la stessa persona tra aziende diverse | le 59 schede `PER-` |
| `persone-ruoli.csv` | nome, azienda, ruolo, dicitura | come consiglieri e dirigenti | costruito da noi dagli altri file | no |
| `persone-verifica.csv` (189 righe) | per ogni persona, il giudizio di un modello (Exa) se due nomi sono la stessa persona, con motivazione in testo libero | **nessuna** | prodotto da noi | no |
| `controlli-manuali.csv` (143 righe) | persone da controllare, con note | **nessuna** | prodotto da noi | no |
| `warnings.csv` | avvisi dell'estrazione, a volte su persone (136 righe parlano di candidati) | **nessuna** | prodotto dal modello | no |
| `json/*.json` (161 file) | tutto quanto sopra, per azienda, indirizzi compresi | come i CSV | estratto con un modello | no |

## Cosa ne esce

1. I dati che vengono dai documenti (nomi, cariche, età, quote, indirizzi, transazioni, azioni dei familiari) sono dichiarati per legge e la SEC li pubblica con riuso libero. Il database e il sito ne usano una parte: niente età, niente indirizzi, niente transazioni.
2. Tre file contengono giudizi e note prodotti da noi o da un modello su persone identificate: `persone-verifica.csv`, `controlli-manuali.csv`, `warnings.csv`. Le regole SEC non li coprono.
3. Quasi tutti i file passano da un'estrazione con un modello. Un errore su una persona (nella release del 21 novembre 10 candidati scritti come consiglieri e un consigliere mancante, su 1.601; commento di Andrea nella #138) non è più il dato depositato.
4. `persone.csv` unisce la stessa persona tra aziende diverse. La SEC pubblica documento per documento; l'unione è un lavoro nostro.
5. Le regole SEC valgono negli USA. Se bastano quando a ripubblicare è un'associazione italiana, soggetta al GDPR, è una domanda per un legale.
