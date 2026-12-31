# packs

Golavo vendors data as **pinned, hash-verified packs**. Each pack carries a
license manifest with a per-file SHA-256 list, and every retained snapshot's
manifest hash is pinned in `snapshots.json`; the app re-hashes every declared file
before load. Official frozen app bundles add a detached Minisign signature to every
active pack manifest. The sidecar verifies that signature against Golavo's pinned
release public key and refuses a missing or altered signature before reading pack data.
Source checkouts and locally generated refresh generations stay unsigned and
reproducible; their immutable receipts, hashes, and atomic generation pointer are the
local integrity boundary.

| Pack | Sources | License | Status |
|---|---|---|---|
| `core-cc0` | openfootball, martj42, Wikidata | CC0 (public domain) | primary |
| `overlay-odbl` | OpenLigaDB | ODbL 1.0 | **isolated** optional overlay |
| `fjelstul-worldcup-f942c6b` | Fjelstul World Cup Database | CC-BY-SA-4.0 | **vendored, isolated facts-only pack** |
| `pappalardo-wyscout-research-2019` | Pappalardo/Wyscout public event corpus | CC-BY-4.0 | **bundled compact team-only research artifacts; raw events excluded** |
| `wyscout-liverpool-2018` | Same collection, Liverpool’s final six 2017/18 league fixtures | CC-BY-4.0 | [Isolated Match Debrief totals by team, player and half](wyscout-liverpool-2018/ATTRIBUTION.md) |
| `wyscout-clubs-2018` | Same collection, Brighton and Manchester United’s final six league fixtures each in 2017/18 | CC-BY-4.0 | [Match Debrief totals for both clubs](wyscout-clubs-2018/ATTRIBUTION.md) |

The Pappalardo/Wyscout pack contains seven competition-and-era summaries
(2017/18 big-five leagues, Euro 2016, World Cup 2018). Its generated artifacts
cover the published 1,941 matches and 3,251,294 events in about 100 KB.
Only the separate six-match pack includes public short names and substitution
minutes. Neither pack includes the raw event archive or player IDs.

## Vendored sourcepacks (in this repository)

Pinned, byte-exact snapshots with per-file SHA-256 manifests, validated by
`scripts/validate_provenance.py`. One pack per competition source; the
openfootball JSON packs share a single pinned upstream ref and remain the historical
base. Current-season Football.TXT snapshots are layered only after their own path,
revision, license, schema, and schedule checks pass.

| Directory | Coverage | License |
|---|---|---|
| `martj42-internationals/` | men's senior full internationals (current primary snapshot; ref `ddd7249…`) | CC0-1.0 |
| `martj42-internationals-273c731492df/` | retained older internationals snapshot (forward-loop T0; `core` file set) | CC0-1.0 |
| `openfootball-eng-pl/` | English Premier League seasons 2010-11 → 2025-26 (historical only) | CC0-1.0 |
| `openfootball-esp-ll/` | La Liga seasons 2012-13 → 2025-26 (historical only) | CC0-1.0 |
| `openfootball-deu-bl/` | Bundesliga seasons 2010-11 → 2025-26 (historical only) | CC0-1.0 |
| `openfootball-ita-sa/` | Serie A seasons 2013-14 → 2025-26 (historical only) | CC0-1.0 |
| `openfootball-fra-l1/` | Ligue 1 seasons 2014-15 → 2025-26 (historical only) | CC0-1.0 |

Vendored season files include seasons the audit flags (Ligue 1's 2025-26, which
has a cancelled fixture, and the La Liga and Serie A 2024-25 captures, which are
missing their final matchday); the audit gate — not the pack contents — decides
which seasons the engine may treat as clean.

## Snapshot retention

Snapshots are **immutable and retained**. `scripts/build_sourcepack.py --ref
<full-sha> [--files core|full]` vendors one pinned upstream ref into a new
directory (`martj42-internationals-<ref12>` by default), records the upstream
commit time (`upstream_committed_at_utc` — the data-state anchor that seals
validate against) alongside the honest retrieval time, and registers the pack
in `packs/snapshots.json`. A ref that is already registered is never
re-fetched; an existing directory or registry entry is never rewritten.
`validate_provenance.py` re-verifies every pack byte and the registry on every
CI run. The `core` file set (`results.csv`, `former_names.csv`, license) is the
minimum the match table reads and keeps retained snapshots small; `full` also
vendors goalscorers and shootouts.

## Isolation is mandatory

`core-cc0` and `overlay-odbl` are **never merged on disk** and never joined into
the same database. ODbL's share-alike would otherwise attach to the entire
combined dataset. `scripts/check_license_isolation.sh` enforces this in CI.

BYOK data (football-data.org, API-Football) is **never** packaged — it stays in
the user's private local session and is purged when the key is removed.
