"""Send a task brief to a worker engine and check what it did.

    aos dispatch <brief-file> [--project DIR] [--engine E] [--model M | --tier cheap|standard|hard]
                 [--verify "cmd"] [--expect FILE] [--agent NAME] [--private]
    aos engines

Engines are declared in ~/.agent-os/engines.json (made by `aos engines --apply` from the kit template).
Nothing here knows the name of any engine.

Exit code = worker exit code, except:
  2   refused before sending (a key in the brief, or private material to a free cloud engine)
  3   the worker exited 0 but changed nothing (a quota death often looks like success)
  4   the worker finished but the --verify command failed
  124 the worker ran past --timeout

Guards enforced here, not asked for in the brief:
  - CLI workers cannot `git push` to a network remote (--allow-push lifts it)
  - CLI workers do not inherit key/token environment variables (engine "pass_env" opts in)
  - briefs and outputs are saved to the run record with keys masked
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common
import runlog
from secret_scan import PATS

FOOTER = "Be concise. No filler, no preamble, fewer words."
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL", re.I)
PUSH_PREFIXES = ("https://", "http://", "ssh://", "git://", "git@")
ENGINES: Path | None = None   # tests point this at a throwaway registry


def load_registry() -> dict:
    if ENGINES:
        return json.loads(Path(ENGINES).read_text(encoding="utf-8"))
    return common.load_registry()


def expand(value: str, fields: dict) -> str:
    """Fill {placeholders} from fields and ${NAME} from secrets.env / the environment."""
    store = common.secrets()
    value = re.sub(r"\$\{(\w+)\}", lambda m: store.get(m.group(1)) or os.environ.get(m.group(1), ""), value)
    for key, val in fields.items():
        value = value.replace("{" + key + "}", str(val))
    return value


# --------------------------------------------------------------------------- guards
def find_secrets(text: str) -> list[str]:
    found = [kind for kind, rx in PATS.items() if rx.search(text)]
    found += [n for n, v in common.secrets().items() if len(v) >= 12 and v in text]
    return found


def private_markers(project: str | None = None) -> list[str]:
    """Words that mark material as private: ~/.agent-os/private-markers.txt + the project's own list."""
    words = []
    files = [common.USER_DIR / "private-markers.txt"]
    if project:
        files.append(common.project_dir(Path(project)) / "private-markers.txt")
    for f in files:
        if f.is_file():
            words += [l.strip() for l in f.read_text(encoding="utf-8").splitlines()
                      if l.strip() and not l.strip().startswith("#")]
    return words


def private_hits(text: str, words: list[str]) -> list[str]:
    low = text.lower()
    return sorted({w.lower() for w in words if w.lower() in low})


def redact(text: str) -> str:
    for name, value in common.secrets().items():
        if len(value) >= 12:
            text = text.replace(value, f"[REDACTED:{name}]")
    for kind, rx in PATS.items():
        text = rx.sub(f"[REDACTED:{kind}]", text)
    return text


def worker_env(engine: dict, fields: dict, allow_push: bool = False) -> dict:
    """What a CLI worker inherits: no keys, and a git that cannot push over the network."""
    keep = set(engine.get("pass_env") or [])
    env = {k: v for k, v in os.environ.items() if k in keep or not SECRET_NAME.search(k)}
    for key, raw in (engine.get("env") or {}).items():
        env[key] = expand(raw, fields)
    if not allow_push:
        # Rewrites every network push URL to a scheme git cannot speak. A remote with an explicit
        # pushurl, or gh/vercel CLIs, are not covered, so briefs still say "do not push".
        names = ["GIT_CONFIG_COUNT"]
        env["GIT_CONFIG_COUNT"] = str(len(PUSH_PREFIXES))
        for i, prefix in enumerate(PUSH_PREFIXES):
            env[f"GIT_CONFIG_KEY_{i}"] = "url.no-push-from-agent-os://.pushInsteadOf"
            env[f"GIT_CONFIG_VALUE_{i}"] = prefix
            names += [f"GIT_CONFIG_KEY_{i}", f"GIT_CONFIG_VALUE_{i}"]
        env["WSLENV"] = ":".join(filter(None, [env.get("WSLENV", "")] + names))   # WSL-hosted workers
    return env


