<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/animated/golavo-icon-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/brand/animated/golavo-icon-light.svg">
    <img src="assets/brand/animated/golavo-icon-light.svg" alt="Animated Golavo mark: a football traces a golden arc through a rising-sun goal" width="260">
  </picture>
</p>

<h1 align="center">Golavo</h1>

<p align="center"><em>The numbers remember everything. The beautiful game still keeps the last word.</em></p>

<p align="center">
  An honest, local-first football intelligence cockpit. Open any match — past or upcoming —<br>
  and see what the models predict, where they disagree, and why. Call the score,<br>
  race five transparent model rivals, or seal an expert prediction<br>
  before kickoff to put it on the record.<br>
  No bet placement. No oracle. No moving the goalposts.
</p>

<p align="center">
  <strong>No account</strong>&nbsp;&nbsp;·&nbsp;&nbsp;<strong>No telemetry</strong>&nbsp;&nbsp;·&nbsp;&nbsp;<strong>No invented certainty</strong>
</p>

<p align="center">
  <sub>予測&nbsp;&nbsp;the forecast&nbsp;&nbsp;·&nbsp;&nbsp;記録&nbsp;&nbsp;the record&nbsp;&nbsp;·&nbsp;&nbsp;間&nbsp;&nbsp;room for uncertainty&nbsp;&nbsp;·&nbsp;&nbsp;笛&nbsp;&nbsp;the final whistle</sub>
</p>

<p align="center">
  <sub>Source candidate</sub> <img alt="version v0.21.0" src="https://img.shields.io/badge/version-v0.21.0-6082b8?style=flat-square">
  <img alt="Local-first" src="https://img.shields.io/badge/runtime-local--first-0b6e4f?style=flat-square">
  <img alt="macOS and Windows" src="https://img.shields.io/badge/desktop-macOS_%2B_Windows-101312?style=flat-square">
  <img alt="Unsigned pre-alpha" src="https://img.shields.io/badge/status-unsigned_pre--alpha-d9622b?style=flat-square">
  <img alt="Apache 2.0 License" src="https://img.shields.io/badge/license-Apache_2.0-c9a227?style=flat-square">
  <a href="https://github.com/udhawan97/Golavo/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/udhawan97/Golavo/actions/workflows/ci.yml/badge.svg"></a>
</p>

<p align="center">
  <a href="https://udhawan97.github.io/Golavo/#gv-install-title"><kbd>&nbsp;⬇️&nbsp;Download&nbsp;</kbd></a>&nbsp;
  <a href="https://udhawan97.github.io/Golavo/build-from-source/"><kbd>&nbsp;🌐&nbsp;Run&nbsp;in&nbsp;browser&nbsp;</kbd></a>&nbsp;
  <a href="#what-it-does"><kbd>&nbsp;📋&nbsp;Features&nbsp;</kbd></a>&nbsp;
  <a href="#the-rule-of-the-room"><kbd>&nbsp;🧠&nbsp;Local&nbsp;vs&nbsp;AI&nbsp;</kbd></a>&nbsp;
  <a href="#under-the-hood"><kbd>&nbsp;⚙️&nbsp;Architecture&nbsp;</kbd></a>&nbsp;
  <a href="https://udhawan97.github.io/Golavo"><kbd>&nbsp;📖&nbsp;Docs&nbsp;</kbd></a>
</p>

