from __future__ import annotations

import re
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "release.yml"
LOCK_PATH = ROOT / "packaging" / "uv.lock"


def test_release_actions_and_runtime_versions_are_exactly_pinned() -> None:
    text = WORKFLOW_PATH.read_text(encoding="utf-8")
    action_refs = re.findall(r"uses:\s*([^@\s]+)@([^\s#]+)", text)
    assert action_refs
    assert all(re.fullmatch(r"[0-9a-f]{40}", revision) for _action, revision in action_refs)
    assert len(re.findall(r"uses:.*@[0-9a-f]{40}\s+#\s+v\d", text)) == len(action_refs)

    workflow = yaml.safe_load(text)
    python_versions = []
    node_versions = []
    uv_versions = []
    for job in workflow["jobs"].values():
        for step in job.get("steps", []):
            action = step.get("uses", "")
            if action.startswith("actions/setup-python@"):
                python_versions.append(step["with"]["python-version"])
            elif action.startswith("actions/setup-node@"):
                node_versions.append(step["with"]["node-version"])
            elif action.startswith("astral-sh/setup-uv@"):
                uv_versions.append(step["with"]["version"])
    assert python_versions and set(python_versions) == {"3.12.10"}
    assert node_versions and set(node_versions) == {"22.23.2"}
    assert uv_versions and set(uv_versions) == {"0.11.30"}


def test_linux_release_jobs_use_an_image_with_the_pinned_python() -> None:
    jobs = yaml.safe_load(WORKFLOW_PATH.read_text(encoding="utf-8"))["jobs"]
    for name in ("prepare", "preflight", "assemble"):
        assert jobs[name]["runs-on"] == "ubuntu-24.04", name


def test_release_permissions_are_job_local_and_least_privilege() -> None:
    workflow = yaml.safe_load(WORKFLOW_PATH.read_text(encoding="utf-8"))
    assert workflow.get("permissions") is None
    assert {name: job.get("permissions") for name, job in workflow["jobs"].items()} == {
        "prepare": {"contents": "read"},
        "preflight": {"contents": "read"},
        "build": {"contents": "read"},
        "assemble": {"contents": "read"},
        "windows-probe": {"contents": "read"},
    }


def test_release_workflow_uses_frozen_lock_and_verifies_sbom_before_signing() -> None:
    text = WORKFLOW_PATH.read_text(encoding="utf-8")
    assert "pip install" not in text
    assert text.count("uv sync --project packaging --frozen --python 3.12.10") == 3
    # Frozen sync alone accepts stale project versions after a source version bump.
    lock_check = "uv lock --project packaging --check --python 3.12.10"
    assert text.index(lock_check) < text.index("uv sync --project packaging --frozen")
    assert "uv export --project packaging --frozen --format cyclonedx1.5" in text
    assert text.count("--sbom ") == 4
    assert text.index("Verify platform inventories before signing and publication") < text.index(
        "Assemble + validate updater manifest"
    )
    assert text.index("Export SBOM, inventory, and verify inputs entering the signer") < text.index(
        "Build sidecar (PyInstaller) + Tauri bundle"
    )


def test_release_lock_hashes_registry_artifacts_and_includes_local_packages() -> None:
    lock = tomllib.loads(LOCK_PATH.read_text(encoding="utf-8"))
    packages = {entry["name"]: entry for entry in lock["package"]}
    assert packages["pyinstaller"]["version"] == "6.22.2"
    assert packages["golavo-core"]["source"] == {"editable": "../core"}
    assert packages["golavo-server"]["source"] == {"editable": "../server"}
    for directory, package_name in (("core", "golavo-core"), ("server", "golavo-server")):
        project = tomllib.loads((ROOT / directory / "pyproject.toml").read_text(encoding="utf-8"))
        assert packages[package_name]["version"] == project["project"]["version"]

    registry_packages = [
        entry for entry in lock["package"] if "registry" in entry.get("source", {})
    ]
    assert registry_packages
    for entry in registry_packages:
        assert entry["sdist"]["hash"].startswith("sha256:")
        assert entry["wheels"]
        assert all(wheel["hash"].startswith("sha256:") for wheel in entry["wheels"])

    assert any("sys_platform == 'win32'" in marker for marker in lock["resolution-markers"])
    for name in ("numpy", "pyarrow", "pydantic-core", "scipy"):
        urls = [wheel["url"] for wheel in packages[name]["wheels"]]
        assert any("macosx" in url and "arm64" in url for url in urls)
        assert any("win_amd64" in url for url in urls)


