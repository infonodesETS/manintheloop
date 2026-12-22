# Classificazioni del 2026-12-22: aziende (defence tech)

`aziende.csv` è il foglio «defence-tech-REVIEW-shortlist» (issue #291) scaricato il 2026-12-22 con il connettore Google Sheets e convertito con `work/classificazioni/converti_foglio.py` (392 righe, md5 della conversione `5a7ec67e0caf784690e92d05d40b8c7d`, uguale a quella del 2026-12-20: foglio invariato, ultima modifica 2026-12-16).

Due modifiche fatte a mano dopo la conversione (decisione di Nelson del 2026-12-22, segnalazione del revisore Simone):

- `IN-1241` TEKEVER: tolto dalla colonna `colonna_M` il link `https://www.udefenses.com/about-us`, che è il sito di Unmanned Defense Systems (`IN-1242`, riga successiva del foglio, senza link);
- `IN-1407` Satrec Initiative: tolto dalla colonna `colonna_M` il link `https://rdw.com/defense-tech/`, che è il sito di Redwire (`IN-1408`, riga successiva del foglio, senza link).

I due link erano finiti sulla riga sbagliata del foglio, che non possiamo modificare. Il giudizio delle quattro schede non cambia; le due schede ricevono il giudizio senza `evidence_url`. Al prossimo import il foglio va riconvertito e le due correzioni rifatte, salvo che il foglio sia stato corretto.

Decisioni applicate all'import (`reference/PIANO-CLASSIFICAZIONI.md`): le celle senza sì né no diventano `unclear` (D4) e i NO da rileggere si importano subito (D7). Autore: «info.nodes» (P1).

# Classificazioni del 2026-12-22: investitori (enti pubblici)

`investitori.csv` è la copia di `../2026-12-20/investitori.csv` (foglio della #290 riscaricato il 2026-12-22: la conversione ha lo stesso md5 del 2026-12-20, `1fe77a3e6d83746dbb47e630a5a74234`, quindi il foglio non è cambiato), con una modifica fatta a mano: nella riga `IV-0136` Connect Maryland sono svuotati il giudizio «Company» e il link `https://www.mdcourts.gov/connectlogin`, che parla di un altro ente. `IV-0136` è stata unita in `IV-0371` (Maryland Department of Housing and Community Development) il 2026-12-22 (PR #331): con il giudizio la riga passerebbe alla canonica, e da esclusa fermerebbe l'import. Per lo stesso motivo la riga `IV-0136` non è più in `esclusi.csv`.

`enti-pubblici.csv` è quello del 2026-12-20 senza la riga `IV-0291` (scheda ritirata, unita in `IV-0158`) e con il tipo «Government Agency» al posto di «Public Body» per 50 enti: quelli su cui due agenti indipendenti (Costacurta e Albertini, `work/agenti-2026-12-22/`) concordano con certezza alta o media, con le definizioni di Davide nella #292 (decisione di Nelson del 2026-12-22). Restano «Public Body» quattro enti incerti, da verificare sulle fonti: `IV-0104` Cardiff Capital Region, `IV-0241` Government of Norway, `IV-0299` Internal Revenue Service, `IV-0707` Government of British Columbia. Nessun ente è stato classificato «Public Fund».
