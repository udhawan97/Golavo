"""Fetch a signed Golavo candidate, bind native evidence and promote it without rebuilding.

Run with python -m scripts.promote_release from the reviewed, clean repository root.
Only the explicit publish command can write to GitHub. See packaging/RELEASE_ACCEPTANCE.md.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from scripts.release_inventory import validate_inventory

REPO = "udhawan97/Golavo"
ROOT = Path(__file__).resolve().parents[1]
MAC = "aarch64-apple-darwin"
WIN = "x86_64-pc-windows-msvc"
# Pin the same rollback inputs as the Windows probes, even if a release asset
# is replaced under the same tag after the drill.
WINDOWS_BASELINE = {
    "Golavo_0.20.0_x64-setup.exe": (
        "sha256:d2dc0bea6049cce019a2807a6441d4aff768affa0c165bb486b2e21e4803fade"
    ),
    "Golavo_0.20.0_x64_en-US.msi": (
        "sha256:89c6408d5d4393b9797966485aee7837fa405e15d1c0ff4484e9224ec28bf25c"
    ),
}
CHECKS = (
    "clean-install",
    "usable-first-window",
    "upgrade",
    "sidecar-startup",
    "offline",
    "fixture-identity",
    "interrupted-update",
    "invalid-signature",
    "rollback",
    "model-ready",
    "model-cancel",
    "fast",
    "deep",
    "verdict",
    "visible-error",
)
SOURCE = ("source-and-contracts", "security-and-ci", "graphify", "rollback-plan")
ROLES = ("evidence", "coverage", "risk", "outcome")


def require(ok: bool, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


def run(*args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(
        args,
        input=data,
        stdout=subprocess.PIPE,
        check=True,
        cwd=ROOT,
    ).stdout


def api(path: str, patch: dict | None = None) -> dict:
    args = ["gh", "api", "--hostname", "github.com", f"repos/{REPO}/{path}"]
    if patch is not None:
        return json.loads(
            run(*args, "-X", "PATCH", "--input", "-", data=json.dumps(patch).encode())
        )
    return json.loads(run(*args))


def digest(path: Path) -> str:
    require(path.is_file() and not path.is_symlink(), f"Expected a regular file: {path.name}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint(record: dict) -> str:
    return hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()


def timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


REQUIRED_JOBS = {
    "core / server (python)",
    "ui (node)",
    "docs-site build",
    "license isolation guard",
    "sidecar smoke (windows-latest)",
    "sidecar smoke (macos-latest)",
    "desktop shell (cargo test)",
    "desktop shell (Windows NSIS)",
    "desktop shell (Windows MSI)",
    "Analyze (actions)",
    "Analyze (python)",
    "Analyze (rust)",
    "Analyze (javascript-typescript)",
}


def check_main(sha: str, version: str) -> dict:
    stable = api("releases/latest")
    latest = stable["tag_name"]
    require(
        re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", latest)
        and tuple(map(int, version.split("."))) > tuple(map(int, latest[1:].split("."))),
        "Candidate must advance the current stable version",
    )
    result = api(f"commits/{sha}/check-runs?filter=latest&per_page=100")
    checks = result["check_runs"]
    require(
        result["total_count"] == len(checks)
        and all(c["head_sha"] == sha and c["conclusion"] == "success" for c in checks)
        and REQUIRED_JOBS <= {c["name"] for c in checks if c["app"]["slug"] == "github-actions"},
        "Expected all main checks including both Windows installers, CI and CodeQL",
    )
    require(
        not api("code-scanning/alerts?state=open&ref=refs/heads/main&per_page=1"),
        "Open code scanning alert on main",
    )

    previous = packages(latest[1:])
    hashes = {
        a["name"]: a["digest"]
        for a in stable["assets"]
        if a["name"] in previous and a["state"] == "uploaded"
    }
    require(
        set(hashes) == set(previous)
        and all(re.fullmatch(r"sha256:[0-9a-f]{64}", d) for d in hashes.values()),
        "Incomplete upgrade baseline",
    )
    require(
        WINDOWS_BASELINE.items() <= hashes.items(),
        "Windows rollback packages differ from the tested baseline",
    )
    return {"release": stable["id"], "tag": latest, "packages": hashes}


def candidate(run_id: int) -> dict:
    """A dispatch is superseded even if the next run failed or used identical bytes."""
    require(not run("git", "status", "--porcelain"), "Use a clean checkout")
    sha = run("git", "rev-parse", "HEAD").decode().strip()
    require(api("branches/main")["commit"]["sha"] == sha, "Checkout and current main differ")
    cfg = json.loads((ROOT / "desktop/src-tauri/tauri.conf.json").read_bytes())
    version = cfg["version"]
    require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version), "Expected a stable version")
    run(sys.executable, "scripts/bump_version.py", "--check", version)
    baseline = check_main(sha, version)
    route = "actions/workflows/release.yml/runs?branch=main&event=workflow_dispatch&per_page=1"
    build = api(route)["workflow_runs"][0]
    require(
        build["id"] == run_id
        and build["repository"]["full_name"] == REPO
        and build["head_repository"]["full_name"] == REPO
        and build["path"] == ".github/workflows/release.yml"
        and build["run_attempt"] == 1
        and build["head_branch"] == "main"
        and build["event"] == "workflow_dispatch"
        and build["head_sha"] == sha
        and build["status"] == "completed"
        and build["conclusion"] == "success",
        "Expected the latest successful first-attempt Release dispatch on current main",
    )
    result = api(f"actions/runs/{run_id}/artifacts?per_page=100")
    require(result["total_count"] == len(result["artifacts"]), "Incomplete artifact list")
    name = f"golavo-candidate-{run_id}-1"
    matches = [a for a in result["artifacts"] if a["name"] == name]
    require(len(matches) == 1, "Expected one stable candidate")
    artifact = matches[0]
    require(
        not artifact["expired"]
        and timestamp(artifact["expires_at"]) > datetime.now(UTC)
        and artifact["workflow_run"]["id"] == run_id
        and artifact["workflow_run"]["head_sha"] == sha
        and re.fullmatch("sha256:[a-f0-9]{64}", artifact["digest"])
        and 0 < artifact["size_in_bytes"] <= 1024**3,
        "Invalid or expired candidate archive",
    )
    return {
        "repository": REPO,
        "source_sha": sha,
        "version": version,
        "run": run_id,
        "attempt": 1,
        "artifact": artifact["id"],
        "archive": artifact["digest"],
        "created": artifact["created_at"],
        "baseline": baseline,
    }


def platforms(version: str) -> dict[str, str]:
    base = f"Golavo_{version}"
    return {
        "darwin-aarch64": base + "_aarch64.app.tar.gz",
        "windows-x86_64-nsis": base + "_x64-setup.exe",
        "windows-x86_64-msi": base + "_x64_en-US.msi",
    }


def packages(version: str) -> dict[str, str]:
    names = platforms(version)
    return {
        names["darwin-aarch64"]: MAC,
        f"Golavo_{version}_aarch64.dmg": MAC,
        names["windows-x86_64-msi"]: WIN,
        names["windows-x86_64-nsis"]: WIN,
    }


def filenames(version: str) -> set[str]:
    return {
        *packages(version),
        *(p + ".sig" for p in platforms(version).values()),
        *(f"release-inventory-{t}.json" for t in (MAC, WIN)),
        *(f"release-sbom-{t}.cdx.json" for t in (MAC, WIN)),
        "latest.json",
        "SHA256SUMS.txt",
        "SHA256SUMS.txt.sig",
    }


def extract(archive: Path, out: Path, identity: dict) -> None:
    require("sha256:" + digest(archive) == identity["archive"], "Archive digest mismatch")
    with zipfile.ZipFile(archive) as z:
        files = z.infolist()
        expected = filenames(identity["version"])
        require(
            len(files) == len(expected) and set(z.namelist()) == expected,
            "Unexpected, duplicate or missing release asset",
        )
        require(sum(f.file_size for f in files) <= 2 * 1024**3, "Oversized release archive")
        out.mkdir(mode=0o700)
        for item in files:
            require(
                stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG) and item.file_size > 0,
                "Expected nonempty regular files",
            )
            with (out / item.filename).open("xb") as dest:
                dest.write(z.read(item))


def verify_signature(payload: Path) -> None:
    cfg = json.loads((ROOT / "desktop/src-tauri/tauri.updater.conf.json").read_bytes())
    key = base64.b64decode(cfg["plugins"]["updater"]["pubkey"], validate=True)
    detached = Path(str(payload) + ".sig").read_bytes().strip()
    with tempfile.TemporaryDirectory() as tmp:
        pub = Path(tmp) / "golavo.pub"
        sig = Path(tmp) / "payload.minisig"
        pub.write_bytes(key)
        sig.write_bytes(base64.b64decode(detached, validate=True))
        run("minisign", "-Vm", str(payload), "-p", str(pub), "-x", str(sig))


def notes(version: str) -> str:
    text = (ROOT / f"docs/releases/v{version}.md").read_text(encoding="utf-8").strip()
    require(bool(text), "Missing reviewed release notes")
    return text


def verify(dist: Path, identity: dict) -> dict:
    version = identity["version"]
    assets = {p.name: digest(p) for p in dist.iterdir()}
    require(set(assets) == filenames(version), "Unexpected asset set")
    ledger = dist / "SHA256SUMS.txt"
    verify_signature(ledger)
    expected = sorted(
        f"{sha}  {name}"
        for name, sha in assets.items()
        if name not in {"SHA256SUMS.txt", "SHA256SUMS.txt.sig"}
    )
    require(sorted(ledger.read_text().splitlines()) == expected, "Signed checksums differ")
    manifest = json.loads((dist / "latest.json").read_bytes())
    feed = {}
    for key, name in platforms(version).items():
        verify_signature(dist / name)
        feed[key] = {
            "url": f"https://github.com/{REPO}/releases/download/v{version}/{name}",
            "signature": (dist / (name + ".sig")).read_text().strip(),
        }
    require(
        manifest["version"] == version
        and manifest["platforms"] == feed
        and manifest["notes"] == notes(version),
        "Updater manifest differs",
    )
    timestamp(manifest["pub_date"])
    builds = {}
    for target in (MAC, WIN):
        inventory = json.loads((dist / f"release-inventory-{target}.json").read_bytes())
        validate_inventory(
            inventory,
            ROOT,
            source_sha=identity["source_sha"],
            target=target,
            sbom=dist / f"release-sbom-{target}.cdx.json",
            require_build=True,
        )
        builds[target] = inventory["build"]
    return {**identity, "files": assets, "targets": packages(version), "features": builds}


def require_windows_jobs(record: dict) -> None:
    """A successful workflow may have skipped an installer or its actual install step."""
    run_id = record["run"]
    result = api(f"actions/runs/{run_id}/attempts/1/jobs?per_page=100")
    jobs = result["jobs"]
    require(result["total_count"] == len(jobs), "Incomplete Windows job list")
    seen = set()
    for kind in ("msi", "nsis"):
        matches = [j for j in jobs if j["name"] == f"Staged Windows {kind}"]
        require(len(matches) == 1, f"Expected one Windows {kind} job")
        job = matches[0]
        filename = platforms(record["version"])[f"windows-x86_64-{kind}"]
        expected = (
            f"Install {kind} {record['baseline']['tag']} {record['artifact']} "
            f"{record['files'][filename]}"
        )
        installs = [step for step in job["steps"] if step["name"].startswith("Install ")]
        require(
            job["run_id"] == run_id
            and job["run_attempt"] == 1
            and job["head_sha"] == record["source_sha"]
            and job["id"] not in seen
            and job["labels"] == ["windows-latest"]
            and job["status"] == "completed"
            and job["conclusion"] == "success"
            and len(installs) == 1
            and installs[0]["name"] == expected
            and installs[0]["status"] == "completed"
            and installs[0]["conclusion"] == "success",
            f"Missing successful Windows {kind} installation for the signed candidate",
        )
        seen.add(job["id"])
        print(f"{expected} https://github.com/{REPO}/actions/runs/{run_id}/job/{job['id']}")


def write_json(path: Path, record: dict) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
        stream.write("\n")


def fetch(folder: Path, identity: dict) -> None:
    folder.mkdir(mode=0o700)
    archive = folder / "candidate.zip"
    with archive.open("xb") as stream:
        path = f"repos/{REPO}/actions/artifacts/{identity['artifact']}/zip"
        subprocess.run(["gh", "api", "--hostname", "github.com", path], stdout=stream, check=True)
    extract(archive, folder / "dist", identity)
    record = verify(folder / "dist", identity)
    require_windows_jobs(record)
    write_json(folder / "candidate.json", record)
    checks = {"source": SOURCE, **dict.fromkeys(record["targets"], CHECKS)}
    for subject, cases in checks.items():
        target = folder / subject
        target.mkdir()
        for case in cases:
            write_json(
                target / f"{case}.json",
                {
                    "candidate": fingerprint(record),
                    "subject": subject,
                    "case": case,
                    "input_digest": record["files"].get(subject, record["source_sha"]),
                    "operator": "",
                    "performed_at": "",
                    "procedure": "",
                    "observed": "",
                    "result": "",
                    "log_sha256": "",
                },
            )


def evidence(folder: Path, subject: str, case: str, start: datetime) -> tuple[dict, str]:
    directory = folder / subject
    path = directory / f"{case}.json"
    log = path.with_suffix(".log")
    require(directory.is_dir() and not directory.is_symlink(), "Unsafe evidence path")
    receipt = digest(path)
    entry = json.loads(path.read_bytes())
    require(
        entry["subject"] == subject
        and entry["case"] == case
        and start <= timestamp(entry["performed_at"]) <= datetime.now(UTC)
        and all(
            isinstance(entry[k], str) and entry[k].strip()
            for k in ("operator", "procedure", "observed")
        )
        and digest(log) == entry["log_sha256"]
        and log.read_bytes().strip(),
        f"Incomplete evidence for {subject}/{case}",
    )
    return entry, receipt


def acceptance(folder: Path, record: dict, *, prepare_review: int = 0) -> str:
    """Bind each actual log to its observation, then both council rounds to those receipts."""
    manifest = folder / "candidate.json"
    require(json.loads(manifest.read_bytes()) == record, "Candidate identity changed")
    receipts = {"candidate": digest(manifest)}
    operators = set()
    start = latest = timestamp(record["created"])
    cases = {"source": SOURCE, **dict.fromkeys(record["targets"], CHECKS)}
    for subject, expected in cases.items():
        for case in expected:
            entry, receipts[f"{subject}/{case}"] = evidence(folder, subject, case, start)
            require(
                entry["candidate"] == fingerprint(record)
                and entry["result"] == "pass"
                and entry["input_digest"] == record["files"].get(subject, record["source_sha"]),
                f"Missing or incorrect acceptance for {subject}/{case}",
            )
            operators.add(entry["operator"].strip().casefold())
            latest = max(latest, timestamp(entry["performed_at"]))
    for number in (1, 2):
        subject = f"round-{number}"
        reviewers = set()
        prior = latest
        bound = fingerprint(receipts)
        if prepare_review == number:
            (folder / subject).mkdir()
        for role in ROLES:
            if prepare_review == number:
                write_json(
                    folder / subject / f"{role}.json",
                    {
                        "subject": subject,
                        "case": role,
                        "reviewed": bound,
                        "operator": "",
                        "performed_at": "",
                        "procedure": "",
                        "observed": "",
                        "result": "",
                        "log_sha256": "",
                    },
                )
                continue
            entry, receipts[f"{subject}/{role}"] = evidence(folder, subject, role, prior)
            reviewer = entry["operator"].strip().casefold()
            require(
                reviewer not in reviewers | operators
                and entry["reviewed"] == bound
                and entry["result"] in ("APPROVE", "APPROVE_WITH_NITS"),
                f"Missing independent review for {subject}/{role}",
            )
            reviewers.add(reviewer)
            latest = max(latest, timestamp(entry["performed_at"]))
        if prepare_review == number:
            return bound
    return fingerprint(receipts)


def owner_and_tag(record: dict, accepted: str) -> None:
    user = json.loads(run("gh", "api", "--hostname", "github.com", "user"))
    require(user["login"] == "udhawan97", "Unexpected GitHub identity")
    name = "v" + record["version"]
    ref = api(f"git/ref/tags/{name}")["object"]
    require(ref["type"] == "tag", "An annotated acceptance tag is required")
    tag = api(f"git/tags/{ref['sha']}")
    message = tag["message"]
    verification = tag.get("verification") or {}
    if verification.get("signature"):
        require(verification["verified"], "Tag signature did not verify")
        message = verification["payload"].split("\n\n", 1)[1]
    require(
        tag["tag"] == name
        and tag["object"]["type"] == "commit"
        and tag["object"]["sha"] == record["source_sha"]
        and message.strip() == f"Golavo acceptance sha256:{accepted}",
        "Tag does not bind this source and acceptance record",
    )


def release_matches(release: dict, release_id: int, record: dict, *, draft: bool) -> None:
    version = record["version"]
    assets = release["assets"]
    expected = {k: "sha256:" + v for k, v in record["files"].items()}
    require(
        release["id"] == release_id
        and release["draft"] is draft
        and release["tag_name"] == "v" + version
        and not release["prerelease"]
        and release["body"].replace("\r\n", "\n").strip() == notes(version)
        and len(assets) == len(expected)
        and all(a["state"] == "uploaded" for a in assets)
        and {a["name"]: a["digest"] for a in assets} == expected,
        "Release identity, state, notes or uploaded bytes differ",
    )


def publish(folder: Path, dist: Path, record: dict, accepted: str) -> None:
    tag = "v" + record["version"]
    owner_and_tag(record, accepted)
    repo = ["-R", f"github.com/{REPO}"]
    existing = json.loads(
        run(
            "gh",
            "api",
            "--hostname",
            "github.com",
            "--paginate",
            "--slurp",
            f"repos/{REPO}/releases?per_page=100",
        )
    )
    require(
        all(r["tag_name"] != tag for page in existing for r in page),
        "Release or draft already exists. Reconcile it separately",
    )
    # Never retry a write on an uncertain response. A partial draft stays for owner inspection.
    run(
        "gh",
        "release",
        "create",
        *repo,
        tag,
        "--draft",
        "--verify-tag",
        "--title",
        tag,
        "--notes-file",
        f"docs/releases/{tag}.md",
        *(str(dist / n) for n in record["files"]),
    )
    release_id = json.loads(run("gh", "release", "view", *repo, tag, "--json", "databaseId"))[
        "databaseId"
    ]
    path = f"releases/{release_id}"
    print(f"Check release ID {release_id} before any recovery", flush=True)
    require(acceptance(folder, record) == accepted, "Acceptance changed during upload")
    owner_and_tag(record, accepted)
    require(
        candidate(record["run"])
        == {k: v for k, v in record.items() if k not in ("files", "targets", "features")},
        "Candidate changed",
    )
    require_windows_jobs(record)
    release_matches(api(path), release_id, record, draft=True)
    try:
        api(path, {"draft": False, "make_latest": "true"})
    except (OSError, ValueError, subprocess.CalledProcessError):
        print("Undraft response lost. Checking the same release once.", file=sys.stderr)
    try:
        final = api(path)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        raise RuntimeError(f"Publication unknown for {release_id}. Do not retry.") from exc
    release_matches(final, release_id, record, draft=False)
    print(f"Published and verified {tag} at GitHub release ID {release_id}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["fetch", "review1", "review2", "check", "publish"])
    parser.add_argument("run", type=int)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    folder = args.folder.resolve()
    require(not folder.is_relative_to(ROOT), "Keep native evidence outside the repository")
    os.umask(0o077)
    identity = candidate(args.run)
    if args.operation == "fetch":
        fetch(folder, identity)
        return
    # Always reopen the original authenticated archive in a fresh private directory.
    # Never promote from the editable files used during installation tests.
    with tempfile.TemporaryDirectory() as tmp:
        dist = Path(tmp) / "dist"
        extract(folder / "candidate.zip", dist, identity)
        record = verify(dist, identity)
        require(verify(folder / "dist", identity) == record, "Native test inputs changed")
        require_windows_jobs(record)
        if args.operation.startswith("review"):
            bound = acceptance(folder, record, prepare_review=int(args.operation[-1]))
            print(f"Review the checks bound to {bound}.")
            return
        accepted = acceptance(folder, record)
        if args.operation == "publish":
            publish(folder, dist, record, accepted)
        else:
            print(f"Golavo acceptance sha256:{accepted}")


if __name__ == "__main__":
    main()
