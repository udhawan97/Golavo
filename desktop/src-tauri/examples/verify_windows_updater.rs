//! Exercise the pinned plugin with signed historical releases on disposable Windows CI.
//! This example is never linked into Golavo. The job chooses a case, never an arbitrary URL.
use sha2::{Digest, Sha256};
use std::{env, error::Error, fs::OpenOptions, io::Write, process, time::Duration};
use tauri_plugin_updater::{Update, UpdaterExt};

const ROOT: &str = "https://github.com/udhawan97/Golavo/releases/download";

struct Fixture {
    version: &'static str,
    target: &'static str,
    file: &'static str,
    digest: &'static str,
}

impl Fixture {
    fn select(kind: &str, previous: bool) -> Self {
        let (target, file, digest) = match (kind, previous) {
            ("nsis", true) => (
                "windows-x86_64-nsis",
                "Golavo_0.19.0_x64-setup.exe",
                "5d898872f90a18f77a379abd7c302057525965cd7c4c99424f3db7395041d511",
            ),
            ("nsis", false) => (
                "windows-x86_64-nsis",
                "Golavo_0.20.0_x64-setup.exe",
                "d2dc0bea6049cce019a2807a6441d4aff768affa0c165bb486b2e21e4803fade",
            ),
            ("msi", true) => (
                "windows-x86_64-msi",
                "Golavo_0.19.0_x64_en-US.msi",
                "1621db82d8ba7c1147c574a132fb1338a67f4b6a8b93796d01e733a6ac763b05",
            ),
            ("msi", false) => (
                "windows-x86_64-msi",
                "Golavo_0.20.0_x64_en-US.msi",
                "89c6408d5d4393b9797966485aee7837fa405e15d1c0ff4484e9224ec28bf25c",
            ),
            _ => panic!("unknown installer case"),
        };
        Self {
            version: if previous { "0.19.0" } else { "0.20.0" },
            target,
            file,
            digest,
        }
    }

    async fn check(&self, app: &tauri::App) -> Result<Update, Box<dyn Error>> {
        let version = self.version;
        let url = format!("{ROOT}/v{version}");
        // The example is built at HEAD. Select only the historical version under test.
        let update = app
            .updater_builder()
            .target(self.target)
            .endpoints(vec![format!("{url}/latest.json").parse()?])?
            .version_comparator(move |_, release| release.version.to_string() == version)
            .timeout(Duration::from_secs(120))
            .build()?
            .check()
            .await?
            .ok_or("missing fixture")?;
        assert_eq!(update.version, version);
        assert_eq!(update.download_url.as_str(), format!("{url}/{}", self.file));
        Ok(update)
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    if !cfg!(all(windows, target_arch = "x86_64"))
        || env::var("GITHUB_ACTIONS").as_deref() != Ok("true")
        || env::var("RUNNER_ENVIRONMENT").as_deref() != Ok("github-hosted")
        || env::var("GITHUB_REPOSITORY").as_deref() != Ok("udhawan97/Golavo")
        || env::var("GOLAVO_DISPOSABLE_INSTALL").as_deref() != Ok("1")
    {
        return Err("requires a disposable hosted Windows runner".into());
    }
    let kind = env::var("INSTALLER")?;
    let step = env::var("PROBE_STEP")?;
    let fixture = Fixture::select(&kind, step == "baseline");
    let config: serde_json::Value =
        serde_json::from_str(include_str!("../tauri.updater.conf.json"))?;
    // A cargo example does not inherit the release CLI's --config overlay.
    let mut context = tauri::generate_context!();
    context
        .config_mut()
        .plugins
        .0
        .insert("updater".into(), config["plugins"]["updater"].clone());
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_updater::Builder::new().build())
        .build(context)?;
    tauri::async_runtime::block_on(async {
        let mut update = fixture.check(&app).await?;
        if step == "reject" {
            // A valid signature for different bytes must be rejected, even from the same signer.
            update.signature = Fixture::select(&kind, true).check(&app).await?.signature;
            let result = update.download(|_, _| {}, || {}).await;
            assert!(matches!(
                result,
                Err(tauri_plugin_updater::Error::Minisign(_))
            ));
            println!("rejected mismatched installer signature");
            return Ok(());
        }
        let bytes = update
            .download(
                |chunk, total| {
                    if step == "interrupt"
                        && chunk > 0
                        && total.is_some_and(|size| size > chunk as u64)
                    {
                        println!("interrupted before signature verification and installer handoff");
                        process::exit(72);
                    }
                },
                || {},
            )
            .await?;
        let hash = format!("{:x}", Sha256::digest(&bytes));
        assert_eq!(hash, fixture.digest);
        println!("verified signature and SHA-256 {hash} for {}", fixture.file);
        // Keep the verified MSI for a product-scoped uninstall during rollback.
        let mut file = OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(fixture.file)?;
        file.write_all(&bytes)?;
        file.sync_all()?;
        drop(file);
        match step.as_str() {
            "baseline" => (),
            // The plugin exits on Windows. The supervisor checks the installed result.
            "upgrade" => update.install(bytes)?,
            _ => return Err("unexpected probe step or uninterrupted transfer".into()),
        }
        Ok(())
    })
}
