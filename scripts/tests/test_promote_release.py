"""Exercise the publication boundary with an offline GitHub transport and synthetic bytes."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path

import pytest

from scripts import promote_release as gate
from scripts import release_inventory as inventory

SHA = "1" * 40
VERSION = "1.2.3"
WHEN = "2024-01-02T00:00:00Z"
IDENTITY = {
    "version": VERSION,
    "source_sha": SHA,
    "run": 42,
    "attempt": 1,
    "artifact": 89,
    "created": "2024-01-01T00:00:00Z",
    "baseline": {
        "release": 10,
        "tag": "v1.2.2",
        "packages": {name: "sha256:" + "a" * 64 for name in gate.packages("1.2.2")},
    },
}


def content_sha(content):
    return hashlib.sha256(content).hexdigest()


def change(path, **kwargs):
    path.write_text(json.dumps({**json.loads(path.read_bytes()), **kwargs}))


def fill(folder, *, review=False):
    for path in folder.glob("*.json"):
        log = path.with_suffix(".log")
        log.write_text(f"synthetic results for {path.parent.name}/{path.stem}")
        change(
            path,
            operator=f"reviewer-{path.stem}" if review else "tester",
            procedure="exercise fixture",
            observed="expected result on synthetic fixture",
            log_sha256=gate.digest(log),
            performed_at=WHEN,
            result="APPROVE" if review else "pass",
        )


def make_candidate(tmp_path, monkeypatch, invalid=None):
    """Run the actual archive, asset, receipt and promotion code. No network or signer."""
    monkeypatch.setattr(gate, "notes", lambda version: "notes")
    monkeypatch.setattr(gate, "verify_signature", lambda payload: None)
    assets = {f: f.encode() for f in gate.filenames(VERSION)}
    for target in (gate.MAC, gate.WIN):
        packages = [
            {"name": name, "version": "1.0.0"} for name in sorted(inventory.REQUIRED_PACKAGES)
        ]
        sbom = f"release-sbom-{target}.cdx.json"
        assets[sbom] = json.dumps(
            {
                "bomFormat": "CycloneDX",
                "specVersion": "1.5",
                "components": [{"type": "library", **entry} for entry in packages],
            }
        ).encode()
        data = {
            "schema_version": inventory.SCHEMA_VERSION,
            "source_sha": SHA,
            "target": target,
            "python": "3.12.10",
            "locks": inventory.lock_inventory(gate.ROOT),
            "sbom": {"path": sbom, "sha256": content_sha(assets[sbom])},
            "packages": packages,
            "build": {
                "args": [
                    "build",
                    "--target",
                    target,
                    "--features",
                    "updater",
                    "--config",
                    "src-tauri/tauri.updater.conf.json",
                ],
                "resolved": {
                    "golavo-desktop": ["default", "updater"],
                    "tauri-plugin-updater": ["rustls-tls"],
                },
            },
        }
        if target == gate.WIN:
            if invalid == "missing":
                del data["build"]
            elif invalid == "zip":
                data["build"]["resolved"]["tauri-plugin-updater"].append("zip")
            elif invalid == "flags":
                data["build"]["args"][4] = "default"
        assets[f"release-inventory-{target}.json"] = json.dumps(data).encode()
    feed = {
        key: {
            "signature": name + ".sig",
            "url": f"https://github.com/{gate.REPO}/releases/download/v{VERSION}/{name}",
        }
        for key, name in gate.platforms(VERSION).items()
    }
    assets["latest.json"] = json.dumps(
        {
            "version": VERSION,
            "notes": "notes",
            "pub_date": WHEN,
            "platforms": feed,
        }
    ).encode()
    assets["SHA256SUMS.txt"] = "".join(
        f"{content_sha(data)}  {name}\n"
        for name, data in assets.items()
        if not name.startswith("SHA256SUMS")
    ).encode()

    def download(args, **kwargs):
        assert args[0:2] == ["gh", "api"] and args[-1].endswith("/89/zip")
        kwargs["stdout"].write(archive.read_bytes())

    def blocked(*args, **kwargs):
        raise AssertionError("External call during offline test")

    monkeypatch.setattr(subprocess, "run", blocked)
    archive = tmp_path / "input.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for name, data in assets.items():
            z.writestr(name, data)
    identity = dict(IDENTITY, archive="sha256:" + gate.digest(archive))
    folder = tmp_path / "test"
    with monkeypatch.context() as m:
        m.setattr(subprocess, "run", download)
        hashes = {name: content_sha(value) for name, value in assets.items()}
        m.setattr(gate, "api", lambda path: windows_jobs(identity, hashes))
        gate.fetch(folder, identity)
    record = json.loads((folder / "candidate.json").read_bytes())
    for subject in [*record["targets"], "source"]:
        fill(folder / subject)
    for number in (1, 2):
        gate.acceptance(folder, record, prepare_review=number)
        fill(folder / f"round-{number}", review=True)
    return folder, record


@pytest.fixture()
def candidate(tmp_path, monkeypatch):
    return make_candidate(tmp_path, monkeypatch)


@pytest.mark.parametrize("fault", ["zip", "missing", "flags"])
def test_consistent_archive_still_requires_signed_build_configuration(tmp_path, monkeypatch, fault):
    with pytest.raises(ValueError, match="build features"):
        make_candidate(tmp_path, monkeypatch, fault)
    assert not (tmp_path / "test" / "candidate.json").exists()


class Transport:
    def __init__(self, record, accepted):
        self.record = record
        self.message = f"Golavo acceptance sha256:{accepted}"
        self.actor = "udhawan97"
        self.draft = True
        self.uploads = {}
        self.patches = 0
        self.failure = ""

    def run(self, *args, **kwargs):
        if args[-1] == "user":
            return json.dumps({"login": self.actor}).encode()
        if "--paginate" in args:
            return b"[[]]"
        if args[1:3] == ("release", "create"):
            assert "--draft" in args and "--verify-tag" in args
            for name in args[args.index("--notes-file") + 2 :]:
                path = Path(name)
                self.uploads[path.name] = path.read_bytes()
            if self.failure == "upload":
                raise OSError("write status unknown")
            return b""
        assert args[1:3] == ("release", "view")
        return b'{"databaseId": 27}'

    def api(self, path, patch=None):
        if path == "actions/runs/42/attempts/1/jobs?per_page=100":
            return windows_jobs(self.record, self.record["files"])
        if path.startswith("git/ref/"):
            return {"object": {"type": "tag", "sha": "ff"}}
        if path == "git/tags/ff":
            return {
                "tag": f"v{VERSION}",
                "object": {"type": "commit", "sha": SHA},
                "message": self.message,
            }
        assert path == "releases/27"
        if patch is not None:
            self.patches += 1
            assert patch["draft"] is False and self.draft
            self.draft = False
            if self.failure in ("lost", "unreachable"):
                raise OSError("lost response")
        if not self.draft and self.failure == "unreachable":
            raise OSError("unreachable")
        if self.failure == "bytes":
            self.uploads["latest.json"] = b"different"
        return {
            "id": 27,
            "tag_name": f"v{VERSION}",
            "body": "notes",
            "draft": self.draft,
            "prerelease": False,
            "assets": [
                {"state": "uploaded", "name": name, "digest": "sha256:" + content_sha(data)}
                for name, data in self.uploads.items()
            ],
        }


@pytest.fixture()
def transport(candidate, monkeypatch):
    folder, record = candidate
    bot = Transport(record, gate.acceptance(folder, record))
    meta = {k: v for k, v in record.items() if k not in ("files", "targets", "features")}
    monkeypatch.setattr(gate, "run", bot.run)
    monkeypatch.setattr(gate, "api", bot.api)
    monkeypatch.setattr(gate, "candidate", lambda rid: meta)
    monkeypatch.setattr(gate.sys, "argv", ["test", "publish", "42", str(folder)])
    return bot


@pytest.mark.parametrize("failure", ["", "lost", "unreachable"])
def test_only_accepted_bytes_reach_one_cutover(transport, failure):
    transport.failure = failure
    if failure == "unreachable":
        with pytest.raises(RuntimeError, match="unknown"):
            gate.main()
    else:
        gate.main()
    assert transport.patches == 1 and not transport.draft
    assert {k: content_sha(v) for k, v in transport.uploads.items()} == transport.record["files"]


@pytest.mark.parametrize(
    "bad",
    [
        "missing",
        "changed-log",
        "skip",
        "fail",
        "stale",
        "self",
        "digest",
        "rebuild",
        "signature",
        "target",
        "feature",
        "scope",
        "owner",
        "tag",
        "local-bytes",
        "bytes",
        "upload",
    ],
)
def test_bad_inputs_cannot_undraft(candidate, transport, bad, monkeypatch):
    folder, record = candidate
    receipt = folder / next(iter(record["targets"])) / "upgrade.json"
    if bad == "missing":
        receipt.unlink()
    elif bad == "changed-log":
        receipt.with_suffix(".log").write_text("altered")
    elif bad in ("skip", "fail"):
        change(receipt, result=bad)
    elif bad == "stale":
        change(receipt, performed_at="2023-01-01T00:00:00Z")
    elif bad == "self":
        change(folder / "round-1/risk.json", operator="tester")
    elif bad == "digest":
        change(receipt, input_digest="f" * 64)
    elif bad == "rebuild":
        with (folder / "candidate.zip").open("ab") as f:
            f.write(b"changed")
    elif bad == "signature":

        def reject(payload):
            raise ValueError("signature mismatch")

        monkeypatch.setattr(gate, "verify_signature", reject)
    elif bad == "target":
        change(folder / "candidate.json", targets={})
    elif bad == "feature":
        change(folder / "candidate.json", features=[])
    elif bad == "scope":
        change(folder / "round-2/outcome.json", reviewed="different")
    elif bad == "owner":
        transport.actor = "other"
    elif bad == "tag":
        transport.message = "different"
    elif bad == "local-bytes":
        (folder / "dist/latest.json").write_bytes(b"x")
    else:
        transport.failure = bad
    with pytest.raises((ValueError, OSError)):
        gate.main()
    assert transport.patches == 0
    if bad not in ("bytes", "upload"):
        assert not transport.uploads


@pytest.mark.parametrize(
    "fault",
    [
        "",
        "expired",
        "time",
        "rerun",
        "superseded",
        "source",
        "wrong-workflow",
        "older-version",
        "replaced-msi",
        "replaced-exe",
        "missing-check",
        "failed-check",
        "alert",
        "beta",
        "failure",
        "artifact-run",
        "dirty",
    ],
)
def test_recheck_immutable_run_and_artifact(tmp_path, monkeypatch, fault):
    config = tmp_path / "desktop/src-tauri"
    config.mkdir(parents=True)
    (config / "tauri.conf.json").write_text(json.dumps({"version": VERSION}))
    repo = {"full_name": gate.REPO}
    build = {
        "id": 43 if fault == "superseded" else 42,
        "repository": repo,
        "head_repository": repo,
        "path": ".github/workflows/other.yml"
        if fault == "wrong-workflow"
        else ".github/workflows/release.yml",
        "run_attempt": 2 if fault == "rerun" else 1,
        "head_branch": "main",
        "event": "workflow_dispatch",
        "head_sha": SHA,
        "status": "completed",
        "conclusion": "failure" if fault == "failure" else "success",
    }
    artifact = {
        "id": 89,
        "name": "beta" if fault == "beta" else "golavo-candidate-42-1",
        "expired": fault == "expired",
        "expires_at": WHEN if fault == "time" else "2099-01-01T00:00:00Z",
        "created_at": WHEN,
        "size_in_bytes": 1234,
        "workflow_run": {"id": 70 if fault == "artifact-run" else 42, "head_sha": SHA},
        "digest": "sha256:" + "a" * 64,
    }

    def api(path):
        if path == "branches/main":
            return {"commit": {"sha": "0" * 40 if fault == "source" else SHA}}
        if path == "releases/latest":
            return {
                "tag_name": "v1.2.4" if fault == "older-version" else "v0.20.0",
                "id": 10,
                "assets": [
                    {
                        "name": name,
                        "state": "uploaded",
                        "digest": "sha256:" + "a" * 64
                        if fault == "replaced-" + name.rsplit(".", 1)[1]
                        else gate.WINDOWS_BASELINE.get(name, "sha256:" + "a" * 64),
                    }
                    for name in gate.packages("0.20.0")
                ],
            }
        if path.startswith("commits/"):
            checks = [
                {
                    "head_sha": SHA,
                    "name": name,
                    "app": {"slug": "github-actions"},
                    "conclusion": "failure" if fault == "failed-check" else "success",
                }
                for name in gate.REQUIRED_JOBS
            ]
            if fault == "missing-check":
                checks.pop()
            return {"total_count": len(checks), "check_runs": checks}
        if path.startswith("code-scanning/alerts"):
            return [{}] if fault == "alert" else []
        if "workflows/release.yml/runs" in path:
            return {"workflow_runs": [build]}
        assert path.startswith("actions/runs/42/artifacts")
        return {"total_count": 1, "artifacts": [artifact]}

    def run(*args):
        if "status" in args:
            return b"M file" if fault == "dirty" else b""
        return SHA.encode()

    monkeypatch.setattr(gate, "run", run)
    monkeypatch.setattr(gate, "api", api)
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    if fault:
        with pytest.raises(ValueError):
            gate.candidate(42)
    else:
        assert gate.candidate(42)["artifact"] == 89


def test_even_a_matching_archive_digest_cannot_add_paths(tmp_path):
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("../unexpected", b"extra file")
    with pytest.raises(ValueError, match="Unexpected"):
        gate.extract(
            archive, tmp_path / "files", dict(IDENTITY, archive="sha256:" + gate.digest(archive))
        )
    assert not (tmp_path / "unexpected").exists()


@pytest.mark.parametrize("drift", ["baseline", "artifact", "log"])
def test_changed_during_upload_cannot_publish(candidate, transport, monkeypatch, drift):
    folder, _ = candidate
    live = gate.candidate
    upload = transport.run

    def new_meta(rid):
        meta = live(rid)
        if transport.uploads and drift == "baseline":
            return dict(meta, baseline=dict(meta["baseline"], release=11))
        if transport.uploads and drift == "artifact":
            return dict(meta, artifact=90)
        return meta

    def run(*args, **kwargs):
        result = upload(*args, **kwargs)
        if args[1:3] == ("release", "create") and drift == "log":
            next((folder / "source").glob("*.log")).write_text("changed")
        return result

    monkeypatch.setattr(gate, "candidate", new_meta)
    monkeypatch.setattr(gate, "run", run)
    with pytest.raises(ValueError):
        gate.main()
    assert transport.uploads and transport.draft and transport.patches == 0


def test_previous_installers_match_both_disposable_drivers():
    rust = (gate.ROOT / "desktop/src-tauri/examples/verify_windows_updater.rs").read_text()
    powershell = (gate.ROOT / "scripts/test-windows-updater.ps1").read_text()
    previous = {name for name, target in gate.packages("0.20.0").items() if target == gate.WIN}
    assert set(gate.WINDOWS_BASELINE) == previous
    for name, digest in gate.WINDOWS_BASELINE.items():
        value = digest.removeprefix("sha256:")
        assert re.search(rf'"{re.escape(name)}",\s*"{value}"', rust)
        assert f"'{value}'" in powershell


def windows_jobs(identity, files):
    jobs = []
    for kind in ("nsis", "msi"):
        digest = files[gate.platforms(identity["version"])[f"windows-x86_64-{kind}"]]
        jobs.append(
            {
                "id": 101 + len(jobs),
                "name": f"Staged Windows {kind}",
                "run_id": identity["run"],
                "run_attempt": 1,
                "head_sha": identity["source_sha"],
                "labels": ["windows-latest"],
                "status": "completed",
                "conclusion": "success",
                "steps": [
                    {
                        "name": (
                            f"Install {kind} {identity['baseline']['tag']} "
                            f"{identity['artifact']} {digest}"
                        ),
                        "conclusion": "success",
                        "status": "completed",
                    }
                ],
            }
        )
    return {"total_count": len(jobs), "jobs": jobs}


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "duplicate",
        "same-job",
        "partial",
        "failed",
        "cancelled",
        "skipped",
        "wrong-sha",
        "rerun",
        "wrong-run",
        "wrong-format",
        "wrong-digest",
        "wrong-artifact",
        "missing-step",
        "skip-step",
        "no-baseline",
        "wrong-host",
    ],
)
def test_windows_evidence_is_required_for_both_installers(monkeypatch, fault):
    files = {name: content_sha(name.encode()) for name in gate.packages(VERSION)}
    record = dict(IDENTITY, files=files)
    response = windows_jobs(record, files)
    jobs = response["jobs"]
    target = jobs[1]
    step = target["steps"][0]
    if fault == "missing":
        jobs.pop()
        response["total_count"] = 1
    elif fault == "duplicate":
        jobs.append(target)
        response["total_count"] = 3
    elif fault == "same-job":
        target["id"] = jobs[0]["id"]
    elif fault == "partial":
        response["total_count"] = 103
    elif fault in ("failed", "cancelled", "skipped"):
        target["conclusion"] = fault
    elif fault == "wrong-sha":
        target["head_sha"] = "2" * 40
    elif fault == "rerun":
        target["run_attempt"] = 2
    elif fault == "wrong-run":
        target["run_id"] = 90
    elif fault == "wrong-format":
        step["name"] = jobs[0]["steps"][0]["name"]
    elif fault == "wrong-digest":
        step["name"] += "f"
    elif fault == "wrong-artifact":
        record["artifact"] += 1
    elif fault == "missing-step":
        target["steps"] = []
    elif fault == "skip-step":
        step["conclusion"] = "skipped"
    elif fault == "no-baseline":
        record["baseline"] = {"tag": "v0.19.0"}
    elif fault == "wrong-host":
        target["labels"] = ["self-hosted"]
    monkeypatch.setattr(gate, "api", lambda path: response)
    with pytest.raises(ValueError, match="Windows"):
        gate.require_windows_jobs(record)


def test_windows_job_loss_during_upload_keeps_draft(candidate, transport, monkeypatch):
    original = transport.api

    def api(path, patch=None):
        if path.endswith("jobs?per_page=100") and transport.uploads:
            return {"total_count": 0, "jobs": []}
        return original(path, patch)

    monkeypatch.setattr(gate, "api", api)
    with pytest.raises(ValueError, match="Windows"):
        gate.main()
    assert transport.uploads and transport.draft and transport.patches == 0