def is_local(engine: dict) -> bool:
    return bool(re.match(r"https?://(localhost|127\.0\.0\.1)[:/]", engine.get("base_url", "")))


def run_verify(command: str, project: str, timeout_s: int = 900) -> tuple[int, str]:
    """The acceptance command. The Supervisor writes it, never a worker."""
    try:
        p = subprocess.run(command, shell=True, cwd=project, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return 1, f"verify command ran past {timeout_s}s"
    except OSError as e:
        return 1, f"verify command could not start: {e}"
    return p.returncode, (p.stdout + p.stderr)[-3000:]


# --------------------------------------------------------------------------- adapters
def agy_event(line: str, fields: dict):
    """One `agy --output-format stream-json` line → readable text, or None."""
    try:
        ev = json.loads(line)
    except ValueError:
        return line
    if not isinstance(ev, dict):
        return line
    if ev.get("event") == "result":
        res = ev.get("result") or {}
        fields["_usage"] = res.get("usage") or {}
        return f"\n[agy] {res.get('status', '?')} · {res.get('num_turns', '?')} turn(s)\n"
    step = ev.get("step_update") or {}
    if step.get("step_type") == "tool" and step.get("state") == "ACTIVE":
        params = (step.get("tool_info") or {}).get("parameters") or {}
        detail = next(iter(params.values()), "") if params else ""
        return f"[tool] {step.get('tool_name', '?')}: {str(detail)[:160]}\n"
    return step.get("text_delta") or None


def run_cli(engine: dict, fields: dict, timeout_s: int) -> tuple[int, str]:
    args = list(engine.get("args", []))
    if fields.get("model"):
        args += engine.get("model_args", [])
    if fields.get("agent"):
        args += engine.get("agent_args", [])
    cmd = [engine["exe"]] + [expand(a, fields) for a in args]
    cwd = expand(engine["cwd"], fields) if engine.get("cwd") else None
    env = worker_env(engine, fields, fields.get("allow_push", False))
    try:
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")
    except OSError as e:
        print(f"could not start {engine['exe']}: {e}", file=sys.stderr)
        return 1, ""
    timed_out = threading.Event()

    def stop():
        timed_out.set()
        proc.kill()

    timer = threading.Timer(timeout_s, stop)
    timer.start()
    lines, agy_json = [], engine.get("stream_format") == "agy-json"
    try:
        for line in proc.stdout:
            if agy_json:
                line = agy_event(line, fields)
                if line is None:
                    continue
            print(line, end="", flush=True)
            lines.append(line)
        proc.wait()
    finally:
        timer.cancel()
    if timed_out.is_set():
        print(f"[timeout] stopped after {timeout_s}s", file=sys.stderr)
        return 124, "".join(lines)
    return proc.returncode, "".join(lines)


def run_http_openai(engine: dict, fields: dict, timeout_s: int) -> tuple[int, str]:
    """Any OpenAI-compatible endpoint: Groq, Gemini, OpenRouter, NVIDIA NIM, Ollama, LM Studio..."""
    payload = {"model": fields["model"], "messages": [{"role": "user", "content": fields["brief"]}],
               "max_tokens": engine.get("max_tokens", 4096)}
    req = urllib.request.Request(
        expand(engine["base_url"], fields).rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {expand(engine.get('api_key', ''), fields)}",
                 "Content-Type": "application/json", "User-Agent": "agent-os-dispatch"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        print(f"{engine['base_url']} returned {e.code}: {e.read().decode(errors='replace')[:300]}", file=sys.stderr)
        return 1, ""
    except (urllib.error.URLError, TimeoutError) as e:
        print(f"{engine['base_url']} unreachable or timed out: {e}", file=sys.stderr)
        return 1, ""
    message = (data.get("choices") or [{}])[0].get("message") or {}
    text = message.get("content") or message.get("reasoning_content") or ""
    if not text.strip():   # some gateways answer 200 with an error body
        print(f"{engine['base_url']} returned no text: {json.dumps(data)[:300]}", file=sys.stderr)
        return 1, ""
    print(text)
    fields["_usage"] = data.get("usage") or {}
    return 0, text


ADAPTERS = {"cli": run_cli, "http_openai": run_http_openai}


# --------------------------------------------------------------------------- did anything change?
def project_state(project: str):
    """Fingerprint of HEAD + working tree, or None outside git. Sees self-committing workers too."""
    def git(*a):
        return subprocess.run(["git", "-C", project, *a], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=120)
    try:
        status = git("status", "--porcelain", "-uall", "--", ".")
        if status.returncode != 0:
            return None
        head, diff = git("rev-parse", "HEAD").stdout, git("diff", "HEAD", "--", ".").stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    untracked = ""
    for line in status.stdout.splitlines():
        if line.startswith("?? "):
            try:
                st = (Path(project) / line[3:].strip('"')).stat()
                untracked += f"{line}{st.st_size}:{st.st_mtime_ns}"
            except OSError:
                pass
    return hashlib.sha256((head + status.stdout + diff + untracked).encode()).hexdigest()


def file_stamp(path: Path):
    try:
        return path.stat().st_mtime
    except OSError:
        return None


def log_usage(engine: str, model: str, usage: dict) -> None:
    common.USER_DIR.mkdir(parents=True, exist_ok=True)
    row = {"date": datetime.now().isoformat(timespec="seconds"), "engine": engine, "model": model,
           "input": int(usage.get("prompt_tokens") or usage.get("input_tokens") or 0),
           "output": int(usage.get("completion_tokens") or usage.get("output_tokens") or 0)}
    with (common.USER_DIR / "usage.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def runs_dir(project: str) -> Path:
    local = common.project_dir(Path(project))
    if "workers" in common.load_features(Path(project)).get("enabled", []):
        return local / "runs"
    return common.USER_DIR / "runs"


# --------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(prog="aos dispatch")
    ap.add_argument("brief", nargs="?")
    ap.add_argument("--project")
    ap.add_argument("--engine")
    ap.add_argument("--model")
    ap.add_argument("--tier", choices=["cheap", "standard", "hard"])
    ap.add_argument("--timeout", type=int, default=15, help="minutes")
    ap.add_argument("--expect", help="file (relative to --project) the run must create or update")
    ap.add_argument("--agent", help="prebuilt agent from the kit's agents/ (engines with agent_args)")
    ap.add_argument("--verify", help="command run in --project afterwards; done only if it exits 0")
    ap.add_argument("--private", action="store_true", help="private material: refuse free cloud engines")
    ap.add_argument("--allow-push", action="store_true")
    ap.add_argument("--allow-secrets", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    registry = load_registry()
    engines = registry.get("engines", {})
    if args.list:
        for name, e in engines.items():
            state = "on " if e.get("enabled") else "off"
            edits = "edits files" if e.get("edits_files") else "text only"
            print(f"  [{state}] {name:11} {e.get('cost', '?'):13} {edits}")
        return 0
    if not args.brief or not args.project:
        ap.error("brief and --project are required (or use --list)")

    name = args.engine or registry.get("default") or next((n for n, e in engines.items() if e.get("enabled")), None)
    engine = engines.get(name or "")
    if not engine:
        raise SystemExit(f"No engine {name!r}. Run `aos engines` to see what is set up.")
    if not engine.get("enabled"):
        raise SystemExit(f"Engine {name!r} is off. `aos doctor` shows how to set it up.")
    adapter = ADAPTERS.get(engine.get("type"))
    if not adapter:
        raise SystemExit(f"Engine {name!r} has unknown type {engine.get('type')!r}.")
    if args.agent:
        if not engine.get("agent_args"):
            raise SystemExit(f"Engine {name!r} cannot run prebuilt agents.")
        if not (common.KIT / "agents" / args.agent / "agent.md").is_file():
            raise SystemExit(f"No agent {args.agent!r} in {common.KIT / 'agents'}.")

    brief_path = Path(args.brief)
    brief = brief_path.read_text(encoding="utf-8")
    if FOOTER not in brief:
        brief = brief.rstrip() + "\n\n" + FOOTER + "\n"
    project = str(Path(args.project).resolve())
    model = args.model or (engine.get("tiers") or {}).get(args.tier or "", "") or engine.get("default_model", "")
    verify = args.verify or common.load_features(Path(project)).get("verify", "")

    # Refuse before anything leaves this machine.
    leaked = find_secrets(brief)
    if leaked and not args.allow_secrets:
        print(f"[refused] the brief contains a key ({', '.join(sorted(set(leaked)))}). Remove it; "
              "workers read keys from the project's .env, never from a brief.", file=sys.stderr)
        return 2
    free_cloud = engine.get("cost") == "free" and not is_local(engine)
    if args.private and free_cloud:
        print(f"[refused] {name} is a free cloud engine and may keep prompts for training. "
              "Use a paid, local or subscription engine for private material.", file=sys.stderr)
        return 2
    hits = private_hits(brief, private_markers(project))
    if hits and free_cloud:
        print(f"[refused] the brief contains private markers ({', '.join(hits)}) and {name} is a free cloud "
              "engine. Edit ~/.agent-os/private-markers.txt if this is wrong.", file=sys.stderr)
        return 2
    if not engine.get("edits_files"):
        print(f"[note] {name} returns text only; it cannot modify {Path(project).name}.", file=sys.stderr)

    fields = {"brief": brief, "brief_file": str(brief_path.resolve()), "model": model, "project": project,
              "timeout": args.timeout, "agent": args.agent or "", "allow_push": args.allow_push}
    print(f"[dispatch] {name} · {model or 'default model'} · {Path(project).name}", file=sys.stderr)
    expect = Path(project) / args.expect if args.expect else None
    stamp_before = file_stamp(expect) if expect else None
    state_before = project_state(project) if engine.get("edits_files") and not expect else None

    started = time.time()
    code, output = adapter(engine, fields, args.timeout * 60 + 60)
    if fields.get("_usage"):
        log_usage(name, model, fields["_usage"])

    status = "done" if code == 0 else "timeout" if code == 124 else "failed"
    if code == 0:
        if expect:
            after = file_stamp(expect)
            unchanged = after is None or after == stamp_before
        else:
            unchanged = state_before is not None and project_state(project) == state_before
        if unchanged:
            status, code = "no-change", 3
            print(f"[no-change] {name} exited 0 but "
                  f"{'did not write ' + args.expect if expect else 'changed nothing'}. Treat as FAILED.",
                  file=sys.stderr)
    if code == 0 and verify:
        vcode, vout = run_verify(verify, project)
        output += f"\n\n--- verify: {verify} (exit {vcode}) ---\n{vout}"
        if vcode == 0:
            status = "verified"
            print(f"[verified] {verify}", file=sys.stderr)
        else:
            status, code = "verify-failed", 4
            print(f"[verify-failed] {verify} exited {vcode}:\n{vout[-1500:]}", file=sys.stderr)

    try:
        rec = runlog.write_run((f"{args.agent}: " if args.agent else "") + brief_path.stem.replace("-", " "),
                               name, status, runs_dir=runlog.RUNS or runs_dir(project), model=model,
                               project=Path(project).name, brief=redact(brief), output=redact(output),
                               duration=time.time() - started, returncode=code)
        print(f"[record] {rec}", file=sys.stderr)
    except OSError as e:
        print(f"warning: could not write run record: {e}", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
