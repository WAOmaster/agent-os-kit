"""Self-check for dispatch guards and change detection. Uses a fake worker; spends nothing."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
tmp_home = tempfile.mkdtemp()
os.environ["AGENT_OS_HOME"] = tmp_home          # never touch the real ~/.agent-os
sys.path.insert(0, str(KIT / "scripts"))
import dispatch
import runlog

FAKE_KEY = "AIza" + "A" * 35   # shaped like a Google key, not a real one

assert "google_api_key" in dispatch.find_secrets(f"use {FAKE_KEY} here")
assert dispatch.find_secrets("nothing to see") == []
assert dispatch.private_hits("Draft for Acme Corp", ["acme corp"]) == ["acme corp"]
assert dispatch.private_hits("load balancers", ["acme corp"]) == []
assert FAKE_KEY not in dispatch.redact(f"key={FAKE_KEY}")

os.environ["FAKE_SERVICE_TOKEN"] = "x"
os.environ["HARMLESS_SETTING"] = "y"
env = dispatch.worker_env({}, {})
assert "FAKE_SERVICE_TOKEN" not in env, "workers must not inherit tokens"
assert env.get("HARMLESS_SETTING") == "y"
assert "FAKE_SERVICE_TOKEN" in dispatch.worker_env({"pass_env": ["FAKE_SERVICE_TOKEN"]}, {})
assert "GIT_CONFIG_COUNT" not in dispatch.worker_env({}, {}, allow_push=True)
assert dispatch.is_local({"base_url": "http://localhost:11434/v1"})
assert not dispatch.is_local({"base_url": "https://api.groq.com/openai/v1"})

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    repo = tmp / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    g = ["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t"]
    subprocess.run(g + ["commit", "-q", "--allow-empty", "-m", "x"], check=True)
    subprocess.run(g + ["remote", "add", "origin", "https://example.invalid/none.git"], check=True)
    push = subprocess.run(g + ["push", "origin", "HEAD"], env=env, capture_output=True, text=True)
    assert push.returncode != 0 and "no-push-from-agent-os" in push.stderr, push.stderr

    assert dispatch.run_verify("exit 0", str(repo))[0] == 0
    code, out = dispatch.run_verify("echo broken && exit 7", str(repo))
    assert code == 7 and "broken" in out

    # change detection
    s0 = dispatch.project_state(str(repo))
    (repo / "a.txt").write_text("1")
    assert dispatch.project_state(str(repo)) != s0, "an untracked file must be seen"
    assert dispatch.project_state(str(tmp)) is None, "outside git must be None"

    runlog.RUNS = tmp / "runs"
    a = runlog.write_run("same", "x", "done", output="START" + "." * 7000 + "EVIDENCE-END")
    b = runlog.write_run("same", "x", "done")
    assert a != b and "EVIDENCE-END" in a.read_text(encoding="utf-8")

    worker = tmp / "worker.py"
    worker.write_text("import sys, pathlib, time\nmode = sys.argv[1]\n"
                      "if mode == 'sleep': time.sleep(60)\n"
                      "if mode != 'idle': pathlib.Path('out.txt').write_text(mode)\n"
                      f"print('worker says {FAKE_KEY}')\n")
    engines = tmp / "engines.json"
    engines.write_text(json.dumps({"default": "fake", "engines": {
        "fake": {"type": "cli", "exe": sys.executable, "args": [str(worker)], "model_args": ["{model}"],
                 "cwd": "{project}", "edits_files": True, "enabled": True, "cost": "free"},
        "freecloud": {"type": "http_openai", "base_url": "https://example.invalid/v1",
                      "edits_files": False, "enabled": True, "cost": "free"}}}))
    dispatch.ENGINES = engines
    brief = tmp / "brief.md"
    brief.write_text("do the thing")
    leaky = tmp / "leaky.md"
    leaky.write_text(f"use this key {FAKE_KEY}")
    Path(tmp_home, "private-markers.txt").write_text("# test\nacme corp\n")
    private = tmp / "private.md"
    private.write_text("Summarise the Acme Corp contract.")

    def run(*argv, timeout_s=None):
        real = dispatch.run_cli
        if timeout_s is not None:
            dispatch.ADAPTERS["cli"] = lambda e, f, t: real(e, f, timeout_s)
        sys.argv = ["dispatch.py", *map(str, argv)]
        try:
            return dispatch.main()
        finally:
            dispatch.ADAPTERS["cli"] = real

    def last():
        return max((tmp / "runs").glob("*/*.md"), key=lambda f: f.stat().st_mtime).read_text(encoding="utf-8")

    assert run(leaky, "--project", repo) == 2, "a brief holding a key must be refused"
    assert run(brief, "--project", repo, "--engine", "freecloud", "--private") == 2
    assert run(private, "--project", repo, "--engine", "freecloud") == 2, "private markers to a free engine"
    assert run(brief, "--project", repo, "--model", "ok", "--verify", "exit 0") == 0
    rec = last()
    assert "status: verified" in rec and "worker says" in rec and FAKE_KEY not in rec
    assert run(brief, "--project", repo, "--model", "ok2", "--verify", "exit 1") == 4
    assert run(brief, "--project", repo, "--model", "idle") == 3, "no change must be a failure"
    assert run(brief, "--project", repo, "--model", "sleep", timeout_s=2) == 124
print("ok")
