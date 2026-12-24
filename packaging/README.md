# packaging

Build and release tooling for the desktop application.

- `build.sh <target-triple>` — freeze the PyInstaller sidecar, build the UI, then
  the Tauri bundle for one platform. Invoked by `.github/workflows/release.yml`
  and runnable locally. Emits artifacts + `SHA256SUMS` into `packaging/out/`.
- `golavo-sidecar.spec` — PyInstaller spec for the FastAPI sidecar.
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

- Windows keeps the self-extracting executable. On macOS, PyInstaller lays out
  libraries in `Contents/Frameworks` and read-only data in `Contents/Resources`.
  Tauri copies both trees with their relative links into Golavo.app before sealing
  it. Keep these inputs under `packaging/build/frozen`. The release collector
  skips app interiors so pack signatures stay inside their own packages.
- Verify the assembled macOS app with `codesign --verify --deep --strict` and
  run its `Contents/MacOS/golavo-sidecar --smoke` with a disposable
  `GOLAVO_DATA_DIR`. The smoke deadline starts inside Python. Also measure time
  from process launch to health, index readiness and first analysis on a fresh
  profile and a repeat launch. An ad-hoc seal cannot establish Developer ID
  compatibility or signed updater acceptance.
- `build.sh` copies the frozen sidecar to
  `desktop/src-tauri/binaries/golavo-sidecar-<target-triple>` (with `.exe` on
  Windows) — the name Tauri's `externalBin` resolver expects.
