"""aos: the Agent OS command. Run from inside any project.

  aos onboard [--json]            look at this machine + this codebase, recommend features (changes nothing)
  aos doctor  [--json]            machine only: agent hosts, tools, which worker engines can work and how to add the rest
  aos scan    [--json]            codebase only: languages, test/build commands, CI, existing agent instructions
  aos enable  <feature...> [--yes] [--verify "cmd"]   preview, then (with --yes) switch features on
  aos disable <feature...> [--yes]
  aos mode                        project or global? (global = Agent OS in every project on this machine)
  aos mode global [--features a,b] [--adopt path,path] [--yes]   move to global; adopts projects already set up
  aos mode project [--yes]        back to per-project mode, undoing exactly what global mode changed
  aos where                       this project's Agent OS folder (global mode: sets it up on first use)
  aos engines [--apply] [--yes]   list engines; --apply writes ~/.agent-os/engines.json with ready ones on
  aos engines --test NAME         send one tiny prompt to prove an engine answers (one call)
  aos dispatch <brief> [...]      send a brief to a worker (project = this folder; see `aos dispatch -h`)
  aos guard "<command>"           would command-guard stop this command? (checks only; runs nothing)
  aos usage                       tokens per engine from ~/.agent-os/usage.jsonl
  aos install [--yes] [--hosts claude,codex,agy]   put `aos` on PATH, the skills (and Claude Code agents) where each host finds them
  aos update [--check] [--yes]    newer kit published? --check only looks; otherwise previews, then --yes updates
  aos check                       run the kit's self-tests
  aos root                        print where the kit lives

Features: memory, rules, workers, quality, secret-guard, update-check, agents, command-guard.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import addons
import common
import envscan
import features
import globalmode
import update_check

KIT_MARK = "<!-- agent-os-kit -->"
# Skills the kit used to ship. `aos install` (and so `aos update`) removes our old copies of them.
RETIRED_SKILLS = ["aos-consolidate", "aos-improve"]   # merged into aos-tune


def flag(args: list[str], name: str) -> bool:
    if name in args:
        args.remove(name)
        return True
    return False


def option(args: list[str], name: str):
    if name in args:
        i = args.index(name)
        value = args[i + 1] if i + 1 < len(args) else ""
        del args[i:i + 2]
        return value
    return None


# --------------------------------------------------------------------------- reports
def print_doctor(d: dict) -> None:
    print(f"Machine: {d['os']} · Python {d['python']['version']}"
          + ("" if d["python"]["ok"] else "  (needs 3.10 or newer: python.org/downloads)"))
    host = d["hosts"].get(d["host"], {}).get("name", "not detected")
    print(f"Running inside: {host}")
    print("Agent hosts installed: " + (", ".join(h["name"] for h in d["hosts"].values() if h["installed"]) or "none"))
    missing = [f"{t} ({v['why']})" for t, v in d["tools"].items() if not v["installed"]]
    print("Tools: " + ", ".join(t for t, v in d["tools"].items() if v["installed"])
          + (f"\n  not found: {'; '.join(missing)}" if missing else ""))
    ready = {n: e for n, e in d["engines"].items() if e["ready"]}
    print("\nWorker engines ready: " + (", ".join(f"{n} ({'edits files' if e['edits_files'] else 'text'}, {e['cost']})"
                                                for n, e in ready.items()) or "none yet"))
    clis = [n for n, e in ready.items() if e["why"].startswith("installed")]
    if clis:
        print(f"  (installed CLIs; sign-in is not checked. Prove one with: aos engines --test {clis[0]})")
    todo = {n: e for n, e in d["engines"].items() if not e["ready"]}
    if todo:
        print("Could add (each is optional):")
        for n, e in todo.items():
            print(f"  - {n}: {e['why']}. {e['setup']}  {e['url']}")
    if ready and not d["user_engines"]:
        print("\nNext: `aos engines --apply` to switch the ready engines on.")
    if not d["secrets_file"]:
        print(f"Keys go in {Path(d['user_dir']) / 'secrets.env'} (created by `aos engines --apply`), never in a repo.")


def print_scan(s: dict) -> None:
    print(f"Project: {s['root']}" + ("" if s["is_git"] else "  (not a git repo)"))
    print(f"  {s['files']} files · languages: {', '.join(s['languages']) or 'none yet'}")
    print("  commands: " + ("; ".join(f"{k} = {v}" for k, v in s["commands"].items()) or "no test/build command found"))
    print(f"  CI: {', '.join(s['ci']) or 'none'} · agent instructions: {', '.join(s['instructions']) or 'none'}")
    print(f"  domain pack: {s['domain'] or 'none fits (core checklists still apply)'}")
    if s["env_committed"]:
        print(f"  WARNING: env files tracked in git: {', '.join(s['env_committed'])}. They may hold keys.")
    if s["features"].get("enabled"):
        print(f"  Agent OS features on: {', '.join(s['features']['enabled'])}")


def onboard(as_json: bool) -> int:
    root = common.project_root()
    d, s = envscan.doctor(), envscan.scan(root)
    rec = features.recommended(s, d)
    table = {}
    for name, desc in features.FEATURES.items():
        ok, why = features.availability(name, root, s)
        state = "on" if name in s["features"].get("enabled", []) else \
            "recommended" if ok and name in rec else "available" if ok else "unavailable"
        table[name] = {"state": state, "what": desc, "why": why}
    extra = addons.for_machine(d)
    if as_json:
        print(json.dumps({"doctor": d, "scan": s, "features": table, "addons": extra}, indent=2))
        return 0
    print_doctor(d)
    print()
    print_scan(s)
    print("\n" + globalmode.status())
    print("\nAgent OS features (nothing is switched on without the user's yes):")
    for name, t in table.items():
        print(f"  [{t['state']:11}] {name:13} {t['what']}" + (f"  ({t['why']})" if t["why"] else ""))
    pick = [n for n, t in table.items() if t["state"] == "recommended"]
    if pick:
        print(f"\nTo preview the recommended set: aos enable {' '.join(pick)}")
    if extra:
        print("\n" + addons.render(extra, {n: h["name"] for n, h in d["hosts"].items()}))
    return 0


# --------------------------------------------------------------------------- engines
def test_engine(name: str) -> int:
    """Send one tiny prompt to prove the engine answers (catches expired sign-ins). Costs one call."""
    import tempfile
    import dispatch
    engine = common.load_registry().get("engines", {}).get(name)
    if not engine:
        print(f"No engine {name!r}.")
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        fields = {"brief": "Reply with the single word: ready", "brief_file": "", "project": tmp, "timeout": 2,
                  "model": (engine.get("tiers") or {}).get("cheap") or engine.get("default_model", ""), "agent": ""}
        code, out = dispatch.ADAPTERS[engine["type"]](engine, fields, 180)
    ok = code == 0 and "ready" in out.lower()
    print(f"\n{name}: {'answers - working' if ok else 'did not answer correctly - check its sign-in or key (aos doctor)'}")
    return 0 if ok else 1


def engines(args: list[str]) -> int:
    name = option(args, "--test")
    if name:
        return test_engine(name)
    if not flag(args, "--apply"):
        return subprocess.run([sys.executable, str(common.KIT / "scripts" / "dispatch.py"), "--list"]).returncode
    yes = flag(args, "--yes")
    template = json.loads(common.TEMPLATE.read_text(encoding="utf-8"))
    path = common.user_engines_file()
    current = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    out = {**template, "engines": {}, "default": current.get("default", "")}
    lines = []
    for name, tmpl in template["engines"].items():
        block = {**tmpl, **current.get("engines", {}).get(name, {})}   # keep the user's own edits
        ok, why = envscan.engine_status(block)
        if block.get("enabled") != ok:
            lines.append(f"{'switch on ' if ok else 'switch off'} {name} ({why})")
        block["enabled"] = ok
        out["engines"][name] = block
    for name, block in current.get("engines", {}).items():   # engines the user added themselves
        out["engines"].setdefault(name, block)
    if not out["default"]:
        out["default"] = next((n for n, e in out["engines"].items() if e["enabled"] and e.get("edits_files")), "")
    secrets = common.USER_DIR / "secrets.env"
    names = sorted({e["requires"]["secret"] for e in template["engines"].values() if "secret" in e.get("requires", {})})
    print(("Applying" if yes else "Would make these changes (nothing written yet)") + ":")
    for l in lines or ["engine list already matches this machine"]:
        print(f"  - {l}")
    print(f"  - write {path} (default engine: {out['default'] or 'none'})")
    if not secrets.exists():
        print(f"  - create {secrets} with empty slots for: {', '.join(names)}")
    if not yes:
        print("\nRe-run with --yes to apply.")
        return 0
    common.USER_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    if not secrets.exists():
        secrets.write_text("# API keys for Agent OS worker engines. This file never goes in a repo.\n"
                           "# Fill only the ones you want; `aos engines --apply` re-checks.\n"
                           + "".join(f"# {n}=\n" for n in names), encoding="utf-8")
        try:
            secrets.chmod(0o600)
        except OSError:
            pass
    markers = common.USER_DIR / "private-markers.txt"
    if not markers.exists():
        markers.write_text("# One word or phrase per line (employer, client, project codenames).\n"
                           "# A brief containing any of them is refused by free cloud engines.\n", encoding="utf-8")
    return 0


# --------------------------------------------------------------------------- install
def install(args: list[str]) -> int:
    yes = flag(args, "--yes")
    hosts = option(args, "--hosts")
    d = envscan.doctor()
    chosen = hosts.split(",") if hosts else [n for n, h in d["hosts"].items() if h["installed"]]
    as_plugin = ".claude" in common.KIT.parts and "plugins" in common.KIT.parts
    steps = []
    bin_dir = Path.home() / ".local" / "bin"
    aos_py = (common.KIT / "scripts" / "aos.py")
    steps.append((f"put `aos` on PATH: {bin_dir / 'aos'} (+ aos.cmd on Windows)", lambda: shim(bin_dir, aos_py)))
    for host in chosen:
        if host not in envscan.HOSTS:
            print(f"  unknown host {host!r}; choose from {', '.join(envscan.HOSTS)}")
            return 2
        if host == "claude" and as_plugin:
            continue   # the Claude Code plugin already provides the skills
        dest = envscan.HOSTS[host]["skills"]
        for skill in sorted((common.KIT / "skills").iterdir()):
            target = dest / skill.name
            if target.exists() and KIT_MARK not in (target / "SKILL.md").read_text(encoding="utf-8", errors="replace"):
                print(f"  skip {target}: a skill of that name already exists and is not ours")
                continue
            steps.append((f"{'update' if target.exists() else 'add'} skill {skill.name} for "
                          f"{envscan.HOSTS[host]['name']} in {dest}", copy_skill(skill, target)))
        steps += retired_skill_steps(dest)
        if host == "claude":
            steps += claude_agent_steps(envscan.HOSTS["claude"]["dir"] / "agents")
    print(("Installing" if yes else "Would make these changes (nothing written yet)") + ":")
    for desc, fn in steps:
        print(f"  - {desc}")
        if yes:
            fn()
    if not yes:
        print("\nRe-run with --yes to apply.")
    elif str(bin_dir).lower() not in os.environ.get("PATH", "").lower():
        print(f"\nNOTE: add {bin_dir} to PATH, or call `python \"{aos_py}\"` directly.")
    return 0


def shim(bin_dir: Path, aos_py: Path) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    (bin_dir / "aos").write_text(f'#!/bin/sh\nPY="$(command -v python3 || command -v python)"\n'
                                 f'exec "$PY" "{aos_py.as_posix()}" "$@"\n', encoding="utf-8", newline="\n")
    (bin_dir / "aos").chmod(0o755)
    if os.name == "nt":
        (bin_dir / "aos.cmd").write_text(f'@echo off\r\npython "{aos_py}" %*\r\n', encoding="utf-8")


def retired_skill_steps(dest: Path) -> list:
    """Steps that remove skills the kit no longer ships from dest, only where the copy there is ours."""
    steps = []
    for name in RETIRED_SKILLS:
        target = dest / name
        if not target.exists():
            continue
        skill_md = target / "SKILL.md"
        if not skill_md.is_file() or KIT_MARK not in skill_md.read_text(encoding="utf-8", errors="replace"):
            print(f"  keep {target}: it is not Agent OS's copy")
            continue
        steps.append((f"remove retired skill {name} from {dest}", remove_tree(target)))
    return steps


def remove_tree(path: Path):
    return lambda: shutil.rmtree(path)


def claude_agent_steps(dest: Path) -> list:
    """Steps that copy the Claude Code versions of the prebuilt agents to dest (the plugin loads them itself)."""
    steps = []
    for src in sorted((common.KIT / "claude-agents").glob("*.md")):
        target = dest / src.name
        if target.exists() and KIT_MARK not in target.read_text(encoding="utf-8", errors="replace"):
            print(f"  skip {target}: an agent of that name already exists and is not ours")
            continue
        steps.append((f"{'update' if target.exists() else 'add'} agent {src.stem} for Claude Code in {dest}",
                      copy_file(src, target)))
    return steps


def copy_file(src: Path, dest: Path):
    def fn():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    return fn


def copy_skill(src: Path, dest: Path):
    def fn():
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(src, dest)
    return fn


# --------------------------------------------------------------------------- small commands
def usage() -> int:
    f = common.USER_DIR / "usage.jsonl"
    totals = {}
    if f.is_file():
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            t = totals.setdefault(r.get("engine", "?"), [0, 0, 0])
            t[0] += 1
            t[1] += r.get("input", 0)
            t[2] += r.get("output", 0)
    if not totals:
        print("No usage logged yet.")
    for name, (calls, inp, out) in sorted(totals.items()):
        print(f"  {name:11} {calls:5} calls  {inp:>10,} in  {out:>9,} out")
    return 0


def check() -> int:
    failed = 0
    for test in sorted((common.KIT / "tests").glob("test_*.py")):
        p = subprocess.run([sys.executable, str(test)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(f"  {'ok  ' if p.returncode == 0 else 'FAIL'} {test.name}")
        if p.returncode:
            failed += 1
            print((p.stdout + p.stderr)[-1500:])
    return 1 if failed else 0


def update(args: list[str]) -> int:
    """Check, then (git installs) pull and refresh the copied skills. Never runs without --yes."""
    yes = flag(args, "--yes")
    local, latest = update_check.check(force=True)
    if not update_check.newer(latest, local):
        print(f"Agent OS {local} is up to date." if latest else
              f"Agent OS {local}; could not reach the update source (offline, or not published yet).")
        return 0
    kind = update_check.install_kind()
    print(f"Agent OS {local} -> {latest} is available.", flush=True)
    if flag(args, "--check"):
        return 0
    if kind != "git":
        print(update_check.notice(local, latest).split("To update, ", 1)[1])
        return 0
    kit = str(common.KIT)
    if subprocess.run(["git", "-C", kit, "fetch", "-q", "origin"]).returncode:
        print("Could not fetch the update (network?). Nothing changed.")
        return 1
    if subprocess.run(["git", "-C", kit, "status", "--porcelain"], capture_output=True, text=True).stdout.strip():
        print(f"The kit folder {kit} has local edits; update it by hand (git pull) so they are not lost.")
        return 1
    print("What changed:", flush=True)
    subprocess.run(["git", "-C", kit, "log", "--oneline", "HEAD..@{u}"])
    if not yes:
        print("\nRe-run with --yes to update (git pull --ff-only, then refresh the skills each agent host uses).")
        return 0
    if subprocess.run(["git", "-C", kit, "pull", "--ff-only", "-q"]).returncode:
        print("Update failed (the kit's history diverged). Nothing changed.")
        return 1
    subprocess.run([sys.executable, str(common.KIT / "scripts" / "aos.py"), "install", "--yes"])
    print("Updated. In each project with the rules feature, run `aos enable rules --yes` to refresh its block.")
    return 0


def main() -> int:
    cmd, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("help", [])
    if cmd not in ("update", "check", "help", "-h", "--help"):
        try:   # once a day at most, silent on failure
            local, latest = update_check.check()
            if update_check.newer(latest, local):
                print(f"[{update_check.notice(local, latest)}]\n", file=sys.stderr)
        except Exception:
            pass
    as_json = flag(args, "--json")
    if cmd == "onboard":
        return onboard(as_json)
    if cmd == "doctor":
        d = envscan.doctor()
        print(json.dumps(d, indent=2)) if as_json else print_doctor(d)
        return 0
    if cmd == "scan":
        s = envscan.scan(common.project_root())
        print(json.dumps(s, indent=2)) if as_json else print_scan(s)
        return 0
    if cmd in ("enable", "disable"):
        yes = flag(args, "--yes")
        verify, host = option(args, "--verify"), option(args, "--host")
        if not args and verify is None:
            print(f"Name at least one feature: {', '.join(features.FEATURES)}")
            return 2
        on, off = (args, []) if cmd == "enable" else ([], args)
        return features.run(common.project_root(), on, off, yes, verify=verify, host=host or "")
    if cmd == "mode":
        yes = flag(args, "--yes")
        feats, adopt = option(args, "--features"), option(args, "--adopt")
        if not args:
            print(globalmode.status())
            return 0
        if args[0] == "global":
            chosen = [f for f in feats.split(",") if f] if feats is not None else globalmode.default_features()
            return globalmode.to_global(chosen, yes, [Path(a) for a in (adopt or "").split(",") if a])
        if args[0] == "project":
            return globalmode.to_project(yes)
        print("Use: aos mode [global|project] [--yes]")
        return 2
    if cmd == "where":
        root = common.project_root()
        d = globalmode.where(root)
        f = common.load_features(root)
        print(d)
        print(f"  mode: {'global' if common.is_global() else 'project'} · features: "
              f"{', '.join(f.get('enabled', [])) or 'none'} · verify: {f.get('verify') or 'none set'}", file=sys.stderr)
        return 0
    if cmd == "engines":
        return engines(args)
    if cmd == "dispatch":
        if "--project" not in args and "--list" not in args and "-h" not in args:
            args += ["--project", str(common.project_root())]
        return subprocess.run([sys.executable, str(common.KIT / "scripts" / "dispatch.py"), *args]).returncode
    if cmd == "guard":
        import guard
        return guard.main(args)
    if cmd == "usage":
        return usage()
    if cmd == "install":
        return install(args)
    if cmd == "update":
        return update(args)
    if cmd == "check":
        return check()
    if cmd == "root":
        print(common.KIT)
        return 0
    print(__doc__)
    return 0 if cmd in ("help", "-h", "--help") else 2


if __name__ == "__main__":
    sys.exit(main())
