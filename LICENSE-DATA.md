# Data licence

## Data and texts produced by the project

The data produced by Man in the Loop and the texts of the website are released under the Creative Commons Attribution 4.0 International licence (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/

This covers the structure of the database, the relationships between entities, the `sources.infonodes`, `history` and `validation` blocks, the corrections made by the team and the texts of the website (pages, glossary, publications list).

Copyright holder: info.nodes ETS.

How to cite: info.nodes, Man in the Loop, data updated on [date], https://github.com/infonodesETS/manintheloop (commit [sha]), CC BY 4.0.

## Data from third-party sources

Each entity in `docs/data/database.json` records where its data comes from in the `sources` block. Data taken from the sources below is not covered by the project licence and stays under the conditions of each source.

| Source | Where in the repository | Conditions |
|---|---|---|
| European Defence Fund, European Commission | `rawdata/edf_calls*.json`, `docs/data/edf_*.json`, `sources.edf`, `sources.edf_project` | CC BY 4.0. Credit the European Commission and indicate changes. https://commission.europa.eu/legal-notice_en |
| SEC EDGAR | `rawdata/sec-edgar/`, `sources.sec` | Free to reuse; the SEC asks to be cited as the source. https://www.sec.gov/privacy (Website Dissemination) |
| Wikidata | `sources.wikidata`, QIDs | CC0, public domain. https://www.wikidata.org/wiki/Wikidata:Licensing |
| Crunchbase | `work/crunchbase/`, `rawdata/mintl-update-companies-*.csv`, `sources.crunchbase` | Not covered by the project licence. Published as excerpts for research, with attribution to Crunchbase. Any other use is subject to the Crunchbase Terms of Service: https://about.crunchbase.com/terms-of-service |
| iShares (BlackRock) | `rawdata/ishare*.csv`, `sources.ishares` | Not covered by the project licence. Subject to BlackRock's terms, which limit use to personal, non-commercial purposes. |

## Third-party code

`docs/web/cytoscape.min.js` is published by The Cytoscape Consortium under its own licence, included at the top of the file.
