"""Supplemental test of the actual installed v0.21.0 sidecar. Never pull a model."""

import http.client
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

SOURCE = "a180073f1a8d92101820ce17ef7921e4882afc08"
MATCH = "/api/v1/matches/m_84f50ee82cd69ce5"
MODELS = {"fast": "llama3.2:latest", "deep": "gemma4:12b-it-qat"}


def check(ok, step):
    if not ok:
        raise RuntimeError(step)


def exercise(api, start, gate, selection="all"):
    check(selection in (*MODELS, "cancel", "all"), "unknown check")
    for path, field, value in [
        ("/health", "app", "golavo"),
        ("/api/v1/status", "index_state", "ready"),
    ]:
        while True:
            try:
                if api(path)[field] == value:
                    break
            except ConnectionError:
                pass
            check(time.monotonic() - start < 120, "startup timeout")
            time.sleep(0.2)
        print(f"Engine {field} ready after {time.monotonic() - start:.2f}s")
    api("/api/v1/status", authenticated=False, expected=401)
    baseline = api(MATCH + "/analysis")
    analysis = baseline["analysis"]
    match = analysis["match"]
    check(
        baseline["available"]
        and match["match_id"] == MATCH.split("/")[-1]
        and match["competition"] == "English Premier League"
        and match["home_team"] == "Aston Villa"
        and match["away_team"] == "Leeds United"
        and match["kickoff_utc"] == "2026-12-26T12:30:00Z"
        and baseline["provenance"]["index_sha256"]
        == "0d0be3b3a9ed479c612f49d811cd45dcf40bdc9d82179275e84ba21395206cb7",
        "fixture or index drift",
    )
    elo = next(v for v in analysis["models"] if v["family"] == "elo_ordlogit")
    check(
        analysis["council"]["leading_outcome"] == "home"
        and not analysis["abstained"]
        and elo["probs"] == {"home": 0.43031, "draw": 0.274314, "away": 0.295376},
        "forecast drift",
    )
    print(f"Auth 401, match, index, Villa and Elo verified after {time.monotonic() - start:.2f}s")
    endpoint = MATCH + "/narrative"
    check(api(endpoint, {"provider": "off"})["status"] == "disabled", "AI off")
    available = api("/api/v1/ai/local-models?provider=ollama")
    status = available["status"]
    check(status in ("ready", "unreachable", "no_models", "no_chat_models"), "unknown model state")
    print("Local model service", status)
    names = {item["name"] for item in available["models"]}
    check(not names or status == "ready", "unexpected provider response")
    # The server can choose a different model when a requested one is absent.
    if not (
        (gate == "absent" and status == "unreachable" and not names)
        or (gate == "verified" and names == set(MODELS.values()))
    ):
        print("Model inventory absent or inconsistent. Generation BLOCKED")
        return False
    if selection == "cancel" and not names:
        return False
    if names and selection in ("cancel", "all"):
        job = "cl-win-" + secrets.token_hex(6)
        path = "/api/v1/ai/jobs/" + job
        state = api(
            endpoint,
            dict(
                provider="ollama",
                model=MODELS["fast"],
                depth="fast",
                allow_research=False,
                refresh=True,
                job_id=job,
                async_job=True,
            ),
            expected=202,
        )
        check(state["state"] == "running" and api(path + "/cancel", {})["cancelled"], "cancel")
        time.sleep(5)
        check(
            api(path)["state"] == "cancelled" and api(MATCH + "/analysis") == baseline,
            "cancel recovery",
        )
        print("Running job cancelled, still cancelled after 5s with forecast intact")
        if selection == "cancel":
            return True
    requested = MODELS if selection == "all" else {selection: MODELS[selection]}
    completed = 0
    for depth, model in requested.items():
        request = dict(
            provider="ollama", model=model, depth=depth, allow_research=False, refresh=True
        )
        t = time.monotonic()
        result = api(endpoint, request)
        elapsed = time.monotonic() - t
        print(f"{depth} installed engine narrative endpoint returned in {elapsed:.2f}s")
        check(not result["web_sources"] and not result["cached"], "unexpected research or cache")
        check(api(MATCH + "/analysis") == baseline, "forecast changed")
        if not names:
            check(result["status"] == "unavailable" and not result["narration"], "unsafe fallback")
            print(depth, "unavailable fallback preserved the forecast. Generation BLOCKED")
            continue
        if result["status"] != "ok" or not result["narration"]:
            if "provider call timed out" in result.get("notes", []):
                cause = "provider timeout"
            elif (result.get("reason") or "").startswith("AI output could not be verified"):
                cause = "output rejected"
            else:
                cause = "other fallback"
            print(f"{depth} missing fresh narration ({cause})")
            continue
        check(result["model"] == model, "model changed")
        print(f"{depth} fresh result from {model}, forecast intact")
        completed += 1
    return completed == len(requested)


def main():
    check(
        os.name == "nt"
        and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
        and os.environ.get("GITHUB_REPOSITORY") == "udhawan97/Golavo"
        and os.environ.get("GITHUB_REF") == "refs/heads/chore/verify-windows-17747832247"
        and os.environ.get("GOLAVO_NO_RESEARCH") == "1"
        and os.environ.get("OLLAMA_BASE_URL") == "http://127.0.0.1:11434/v1",
        "expected isolated hosted Windows job",
    )
    root = {"msi": "ProgramFiles", "nsis": "LOCALAPPDATA"}[os.environ["INSTALLER"]]
    binary = Path(os.environ[root]) / "Golavo" / "golavo-sidecar.exe"
    folder = Path(tempfile.mkdtemp(dir=os.environ["RUNNER_TEMP"]))
    (folder / "ledger").mkdir()
    token = secrets.token_hex(32)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    def api(path, body=None, expected=200, authenticated=True):
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=650 if body else 8)
        headers = {"Content-Type": "application/json"}
        if authenticated:
            headers["x-golavo-token"] = token
        try:
            connection.request(
                "GET" if body is None else "POST",
                path,
                None if body is None else json.dumps(body),
                headers,
            )
            response = connection.getresponse()
            check(response.status == expected, "unexpected HTTP status")
            return json.loads(response.read())
        finally:
            connection.close()

    env = dict(
        os.environ,
        GOLAVO_SOURCE_SHA=SOURCE,
        GOLAVO_DATA_DIR=str(folder / "ledger"),
        GOLAVO_TOKEN=token,
        GOLAVO_PORT=str(port),
    )
    start = time.monotonic()
    # Same watcher as the app. Exiting this process retires the isolated sidecar.
    process = subprocess.Popen(
        [str(binary), "--parent-pid", str(os.getpid())],
        cwd=folder,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    passed = exercise(api, start, os.environ["GOLAVO_MODEL_PROBE"], sys.argv[1])
    check(process.poll() is None, "sidecar exited prematurely")
    return 0 if passed else 3


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        # Never echo raw errors, headers, prompt text or a model response to Actions.
        print(
            "Engine check failed",
            type(exc).__name__,
            "line",
            traceback.extract_tb(exc.__traceback__)[-1].lineno,
        )
        sys.exit(1)
