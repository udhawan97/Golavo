# Third-party notices

Golavo's own code is licensed Apache-2.0 (see `LICENSE`). This file, generated
from `data/sources/registry.json` by `scripts/gen_third_party_notices.py`, records
the data sources Golavo carries, plans, or has rejected. It does not inventory
software dependencies.

> Do not edit by hand — run `python scripts/gen_third_party_notices.py`.

## Bundled data (public domain / CC0)

### footballcsv/deutschland — **bundled**

- Source: https://github.com/footballcsv/deutschland
- Contributors: Gerald Bauer, footballcsv contributors
- License: CC0-1.0 (https://github.com/footballcsv/deutschland/blob/master/LICENSE.md)
- Attribution: Historical the Bundesliga results from footballcsv/deutschland (Gerald Bauer and contributors), CC0-1.0.
- Notes: Bundled as deep pre-2010 history, trimmed to end the season before openfootball's earliest bundled season (2010-11) so it never overlaps or duplicates the football.json rows. Its own source_id keeps it out of any forecast's training set (history and search only, seal-ineligible). Upstream is dormant; no runtime refresh adapter is wired, so the bytes move only when the pack is rebuilt.

### footballcsv/england — **bundled**

- Source: https://github.com/footballcsv/england
- Contributors: Gerald Bauer, footballcsv contributors
- License: CC0-1.0 (https://github.com/footballcsv/england/blob/master/LICENSE.md)
- Attribution: Historical the English Premier League results from footballcsv/england (Gerald Bauer and contributors), CC0-1.0.
- Notes: Bundled as deep pre-2010 history, trimmed to end the season before openfootball's earliest bundled season (2010-11) so it never overlaps or duplicates the football.json rows. Its own source_id keeps it out of any forecast's training set (history and search only, seal-ineligible). Upstream is dormant; no runtime refresh adapter is wired, so the bytes move only when the pack is rebuilt.

### martj42/international_results — **bundled**

- Source: https://github.com/martj42/international_results
- Contributors: Mart Jürisoo
- License: CC0-1.0 (https://github.com/martj42/international_results/blob/master/LICENSE)
- Attribution: International football results from martj42/international_results (Mart Jürisoo), CC0-1.0.
- Notes: Bundled and seal-eligible. Sole forward-seal training source. Date-only; exact kickoff requires the worldcup-json overlay.

### openfootball/champions-league — **bundled**

- Source: https://github.com/openfootball/champions-league
- Contributors: Gerald Bauer, openfootball contributors
- License: CC0-1.0 (https://github.com/openfootball/champions-league/blob/master/LICENSE.md)
- Attribution: European club competition data from openfootball/champions-league (Gerald Bauer and contributors), CC0-1.0.
- Notes: Bundled as three competition-isolated historical packs at commit abfaedd: Champions League 2020/21-2025/26, Europa League 2020/21-2024/25, Conference League 2021/22-2024/25. Every file passed exact declared-row, result-completeness, and format-era checks. Two cancelled Europa ties are retained in source bytes but excluded from the match index. Qualifiers are not bundled; kickoff precision is day-only because upstream local clocks have no timezone.

### openfootball/clubs — **bundled**

- Source: https://github.com/openfootball/clubs
- Contributors: Gerald Bauer, openfootball contributors
- License: CC0-1.0 (https://github.com/openfootball/clubs/blob/master/LICENSE.md)
- Attribution: Club home grounds from openfootball/clubs (Gerald Bauer and contributors), CC0-1.0.
- Notes: Vendored as a display-only venue-context enrichment pack; never joined to the match index and never a model input. It states a club's home ground, and the club's Wikidata entity must independently name the same ground through P115 (current statement only) and place it in the league's country, or no assignment is written and the venue stays unknown. Upstream is not maintained in step with reality — it still lists Tottenham at White Hart Lane and Everton at Goodison Park — so 9 of 46 current top-flight clubs are rejected by that cross-check and recorded in data/context/club_venue_allowlist.json. Assignments are pinned to the 2026-27 window they were verified for.

### openfootball/deutschland — **bundled**

- Source: https://github.com/openfootball/deutschland
- Contributors: Gerald Bauer, openfootball contributors
- License: CC0-1.0 (https://github.com/openfootball/deutschland/blob/master/LICENSE.md)
- Attribution: The bundesliga fixtures from openfootball/deutschland (Gerald Bauer and contributors), CC0-1.0.
- Notes: Bundled and runtime-refreshable as a co-source of openfootball-football-json. Supplies fixture identity, result once published, and the local kickoff clock; unplayed rows are never training-eligible, and the clock has no timezone so kickoff_precision stays 'day'. Each runtime update is commit-pinned, hash-receipted, schedule-certified, diff-checked, and activated atomically with last-known-good fallback.

### openfootball/england — **bundled**

- Source: https://github.com/openfootball/england
- Contributors: Gerald Bauer, openfootball contributors
- License: CC0-1.0 (https://github.com/openfootball/england/blob/master/LICENSE.md)
- Attribution: The english premier league fixtures from openfootball/england (Gerald Bauer and contributors), CC0-1.0.
- Notes: Bundled and runtime-refreshable as a co-source of openfootball-football-json. Supplies fixture identity, result once published, and the local kickoff clock; unplayed rows are never training-eligible, and published local clocks convert via Europe/London. Untimed fixtures retain day precision. Each runtime update is commit-pinned, hash-receipted, schedule-certified, diff-checked, and activated atomically with last-known-good fallback.

### openfootball/espana — **bundled**

- Source: https://github.com/openfootball/espana
- Contributors: Gerald Bauer, openfootball contributors
- License: CC0-1.0 (https://github.com/openfootball/espana/blob/master/LICENSE.md)
- Attribution: La liga fixtures from openfootball/espana (Gerald Bauer and contributors), CC0-1.0.
- Notes: Bundled and runtime-refreshable as a co-source of openfootball-football-json. Supplies fixture identity, result once published, and the local kickoff clock; unplayed rows are never training-eligible, and the clock has no timezone so kickoff_precision stays 'day'. Each runtime update is commit-pinned, hash-receipted, schedule-certified, diff-checked, and activated atomically with last-known-good fallback.

### openfootball/euro — available, not bundled

- Source: https://github.com/openfootball/euro
- Contributors: Gerald Bauer, openfootball contributors
- License: CC0-1.0 (https://github.com/openfootball/euro/blob/master/LICENSE.md)
- Attribution: European Championship data from openfootball/euro (Gerald Bauer and contributors), CC0-1.0.
- Notes: Registered but not bundled: the available finals editions duplicate UEFA Euro results already carried by martj42. Golavo avoids adding duplicate match rows; martj42 remains the historical international results source.

### openfootball/europe — **bundled**

- Source: https://github.com/openfootball/europe
- Contributors: Gerald Bauer, openfootball contributors
- License: CC0-1.0 (https://github.com/openfootball/europe/blob/master/LICENSE.md)
- Attribution: Ligue 1 fixtures from openfootball/europe (Gerald Bauer and contributors), CC0-1.0.
- Notes: Bundled and runtime-refreshable as a co-source of openfootball-football-json. Supplies fixture identity, result once published, and the local kickoff clock; unplayed rows are never training-eligible, and the clock has no timezone so kickoff_precision stays 'day'. Each runtime update is commit-pinned, hash-receipted, schedule-certified, diff-checked, and activated atomically with last-known-good fallback.

### openfootball/football.json — **bundled**

- Source: https://github.com/openfootball/football.json
- Contributors: Gerald Bauer, openfootball contributors
- License: CC0-1.0 (https://github.com/openfootball/football.json/blob/master/LICENSE.md)
- Attribution: Club football results from openfootball/football.json (Gerald Bauer and contributors), CC0-1.0.
- Notes: Bundled and refreshable as the verified historical base for five competition-specific league packs. Certified current schedules can be sealed; completed club settlement still requires an independent result source. Country-repository rows carry day-precision kickoff and exact field-level co-source provenance.

### openfootball/italy — **bundled**

- Source: https://github.com/openfootball/italy
- Contributors: Gerald Bauer, openfootball contributors
- License: CC0-1.0 (https://github.com/openfootball/italy/blob/master/LICENSE.md)
- Attribution: Serie a fixtures from openfootball/italy (Gerald Bauer and contributors), CC0-1.0.
- Notes: Bundled and runtime-refreshable as a co-source of openfootball-football-json. Supplies fixture identity, result once published, and the local kickoff clock; unplayed rows are never training-eligible, and the clock has no timezone so kickoff_precision stays 'day'. Each runtime update is commit-pinned, hash-receipted, schedule-certified, diff-checked, and activated atomically with last-known-good fallback.

### openfootball/worldcup.json — **bundled**

- Source: https://github.com/openfootball/worldcup.json
- Contributors: Gerald Bauer, openfootball contributors
- License: CC0-1.0 (https://github.com/openfootball/worldcup.json/blob/master/LICENSE.md)
- Attribution: World Cup fixtures and kickoff times from openfootball/worldcup.json (Gerald Bauer and contributors), CC0-1.0.
- Notes: Bundled as a fixture/kickoff co-source inside the refreshed internationals pack: supplies the World Cup fixtures martj42 has not published yet plus exact kickoff times. Excluded from model training (martj42 remains the sole training source). A user-authorized post-match check may also use its pinned, hashed final score to settle a World Cup seal when martj42 still reports NA/NA; if both sources publish and disagree, settlement fails closed. W###/L### placeholder fixtures are rejected until the bracket resolves.

## Bundled enrichment data (CC BY)

### GeoNames — **bundled**

- Source: https://www.geonames.org/export/
- Contributors: GeoNames.org
- License: CC-BY-4.0 (https://download.geonames.org/export/dump/readme.txt)
- Attribution: Data from GeoNames (geonames.org), CC BY 4.0.
- Notes: Bundled as a separately registered enrichment pack pinned to the 2026-07-15 dump and exact file hashes. The compact table resolves 1,571 of 2,215 indexed city-country pairs through unique exact GeoNames primary-name matching. All 82 ambiguous pairs remain excluded; 175 alias candidates remain pending, and no manual city resolutions ship. Bulk files only, with no runtime web-service dependency.

### Natural Earth — **bundled**

- Source: https://www.naturalearthdata.com/
- Contributors: Tom Patterson, Nathaniel Vaughn Kelso, Natural Earth contributors
- License: PUBLIC-DOMAIN (https://www.naturalearthdata.com/about/terms-of-use/)
- Attribution: Made with Natural Earth.
- Notes: Bundled as a separately registered public-domain enrichment pack pinned to Admin-0 Countries v5.1.1 at commit 9380cca and exact file hashes. The compact 1:110m GeoJSON basemap is offline; no tile service is required.

### Wikidata — **bundled**

- Source: https://www.wikidata.org/wiki/Wikidata:Licensing
- Contributors: Wikidata contributors
- License: CC0-1.0 (https://www.wikidata.org/wiki/Wikidata:Licensing)
- Attribution: Structured data from Wikidata (CC0); we credit it voluntarily as 'Data from Wikidata'.
- Notes: The bundled Phase 4 context remains limited to a maintainer-reviewed QID allowlist with no runtime network. Phase 7 separately permits explicit, consent-gated runtime research through the declared API paths; those candidates remain untrusted and never trigger automatic identity merges. Structured claims are CC0; prose, sitelink text and Commons media are excluded.

## Optional isolated packs — ODbL (share-alike)

### OpenLigaDB — optional download, isolated pack

- Source: https://www.openligadb.de/
- Contributors: Marcel Siegel, OpenLigaDB community
- License: ODbL-1.0 (https://www.openligadb.de/lizenz)
- Attribution: Datenquelle: OpenLigaDB (www.openligadb.de) — Open Database License (ODbL) v1.0.
- Notes: Optional isolated, per-user ODbL overlay. No response bytes ship with Golavo. The v1 adapter is display-only and allowlists the current-season bl1, bl2, bl3, dfb and ffb1 identities. The optional pl selection is limited to 2026–27 Premier League ID 5996. The retired fbl1 shortcut is rejected. It cannot train models, seal or settle forecasts, enter exports, or join the CC0/CC-BY core. A redistributed adapted database must itself honor ODbL and carry attribution/license information. Single-operator hobby service — feature must tolerate its permanent absence.

## Optional isolated packs — CC BY-SA (share-alike)

### Fjelstul World Cup Database — **vendored, isolated pack**

- Source: https://github.com/jfjelstul/worldcup
- Contributors: Joshua C. Fjelstul
- License: CC-BY-SA-4.0 (https://creativecommons.org/licenses/by-sa/4.0/legalcode)
- Attribution: Fjelstul World Cup Database © 2022 Joshua C. Fjelstul, Ph.D., CC BY-SA 4.0; Golavo selects and summarizes pinned tournament, standings, appearance, and award rows.
- Notes: Vendored as an isolated facts-only CC-BY-SA pack. Grant lives only in README+DESCRIPTION (no LICENSE file), no v1.2.0 tag — pinned at commit f942c6b with README+DESCRIPTION retained as license evidence. NEVER substitute WorldCups.ai downloads (CC BY-NC-SA). Golavo uses the women's 1991–2019 and men's 1930–2022 tournament, standings, appearance, and award history as separately labelled reference lanes.

### English Wikipedia — optional download, isolated pack

- Source: https://en.wikipedia.org/
- Contributors: Wikipedia contributors
- License: CC-BY-SA-4.0 (https://en.wikipedia.org/wiki/Wikipedia:Copyrights)
- Attribution: Text from Wikipedia contributors, CC BY-SA 4.0; page URL and revision retained.
- Notes: Runtime research only, off by default and user-selected. No Wikipedia bytes ship. Captures and local correction candidates remain in a physically isolated, non-exportable BY-SA namespace; media is forbidden.

## Optional research packs (historical event/tracking data)

### IDSSE — integrated spatiotemporal + event data — optional download, isolated pack

- Source: https://springernature.figshare.com/articles/dataset/An_integrated_dataset_of_spatiotemporal_and_event_data_in_elite_soccer/28196177
- Contributors: Manuel Bassek, Robert Rein, Hendrik Weber, Daniel Memmert
- License: CC-BY-4.0 (https://creativecommons.org/licenses/by/4.0/)
- Attribution: IDSSE dataset, provided with authorization of the Deutsche Fußball Liga (DFL); Bassek et al., Sci Data 12:195 (2025), CC BY 4.0.
- Notes: Research-only (pipeline validation). 2.63 GB for 7 matches — not a user-facing pack. Attribution must name DFL and cite the paper.

### Pappalardo/Wyscout public soccer event dataset — **vendored, isolated pack**

- Source: https://figshare.com/collections/Soccer_match_event_dataset/4415000
- Contributors: Luca Pappalardo, Paolo Cintia, Alessio Rossi, Emanuele Massucco, Paolo Ferragina, Dino Pedreschi, Fosca Giannotti
- License: CC-BY-4.0 (https://creativecommons.org/licenses/by/4.0/)
- Attribution: Event data: Pappalardo et al., Sci Data 6:236 (2019), CC BY 4.0 (collected by Wyscout).
- Notes: Seven isolated competition-era team summaries cover 1,941 matches and 3,251,294 events. Two separate Match Debrief packs cover the final six league games each for Liverpool, Brighton and Manchester United in 2017/18 (16 distinct fixtures). They include team and player aggregates, public short names and substitution minutes. All packs include credit and modification notices, exclude raw events and player IDs, and stay outside models and simulations.

### SkillCorner Open Data — optional download, isolated pack

- Source: https://github.com/SkillCorner/opendata
- Contributors: SkillCorner, PySport
- License: MIT (https://github.com/SkillCorner/opendata/blob/master/LICENSE)
- Attribution: Tracking data courtesy of SkillCorner and PySport (SkillCorner Open Data, MIT).
- Notes: Optional research pack. Preserve documented limits (~97% ID accuracy; extrapolated frames flagged).

## Evaluated but blocked (not used)

### martj42/womens-international-results

- Source: https://github.com/martj42/womens-international-results
- Contributors: Mart Jürisoo
- License: NONE
- Recheck by: 2026-10-01
- Notes: BLOCKED: no LICENSE file as of the verified date (default all-rights-reserved). Do not use or redistribute. Recheck for an added open license.

### Meteostat

- Source: https://dev.meteostat.net/
- Contributors: Meteostat, Deutscher Wetterdienst, NOAA, ECCC
- License: UNRESOLVED (https://dev.meteostat.net/license)
- Recheck by: 2026-10-01
- Notes: BLOCKED: /license states CC BY 4.0 but the live /faq states CC BY-NC 4.0 — a contradiction that must be resolved in writing before adoption. Also no historical-FORECAST archive exists, so weather can only ever be context, never a backtested pre-match feature.

## Reviewed and rejected (not used)

### ClubElo

- Source: http://clubelo.com/
- Contributors: ClubElo
- License: NONE
- Notes: REJECTED: publishes no license or terms of any kind. Free access is not a redistribution grant.

### football-data.org

- Source: https://www.football-data.org/
- Contributors: Freitag Web Tec UG
- License: PROPRIETARY-API-TERMS (https://www.football-data.org/about)
- Notes: REJECTED: proprietary API service with a post-cancellation data restriction. Free access is not openly licensed redistributable data.

### StatsBomb Open Data

- Source: https://github.com/statsbomb/open-data
- Contributors: StatsBomb
- License: PROPRIETARY-USER-AGREEMENT (https://github.com/statsbomb/open-data/blob/master/LICENSE.pdf)
- Notes: REJECTED: user agreement forbids redistribution and commercial use, is revocable, and mandates logo attribution. Not an open-data license.