> [!WARNING]
> Golavo is a **v0.21.0 pre-alpha** source candidate. [Desktop downloads](https://github.com/udhawan97/Golavo/releases/latest) still install v0.20.0. The
> deterministic engine, the on-demand multi-model **Match Cockpit** (Replay for a played
> match, Preview for a scheduled one), Games-first browsing, historical backtests, the
> international and bundled-league seal→score loops, approved-source refresh, followed-match checks while the app
> is open, provenance-first corrections, optional evidence-bound research, the World Cup 2026
> retrospective (a backtest of every played match, never a record), the women-first 1991–2019
> and men's 1930–2022 World Cup history archive, and desktop packaging are implemented. The
> isolated OpenLigaDB overlay is opt-in and display-only, including the current
> Frauen-Bundesliga under its verified `ffb1` source identity. The
> Sportmonks connector is BYOK, foreground-click-only, and keeps predictions, odds,
> top-five fixture player match data, and bounded top-five transfer records in separate
> provider panels. The Match Cockpit now begins with a fixed Study Desk over separate model
> voices, exact-score and goal-line marginals, and explicit unavailable scorer/corner/card
> forecasts. Season simulations require a complete, verified schedule and results.
> Missing Premier League results currently block the full-season outlook. Official
> bundles authenticate pack manifests and the checksum list. OS signing and
> notarization remain unavailable.
> This is a football analysis workbench, **not a betting product**. Optional
> Sportmonks odds/predictions are isolated, attributed outside signals — never a
> Golavo forecast, model input, affiliate surface, or bet-placement path.
>
> **Release boundary:** v0.20.0 is the published stable desktop release from tag
> `v0.20.0` at `0b188f6d9fc973f8f97d3347aafa0c75300fb866`. Its macOS and Windows
> artifacts, checksums, updater manifest, signatures, SBOMs, and release inventories passed
> the hosted release gate. Provider-backed behavior still depends on the user's own token, subscription,
> entitlement, and an explicit foreground fetch. Archive restore and checkpoint creation
> require the installed desktop app's private launch token.

## Try the Premier League preview from source

Open **Leagues → Premier League → Show probabilities**. Switch between fixtures
and the club table to compare Elo and Dixon–Coles for the same gameweek.
These are speculative estimates for one match. A team’s row shows its chance
of a win, draw or loss in that fixture.

**Turn on automatic scores** opts into a separate OpenLigaDB feed. Community
scores stay out of training, forecasts and settlement. Keep Golavo open for
followed-match reminders. [Read the changes and limits](docs/releases/v0.21.0.md).

## Golavo at a glance

| If you are here to… | Start with | What you get |
| --- | --- | --- |
| **Read a match** | Games → open any past or upcoming fixture | Two separate model voices, the likely scoreline, readiness and generation-change context, plus source-backed facts |
| **Play the season** | Make a score call on any upcoming match | A kickoff-locked pick, simple points, and a private race against five deterministic rivals |
| **Put a model prediction on the record** | Seal an eligible upcoming international or bundled-league fixture | An immutable expert claim that is scored or voided later without rewriting the original; club grading waits for two agreeing result sources |
| **Audit the system** | Model Lab or a forecast's Download proof action | Track record, chronological backtests, calibration, artifact hashes, and a portable offline-verifiable lineage bundle |
| **Explore a competition** | Leagues & Europe or Model Lab → World Cup lab | Competition-local strengths and workload, honest season gates, World Cup outlooks, a women-first source-backed tournament archive, and clearly era-badged historical team research |
| **Follow a fixture** | Use Follow on Games or Match Cockpit | Source-aware change history and optional local notifications while Golavo is open; no hidden background service |
| **Study the model read** | Match Cockpit → Study Desk | Separate local-model W/D/L voices, exact score, over/under 2.5, BTTS and clean-sheet probabilities, with mathematical `1/p` equivalents that are not recommendations |
| **Keep clubs together** | My Teams → open a club dossier | A local-only club room with an exact-identity dossier that separates observed record, each named model voice, and competition-scoped evidence before the next five fixtures and follow/pick links |
| **Inspect transfers** | Leagues → Transfer Desk | One explicit, no-store Sportmonks fetch for a selected top-five club: arrivals, departures, nullable provider amount, and every unavailable payment component named |
| **Inspect local integrity** | Trust Center | Verify a portable proof, preview or restore an allowlisted ledger backup, create a local checkpoint, and inspect refresh application receipts without contacting a provider |
| **Compare an outside signal** | Accept the first-run Sportmonks disclosure, add your token in Settings on macOS (or set `SPORTMONKS_API_TOKEN` before launch on Windows/Linux), then click Fetch outside signals on a match | Separately labelled provider probabilities, top-five lineups/player match statistics, and pre-match prices; exact scoped identity or unavailable, never blended into Golavo's forecast |
| **Inspect or improve data** | Settings → Data sources / Corrections | Approved-source health, an isolated optional ODbL overlay, and a local untrusted proposal queue that never edits source packs or forecasts |
| **Build or review the code** | [Architecture](https://udhawan97.github.io/Golavo/architecture/) → [Build from source](https://udhawan97.github.io/Golavo/build-from-source/) | The Tauri → React → FastAPI → deterministic Python boundary, typed contracts, and local verification commands |

<p align="center">
  <img src="docs-site/public/screenshots/games-home.jpg" alt="Golavo Games home with match search, league shortcuts, onboarding, and recent results" width="920">
</p>

<p align="center">
  <sub><strong>Games first.</strong> A fresh install opens on football: search, leagues, recent results, and any honestly available upcoming fixtures.</sub>
</p>

### Premier League matchday in source builds

On **Leagues → Premier League**, open the next match for a speculative preview.
Elo and Dixon–Coles estimate outcomes separately using recorded history before kickoff.
Read the results cutoff beside the preview. The bundled December snapshot has
60 scores through October 12 and exact times for all 380 fixtures. On December 23,
100 past kickoffs still lacked scores. Season simulations wait for those results.
If you already use a downloaded data generation, a rejected refresh keeps
your last verified copy. Its scores and kickoff times may be older than the
bundled ones. Check the source status before relying on a reminder.

- **Check for missing results.** In Settings, set **Approved-source refresh**
  to **Refresh while Golavo is open**. A failed check preserves the previous
  data. The table and models use only approved history.
- **See newer scores for free.** On first use of OpenLigaDB, read the licence
  on the Premier League page and choose **Turn on automatic scores**. This
  checks just the Premier League while Golavo is visible. After a successful
  check it waits at least 12 hours. Browse saved scores by round. You can
  stop or change the selection under **Settings → OpenLigaDB community
  overlay**. Existing users can select Premier League there and choose
  **On launch and periodically while open**. If a competition conflicts,
  review the selection before retrying. Community scores are attributed,
  stored separately and excluded from the table, predictions and settlement.
- **Compare the games.** Choose a gameweek and **Show probabilities** to run
  local previews. Switch between fixtures and the league table for either
  model. Each row in the table shows the club's chances in that match,
  including a win on the road. A short history can leave a match without
  estimates. **Methods and papers** explains how to read the models and
  compare their historical tests.
- **Get a reminder.** Follow an upcoming game. Enable **Premier League kickoff
  reminders**, use **Check approved sources** within 24 hours of kickoff and keep
  Golavo open around 30 minutes before the match. A fresh, matching schedule is
  required. Check the inbox or separately allow desktop alerts in Settings.
- **Compare a market.** In the desktop match view, find **Outside signals**.
  Polymarket is a manual, keyless check for personal use where available.
  Kalshi prices come only through The Odds API. This optional check requires
  your own free-tier key in the desktop launch environment as
  `GOLAVO_ODDS_API_FREE_KEY`. Leave it unset to avoid quota use. Never put it
  in a frontend variable or repository. The app cannot verify your plan.
  Each click requests one EPL odds snapshot. Free coverage can vary.
  Missing, ambiguous, stale or incomplete quotes stay unavailable.

Market checks disclose your IP. Polymarket receives an EPL team lookup and a
fixture identifier. The Odds API receives the EPL market request and the free
key in an HTTPS header. Golavo holds a comparison in memory until cleared,
expired, replaced or closed. The displayed Yes prices and decimal odds use
different units. Neither is an input to Golavo, a guarantee or a recommendation.

## Play the season

Make the score call you believe before kickoff, then let the final result settle it. Your pick
locks with a SHA-256 fingerprint and joins **My Season**, a private race against five disclosed
model rivals on exactly the matches you choose to play.

<p align="center">
  <img src="docs-site/public/screenshots/my-season.jpg" alt="Golavo My Season standings and pick history against five deterministic model rivals" width="920">
</p>

- **3 points** for the exact score, **1** for the right winner or draw, and **+1** only when
  your call strictly beats every available rival.
- Rival calls stay hidden until you save yours. Goal models call exact scores; ratings and the
  historical baseline call only the outcome. An abstaining model never gets a made-up pick.
- No money, wagering account, public leaderboard, or upload. Provider odds never enter Picks or
  scoring. The web preview is clearly labelled practice mode; the desktop app keeps picks in its local ledger.

[How picks and points work](https://udhawan97.github.io/Golavo/picks-and-points/) ·
[Match Notes and optional enrichment](https://udhawan97.github.io/Golavo/match-enrichment/)

## The Match Cockpit

Most prediction products show you a number. Golavo opens with a compact Study Desk, then gives
the match room to unfold: six chapters move from recent form and fitted style through history and model disagreement to
the verdict, your call, and an optional evidence-bound analyst column. The result may humble
the model; it still cannot rewrite the original evidence.

<p align="center">
  <img src="docs-site/public/screenshots/match-study-desk.png" alt="Golavo Match Study Desk comparing separate Elo and Dixon–Coles voices with exact-score and goal-model probability lenses" width="920">
</p>

<p align="center">
  <sub><strong>Fixed lenses, separate voices.</strong> The engine shows what it can support and names scorer, corner, and card forecasts as unavailable when approved evidence is missing.</sub>
</p>

<details>
<summary>&nbsp;📖&nbsp; Watch the programme unfold</summary>

<br>

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs-site/public/screenshots/match-cockpit.jpg">
    <img src="docs-site/public/screenshots/match-programme.gif" alt="Animated tour through Golavo's form, style, history, models, Expert detail, markets, and verdict chapters" width="1120">
  </picture>
</p>

<p align="center">
  <img src="docs-site/public/screenshots/match-cockpit-expert.png" alt="Golavo Expert mode showing fitted Elo and Dixon–Coles values under the hood" width="920">
</p>

</details>

- **Study:** compare each deterministic voice, the likely exact score, over/under 2.5,
  BTTS, and home/away clean-sheet probabilities without a ranked or averaged pick.
- **Read:** move through form, style, history, model deliberation, verdict and pick, then the optional analyst column.
- **Choose depth:** Casual presents the essential story; Expert adds fitted values, full markets, source proof, and audit detail in the same order.
- **Compare:** Elo ratings and Dixon–Coles goals stay separate, with climatology shown only as an Expert reference.
- **Seal:** for eligible upcoming internationals, freeze the model, cutoff, inputs, source state, probabilities, and digest.
- **Score:** after full time, append a scored or voided successor; never edit the original claim.

<details>
<summary>&nbsp;🔏&nbsp; See how sealing keeps the receipts</summary>

<br>

<p align="center">
  <a href="docs-site/public/assets/golavo-match-story.svg"><img src="docs-site/public/assets/golavo-match-story.svg" alt="Animated Golavo walkthrough from a model council read to an immutable sealed claim and a separate scored successor" width="980"></a>
</p>

<p align="center">
  <sub><strong>Synthetic walkthrough.</strong> The motion only traces the order; the model state, source receipt, seal, and later result remain separate and visible.</sub>
</p>

</details>

## What it does

The model gets one chance to speak before kickoff. VAR is not available for JSON.

| | Do this | Get this |
| :---: | --- | --- |
| 🔭 | **Open any match in the Match Cockpit** — past or upcoming, club or international | A fixed Study Desk plus a six-chapter, leak-safe programme: separate model voices, exact score and goal-line marginals, form, fitted style, history, Score Outlook, verdict and pick, plus the optional evidence-bound analyst column |
| ⚽ | **Browse Games, Leagues, and search 100,000 matches** — recent results, any upcoming fixtures, the big-five leagues, and UEFA club competitions | A useful home from the first launch, offline, with an empty ledger — the app opens on football, not on an audit form |
| 🗺️ | **Open the Conditions Snapshot** — pinned GeoNames city context, local kickoff when exact, rest since each side's previous indexed match, an offline Natural Earth travel map, and an opt-in Open-Meteo forecast for eligible upcoming fixtures | Display-only context with visible attribution and explicit unknowns; weather is kept only when fetched before kickoff, and none of it enters a model |
| 🏟️ | **Open a domestic league's Season outlook** — title, top-four and relegation odds per model voice, with an optional 1-to-12-result conditional run | Available for a league only when its schedule and past results are complete. Verified and conditional engine values stay side by side; hypotheticals are never saved, sealed, or fed back into a model |
| 🏆 | **Open the World Cup 2026 outlook** — switch between Ratings, Goals, and the baseline | Exact four-team bracket enumeration with a disclosed extra-time rule, never blended or written as a sealed forecast |
| 📚 | **Open World Cup history** — switch between the women's 1991–2019 and men's 1930–2022 records | Titles, finals, appearances, final fours, and player awards from one hash-verified CC-BY-SA pack; reference history only, never training data or a seal |
| 🔬 | **Open historical team research** — choose a club inside its exact competition-and-era disclosure | Team-only progressive passing, shot, event-run, and research-xT summaries from the 1,941-match Pappalardo/Wyscout corpus; never current-player data or a model input |
| 🎟️ | **Make your score call** — edit until kickoff, then race five named model rivals | A fingerprinted local pick, simple 3 / 1 / +1 scoring, and My Season standings over only the matches you play |
| 📦 | **Pin lawful open data** — retain source refs, licenses, manifests, and SHA-256 hashes | A forecast that can name the exact bytes it learned from; official bundles authenticate active manifest bytes before load |
| 🔄 | **Refresh eight approved CC0 repositories** — choose manual checks or consent to launch/while-open refresh | International and current big-five league continuity from exact allowlisted paths, immutable receipts, schema validation, two retained generations, and last-known-good rollback; no daemon runs after Golavo closes |
| 👁️ | **Follow a match** — from Games or Match Cockpit | Deduplicated kickoff, venue, score, and settlement-availability changes with optional local notifications while the app is open |
| 🗓️ | **Export followed matches** — from Settings | A static RFC 5545 calendar with stable event identities and only exact UTC kickoffs; unknown times are omitted rather than guessed |
| 🏠 | **Build My Teams** — choose a club from a verified domestic outlook, then open its dossier | A local-only club room with a three-layer exact-identity reading: observed record, separate model voices, and competition-scoped ratings/strength/workload/run-in evidence |
| 🧩 | **Enable OpenLigaDB** *(optional)* — accept the ODbL disclosure and choose Bundesliga 1/2/3, DFB-Pokal, Frauen-Bundesliga or Premier League 2026–27 | A removable, separately attributed display overlay whose bytes never enter the CC0 pack, model training, forecasts, calibration, or exports |
| 📡 | **Enable Sportmonks outside signals** *(optional BYOK)* — accept the provider disclosure, save your token, then fetch on one match | Attributed external probabilities, top-five lineups/player match statistics, and pre-match prices, held in memory only and structurally excluded from every Golavo forecast/score path |
| 🔁 | **Open Transfer Desk** *(optional BYOK)* — separately enable transfers, choose one exact top-five club, then fetch | A bounded one-year arrival/departure ledger with provider IDs, completion state, reported amount preserved verbatim, visible truncation, and no invented currency or payment breakdown |
| ✍️ | **Propose a correction** — attach a source URL and captured evidence, then review locally | An append-only untrusted candidate with conflicts and license class kept explicit; acceptance changes display context only, never authoritative data or a sealed forecast |
| 🧪 | **Test five deterministic candidates** — climatology, Elo, independent Poisson, Dixon–Coles, and bivariate Poisson | Chronological log loss, Brier, ECE, RPS, and reliability instead of a victory-lap accuracy percentage |
| 🔏 | **Track a prediction — seal before kickoff** — freeze probabilities, model version, seed, parameters, cutoff, and inputs | An immutable claim the result cannot rewrite; the cockpit’s live preview, put on the record |
| 🥅 | **Explore the Score Outlook** — key goal signals in Casual; double chance, every total-goal line, distribution, exact-score matrix, and the outcome split beyond the grid in Expert | The same goal distribution behind the 1X2 forecast, with progressive depth instead of a decorative second guess |
| 🧾 | **Score after full time** — write a linked scored or voided successor | Outcome, assigned probability, log loss, Brier, or a real void reason |
| 📈 | **Keep a forward ledger** — aggregate genuine pre-kickoff seals separately from backtests | A calibration record that starts small because history is not available on back-order |
| 🛡️ | **Open Trust Center** — verify a proof, back up the forecast ledger, or checkpoint it | Structured local verification, recoverable allowlisted archive/restore, data-application receipts, and a local hash chain whose limits stay visible |
| 🗒️ | **Read the programme evidence** — venue-aware form timelines and streaks, fitted team style, guarded goal timing, head-to-head features, and competition/team records | Source-backed evidence separated into competition context, like-for-like team comparisons, and team-specific lanes, with sample/freshness guards and coincidences quarantined |
| 🏆 | **Read the match's history** — club comeback/lead records from recorded half-time scores, plus a trophy-and-awards shelf on exact FIFA World Cup fixtures | Source-backed context with visible sample limits and as-of filtering, never a second forecast engine |
| 🤖 | **Enable the AI Analyst Read** *(optional)* — use a local Ollama/llama.cpp model or bring a cloud key; optionally research a Wikimedia page or entity you explicitly select | A cited synthesis that connects engine-owned evidence without authoring a number. Research captures exact text, URL, retrieval time, and hash into the correction-review lane; search only discovers candidates and never makes a fact authoritative |
| 👓 | **Switch Casual / Expert** | A concise editorial read or visibly deeper model values, market rows, sources, seal, provenance and score-matrix detail — same numbers, different depth |
| 🖥️ | **Run locally** — source web app or Tauri desktop shell | A private workbench with no account, ads, or hosted forecasting backend |

<p align="center">
  <img src="docs-site/public/screenshots/transfer-desk.png" alt="Golavo Transfer Desk before an explicit provider fetch, showing exact club selection, foreground-only access, and the payment evidence boundary" width="920">
</p>

<p align="center">
  <sub><strong>Foreground only.</strong> The page does nothing on open or club selection; live rows require the installed app, a separately enabled capability, and the user's own provider access.</sub>
</p>

<details>
<summary>&nbsp;📋&nbsp; The full capability and status list</summary>

<br>

| Area | What exists today |
| --- | --- |
| **Forward forecasting** | Men's senior full internationals and fixtures in the five pinned 2026–27 domestic schedules can be sealed before kickoff. International results score from retained snapshots; club results require two agreeing sources and otherwise remain pending. |
| **Historical evaluation** | Internationals plus the men's top-5 European leagues, modeled independently over accepted completed seasons |
| **Artifacts** | Versioned JSON contracts for forecasts, evidence bundles, facts, and AI narration; canonical payload hashes, source snapshot ids, and downloadable portable verification proofs, an in-app verifier, and local hash-chained checkpoints |
| **Models** | Climatological baseline, Elo ordinal-logit, independent Poisson, time-decayed Dixon–Coles, and bivariate Poisson; no permanent champion declared |
| **Exact scores** | Goal-based seals include the coherent score grid they already imply, including an explicit high-score tail |
| **Match Cockpit** | On-demand analysis for **any** indexed match at the seal's own `kickoff − 1s` cutoff: a **Replay** or **Preview** arranged as six programme chapters. Casual keeps the essential story; Expert exposes fitted model internals, complete market rows, source proof, and the coherent score grid — machine-checked leak-safe, never averaged |
| **Navigation** | Games-first home (recent + upcoming rails, offline), text-safe mobile destinations, history-aware return to the exact Matchday card, Leagues browse hub, and a Model Lab that holds Track record, Backtests, Methodologies, and the sealed-forecast list. Old `#/ledger` and `#/eval` links redirect into the Lab |
| **Conditions Snapshot** | Read-only rest and travel context from the local index plus pinned GeoNames and Natural Earth side tables. City resolution is exact-name and country scoped; stadium remains unknown without a stadium-level source. Eligible upcoming fixtures can opt into an Open-Meteo forecast that is retained only when fetched before kickoff. Labeled “Context, not a model input.” |
| **Tournament / Season outlooks** | The World Cup four-team bracket is exactly enumerated per voice. Five domestic standings rule sets run 10,000 seeded simulations only after a complete, gap-free schedule certificate. A conditional run can apply 1–12 unique future results together, compares engine-produced values with the verified outlook, and never enters the seal ledger or model inputs. |
| **World Cup history archive** | Women's 1991–2019 and men's 1930–2022 tournament records, pedigree, final fours, and awards from the isolated, pinned Fjelstul CC-BY-SA-4.0 pack. The archive is descriptive only and cannot train, forecast, simulate, or seal. |
| **Historical team research** | Seven isolated CC-BY-4.0 competition-era artifacts cover 1,941 Pappalardo/Wyscout matches and 3,251,294 events. These artifacts contain team aggregates only. |
| **Match Debrief** | From the empty match directory, open **Brighton v Manchester United · 2018 debrief** and choose **Generate debrief**. Switch teams, compare central entries or explore individual players by half. The CC BY samples cover the final six league matches each for [Liverpool](packs/wyscout-liverpool-2018/ATTRIBUTION.md), [Brighton and Manchester United](packs/wyscout-clubs-2018/ATTRIBUTION.md) in 2017/18. Raw events and player IDs stay out of Golavo. |
| **Your Call / My Season** | Kickoff-locked score picks with SHA-256 integrity, durable local storage, five deterministic rivals, 3 / 1 / +1 scoring, standings, history, filters, cumulative points, and streaks |
| **My Teams** | Exact competition-and-team local favorites for the five supported domestic leagues, with current/projected points, like-for-like local change notes, a five-match importance-labelled run-in, live follow/pick routing, portable preference preview, and fail-closed rename/promotion handling. |
| **Team dossiers** | The dedicated exact-identity reading keeps the observed record, the complete available model-voice set, and competition-scoped ratings/strength/workload/run-in context visibly separate. A missing voice identity withholds the whole comparison; reading the dossier never loads or settles pick records. |
| **Approved-source refresh** | Consent-gated manual, launch, and while-open checks across eight fixed repositories: martj42, World Cup/football JSON, and five country Football.TXT sources. Current domestic schedules/results activate only from exact allowlisted paths after validation; failures keep the last-known-good generation. Checksummed local application receipts retain explicit secondary-append gap reporting in Trust Center. |
| **Followed matches** | Local follow/unfollow, targeted source checks, deduplicated kickoff/venue/score/settlement history, a bounded recent-update inbox, static exact-time calendar export, and optional desktop notifications. No account, cloud sync, daemon, Login Item, or LaunchAgent. |
| **Forward calibration** | Real sealed→resolved chains stay separate from backtests. Predeclared competition/model-family cuts are held back below 30 scored seals; reliability needs 100 seals and three populated bins of at least 20, and remains descriptive rather than comparative. |
| **Forecast-ledger archive** | Checksummed export, preview, named conflict confirmation, durable recovery journal, retained pre-restore backup, and an explicit allowlist limited to forecasts, picks, followed-match state, and a verified head-reachable checkpoint chain when present. Preview rehearses that chain in a disposable ledger; legacy archives remain readable. Browser team favorites, credentials, providers, overlays, weather, research captures, refresh generations, and caches are excluded. |
| **License-isolated overlay** | OpenLigaDB Bundesliga 1/2/3, DFB-Pokal, Premier League 2026–27, and current Frauen-Bundesliga (`ffb1`) context is optional, ODbL-attributed, display-only, stored under a separate overlay root, and removable. Exact source identities are used without fuzzy or automatic CC0 merging. |
| **Match Study Desk** | Separate deterministic model voices plus exact score-matrix lenses for likely score, over/under 2.5, BTTS, and home/away clean sheets. `1 / probability` is labelled a model-implied mathematical equivalent with no margin, market movement, ranking, or recommendation. Scorer, corner, and card forecasts stay explicitly unavailable without approved historical corpora and target-specific models. |
| **Outside signals** | Sportmonks Football API v3 is optional, paid BYOK, and foreground-click-only. Top-five domestic and all day-precision matching requires exact competition/season scope and exact normalized teams with distinct numeric provider ids; other matches require exact teams and kickoff and never receive Player Lens. Top-five Player Lens preserves provider player/lineup/metric identities and missingness; completed fixtures use final-stat fetch/refresh wording. Responses remain in memory and cannot enter model inputs, verdicts, seals, settlement, calibration, scoring, AI evidence, or exports. No logos, bookmaker links, affiliate tracking, advice, or bet placement. |
| **Selected-match player dossiers** | A player row in the already-fetched Player Lens can open an exact-provider-identity reading for that fixture only. It groups supplied match values with their metric-type ids and keeps the response in memory; it is not a career profile, form series, ranking, Golavo assessment, model input, AI evidence, or export. |
| **Transfer Desk** | A separately enabled Sportmonks capability resolves one top-five club through an exact fixture/team identity, then reads at most four pages of 50 provider transfers from the preceding 365 days. Arrivals/departures, IDs, date, completion and free-text amount remain attributed and no-store; partial coverage is visible. Currency, installments, add-ons, sell-ons, agent fees, training rewards and conditional consideration remain unavailable. |
| **Corrections** | Local append-only proposals for fixtures, kickoff, aliases, venues, and scores. Evidence and source URL are mandatory before validation; conflicts fail closed; exports require an explicit final action. Nothing enters packs, training, calibration, or seals. |
| **Workbench** | Match cockpit, forecast detail, historical Backtests, forward Track record, discoverable keyboard-focusable wide tables, provenance, scored/voided/superseded states, Casual and Expert presentation, forecast readiness, verified-generation probability diffs, revision-pinned venue reference facts, deterministic history support, and focus-safe reading-comfort themes |
| **Facts** | Pre-registered deterministic templates; sample/freshness/base-rate guardrails; competition context, direct team comparisons and team-specific records separated; coincidences capped and quarantined |
| **Evidence research** | User-selected capture from permissioned Wikimedia pages and entities, deterministic parsing before optional local AI fallback, immutable quote/hash receipts, cancellation/resume, and direct routing to the untrusted correction queue. DuckDuckGo HTML search is disabled. |
| **AI Deep Read** | Implemented, off by default, and additive; local Ollama/llama.cpp and BYOK reads pass schema, citation, numeric-whitelist, grounding, and betting-language guards that fail closed to deterministic analysis only |
| **Desktop** | Tauri 2 shell supervising a PyInstaller/FastAPI sidecar on an ephemeral loopback port with a fresh per-launch token |
| **Distribution** | macOS DMG and Windows MSI/EXE builds, signed updater payloads, signed aggregate checksums, and signed active pack manifests; OS signing/notarization still gated on real credentials |
| **Not yet shipped** | Confirmed-lineup/model-input data adapters, live event feeds, cups, leakage-safe historical weather forecasts, optional external checkpoint anchoring, OS-signed/notarized installers |

</details>

<p align="center">
  <img src="docs-site/public/screenshots/world-cup-history.png" alt="Golavo World Cup lab showing the women-first tournament history archive, source boundary, pedigree table, final four, and player awards" width="920">
</p>

<p align="center">
  <sub><strong>History beside history.</strong> Women’s and men’s records share one explicit source boundary and never become prediction inputs.</sub>
</p>

## The rule of the room

**The statistical engine owns every number.** Not the interface. Not the prose. Not
the AI wearing a very confident scarf.

| | Statistical engine | Optional AI layer |
|---|---|---|
| **Owns** | The verdict, probabilities, expected goals, score matrix and evaluation metrics | Explanations and possible scenarios |
| **Receives** | Pinned, typed local data | A deterministic evidence bundle with exact allowed numbers and sources |
| **May** | Recompute an exploratory analysis from the same typed, cutoff-safe inputs | Cite facts, connect the evidence, and — only if you opt in — extract candidates from source text you explicitly selected |
| **May never** | Hide a failed seal or rewrite history | Invent, adjust, override, or loosely paraphrase an engine number |

The **Commentator's Notebook** sits between statistics and prose. Its fact templates
are deterministic and source-backed; a machine-checked dependency rule prevents them
from importing forecast, model, or calibration writers. Coincidences are welcome in
the pub. They do not get a key to the model.

AI is **off by default**. In the v0.21.0 candidate, the read shows an **engine pick**
only when the match analysis or sealed forecast has a clear leader. The optional
AI explains the evidence and possible scenarios.
Every claim must survive schema validation, source checks, an exact numeric whitelist,
quote grounding where required, and a betting-language filter. A failed response becomes
`local_only`; the deterministic analysis carries on untouched.

Turning on **match research** is separate and off by default. Discovery is restricted to
Wikimedia pages and entities, and capture starts only after you explicitly select one. Golavo captures exact source
text, URL, retrieval time, and a content hash; deterministic parsers run before optional
local AI fallback. Every extracted value remains an untrusted candidate in the correction
queue until you review it. DuckDuckGo HTML scraping is disabled, and discovery never makes
a fact true.

<details>
<summary>&nbsp;🦙&nbsp; Run Fast and Deep locally with Ollama — no terminal required</summary>

1. Open **Settings → Local intelligence**. The setup guide is visible even while AI is Off.
2. Install and open [Ollama for macOS](https://ollama.com/download/mac), then choose
   **Check again**. Golavo talks only to Ollama on this Mac.
3. Download the recommended **Fast** model (`llama3.2:latest`, about 2.0 GB) or
   **Deep** model (`gemma4:12b-it-qat`, about 7.2 GB) inside Golavo. Progress and
   cancellation stay in the app; selecting a model enables Local · Ollama automatically.

The same guide is available beside the AI controls on a match. Nothing downloads until
you click, and installing a model never uploads match data. See the full
[local model guide](https://udhawan97.github.io/Golavo/ai/providers/#set-up-ollama-inside-golavo).

</details>

<p align="center">
  <a href="docs-site/public/assets/golavo-intelligence-boundary.svg"><img src="docs-site/public/assets/golavo-intelligence-boundary.svg" alt="Who controls a Golavo forecast: the local deterministic engine makes every number, evidence adds sourced context, and optional AI may explain but cannot edit the sealed forecast" width="980"></a>
</p>

More detail: [Local Intelligence](https://udhawan97.github.io/Golavo/local-intelligence/) ·
[AI providers and guards](https://udhawan97.github.io/Golavo/ai/providers/) ·
[Fact & Coincidence engine](https://udhawan97.github.io/Golavo/methodology/facts/)

## How a forecast earns the right to exist

<p align="center">
  <a href="docs-site/public/assets/golavo-forecast-lifecycle.svg"><img src="docs-site/public/assets/golavo-forecast-lifecycle.svg" alt="Golavo's six-step forecast lifecycle: collect, prepare, predict, lock before kickoff, score with a newer source snapshot, and learn through forward calibration without rewriting the original seal" width="980"></a>
</p>

1. **Retain the source state.** A refresh writes a new pack; old packs stay put.
2. **Normalize and fit chronologically.** Future matches are not allowed to wander
   into the training room wearing a fake moustache.
3. **Pass the seal gate.** Data state ≤ seal time, seal time &lt; kickoff proxy,
   training rows ≤ cutoff, target fixture still scheduled.
4. **Write the claim.** Probabilities, score matrix, model metadata, source ids, and
   canonical payload digest become one `ForecastArtifact`.
5. **Wait for a newer source state.** No result is invented because everyone is impatient.
6. **Write a successor.** Score it, or void it with a reason. Never edit the seal.
7. **Update forward calibration.** Genuine seals only; historical backtests stay in
   their own dressing room.

Most source rows publish dates without a verified UTC instant, so Golavo marks them
`kickoff_precision=day` and uses 00:00 UTC on match day as a conservative proxy. Rows with
a pinned exact UTC kickoff—including the 2026 World Cup overlay and certified domestic
schedule rows—use `kickoff_precision=exact`; naive venue-local clocks are never relabeled
as UTC. At runtime, a local seal must pass the cutoff and leakage gates above. Its canonical
digest proves byte integrity, but neither the bytes nor a local checkpoint proves creation
time. Independently publishing a digest or artifact before the declared cutoff can add
external timing evidence; publication is optional and never happens automatically.
Retrospective seals against retained source states remain test artifacts, not forward calls.

## Coverage — no dramatic hand-waving

Golavo's **forward** surfaces are men's senior full internationals and the five pinned,
2026–27 domestic schedules. A fixture can support a preview even when missing results pause the season outlook. The domestic loop is deliberately
bounded: schedule rows provide fixture identity and cutoff timing, while training still
uses only accepted completed history. It is not a claim of a continuously updating live
club feed, and automatic club grading stays pending until two independent result sources
agree. The three UEFA club competitions remain historical browsing and competition-local
analytics surfaces. Every competition is modeled independently; there is no
cross-competition strength calibration.
Lineups, injuries, corners, xG, and proprietary feeds are not quietly inferred from
vibes.

Display context is separate from match rows and models: GeoNames CC BY 4.0 provides a
pinned city-country lookup (1,571 of 2,215 indexed pairs resolved by unique exact primary-name matching), and
Natural Earth v5.1.1 provides the public-domain offline basemap. Missing places, travel
origins, local times, and stadiums render as unknown rather than being guessed.

| Scope | Accepted results coverage | Deeper event data | Product use |
|---|---|---|---|
| **Men's senior full internationals** | Pinned `martj42/international_results` CC0 snapshots | Goalscorers/shootouts present but not modeled; former names consumed | **Forward seal→score** + historical evaluation |
| **English Premier League** | 34 clean seasons, 1992-93→2025-26 | Not in accepted pack | Historical evaluation + bounded 2026–27 sealing; two-source grading |
| **La Liga** | 13 clean seasons, 2012-13→2025-26 | Not in accepted pack | Historical evaluation + bounded 2026–27 sealing; two-source grading |
| **Bundesliga** | 63 clean seasons, 1963-64→2025-26 | Not in accepted pack | Historical evaluation + bounded 2026–27 sealing; two-source grading |
| **Serie A** | 12 clean seasons, 2013-14→2025-26 | Not in accepted pack | Historical evaluation + bounded 2026–27 sealing; two-source grading |
| **Ligue 1** | 10 clean seasons, 2014-15→2024-25 | Not in accepted pack | Historical evaluation + bounded 2026–27 sealing; two-source grading |
| **UEFA Champions League** | 6 complete main-competition editions, 2020-21→2025-26 | Not in accepted pack | Historical browsing + competition-local strength/rest analytics |
| **UEFA Europa League** | 5 complete main-competition editions, 2020-21→2024-25 | Not in accepted pack | Historical browsing + competition-local strength/rest analytics |
| **UEFA Conference League** | 4 complete main-competition editions, 2021-22→2024-25 | Not in accepted pack | Historical browsing + competition-local strength/rest analytics |

A season enters the clean set only through the audit gate: 2025-26 passes for four of the
five leagues, and Ligue 1's does not because one fixture was cancelled. UEFA qualifiers are not bundled,
and historical results do not imply a complete future schedule. Free access is not the same as
lawful open data, and a filename is not a provenance strategy. Read the
[coverage audit](docs/handoff/openfootball-audit.md) or the
[data-source guide](https://udhawan97.github.io/Golavo/data/coverage/) for the
season-by-season verdicts.

## Download or run locally

Choose one of three local-first paths. The
[website download section](https://udhawan97.github.io/Golavo/#gv-install-title)
detects macOS or Windows and links directly to the matching installer in the newest
stable release.

| Run Golavo as… | Platforms | Start here |
|---|---|---|
| **Local browser UI** | macOS, Windows, Linux | [Browser setup](https://udhawan97.github.io/Golavo/build-from-source/) |
| **macOS desktop app** | Apple Silicon | [Download the latest DMG](https://github.com/udhawan97/Golavo/releases/latest) |
| **Windows desktop app** | x64 Windows 10/11 | [Download the latest EXE or MSI](https://github.com/udhawan97/Golavo/releases/latest) |

The desktop links install the newest stable release. Trust Center restore/checkpoint
mutations and OS-keychain provider setup require the installed desktop app's private
launch token; the local browser path remains available for read-only source exploration.

The macOS and Windows downloads include Golavo's signed in-app updater. After you opt
into automatic checks, the app asks GitHub once a day and shows an in-app notification
when a newer stable release is available. Downloads and installation still require an
explicit click; **Settings → Updates** also provides a manual check at any time.

### Run locally in your browser

Requires Python 3.12+ and Node 22+.

```bash
git clone https://github.com/udhawan97/Golavo.git
cd Golavo
cp .env.example .env      # optional; local forecasting needs no key
make setup
make dev
```

Golavo starts the local API and UI together, then opens `http://127.0.0.1:5173`.
Press `Ctrl+C` to stop both. Use `python scripts/dev.py --no-open` to skip opening
a new tab. On Windows without `make`, the
[browser setup guide](https://udhawan97.github.io/Golavo/build-from-source/#windows-powershell-without-make)
includes native PowerShell commands.

> [!TIP]
> No AI key is required. In fact, no AI is required. The numbers will cope.

### Desktop app

Use the platform-aware download buttons on the [Golavo website](https://udhawan97.github.io/Golavo/#gv-install-title),
or browse [GitHub Releases](https://github.com/udhawan97/Golavo/releases). To build an
installer yourself:

```bash
packaging/build.sh aarch64-apple-darwin      # macOS → DMG + app
packaging/build.sh x86_64-pc-windows-msvc   # Windows → MSI + EXE
```

Outputs and per-target `SHA256SUMS-<target>` files land in `packaging/out/`.
These builds are **OS-unsigned**: macOS requires right-click → **Open** on first
launch; Windows requires **More info → Run anyway**. That warning is the
operating system accurately describing the missing certificate, not Golavo
asking you to lower your standards.

**Updates are a different story**: from the first updater-enabled release
(v0.2.1) the desktop app updates itself in-app — consent-first daily checks
(off until you say yes; the local-first promise holds), cryptographically
signed and verified downloads, a ledger backup before every install, and a
health-checked first boot that restores the backup and explains itself if the
new version can't start. Installs of v0.2.0 and earlier predate the updater:
update from them with one manual download. OS signing and notarization remain
gated on credentials the project does not yet hold — Golavo would rather show
an honest warning than cosplay as a notarized release. See
[Installation](https://udhawan97.github.io/Golavo/installation/) and
[Updates & rollback](https://udhawan97.github.io/Golavo/updates-rollback/).

## Privacy

Golavo is local-first by architecture, not by a privacy toggle hidden under seventeen
cookie banners.

- 🖥️ **Forecasting runs locally.** Core computation and normal API reads use files
  already on your machine.
- 👤 **No account.** There is no hosted Golavo user database because there is no
  hosted Golavo backend.
- 📡 **No telemetry or ads.** The workbench has nothing useful to tell an analytics
  company, and no analytics company has been invited.
- 🔄 **Data sync is explicit.** Building a new source pack uses the network and records
  the source, ref, license, retrieval time, and hashes.
- 🤖 **AI is explicit.** Local models stay on loopback. Cloud AI uses your own key only
  after you choose it; the key stays in environment/Keychain handling and is never
  written into artifacts, prompts, logs, caches, or responses.
- 📡 **Outside signals are explicit.** Sportmonks stays off until you accept its
  disclosure and add your own token. A provider request occurs only when you click on
  a match; it sends that fixture's date/team names, keeps derived display values in
  memory only, and cannot change or grade a Golavo forecast.
- 🔐 **The desktop sidecar stays private.** It binds to an ephemeral `127.0.0.1` port
  behind a fresh per-launch token and dies with the app.

> The short version: Golavo does not know who you are. Your centre-back may still
> know exactly what you shouted at the screen.

## Under the hood

*For developers, researchers, contributors, and people who read model cards for fun.*

| | |
|---|---|
| **Core** | Python 3.12+ · pandas · NumPy · SciPy · PyArrow/Parquet |
| **Models** | Climatology · Elo ordinal-logit · independent Poisson · time-decayed Dixon–Coles · bivariate Poisson |
| **API** | FastAPI sidecar · typed forecast/facts/evaluation/calibration reads · narrow append-only and local-state mutation routes · optional guarded narrative endpoint |
| **Interface** | React · TypeScript · Vite · hand-rolled SVG reliability and score-matrix views |
| **Desktop** | Tauri 2 / Rust supervisor · PyInstaller sidecar · ephemeral loopback token |
| **Artifacts** | Versioned JSON schemas · canonical SHA-256 payloads · retained source manifests |
| **Evaluation** | Chronological folds · log loss primary · Brier · ECE · RPS · forward calibration kept separate |
| **Docs** | Astro + Starlight on GitHub Pages |
| **Distribution** | GitHub Actions · unsigned DMG / MSI / EXE · checksums · signing-capable gated path |

<p align="center">
  <a href="docs-site/public/assets/golavo-system-architecture.svg"><img src="docs-site/public/assets/golavo-system-architecture.svg" alt="How Golavo works for users and developers: the desktop shell starts a private local service, React presents read-only views, FastAPI serves validated contracts, and the deterministic Python core owns every forecast number while optional AI stays outside" width="980"></a>
</p>

The packaged request path is deliberately boring:
**Tauri webview → token-protected FastAPI sidecar → deterministic core → local artifacts**.
Boring is excellent when the alternative is “the AI changed 47% to 51% because it felt
momentum in the second paragraph.”

<details>
<summary>&nbsp;📁&nbsp; Project layout</summary>

<br>

```text
core/       Python modeling library — ingest, models, artifacts, evaluation, facts, evidence
server/     FastAPI app — local routes and the optional AI gateway
ui/         React + TypeScript Forecast Audit Workbench
desktop/    Tauri 2 shell — sidecar lifecycle, runtime bootstrap, gated updater
packaging/  PyInstaller + Tauri bundle scripts and checksums
packs/      pinned data packs, manifests, licenses, retained snapshot registry
data/       typed tables, real forward artifacts, and audit records
docs/       contracts, ADRs, source audits, and implementation handoffs
docs-site/  Astro + Starlight product documentation
scripts/    provenance, artifact, release, and sourcepack validation
```

</details>

<details>
<summary>&nbsp;🔨&nbsp; Build, test, and validate</summary>

<br>

```bash
make setup
make test
make lint
make validate
make build
```

The release path freezes the sidecar, builds the UI, bundles the platform app,
emits checksums, and only enables signing/updating when the required secrets are
actually present. The architecture guide documents the full route map, lifecycle,
failure behavior, and trust boundaries.

</details>

Read the [architecture guide](https://udhawan97.github.io/Golavo/architecture/) ·
[prediction methodology](https://udhawan97.github.io/Golavo/methodology/prediction/) ·
[model cards](https://udhawan97.github.io/Golavo/methodology/model-cards/) ·
[prediction ledger](https://udhawan97.github.io/Golavo/prediction-ledger/)

## Methodology — humility, but with equations

Golavo evaluates five deterministic candidates on chronological folds. Log loss is
primary; Brier, ECE with reliability bins, and RPS provide the supporting argument.
On the accepted historical folds, every candidate beats the climatological baseline
on log loss, but the best family varies. No permanent champion has been crowned.
Football has seen enough managers appointed after three good matches.

Forward evidence has its own Ledger view and API. Real seals are scored after full
time and added to running calibration; historical folds never sneak into that count.

> [!NOTE]
> Golavo does **not** claim that AI, deep learning, head-to-head trivia, or a
> “new-manager bounce” improves accuracy without forward evidence. A compelling
> anecdote is still just an anecdote in a nice jacket.

## Roadmap

Golavo is useful today and nowhere near finished. A roadmap is a direction of travel,
not a legally binding promise made to a spreadsheet.

The packaged v0.20.0 product includes the deterministic engine, historical top-5 league
backtests, the international forward seal→score loop, desktop apps with signed in-app
updates, approved-source refresh, the optional ODbL-isolated OpenLigaDB overlay,
including current Frauen-Bundesliga display context, the women-first World Cup history
archive, followed matches, local correction review, evidence-bound research, optional guarded AI,
deterministic explanation surfaces, the Commentator's Notebook, exact-score grids, Match
Cockpit with the Match Study Desk, Model Lab, My Season, My Teams, exact-time calendar
export, Trust Center proof/archive/checkpoint tools, backward-compatible checkpoint recovery
drills, data-application receipts, guarded calibration slices, and the bounded optional
Transfer Desk.

| Remaining workstream | What remains | Gate |
|---|---|---|
| **Live club continuity** | keep lawful schedules current beyond the pinned 2026–27 season and add a second independent result source for automatic grading | verified source licenses, complete coverage, cadence, cutoff semantics, and source agreement |
| **League Outlook continuity** | refresh future schedules only after they pass the complete schedule and result checks | lawful complete season state |
| **Observed match data** | optional verified lineups, injuries, xG, scorers, corners, and cups | lawful licensed source; typed provenance-safe adapters |
| **Distribution trust** | OS-signed Windows installers and signed/notarized macOS releases | real platform signing credentials and release-matrix validation |
| **External checkpoint anchoring** | decide whether an opt-in independent anchor adds enough value beyond local recovery | explicit provider/privacy/retention design, revocation, and proof that local-only operation remains complete |
| **Product reach** | persistent multi-match player profiles, manager dossiers, community packs, and i18n | source-specific review and isolation tests |

Entry criteria, kill switches, and the less photogenic details live in the
[full roadmap](https://udhawan97.github.io/Golavo/roadmap/).

## Contributing

Bug reports, model critiques, data-source audits, and focused pull requests are welcome.
Start with [CONTRIBUTING.md](CONTRIBUTING.md) and the
[Code of Conduct](CODE_OF_CONDUCT.md). If a change touches a model, bring a
chronological backtest. If it makes an accuracy claim, bring forward evidence.
If it adds “guaranteed lock,” bring an eraser.

Golavo code is Apache-2.0. Data packs carry their own licenses and must declare
provenance explicitly. No source, no ship.

## License

Golavo's code is available under the [Apache License 2.0](LICENSE). Data packs are
licensed separately: the vendored international and OpenFootball packs are
`CC0-1.0`, while the isolated Fjelstul World Cup history pack is
`CC-BY-SA-4.0`. Every accepted source family is free/open data; attribution,
isolation, and field-level decisions live in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md),
[NOTICE](NOTICE), and the [data-source guide](https://udhawan97.github.io/Golavo/data/sources/).

---

<p align="center">
  If Golavo rescued you from a prediction thread beginning with
  <em>“trust me, I watch a lot of football”</em>,
  <a href="https://github.com/udhawan97/Golavo/stargazers">star the repo</a>.<br>
  There is no telemetry, so stars are still the only applause the model can measure. ⭐
</p>

<p align="center">
  <sub>Built local-first, audited in public, and permanently aware that football may ignore the spreadsheet.</sub>
</p>

<sub>Golavo is not affiliated with, endorsed by, or sponsored by FIFA, UEFA, any league, club, or competition. Competition names are used factually to identify matches. No official logos, emblems, mascots, trophy imagery, crests, or kit designs are used.</sub>
