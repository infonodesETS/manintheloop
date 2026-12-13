TITOLO

Dati di persone nei grezzi SEC: cosa dicono le regole SEC e cosa pubblichiamo noi

TESTO

Ciao Andrea, ciao Davide,

prima della Release 2 vorrei chiarire con voi una questione: nei grezzi SEC del repo (rawdata/sec-edgar/) ci sono molti dati su persone fisiche, e voglio capire se li pubblichiamo nel modo giusto.

Di cosa parliamo

Le 161 aziende USA del perimetro depositano alla SEC documenti con dati su consiglieri, dirigenti, chi ha più del 5% delle azioni e chi compra e vende azioni da insider. Nella release del 21 novembre ci sono, tra l'altro:

(a) 2.294 persone con nome, aziende e CIK (persone.csv);
(b) l'età di 974 dirigenti (dirigenti.csv);
(c) 92 righe di persone tra chi ha più del 5%, 71 con un indirizzo, 19 senza «c/o» un'azienda (detentori-oltre-5.csv);
(d) 56.275 transazioni di persone dai Form 4 e 5 (transazioni-insider.csv), con data, prezzo e azioni possedute dopo. Circa 1.400 righe dicono che le azioni sono del coniuge, di un trust per i figli o di un trust di famiglia.

Il sito ne usa una parte piccola: 59 schede di persone, con nome, quote e ruoli, senza età, indirizzi e transazioni. I grezzi il sito non li serve, ma il repo è pubblico.

Cosa dicono le regole SEC

Le norme e le pagine SEC sono salvate in rawdata/sec-edgar/norme/2026-12-13/ (testi dell'eCFR aggiornati al 10 dicembre e copie delle pagine di sec.gov, con le impronte sha256):

(1) Section 16(a) dell'Exchange Act e Rule 16a-3: consiglieri, dirigenti e chi ha più del 10% devono dichiarare ogni operazione con i Form 3, 4 e 5. Il Form 4 scrive: «Information disclosed will be a matter of public record and available for inspection by members of the public». Chi non dichiara rischia azioni civili o penali.

(2) Regulation S-K, Item 401: il proxy riporta nomi ed età di consiglieri e dirigenti.

(3) Regulation S-K, Item 403: il proxy riporta nome e indirizzo di chi ha più del 5%. L'indirizzo «may be a business, mailing or residence address».

(4) Rule 16a-1(a)(2)(ii)(A): le azioni dei familiari conviventi contano come interesse indiretto dell'insider, che le dichiara nel suo Form 4.

(5) Riuso: «All Government-created content on sec.gov and EDGAR public filing content are free to access and reuse» (FAQ del webmaster SEC) e «Information presented on sec.gov is considered public information and may be copied or further distributed by users of the web site without the SEC's permission» (Privacy Policy, sezione Website Dissemination).

(6) Limiti: la SEC toglie dai documenti i Social Security number. Gli altri dati personali li toglie solo se chi ha depositato dimostra «a significant risk of financial or personal harm». Gli Insider Transactions Data Sets sono pubblicati «as-filed».

Per la SEC, quindi, questi dati sono pubblici per legge e si possono riusare.

Due casi

Caso 1: Charles Liang, Super Micro Computer (SMCI). Nella release ci sono la sua età, 68 anni (dirigenti.csv), le cariche di CEO, presidente e consigliere dal 1993, e il 13,4% delle azioni, dichiarato insieme alla moglie Sara Liu con l'indirizzo 980 Rock Avenue, San Jose, che è la sede dell'azienda (detentori-oltre-5.csv). In transazioni-insider.csv ha 58 righe: 48 sono «By Spouse», cioè azioni della moglie che lui dichiara come interesse indiretto. Sara Liu è a sua volta consigliera, cofondatrice e Senior Vice President, quindi è un insider anche lei. Nel database ci sono le schede PER-0058 e PER-0059, con quota e ruolo, senza età, indirizzo e transazioni.

Caso 2: Carl Eschenbach, CEO di Workday (WDAY) e consigliere di Palo Alto Networks. In transazioni-insider.csv ci sono 21 sue operazioni su azioni Workday (19 vendite, con data e prezzo) intestate a «Eschenbach Family Trust dtd 4/15/2014, Carl Eschenbach Jr and Ana Eschenbach TTEE». Ana Eschenbach non compare tra consiglieri e dirigenti della release: è nominata solo come co-trustee del trust, nel testo del Form 4 così come è stato depositato. È il caso di una persona senza ruolo nell'azienda che finisce per nome nei nostri file.

Di solito i figli non sono nominati: per Jayshree Ullal (Arista) le righe dicono «By Trust for Child 1» e «By Trust for Child 2».

Cosa resta aperto

(a) La SEC rende questi dati pubblici negli USA. Non so se basta quando a ripubblicarli è un'associazione italiana, soggetta al GDPR: è una domanda per un legale.

(b) Alcuni file della release non sono dati SEC ma nostri, e le regole SEC non li coprono: persone-verifica.csv (per 189 persone il giudizio di un modello su due nomi, con motivazione in testo libero), controlli-manuali.csv (note di controllo su persone) e warnings.csv (avvisi dell'estrazione, 136 parlano di candidati).

(c) Quasi tutti i file passano da un'estrazione con un modello. Un errore su una persona non è più il dato depositato: nella release del 21 novembre 10 candidati scritti come consiglieri e un consigliere mancante su 1.601 (commento di Andrea nella #138).

(d) persone.csv unisce la stessa persona tra aziende diverse. La SEC pubblica documento per documento; l'unione è un lavoro nostro.

Il confronto file per file è in rawdata/sec-edgar/norme/2026-12-13/CONFRONTO.md.

Per ora la release ripubblicata per la Release 2 esce senza transazioni-insider.csv (deciso nella #25).

Vi chiedo:

(1) se vedete altri dati di persone che mi sono sfuggiti, nei grezzi o nel sito;
(2) Andrea, se i file del punto (b) servono a chi usa la release o solo al lavoro di estrazione;
(3) Davide, se info.nodes ha un legale a cui fare la domanda del punto (a).

Grazie,
Nelson
