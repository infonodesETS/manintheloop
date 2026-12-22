# Classificazioni del 2026-12-22: aziende (defence tech)

`aziende.csv` è il foglio «defence-tech-REVIEW-shortlist» (issue #291) scaricato il 2026-12-22 con il connettore Google Sheets e convertito con `work/classificazioni/converti_foglio.py` (392 righe, md5 della conversione `5a7ec67e0caf784690e92d05d40b8c7d`, uguale a quella del 2026-12-20: foglio invariato, ultima modifica 2026-12-16).

Due modifiche fatte a mano dopo la conversione (decisione di Nelson del 2026-12-22, segnalazione del revisore Simone):

- `IN-1241` TEKEVER: tolto dalla colonna `colonna_M` il link `https://www.udefenses.com/about-us`, che è il sito di Unmanned Defense Systems (`IN-1242`, riga successiva del foglio, senza link);
- `IN-1407` Satrec Initiative: tolto dalla colonna `colonna_M` il link `https://rdw.com/defense-tech/`, che è il sito di Redwire (`IN-1408`, riga successiva del foglio, senza link).

I due link erano finiti sulla riga sbagliata del foglio, che non possiamo modificare. Il giudizio delle quattro schede non cambia; le due schede ricevono il giudizio senza `evidence_url`. Al prossimo import il foglio va riconvertito e le due correzioni rifatte, salvo che il foglio sia stato corretto.

Decisioni applicate all'import (`reference/PIANO-CLASSIFICAZIONI.md`): le celle senza sì né no diventano `unclear` (D4) e i NO da rileggere si importano subito (D7). Autore: «info.nodes» (P1).
