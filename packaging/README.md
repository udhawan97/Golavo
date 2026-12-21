# packaging

Build and release tooling for the desktop application.

- `build.sh <target-triple>` — freeze the PyInstaller sidecar, build the UI, then
  the Tauri bundle for one platform. Invoked by `.github/workflows/release.yml`
  and runnable locally. Emits artifacts + `SHA256SUMS` into `packaging/out/`.
- `golavo-sidecar.spec` — PyInstaller **onefile** spec for the FastAPI sidecar.
  Bundles the read-only resources (JSON schema + evaluation summaries) so the
  frozen server resolves them under `sys._MEIPASS`. Excludes heavy unused libs;
  numpy/pandas/scipy/pyarrow are required by the calibration path and included.
- **Signing** — macOS Developer ID + notarization (Apple Developer Program,
  $99/yr); Windows via SignPath Foundation (free OSS) or Azure Trusted Signing.
  All gated on secrets; `build.sh` skips signing when they are unset.
- **Updater** — signed Tauri artifacts + a static `latest.json` on GitHub
  Releases. Enabled only when `TAURI_SIGNING_PRIVATE_KEY` is present (then
  `build.sh` adds `--features updater --config src-tauri/tauri.updater.conf.json`).

The release feed supplies direct Windows NSIS and MSI installers and a macOS
app tarball. The updater keeps Rustls and signature checks. Legacy Windows ZIP
updates are unsupported. On same-repository PRs the desktop jobs use separate
disposable Windows runners to test the signed v0.19.0 → v0.20.0 installers,
interruption, signature rejection and manual reinstall. These historical tests
do not qualify new release bytes. The stable Release workflow uses two fresh
Windows machines to test those bytes separately before [native acceptance](RELEASE_ACCEPTANCE.md).
Never run the install script on a personal PC.

Outputs land in `packaging/out/` (gitignored) and are uploaded as release assets.

## Notes

- The one-file sidecar self-extracts on each launch. The server defers the
  scientific imports until background warm-up or first use. Check both health and index
  readiness with the frozen binary's `--smoke` command. Also time the first
  analysis, which may still pay the scientific import cost.
- `build.sh` copies the frozen sidecar to
  `desktop/src-tauri/binaries/golavo-sidecar-<target-triple>` (with `.exe` on
  Windows) — the name Tauri's `externalBin` resolver expects.
