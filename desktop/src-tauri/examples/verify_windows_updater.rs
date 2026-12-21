//! Exercise the pinned plugin with signed historical or staged installers on disposable Windows CI.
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

// Only the disposable example redirects a verified fixture to loopback. It never
// accepts an endpoint or path from the feed. The plugin still verifies the
// original detached signature with the production key before installation.
fn local_payload(file: &str, bytes: Vec<u8>) -> Result<url::Url, Box<dyn Error>> {
    use std::io::{BufRead, BufReader, Read};
    use std::net::TcpListener;
    let listener = TcpListener::bind(("127.0.0.1", 0))?;
    let address = listener.local_addr()?;
    let path = format!("/{file}");
    let url = format!("http://{address}{path}").parse()?;
    // The probe exits after one operation. Its HTTP client and the supervising
    // PowerShell process both impose independent deadlines.
    std::thread::spawn(move || -> std::io::Result<()> {
        let (mut socket, _) = listener.accept()?;
        socket.set_read_timeout(Some(Duration::from_secs(10)))?;
        socket.set_write_timeout(Some(Duration::from_secs(30)))?;
        let mut request = BufReader::new((&socket).take(8192)).lines();
        if request.next().transpose()? != Some(format!("GET {path} HTTP/1.1")) {
            return Ok(());
        }
        for line in request {
            if line?.is_empty() {
                write!(
                    socket,
                    "HTTP/1.1 200 OK\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                    bytes.len()
                )?;
                socket.write_all(&bytes)?;
                break;
            }
        }
        Ok(())
    });
    Ok(url)
}

fn matches_entry(
    manifest: &serde_json::Value,
    fixture: &Fixture,
    version: &str,
    file: &str,
    signature: &str,
) -> bool {
    let entry = &manifest["platforms"][fixture.target];
    manifest["version"] == version
        && entry["url"] == format!("{ROOT}/v{version}/{file}")
        && !signature.is_empty()
        && entry["signature"] == signature
}

fn prepare_local(
    update: &mut Update,
    kind: &str,
    staged: bool,
    step: &str,
) -> Result<(String, String), Box<dyn Error>> {
    let published = Fixture::select(kind, false);
    let version = if staged {
        env!("CARGO_PKG_VERSION")
    } else {
        published.version
    };
    if staged {
        let v = semver::Version::parse(version)?;
        if !v.pre.is_empty()
            || !v.build.is_empty()
            || v <= semver::Version::parse(published.version)?
            || env::var("GOLAVO_STAGED_VERSION")? != version
        {
            return Err("expected a newer stable version matching this checkout".into());
        }
    }
    let file = published.file.replacen(published.version, version, 1);
    let root = std::path::Path::new("input");
    let manifest: serde_json::Value =
        serde_json::from_slice(&std::fs::read(root.join("latest.json"))?)?;
    let signature = std::fs::read_to_string(root.join(format!("{file}.sig")))?;
    if !matches_entry(&manifest, &published, version, &file, signature.trim()) {
        return Err("unexpected staged updater metadata".into());
    }
    let expected = if staged {
        env::var("GOLAVO_STAGED_DIGEST")?
    } else {
        published.digest.to_owned()
    };
    let mut bytes = std::fs::read(root.join(&file))?;
    if step == "digest" {
        // Exercise the real gate with a modified copy. Never change the accepted file.
        bytes.push(0);
    }
    if format!("{:x}", Sha256::digest(&bytes)) != expected {
        if step == "digest" {
            println!("rejected altered installer before handoff");
            process::exit(73);
        }
        return Err("staged installer digest mismatch".into());
    }
    update.version = version.to_owned();
    update.signature = signature.trim().to_owned();
    update.no_proxy = true;
    update.download_url = local_payload(&file, bytes)?;
    Ok((file, expected))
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
    let mode = env::var("GOLAVO_PROBE_MODE")?;
    let staged = mode == "staged";
    match (env::var("GITHUB_EVENT_NAME")?.as_str(), mode.as_str()) {
        ("pull_request", "historical" | "rehearsal") => (),
        ("workflow_dispatch", "staged")
            if env::var("GITHUB_REF")? == "refs/heads/main"
                && env::var("GITHUB_RUN_ATTEMPT")? == "1" =>
        {
            ()
        }
        _ => return Err("unexpected installer probe context".into()),
    }
    let fixture = Fixture::select(&kind, !staged && step == "baseline");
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
        let (file_name, expected) = if mode != "historical" && step != "baseline" {
            prepare_local(&mut update, &kind, staged, &step)?
        } else {
            (fixture.file.to_owned(), fixture.digest.to_owned())
        };
        if step == "reject" {
            // A valid signature for different bytes must be rejected, even from the same signer.
            update.signature = Fixture::select(&kind, !staged).check(&app).await?.signature;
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
        assert_eq!(hash, expected);
        println!("verified signature and SHA-256 {hash} for {file_name}");
        if mode == "historical" && step == "upgrade" {
            std::fs::write("input/latest.json", serde_json::to_vec(&update.raw_json)?)?;
            std::fs::write(format!("input/{file_name}.sig"), &update.signature)?;
        }
        // Keep the verified MSI for a product-scoped uninstall during rollback.
        let mut file = OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&file_name)?;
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

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Read;

    #[test]
    fn staged_payload_is_served_once_unchanged_on_loopback() {
        let data = b"local fixture\x00\xff";
        let url = local_payload("fixture.msi", data.to_vec()).unwrap();
        assert_eq!(url.host_str(), Some("127.0.0.1"));
        let mut socket = std::net::TcpStream::connect(("127.0.0.1", url.port().unwrap())).unwrap();
        socket
            .set_read_timeout(Some(Duration::from_secs(10)))
            .unwrap();
        socket
            .write_all(b"GET /fixture.msi HTTP/1.1\r\nHost: localhost\r\n\r\n")
            .unwrap();
        let mut response = Vec::new();
        socket.read_to_end(&mut response).unwrap();
        let header = format!(
            "HTTP/1.1 200 OK\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
            data.len()
        );
        assert_eq!(response, [header.as_bytes(), data].concat());
    }

    #[test]
    fn reject_swapped_formats_signatures_and_versions() {
        for kind in ["nsis", "msi"] {
            let f = Fixture::select(kind, false);
            let mut manifest = serde_json::json!({
                "version": f.version,
                "platforms": { (f.target): {
                    "url": format!("{ROOT}/v{}/{}", f.version, f.file),
                    "signature": "fixture",
                }},
            });
            assert!(matches_entry(&manifest, &f, f.version, f.file, "fixture"));
            assert!(!matches_entry(&manifest, &f, f.version, f.file, "other"));
            assert!(!matches_entry(&manifest, &f, "0.19.0", f.file, "fixture"));
            manifest["platforms"][f.target]["url"] = "https://example.invalid/wrong.zip".into();
            assert!(!matches_entry(&manifest, &f, f.version, f.file, "fixture"));
        }
    }
}
