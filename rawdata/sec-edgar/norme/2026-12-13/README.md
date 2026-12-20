# Norme SEC sulla pubblicazione dei dati delle persone (copie del 2026-12-13)

Copie locali delle norme e delle pagine della SEC che obbligano consiglieri, dirigenti e azionisti a dichiarare i dati che troviamo nei grezzi di `rawdata/sec-edgar/`, e che ne permettono il riuso. Servono come prova di cosa dicevano le regole il giorno in cui le abbiamo lette. Il confronto con i nostri file è in [`CONFRONTO.md`](CONFRONTO.md).

## Come sono state scaricate

- `ecfr/`: testi ufficiali del Code of Federal Regulations, dall'API dell'eCFR (`https://www.ecfr.gov/api/versioner/v1/full/2026-12-10/title-17.xml?section=...`), versione aggiornata al 2026-12-10. La Section 16 dell'Exchange Act (15 U.S.C. 78p) è il testo ufficiale dello U.S. Code, edizione 2023, da govinfo.gov (`https://www.govinfo.gov/content/pkg/USCODE-2023-title15/html/USCODE-2023-title15-chap2B-sec78p.htm`).
- `sec-gov/`: copie testuali delle pagine e dei PDF di sec.gov, ottenute con Exa (`/contents`), perché sec.gov rifiuta le richieste automatiche senza un'email di contatto. In testa a ogni file c'è l'URL originale. `exa-contents-risposta.json` è la risposta completa di Exa.

## Documenti

| File | Fonte | Cosa stabilisce |
|---|---|---|
| `ecfr/15-USC-78p-govinfo-2023.htm` | Securities Exchange Act, Section 16 | (a) consiglieri, dirigenti e chi ha più del 10% devono dichiarare alla SEC le loro azioni e ogni cambiamento |
| `ecfr/17-CFR-240.16a-3.xml` | Rule 16a-3 | le dichiarazioni si fanno con i Form 3, 4 e 5 |
| `ecfr/17-CFR-240.16a-1.xml` | Rule 16a-1 | (a)(2)(ii)(A): le azioni dei familiari conviventi («immediate family sharing the same household») sono interesse indiretto dell'insider |
| `ecfr/17-CFR-240.16a-2.xml` | Rule 16a-2 | chi è soggetto alla Section 16 |
| `ecfr/17-CFR-229.401.xml` | Regulation S-K, Item 401 | il proxy riporta «names and ages» di consiglieri e dirigenti |
| `ecfr/17-CFR-229.403.xml` | Regulation S-K, Item 403 | il proxy riporta nome e indirizzo di chi ha più del 5%; l'indirizzo «may be a business, mailing or residence address» |
| `ecfr/17-CFR-240.14a-101.xml` | Schedule 14A (proxy) | rimanda agli Item 401, 403 e 407 |
| `sec-gov/form4-istruzioni.txt` | Form 4 (SEC 1474) | «Information disclosed will be a matter of public record and available for inspection by members of the public»; chi non dichiara rischia azioni civili o penali |
| `sec-gov/forms-3-4-5-guida.txt` | guida SEC ai Form 3, 4 e 5 | chi deve dichiarare e quando |
| `sec-gov/webmaster-faq-riuso.txt` | FAQ del webmaster | «All Government-created content on sec.gov and EDGAR public filing content are free to access and reuse» |
| `sec-gov/privacy-e-diffusione.txt` | Privacy Policy, sezione «Website Dissemination» | «Information presented on sec.gov is considered public information and may be copied or further distributed by users of the web site without the SEC's permission» |
| `sec-gov/rimozione-pii.txt` | Correct or Delete a Filing | la SEC toglie i Social Security number; altri dati personali solo se chi ha depositato dimostra «a significant risk of financial or personal harm» |
| `sec-gov/insider-transactions-data-sets.txt`, `insider-transactions-readme.txt` | Insider Transactions Data Sets | i dati dei Form 3, 4 e 5 pubblicati «as-filed», con un'avvertenza solo sull'esattezza |

## Impronte (sha256)

```
a5d2725ff39c5b400e52ac80579e2a7a9f0267b2b3309f8d4bdd23cf8eed5c0f  ecfr/15-USC-78p-govinfo-2023.htm
a024c93749d90b5d116e41a964cc1a0e4a8c121618ed9229ec2a45dfb2fd7a54  ecfr/17-CFR-229.401.xml
47d6363643aa07fdcd926c0ff9854cbfe407cc2a4d5ddff9e5fc3a8d27f3d86d  ecfr/17-CFR-229.403.xml
2e9234d2959441ad3e6f3b42631943f0cc5c04abf2a46fe4efffa4c926d63c87  ecfr/17-CFR-240.14a-101.xml
b4d65695c64bb661101c99be0e358944032d44f28c90af0d1fd3c9b6d0647d85  ecfr/17-CFR-240.16a-1.xml
44e6c075559468c54c9e6902d7c918a2a2b8ae61ae8fc26677a02f5ec81e8b48  ecfr/17-CFR-240.16a-2.xml
83e0890759054c2205e4ace73f62add9fa495d2234e01456b4312ecbcf660d82  ecfr/17-CFR-240.16a-3.xml
eb20f2d45b6a617114bccf80e26cbe4c097cc0c91542526534eced3052ca066b  sec-gov/exa-contents-risposta.json
9476ad8311a3de98b6f844bc86398d02437d450e0a6223bb4c02094c233766d9  sec-gov/form4-istruzioni.txt
7aad726cf8099737c3950d5d278ad6a00a3c031cae1a6e34357a0e861ad7a097  sec-gov/forms-3-4-5-guida.txt
a3fedbe9c163443050bfa5c8167a169d23f8a7a8353ad4b781e580327451a2c8  sec-gov/insider-transactions-data-sets.txt
d8ce51e697342820e06013e9c49b1a2c83954fe732e8aa1ffb1442f743f734a7  sec-gov/insider-transactions-readme.txt
2b6f5d2854ea66bd958cedaa278080e2074c6b7320e79f9aa9e05b2403749f94  sec-gov/privacy-e-diffusione.txt
cd68bb8ec8855d5e3a87d9772586803c9052e2e7fd90b773e8f212f95ab2e80b  sec-gov/rimozione-pii.txt
7adb6f25e51c7bf4719f4da515eaccfb80a132b9960958a83eb706fe23021fd6  sec-gov/webmaster-faq-riuso.txt
```
