# Accepting a Golavo release

The Release workflow builds a candidate. It cannot publish one. Keep the previous
release current until the exact packages pass the [native checks](../docs/handoff/scheduled-update-plan-2026-10.md#phase-6-candidate-verification-and-justified-release).
Never tag an older commit to recover a build. Older workflows may publish on tag push.

## Freeze and fetch

1. Prepare the version with `make release-bump VERSION=x.y.z`. Run
   `uv lock --project packaging --python 3.12.10` and inspect the diff. A
   version-only bump should update just the local `golavo-core` and
   `golavo-server` versions in `packaging/uv.lock`. Investigate other changes.
   Confirm with `uv lock --project packaging --check --python 3.12.10`.
   Check the generated citation date and version labels. Keep the previous
   download links and distinguish source from the published version on Pages.
   Merge the reviewed fixes, version bump, public docs, fact sheet and release
   notes. Check all source, security and desktop jobs on the resulting main SHA.
   Review the workflow at that commit. Refresh Graphify and confirm a scoped query.
2. From the clean root of that checkout, dispatch **Release** on **main**, channel
   **stable**. Beta has no promotion path. A new dispatch or rerun invalidates the
   prior review. Inspect both native build logs for the updater feature, direct
   installers, signatures, toolchain and smoke tests. Keep their URLs.
3. Check both **Staged Windows** jobs in that same run. Each uses a fresh
   GitHub-hosted machine and the installer from the retained artifact. The step
   name records the format, previous version, artifact ID, and installer SHA-256.
   Keep both job URLs and the printed source SHA. Missing jobs, skipped installer
   steps, or mismatched digests block review and promotion.

   The standalone test driver starts from the pinned v0.20.0 installer. It serves
   only the selected file on loopback, checks the original updater signature and
   digest, and exercises interruption, rejection, restart, installed sidecar,
   ledger preservation, and manual rollback. The packaged app and the public
   feed stay unchanged. After another release, refresh the pinned baseline in
   the driver, script, workflow and promotion check together before staging
   again. A replacement MSI or NSIS under the same tag also invalidates the
   drill. Compare the published digests with the original tested files.

   PR jobs rehearse the driver with published v0.19.0 and v0.20.0 files. Only
   stable dispatches exercise new packages. Neither job completes the acceptance
   forms. Test the installed app's own controls, local models, and other native
   cases below against the exact downloads.
4. Use the existing owner session in GitHub CLI, Git, Minisign and the frozen
   Python 3.12.10 packaging environment. Set `RUN` to the successful workflow
   run ID and `REVIEW` to a new private directory outside the checkout.

```sh
uv sync --project packaging --python 3.12.10 --frozen
uv run --project packaging --frozen python -m scripts.promote_release fetch "$RUN" "$REVIEW"
```

The tool checks current main and the latest dispatch, then verifies the archive
digest, all 14 files, the signed checksum list, three updater signatures, download
URLs, notes, inventories and SBOMs. Keep the archive, test copies and
`candidate.json` unchanged. A missing, replaced or expired artifact blocks release.
Check each signed inventory's build arguments and resolved Cargo features
against its job log. Confirm Rustls and direct installers. For upgrades and
rollback, hash the previous installers too. Use only the published release ID,
tag and package digests in the record's `baseline`. A new baseline requires
renewed acceptance.

## Record what ran

Use clean disposable profiles and synthetic ledgers. Compare each installed
input's SHA-256 to `candidate.json` before testing. Test NSIS and MSI on separate
Windows machines without ZIP extraction. Exercise both the macOS disk image and
signed application update. Record time to a usable window, then health, index,
first analysis and model outputs. Confirm the pinned identity of a real match.
Test upgrade from the current stable installer, offline operation, interruption,
signature rejection, restart, recovery and manual rollback with intact data.
Exercise model readiness, cancellation, Fast and Deep, deterministic wording and
visible failures. Use only already authorized resources. A missing model or
native machine blocks acceptance. Never substitute a mock or a historical run.

Each package directory contains a JSON form per check. The `source` directory
covers contracts and CI, security, Graphify and rollback. For each form keep its
identity fields. Enter the operator, UTC ISO timestamp, exact procedure, observed
result and `result` of `pass` only after success. Save a sanitized nonempty
sibling log with the same stem and `.log` extension. Set `log_sha256` to its
lowercase SHA-256 hex digest. Keep the evidence private. Never save tokens,
real ledgers or provider payloads. The tool checks bindings and completeness.
Reviewers must independently establish that the observations are true.

## Review and publish

Run these separately, completing the generated forms before advancing.

```sh
uv run --project packaging --frozen python -m scripts.promote_release review1 "$RUN" "$REVIEW"
uv run --project packaging --frozen python -m scripts.promote_release review2 "$RUN" "$REVIEW"
uv run --project packaging --frozen python -m scripts.promote_release check "$RUN" "$REVIEW"
```

Use the two-round council with independent evidence, coverage, risk and outcome
reviewers. Each reviewer inspects the source, claims, package digests and native
results. Record distinct reviewer identifiers in `operator` and use the same log
and timestamp format. Only `APPROVE` and `APPROVE_WITH_NITS` clear a review.
Resolve blockers before proceeding. The second round covers the first receipts.
Changed inputs require renewed checks and review. If a correction invalidates a
form, preserve the old directory and run `fetch` again in a new one. Compare
candidate records before carrying forward any unaffected evidence. Verify each
retained log again, repeat affected tests, and regenerate both review rounds in
order. Never reuse approvals or transfer evidence to a different candidate.

Only after all gates pass, use the existing authorized tag process to create
one annotated `vX.Y.Z` tag at the reviewed SHA. The tag message must be exactly
the `Golavo acceptance sha256:…` line printed by `check`. Keep signing and
protections in place. Push only that tag. Reconfirm the remote tag, main and
checks. Then run the single publication command.

```sh
uv run --project packaging --frozen python -m scripts.promote_release publish "$RUN" "$REVIEW"
```

Publication extracts a fresh copy of the accepted archive and uploads it as a
draft. It rechecks the tag, evidence, main, artifact, notes and every uploaded
digest before publishing by release ID. On a failed or uncertain write, stop
and inspect the exact release ID and assets on GitHub. Do not retry blindly,
overwrite files, delete the draft or manually undraft it. Reconcile a partial
draft with the owner. A new candidate needs a fresh acceptance record.

Verify the public downloads, updater feed, checksums, signatures, native smoke,
post-release jobs and live Pages separately. Record each outcome in the handoff.
Use the documented signed recovery or a reviewed forward fix after publication.
Never replace an already published asset.
