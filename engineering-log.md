# Engineering maintenance log

## 2026-12-26 — Verify each Windows read in display order

**IN_PROGRESS** · CAPO `T17747832247` continues P6b from
`47c948e43318387877ac9eee3e0bce2508e91273` on
`chore/verify-windows-17747832247`. Keep main and artifact 17747832247 frozen.

[MSI](https://github.com/udhawan97/Golavo/actions/runs/51925467196/job/160542319522)
produced both direct reads. The UI reached Refresh twice but the test
could not find the credit in a single text control. [NSIS](https://github.com/udhawan97/Golavo/actions/runs/51927094386)
reported a closed menu twice. Neither job verified the verdicts.

Run the isolated workflow and setup once for both installers. Use the
installed model cards in Settings, check both assignments and read the
whole Windows accessibility text in display order. Verify each model,
prompt and verdict before counting a read. Keep earlier service recovery
evidence separate. Retain v0.20.0 until all gates pass. See
[#174](https://github.com/udhawan97/Golavo/pull/174) for the outcome.

## 2026-12-26 — Confirm the Ollama menu selection on NSIS

**IN_PROGRESS** · CAPO `T17747832247` continues P6b on
`chore/verify-windows-17747832247` from
`82ca98ceb153097a78fab26800f12fd1accf34a1`.
The [NSIS check](https://github.com/udhawan97/Golavo/actions/runs/51925467196/job/160542319728)
found the provider control but timed out looking for its Ollama option.
The cause is unknown. No model read started.

Constrain the workflow, setup and PowerShell probe to one fresh NSIS VM.
Focus the control and confirm its state before selecting Ollama. Reopen
once only if it collapsed. Keep the same time limits, signed candidate
and separate MSI evidence. Record the result on [#174](https://github.com/udhawan97/Golavo/pull/174).
Hold publication at v0.20.0 while any gate is open.

## 2026-12-26 — Separate model load time from Windows read time

**IN_PROGRESS** · CAPO `T17747832247` resumes P6b after the
[previous two jobs](https://github.com/udhawan97/Golavo/actions/runs/51917860081)
missed both installed verdicts. The prior claim was released on
[#174](https://github.com/udhawan97/Golavo/pull/174). The test branch
`chore/verify-windows-17747832247` starts at
`cdac4c8fe1de564f9cc4bc807499dc75f08f116c`. Keep the signed installers
from `a180073f1a8d92101820ce17ef7921e4882afc08` unchanged.

Run the one-use workflow and setup script on two fresh Windows VMs.
The PowerShell test loads each model without sending the match, then
times the installed UI. The Python check uses a separate ledger and
the resident model, which may reuse a prompt prefix. Cancel only after
the timed reads. Keep the app deadlines and all six open cases. A warm
result applies only to that configuration. Keep this branch out of main.
Record the final evidence and decision on #174. On failure keep v0.20.0.

## 2026-12-26 — Exercise local AI on both Windows installers

**IN_PROGRESS** · CAPO `O17747832247` resumes P6b after the previous
[handoff](https://github.com/udhawan97/Golavo/pull/174) released its claim.
Use `chore/verify-windows-17747832247` from
`b19a2f239b5132f4e997b5bb510c1b2841c96079` only. The source remains
`a180073f1a8d92101820ce17ef7921e4882afc08`.

The owner requested a one-time Ollama setup on two free disposable
Windows VMs. Verify the runtime and both public models before the offline
test. Check unavailable service, recovery, cancellation, fresh Fast and
Deep results, and both verdicts on each installed package. Keep the
checks separate if a read fails. Do not merge this branch or publish
without full acceptance. See the linked handoff for the final decision.

## 2026-12-26 — Check the installed Windows app on two disposable machines

**IN_PROGRESS** · CAPO `W17747832247` continues P6b for
[#174](https://github.com/udhawan97/Golavo/pull/174) on
`chore/verify-windows-17747832247` from
`a180073f1a8d92101820ce17ef7921e4882afc08`.
[Both installer drills](https://github.com/udhawan97/Golavo/actions/runs/51531056398)
checked upgrades and rollback. We still need evidence from the installed
controls and models. Two four-role plan rounds called for a real control
after launch, separate engine timings and a check of the full AI verdict
for Aston Villa against Leeds in each mode.

Run only the test branch against artifact `17747832247`. Do not merge it.
Keep v0.20.0 current and leave incomplete cases open. Read the linked PR
for the final job results, remaining gates and claim status.

## 2026-12-23 — Keep the engine pick consistent in AI reads

**IN_PROGRESS** · CAPO `6FGvdX` continues P6b on `fix/engine-verdict`
from `e8b0233bf6fa223355532d81c3bb1926a277f72f`.
[#170](https://github.com/udhawan97/Golavo/pull/170) and
[#173](https://github.com/udhawan97/Golavo/pull/173) merged. The
[staged build](https://github.com/udhawan97/Golavo/actions/runs/51506607029)
passed both Windows installer drills but failed Mac acceptance. For Aston
Villa against Leeds, the engine picked Villa while the Fast read displayed
“Draw” as verified. A valid citation cannot prove that a sentence agrees
with the engine.

Two four-role plan rounds covered the shared AI header, both callers,
citations, tests and documentation. Require one engine pick or none on
fresh and cached reads. Keep the failed build out of promotion. See the
linked PR handoff for tests, integration and claim status. Keep v0.20.0
public and revert source through review if necessary. After integration
freeze a new candidate and repeat [native acceptance](packaging/RELEASE_ACCEPTANCE.md)
on all four packages, recording the main verdict and entire AI header
together for Fast and Deep.

## 2026-12-23 — Restore the pinned release environment

**IN_PROGRESS** · CAPO `6FGvdX` continues P6b on `fix/release-python-runner`.
[#170](https://github.com/udhawan97/Golavo/pull/170) merged at
`38436a5de46a07411a678ad7804824e93eda928f`. All 18 main checks passed.
The [first stable dispatch](https://github.com/udhawan97/Golavo/actions/runs/51496970284/job/159146106147)
stopped before packaging. Ubuntu 26.04 lacked Python 3.12.10 x64.
The [Python manifest](https://github.com/actions/python-versions/blob/955bee08215d4a64ebeed41119915bb55c1af231/versions-manifest.json)
lists a build for 24.04. Pin the three Linux release jobs and test their
runner labels in the release policy. Keep the frozen runtime and native gates.

After merge, verify Python setup in all three jobs on a fresh stable dispatch.
Bind both inventories to the new SHA. Keep v0.20.0 public until acceptance.
Revert through review if needed. The #170 handoff links the repair, verification
results and final claim disposition.

## 2026-12-23 — Stage the next desktop candidate

**IN_PROGRESS** · CAPO `6FGvdX` resumes [#170](https://github.com/udhawan97/Golavo/pull/170)
on `test/staged-windows-updater` from `d19bea15a6bc080f418b6d929b155efcdd64f8a9`.
P6b combines the Windows installer checks with main
`72f3c06963810f2b20a4dab2a3c1ed618ac148e4`. The only conflict was this log.
Keep the earlier entries below. Two four-role plan rounds covered the merge
and the v0.21.0 source candidate. The old Mac job was canceled before
assignment. Require fresh hosted checks at the new head.

The v0.20.0 tag already exists. Keep its downloads and test new signed bytes
through the manual release workflow only after source gates pass. See
[release acceptance](packaging/RELEASE_ACCEPTANCE.md) for installer, local
model and recovery checks. Hold publication on missing evidence and retain
the previous installers and ledgers. Revert source through review if needed.
The linked PR records the exact candidate, results, next step and claim release.

## 2026-12-23 — macOS startup on PR #172

**IN_PROGRESS** · CAPO `Ur5v45` resumes `feat/premier-league-gameweeks` at
`c70c9a7cec35572cd26aff91231ff77b12035e58` against main
`62a0a0d3379cdeb888a9afbaebfa70afaac5130c`. Two four-role plan rounds
covered P2/P4 startup, the frozen runtime, signature isolation and the startup
screen. The previous one-file build exceeded the unchanged 30 s smoke budget
under load. Measure launch to health, index and first analysis separately.
Keep existing data, updater signatures and the Windows one-file layout intact.
The P4a failure test restored the engine with the focused retry button, but
stopping it after startup left “Live” beside “Load failed” in the league view.
The same claim covers the source label and read guidance in `ui/src/lib/api.ts`
and `api.test.ts`. Check both alerts, Settings and the desk after reopening.
Candidate review reproduced a missing-signature failure in the new Mac layout.
Include the linked packs directory in `ingest/snapshot.py` and test bundled
and external paths in `test_pack_signatures.py` before integration.
The [delivery PR](https://github.com/udhawan97/Golavo/pull/172) records final
evidence, remaining gates and claim release. Revert this slice through review
if runtime integrity, startup or installer collection regresses.

## 2026-12-23 — Premier League results and match reminders

**IN_PROGRESS** · CAPO `gPZlDs` on `feat/premier-league-gameweeks` from
`62a0a0d3379cdeb888a9afbaebfa70afaac5130c` (released version 0.20.0).
Owner-prioritized P3/P4. Two four-role plan rounds covered the original work
and two more covered the expanded scope before implementation. The linked
delivery PR is the record for the final SHA, review, CI and integration state.

- The owner extended the matchday work to gameweek and table views. Use the
  published round and existing match predictions. Avoid inferring a round from
  the date or blending model outputs. Two further four-role plan rounds covered
  these changes. The signed-off replacement starts from the identical tree of
  draft #171. Its hosted results belong to that earlier commit only.
- Two further plan rounds covered automatic gap checks and the research
  references. The default OpenLigaDB group hit a competition conflict on
  `ffb1`. First use now offers Premier League alone after explicit consent.
  A disposable automatic launch retrieved 380 fixtures with 159 final scores
  through Dec 20. Coverage remains display-only. Existing settings and stored
  data block the shortcut under the lifecycle lock.
- Safari showed eight previews and two short histories in gameweek 17. The
  initial phone checks exposed a wide rank column and a small settings link.
  Retesting the corrected views against the engine at 320, 375 and 1366 pixels
  passed. Check actual club name widths as well as page overflow. Selecting a model or view must reuse the
  round already loaded. Model Lab links the papers to held-out evaluation.
- July had zero 2026–27 results. The England repin supplies 60 through Oct 12.
  Rebuild exact kickoffs on refresh. Copying the old overlay put Villa–Leeds
  at 15:00 UTC instead of 12:30. A disposable replay counted 60 additions,
  verified a new seal and tested inbox deduplication and archive restore.
- On Dec 23 there were 100 gaps and 220 upcoming fixtures. Keep the season
  simulation held. Safari verified the speculative preview and both readings.
  The separate OpenLigaDB capture yielded 159 finished scores over 38 rounds.
  Polymarket matched the exact fixture. Kalshi via The Odds API has synthetic
  coverage only. Both comparisons stay out of predictions and settlement.
- The earlier candidate passed `make test`, `make validate`, `make lint`,
  byte-identical index rebuild, UI typecheck, build, 396 unit tests and
  168 browser checks. Recheck final results on the replacement PR.
  Reminder submission to a real OS and installer acceptance remain unverified.
  A full refresh still rejected 57 changed international scores. No replacement
  was activated. A clean England check matched the shipped reference.
- Review caught a restored pending reminder bypassing device checks and a
  spurious revision on the first successful bundle check. Regression tests
  reproduced both, plus malformed market prices and a league rollover conflict.
- P1 repair for the inherited docs audit failure on #171. Automatic npm repair
  retained both high findings and proposed a breaking Astro downgrade. Scope
  the two overrides to SVGO. Clean Node 22.24 and 24.18 builds produced identical
  pages and identical SVG selector output against each baseline. Three moderate
  findings remain. Remove the overrides once SVGO declares the patched selector
  dependencies and the same audit and parity checks pass without them.
- Next, verify the next CC0 England revision against existing results and
  examine the international discrepancies independently before activating a
  replacement. Keep software publication held for native acceptance and #170.
  The docs lock triggers a rebuild of the existing Pages site on merge.
  Roll back by reviewed revert, preserving user history and the last good index.

## 2026-12-21 — Staged Windows installer checks

CAPO HOIDVr · P6b prerequisite · IN_PROGRESS on `test/staged-windows-updater`
from `62a0a0d3379cdeb888a9afbaebfa70afaac5130c`. The previous drill exercised
published installers only. Reuse its two disposable Windows jobs and direct
updater driver to test signed candidate bytes before publication. Check both
jobs against the signed archive at each promotion gate. Keep full native
acceptance separate. Both four-role planning rounds preceded edits.

The baseline let a simulated promotion finish with missing installer evidence.
The new checks bind each install step to the run, source, baseline, artifact
and file digest. See [the procedure](packaging/RELEASE_ACCEPTANCE.md).
Use the linked PR for exact source and hosted results. Revert this slice by
reviewed PR if required and keep publication on hold. No release or model
download is part of the test change.

## 2026-12-18 — CAPO direct updates and startup

**IN_PROGRESS** · Run `8bTm62` resumes [#167](https://github.com/udhawan97/Golavo/pull/167)
on `fix/release-dependency-security` from `a3a6168e2446561b3b6b03f6e9fdbb6c94bdb76c`
against `1ff1965fe8badc5a0a8eee6dc4b3aaf195954260`. Both four-role plan
rounds preceded edits. The frozen sidecar exceeded the 30 s readiness budget.
Time cold startup and the first prediction separately. Verify the locked
updater without ZIP on disposable Windows NSIS and MSI installations, including
signature rejection, interruption, ledger preservation and manual rollback.
The PR records exact results and claim release. Revert by reviewed PR if needed.
Publication requires separate workflow review and native candidate evidence.

## 2026-12-18 — CAPO public failure reasons

**IN_PROGRESS** · Run `TymlnH-S` continues [#166](https://github.com/udhawan97/Golavo/pull/166)
on `fix/public-failure-reasons` from `eca1eaeabc9d911d89ef6afbea30732c66d23f23`.
Both four-role plan rounds preceded edits. The PR scan showed no findings,
but the full main scan traced exception text through successful payloads.
Seven synthetic probes and two authenticated notebook requests reproduced
the problem. Check the producers of season, notebook, tournament, trust,
archive and receipt messages, including replay from local state.

Preserve unavailable states, retry behavior, checkpoint blocks and committed
refresh or rollback outcomes. Use disposable fixtures and the full main scan
after integration. The delivery PR records the final evidence and claim.
Revert through review if necessary. No release or migration.

## 2026-12-18 — CAPO stable publication hold

**IN_PROGRESS** · Run `8bTm62-P` on `fix/hold-signed-release` from
`1ff1965fe8badc5a0a8eee6dc4b3aaf195954260`. The tag workflow undrafted
immediately after upload. Both plan rounds preceded changes. Keep release
packaging read-only, verify the accepted bytes and exercise failed and
uncertain writes without publishing. The delivery PR records final evidence
and claim status. Follow [native acceptance](packaging/RELEASE_ACCEPTANCE.md)
after source integration. Keep v0.20.0 current on any failure. Repair through
review without restoring automatic publication.

## 2026-12-18 — CAPO job identifiers and API errors

**IN_PROGRESS** · Run `TymlnH-S` on `fix/job-identifiers-and-api-errors`
starts at `a1cf9a1628dda25121b2115d776e420b62bea94a` from
[PR #162](https://github.com/udhawan97/Golavo/pull/162). Keep that delivery
separate and recheck the integrated tree before merging this repair.
Both four-role plan rounds preceded edits.

When the browser lacks UUID support, use Web Crypto or stop before sending
a job. Verify all three lanes and the failure UI. Keep internal exceptions
out of analytics, archive and rollback responses while preserving status,
access checks and recovery instructions. Verify provider references precisely
in the capabilities, weather and research tests. No data migration, provider
request, release workflow or model change. Revert through review if needed.
The delivery PR records the exact checks and claim disposition.

## 2026-12-18 — CAPO sidecar storage checks

**IN_PROGRESS** · CAPO run `jLto14` owns `fix/sidecar-storage-boundaries`
from `d9db40ace5b3d8ff5006d462bcbf51dae36f8871` for this security repair
ahead of P1. The coordinator confirmed the previous handoff closed and
checked for overlapping work. Both four-role plan rounds completed before edits.

Four disposable checks exposed gaps in handling ambiguous weather IDs and
linked files or directories. Scope covers the sidecar's storage helper, weather
store and refresh, pick drafts, research reader, forecast notebook routes,
their regression tests and this entry. Keep valid filenames, seal contents,
source attribution and atomic pick transitions unchanged. No data migration.
Revert the source patch through review if valid stores become inaccessible.
The original four checks and a second notebook entry point now have local
coverage. The focused API run passed 84 tests on Python 3.12.10.

The required docs audit also failed on the unchanged base. After two amendment
reviews the same claim covers only the UI and docs npm locks for the affected
build tooling. Verify clean installs, audits, UI tests, docs build and the
existing Pages deployment separately. Leave broader dependency upgrades to P1.
The first candidate checked resolved containment after inspecting the entry.
Move that check ahead of entry access with a normalized, separator-bounded
root, then retain independent link and resolved-parent checks. Verify both
the early rejection test and the new scanner results on each changed head.
[PR #162](https://github.com/udhawan97/Golavo/pull/162) records exact checks,
final review, integration, rollback conditions and claim disposition.

## 2026-11-08 — CAPO handoff and coordinator selection

- Queue: [Golavo scheduled update plan](docs/handoff/scheduled-update-plan-2026-10.md).
  Current phase remains **P1, READY for fresh remaining-family triage**. The
  Starlight 0.42.8 docs slice below is integrated; do not repeat it or infer
  that every P1 dependency family is complete. P2a follows only if fresh triage
  finds no actionable dependency family.
- Prospective coordinator: the existing Weekly CAPO automation's chat, selected
  after the owner's delegated choice; authenticated app metadata identifies it
  in the private ownership receipt. This handoff reserves `CLAUDE.md` routing, this log and its canonical
  queue to that chat's primary editor. Other runs retain proposed updates;
  ownership is cooperative, not a platform exclusion guarantee.
- This handoff starts from `5fd260ac9c4bf1e582304a4c41bb217a1620ff90` on
  `docs/capo-ownership-handoff-2026-11-08`. Two prospective plan-council rounds,
  four actual roles each, completed before these edits. The containing commit
  identifies this record; [the delivery PR](https://github.com/udhawan97/Golavo/pull/147) binds
  the final candidate SHA, candidate council, source/security checks, integration
  and explicit claim release. Those later gates are not asserted passed by this source snapshot.
- Earlier docs delivery: [PR #146](https://github.com/udhawan97/Golavo/pull/146)
  reviewed `2317f2398d19e5e91f11679cb2ae2e6ad233355d`, then integrated by signed-off
  squash `5fd260ac9c4bf1e582304a4c41bb217a1620ff90`; reviewed/integrated tree
  `f29f96a4d7ca448249fea97a165bf26b2dae5a5f` matched. Starlight rejected the obsolete
  `tagline`; removing it preserved the custom hero. Targeted npm-generated locks
  patched postcss-selector-parser 6.1.5 and fast-uri 3.1.9 after fresh advisories.
- Earlier verification: baseline failed at `cd681498`; clean install, zero
  Astro diagnostics, 28-page build, full docs audit with zero reported
  vulnerabilities, 58 local link/media targets, actual Safari headline/search/
  installation and supplemental settled 320/1440 WebKit checks passed. Two
  final-candidate council rounds were completed. All seven [source CI jobs](https://github.com/udhawan97/Golavo/actions/runs/42464677726)
  passed on the integrated SHA. These are scoped docs checks, not installed-app,
  physical keyboard, VoiceOver or whole-repository security acceptance.
- Historical security/process holds: [main CodeQL](https://github.com/udhawan97/Golavo/actions/runs/42464677541)
  passed three analyses but Rust initialization failed an upstream CLI download
  with HTTP 504. GitHub rejected its normal retry as non-retriable. Earlier
  pre-edit plan approval and exclusive-ownership evidence were not established;
  final review, this new coordinator and fresh handoff checks do not repair
  those historical omissions. Broader phase completion is not claimed.
- Earlier Pages delivery: [run 42464677762](https://github.com/udhawan97/Golavo/actions/runs/42464677762)
  succeeded on `5fd260ac`; all 108 artifact files matched public bytes and actual
  public Safari headline/search/clicked installation checks passed. This handoff
  changes only repository guidance; its paths do not trigger Pages. No new
  software tag, release or installer; latest actual release remains
  [v0.20.0](https://github.com/udhawan97/Golavo/releases/tag/v0.20.0).
- Preserve [PR #145](https://github.com/udhawan97/Golavo/pull/145): a preclosure
  check found its new 0.42.9 head `0115c7fa14bf49f565e73c0b7d796d9dac418c47`.
  The earlier redundancy proof no longer applies; no closure or branch deletion
  occurred. Freshly evaluate it and other P1 families through their own gates.
- Recovery/next action: complete this handoff's normal candidate review/checks
  and integration, then recheck P1 risk and existing PRs before selecting one
  ready family. Revert only this guidance through normal review if necessary.
  Preserve other worktrees and stop on drift; saved automation prompts,
  schedules, models, notification settings and security protections are unchanged.

## 2026-10-19

- Forward queue: [Golavo scheduled update plan](docs/handoff/scheduled-update-plan-2026-10.md).
- Planning baseline: `main` and live remote main at `6af0273568f21414cc9849ec4be036aec759863f`; latest release metadata reports v0.20.0. Baseline CI and Pages workflows succeeded; no new runtime or native acceptance is implied.
- Current phase: P1, READY for fresh dependency/PR triage. Select one evidenced family, reuse its existing PR, and verify source/release lock consistency. If nothing needs action, proceed to P2 Windows shell coverage.
- Subsequent queue: P2 platform coverage; P3 season rollover readiness; P4 recovery journeys; P5 conditional independent-source decision. P6 release evaluation may follow any complete useful slice.
- Scheduled runners should read the canonical plan, record ownership and candidate SHA here, and complete the plan/candidate council gates and relevant tests before advancing state.
- Planning review: two rounds with four independent roles in each; no unresolved blockers. Local links and whitespace checks passed. Reviewed plan SHA-256: `5b9d5ae9abd101107774b0c9cd894f0dc8b7610d5d9977e7c279f7443be3137e`. Plan approval does not certify future implementation.
- Automation cadence and saved prompts are unchanged. Implementation is reserved for subsequent authorized runs; this entry does not claim any phase is implemented.

## 2026-09-23

- Baseline: `main` at `5fc7738be421f91f829944aa844de4563d142654`; its latest push CI run completed successfully.
- Reviewed `CLAUDE.md`, `CONTRIBUTING.md`, `Makefile`, `README.md`, and `NOTES.md` against the current repository structure and maintenance commands.
- The documented setup/validation flow remains aligned with the implemented Makefile targets; no high-confidence product, CI, or documentation correction was identified, so no speculative code change was made.
- Validation scope: this entry changes documentation only; no source, dependency, generated artifact, workflow, permission, or release behavior is modified.
- Next check: re-verify contributor/setup and release guidance after the next Makefile target change or version bump.
