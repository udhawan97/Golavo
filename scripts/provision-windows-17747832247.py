"""One owner-requested setup on two fresh hosted Windows VMs, before offline tests."""

import hashlib
import json
import os
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

BASE = "cdac4c8fe1de564f9cc4bc807499dc75f08f116c"
REF = "refs/heads/chore/verify-windows-17747832247"
CLI = "https://github.com/ollama/ollama/releases/download/v0.40.26/ollama-windows-amd64.zip"
CLI_SHA = "29af00634c3e9122d0c48bc4973b96b5a1fd62ce359b0a25043c36c522bfc891"
MANIFESTS = {
    "llama3.2/latest": "a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72",
    "gemma4/12b-it-qat": "38044be4f923e5a55264ed7df4eaac2676651a905f735197c504045140c02bd3",
}


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def verify(file, expected, size=None):
    if size is not None:
        check(file.stat().st_size == size, "wrong size")
    with file.open("rb") as stream:
        check(hashlib.file_digest(stream, "sha256").hexdigest() == expected, "digest mismatch")


def fetch(url, dest, expected, size=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    check(not os.path.lexists(dest), "unexpected file")
    # Use only public, pinned files. Suppress all redirect URLs and response bodies.
    curl = Path(os.environ["SystemRoot"]) / "System32" / "curl.exe"
    result = subprocess.run(
        [
            str(curl),
            "-q",
            "-fsL",
            "--proto",
            "=https",
            "--proto-redir",
            "=https",
            "--connect-timeout",
            "25",
            "--max-time",
            "600",
            "--retry",
            "2",
            "--max-filesize",
            str(size or 16384),
            "-o",
            str(dest),
            url,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    check(result.returncode == 0, f"public transfer failed (curl {result.returncode})")
    verify(dest, expected, size)


def setup(folder):
    folder.mkdir()
    check(shutil.disk_usage(folder).free >= 11 * 1024**3, "insufficient free disk")
    archive = folder / "cli.zip"
    fetch(CLI, archive, CLI_SHA, 1812044673)
    with zipfile.ZipFile(archive) as src:
        # This runner has no GPU. Use the top-level CPU runtime from the pinned ZIP.
        for entry in src.namelist():
            if entry == "ollama.exe" or (
                entry.startswith("lib/ollama/")
                and entry.count("/") == 2
                and not entry.endswith("/")
            ):
                src.extract(entry, folder)
    archive.unlink()
    for exe in ("ollama.exe", "lib/ollama/llama-server.exe"):
        check((folder / exe).is_file(), "missing runtime")
    print("Verified Ollama v0.40.26 archive", CLI_SHA)
    for path, expected in MANIFESTS.items():
        name, tag = path.split("/")
        registry = f"https://registry.ollama.ai/v2/library/{name}/"
        manifest = folder / "models/manifests/registry.ollama.ai/library" / path
        fetch(registry + "manifests/" + tag, manifest, expected)
        data = json.loads(manifest.read_bytes())
        for layer in [data["config"], *data["layers"]]:
            digest = layer["digest"]
            sha = digest.removeprefix("sha256:")
            check(digest == "sha256:" + sha and len(sha) == 64 and sha.isalnum(), "bad blob name")
            target = folder / "models/blobs" / ("sha256-" + sha)
            if target.exists():
                verify(target, sha, layer["size"])
            else:
                fetch(registry + "blobs/" + digest, target, sha, layer["size"])
        print("Verified manifest and all blobs", name + ":" + tag, expected)


def main():
    env = os.environ
    check(
        os.name == "nt"
        and env.get("RUNNER_ENVIRONMENT") == "github-hosted"
        and env.get("RUNNER_OS") == "Windows"
        and env.get("RUNNER_ARCH") == "X64"
        and env.get("GITHUB_REPOSITORY") == "udhawan97/Golavo"
        and env.get("GITHUB_ACTOR") == "udhawan97"
        and env.get("GITHUB_REF") == REF
        and env.get("GITHUB_EVENT_NAME") == "push"
        and env.get("GITHUB_RUN_ATTEMPT") == "1"
        and env.get("INSTALLER") in ("nsis", "msi")
        and env.get("GITHUB_WORKFLOW_REF")
        == f"udhawan97/Golavo/.github/workflows/verify-windows-17747832247.yml@{REF}",
        "not the authorized hosted job",
    )
    event = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_bytes())
    check(
        event["before"] == BASE
        and event["after"] == env["GITHUB_SHA"]
        and event["repository"]["private"] is False
        and not event["forced"],
        "wrong push",
    )
    start = time.monotonic()
    setup(Path(env["RUNNER_TEMP"]) / "golavo-ollama")
    print(f"Offline model files ready in {time.monotonic() - start:.1f}s")


if __name__ == "__main__":
    main()