def test_rust_toolchain_is_exact() -> None:
    toolchain = tomllib.loads((ROOT / "rust-toolchain.toml").read_text(encoding="utf-8"))
    assert toolchain["toolchain"]["channel"] == "1.97.0"


def test_signed_tauri_build_forwards_locked_to_the_cargo_runner() -> None:
    build = (ROOT / "packaging" / "build.sh").read_text(encoding="utf-8")
    workflow = WORKFLOW_PATH.read_text(encoding="utf-8")
    invocations = re.findall(r"^[ \t]*\( cd desktop && npx tauri .*\)[ \t]*$", build, re.MULTILINE)

    assert invocations == ['( cd desktop && npx tauri "${BUILD_ARGS[@]}" -- --locked )']
    assert build.index("BUILD_ARGS+=(--features updater") < build.index(invocations[0])
    assert build.index(invocations[0]) < build.index('--record-build "${BUILD_ARGS[@]}"')
    assert 'if [[ "${GOLAVO_RELEASE_CHANNEL:-}" == stable ]]' in build
    assert "GOLAVO_RELEASE_CHANNEL: ${{ needs.prepare.outputs.channel }}" in workflow
    assert workflow.count("scripts/release_inventory.py validate --require-build") == 2
    assert "uv run --project packaging --frozen bash packaging/build.sh" in workflow
    assert "TAURI_SIGNING_PRIVATE_KEY: ${{ secrets.TAURI_SIGNING_PRIVATE_KEY }}" in workflow


def test_release_workflow_can_only_stage_new_main_candidates() -> None:
    text = WORKFLOW_PATH.read_text(encoding="utf-8")
    workflow = yaml.safe_load(text)
    # PyYAML treats the unquoted YAML 1.1 key 'on' as True.
    assert set(workflow.get("on", workflow.get(True))) == {"workflow_dispatch"}
    jobs = workflow["jobs"]
    assert "github.ref == 'refs/heads/main'" in jobs["prepare"]["if"]
    assert "github.event_name == 'workflow_dispatch'" in jobs["prepare"]["if"]
    for name in ("prepare", "build", "assemble"):
        assert "github.run_attempt == 1" in jobs[name]["if"]
    assert jobs["build"]["needs"] == ["prepare", "preflight"]
    assert jobs["assemble"]["needs"] == ["prepare", "build"]
    assert "needs.prepare.outputs.channel == 'stable'" in jobs["assemble"]["if"]
    assert 'test -z "$EXISTING"' in text
    assert 'TAG="v${VERSION}"' in text
    assert "TAURI_SIGNING_PRIVATE_KEY secret is not configured" in text
    assert "gh release" not in text and "action-gh-release" not in text
    hold = jobs["assemble"]["steps"][-1]
    assert hold["uses"].startswith("actions/upload-artifact@")
    assert hold["with"]["name"] == "golavo-candidate-${{ github.run_id }}-${{ github.run_attempt }}"
    assert hold["with"]["if-no-files-found"] == "error"


def test_signed_windows_probes_are_independent_of_signing_and_publication() -> None:
    jobs = yaml.safe_load(WORKFLOW_PATH.read_text(encoding="utf-8"))["jobs"]
    probe = jobs["windows-probe"]
    assert probe["runs-on"] == "windows-latest"
    assert probe["needs"] == ["prepare", "assemble"]
    assert "needs.prepare.outputs.channel == 'stable'" in probe["if"]
    assert "github.run_attempt == 1" in probe["if"]
    assert "secrets." not in str(probe) and "continue-on-error" not in str(probe)
    assert probe["strategy"]["matrix"]["installer"] == ["nsis", "msi"]
    assert probe["strategy"]["fail-fast"] is False
    assert probe["name"] == "Staged Windows ${{ matrix.installer }}"
    assert jobs["assemble"]["outputs"]["archive"] == "${{ steps.hold.outputs.artifact-id }}"
    download = next(s for s in probe["steps"] if "download-artifact" in s.get("uses", ""))
    assert download["with"]["artifact-ids"] == "${{ needs.assemble.outputs.archive }}"
    assert "run-id" not in download["with"]
    step = probe["steps"][-1]
    assert step["name"] == (
        "Install ${{ matrix.installer }} v0.20.0 ${{ needs.assemble.outputs.archive }} "
        "${{ needs.assemble.outputs[matrix.installer] }}"
    )
    assert step["env"]["GOLAVO_STAGED_DIGEST"] == "${{ needs.assemble.outputs[matrix.installer] }}"
    assert "test-windows-updater.ps1" in step["run"]
    assert "if" not in step
