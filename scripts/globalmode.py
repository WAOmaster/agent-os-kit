"""Global mode: Agent OS in every project on this machine, and the way back to per-project mode.

    to_global(features, yes)   project -> global (or change the global feature set)
    to_project(yes)            global -> project, undoing exactly what global mode changed
    where(root)                this repo's Agent OS folder in global mode (set up on first use)

What global mode changes, all recorded in ~/.agent-os/mode.json so `to_project` can undo it:
  - a marked Agent OS block in each agent host's user-level instruction file (~/.claude/CLAUDE.md,
    ~/.codex/AGENTS.md, ~/.gemini/GEMINI.md), instead of one block per project;
  - per-project memory moves to ~/.agent-os/projects/<name>-<hash>/ (repos stay untouched). Repos that
    used project mode are adopted: their .agent-os/ is copied in (originals kept) and their rules block
    is lifted out (saved, put back on the way back);
  - secret-guard / update-check run from shared hooks via `git config --global core.hooksPath`. The
    shared hooks run each repo's own .git/hooks first, so nothing a repo had stops working. A machine
    that already has a global hooksPath (husky, company hooks) is never taken over.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common
import envscan
import features

MODE_FILE = common.USER_DIR / "mode.json"
HOOKS_DIR = common.USER_DIR / "hooks"
GLOBAL_TAG = "# agent-os global hook"
HOOK_FEATURES = ("secret-guard", "update-check")
# Every hook git runs from the hooks folder, so a repo's own hooks keep working under core.hooksPath.
HOOK_NAMES = ("applypatch-msg", "pre-applypatch", "post-applypatch", "pre-commit", "pre-merge-commit",
              "prepare-commit-msg", "commit-msg", "post-commit", "pre-rebase", "post-checkout", "post-merge",
              "pre-push", "pre-receive", "update", "proc-receive", "post-receive", "post-update",
              "reference-transaction", "push-to-checkout", "pre-auto-gc", "post-rewrite", "sendemail-validate",
              "post-index-change")
SKIP_COPY = {"runs"}   # run records stay where they were made


# --------------------------------------------------------------------------- small helpers
def git_global(*args: str) -> str:
    p = subprocess.run(["git", "config", "--global", *args], capture_output=True, text=True, timeout=20)
    return p.stdout.strip() if p.returncode == 0 else ""


def hooks_path_now() -> str:
    return git_global("--get", "core.hooksPath")


def ours(path: str) -> bool:
    return bool(path) and Path(os.path.expanduser(path)).resolve() == HOOKS_DIR.resolve()


def save_mode(data: dict):
    return features.write(MODE_FILE, json.dumps(data, indent=2) + "\n")


def known_projects() -> list[Path]:
    try:
        return [Path(p) for p in json.loads((common.USER_DIR / "projects.json").read_text(encoding="utf-8"))]
    except (OSError, ValueError):
        return []


def global_rules_files() -> list[Path]:
    """The user-level instruction file of every agent host installed here (or the one we're running in)."""
    host = envscan.current_host()
    return [h["global_rules"] for n, h in envscan.HOSTS.items() if h["dir"].exists() or n == host]


def files_under(folder: Path):
    for f in sorted(folder.rglob("*")):
        rel = f.relative_to(folder)
        if f.is_file() and rel.parts[0] not in SKIP_COPY:
            yield rel


def copy_missing(src: Path, dest: Path) -> None:
    for rel in files_under(src):
        if not (dest / rel).exists():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / rel, dest / rel)


def copy_changed(src: Path, dest: Path) -> None:
    """Make dest match src (adoption: at that moment the repo's own copy is the newest one; anything only
    the central folder had was handed back to the repo when global mode last ended)."""
    for rel in files_under(src):
        if not (dest / rel).exists() or (dest / rel).read_bytes() != (src / rel).read_bytes():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / rel, dest / rel)


def hook_body(name: str, feats: list[str]) -> str:
    lines = ["#!/bin/sh", GLOBAL_TAG,
             "# Runs this repo's own hook first (git ignores .git/hooks while core.hooksPath is set).",
             f'own="$(git rev-parse --git-dir 2>/dev/null)/hooks/{name}"',
             'if [ -x "$own" ] && ! grep -q "# agent-os " "$own" 2>/dev/null; then "$own" "$@" || exit $?; fi']
    py = 'for PY in python3 python; do "$PY" -c "" 2>/dev/null && break; done'
    if name == "pre-commit" and "secret-guard" in feats:
        lines += [py, f'"$PY" "{(common.KIT / "scripts" / "secret_scan.py").as_posix()}" --staged || exit 1']
    if name in features.UPDATE_HOOKS and "update-check" in feats:
        lines += [py, f'"$PY" "{(common.KIT / "scripts" / "update_check.py").as_posix()}" --hook || true']
    return "\n".join(lines) + "\nexit 0\n"


def write_hooks(feats: list[str]) -> None:
    HOOKS_DIR.mkdir(parents=True, exist_ok=True)
    for name in HOOK_NAMES:
        f = HOOKS_DIR / name
        f.write_text(hook_body(name, feats), encoding="utf-8", newline="\n")
        f.chmod(0o755)


def report(title: str, steps: list, blocked: list, yes: bool) -> int:
    if blocked:
        for b in blocked:
            print(f"  cannot: {b}")
        return 2
    print(("Applying" if yes else "Would make these changes (nothing written yet)") + f": {title}")
    for desc, fn in steps:
        print(f"  - {desc}")
        if yes:
            fn()
    if not yes:
        print("\nRe-run with --yes to apply, once the user has agreed.")
    return 0


# --------------------------------------------------------------------------- project -> global
def to_global(feats: list[str], yes: bool, adopt: list[Path] | None = None) -> int:
    mode = common.load_mode()
    already = mode.get("mode") == "global"
    undo = list(mode.get("undo", [])) if already else []
    since = mode.get("since_ts", time.time()) if already else time.time()
    steps, blocked = [], []

    feats = list(dict.fromkeys(feats))
    for f in feats:
        if f not in features.FEATURES:
            blocked.append(f"unknown feature {f!r}; choose from: {', '.join(features.FEATURES)}")
    if "workers" in feats and not any(e.get("enabled") for e in common.load_registry().get("engines", {}).values()):
        blocked.append("workers: no engine set up yet: run `aos engines --apply`")
    if "agents" in feats and not shutil.which("agy"):
        blocked.append("agents: Antigravity (agy) is not installed")
    hp = hooks_path_now()
    if any(f in feats for f in HOOK_FEATURES):
        if not shutil.which("git"):
            blocked.append("secret-guard / update-check need git")
        elif hp and not ours(hp):
            blocked.append(f"secret-guard / update-check: git already uses shared hooks from {hp} (set by "
                           "another tool, left alone). Leave those two features out, or remove that setting first.")
    targets = global_rules_files()
    if "rules" in feats and not targets:
        blocked.append("rules: no agent host (Claude Code, Codex, Antigravity) found on this machine")
    if blocked:
        return report("", [], blocked, yes)

    # 1. adopt repos that used project mode: copy their notes in, lift their rules block out
    if not already:
        for root in list(dict.fromkeys(known_projects() + list(adopt or []))):
            local = root / ".agent-os"
            if not local.is_dir():
                continue
            central = common.central_dir(root)

            def adopt_one(r=root, src=local, dest=central):
                copy_changed(src, dest)
                (dest / "root.txt").write_text(str(r), encoding="utf-8")
            steps.append((f"adopt {root}: copy .agent-os/ into {central} (the original stays)", adopt_one))
            for name in ("CLAUDE.md", "AGENTS.md", "GEMINI.md"):
                f = root / name
                text = f.read_text(encoding="utf-8") if f.is_file() else ""
                if features.START in text and features.END in text:
                    block = text[text.index(features.START):text.index(features.END) + len(features.END)] + "\n"
                    undo.append({"type": "repo_block", "file": str(f), "block": block})
                    steps.append((f"lift the project's Agent OS block out of {f} (put back if you switch back)",
                                  features.drop_block(f)))

    # 2. rules in each host's user-level file
    recorded = {u["file"] for u in undo if u["type"] == "global_block"}
    if "rules" in feats:
        block = features.rules_block(None, feats, None, "", glob=True)
        for f in targets:
            has = f.is_file() and features.START in f.read_text(encoding="utf-8")
            if has and str(f) not in recorded:
                blocked.append(f"{f} already has an Agent OS block that global mode did not add; remove it first")
                continue
            steps.append((f"{'update' if has else 'add'} the Agent OS block in {f} (marked; removed on switch back)",
                          features.put_block(f, block)))
            if str(f) not in recorded:
                undo.append({"type": "global_block", "file": str(f)})
    else:
        for u in [u for u in undo if u["type"] == "global_block"]:
            f = Path(u["file"])
            if f.is_file() and features.START in f.read_text(encoding="utf-8"):
                steps.append((f"remove the Agent OS block from {f}", features.drop_block(f)))
            undo.remove(u)
    if blocked:
        return report("", [], blocked, yes)

    # 3. shared git hooks
    hook_undo = [u for u in undo if u["type"] == "hookspath"]
    if any(f in feats for f in HOOK_FEATURES):
        on = ", ".join(f for f in feats if f in HOOK_FEATURES)
        steps.append((f"write shared git hooks in {HOOKS_DIR} ({on}; each repo's own hooks still run first)",
                      lambda: write_hooks(feats)))
        if not hp:
            steps.append((f"git config --global core.hooksPath {HOOKS_DIR.as_posix()} (every repo on this machine)",
                          lambda: git_global("core.hooksPath", HOOKS_DIR.as_posix())))
            if not hook_undo:
                undo.append({"type": "hookspath"})
    elif hook_undo:
        steps.append(("stop the shared git hooks (git config --global --unset core.hooksPath)", remove_hooks))
        undo.remove(hook_undo[0])

    # 4. prebuilt agents (already user-wide in project mode)
    agents_undo = [u for u in undo if u["type"] == "agents"]
    registered = features.agents_registry().is_file() and \
        (common.KIT / "agents").as_posix() in features.agents_registry().read_text(encoding="utf-8")
    if "agents" in feats and not registered:
        steps.append((f"register prebuilt agents in {features.agents_registry()}", lambda: features.set_agents(True)))
        undo.append({"type": "agents"})
    elif "agents" not in feats and agents_undo:
        steps.append((f"unregister prebuilt agents from {features.agents_registry()}",
                      lambda: features.set_agents(False)))
        undo.remove(agents_undo[0])

    per_repo = [f for f in feats if f in ("memory", "quality", "workers")]
    if per_repo:
        steps.append((f"each codebase gets its {', '.join(per_repo)} files in {common.USER_DIR / 'projects'} the first "
                      "time the agent runs `aos where` there (repos stay untouched)", lambda: None))
    steps.append((f"save global mode to {MODE_FILE} (features: {', '.join(feats) or 'none'})",
                  save_mode({"mode": "global", "features": feats, "since": mode.get("since", date.today().isoformat())
                             if already else date.today().isoformat(), "since_ts": since, "undo": undo})))
    rc = report("Agent OS in every project" if not already else "global feature set", steps, [], yes)
    if yes and rc == 0:
        print("\nGlobal mode is on. Switch back any time with: aos mode project")
    return rc


def remove_hooks() -> None:
    if ours(hooks_path_now()):
        git_global("--unset", "core.hooksPath")
    shutil.rmtree(HOOKS_DIR, ignore_errors=True)


def set_verify(root: Path, verify: str, yes: bool) -> int:
    d = common.central_dir(root)
    f = d / "features.json"
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    return report(str(root), [(f"set this project's verify command to `{verify}` in {f}",
                               features.write(f, json.dumps({**data, "verify": verify}, indent=2) + "\n"))], [], yes)


# --------------------------------------------------------------------------- global -> project
def to_project(yes: bool) -> int:
    mode = common.load_mode()
    if mode.get("mode") != "global":
        print("Already in project mode.")
        return 0
    feats, since = mode.get("features", []), mode.get("since_ts", 0)
    steps = []

    # 1. notes written while global go back into each repo
    for d in sorted((common.USER_DIR / "projects").glob("*/root.txt")):
        central, root = d.parent, Path(d.read_text(encoding="utf-8").strip())
        if not root.is_dir():
            steps.append((f"{root} no longer exists; its notes stay in {central}", lambda: None))
            continue
        local, kept = root / ".agent-os", []
        for rel in files_under(central):
            if rel.name in ("root.txt", "features.json"):
                continue
            mine, theirs = central / rel, local / rel
            if theirs.is_file() and (theirs.read_bytes() == mine.read_bytes()):
                continue
            if theirs.is_file() and theirs.stat().st_mtime > since:   # the repo copy changed too: keep both
                kept.append(rel)
                steps.append((f"{theirs} also changed while global; global's version saved beside it as "
                              f"{rel.name}.from-global", lambda a=mine, b=theirs: copy_to(a, b.with_name(b.name + ".from-global"))))
            else:
                steps.append((f"copy {rel.as_posix()} back into {local}", lambda a=mine, b=theirs: copy_to(a, b)))
        if not (local / "features.json").is_file():
            try:
                verify = json.loads((central / "features.json").read_text(encoding="utf-8")).get("verify", "")
            except (OSError, ValueError):
                verify = ""
            data = {"enabled": [f for f in feats if f in ("memory", "quality", "workers", "command-guard")],
                    "verify": verify}
            steps.append((f"save project-mode choices to {local / 'features.json'}",
                          features.write(local / "features.json", json.dumps(data, indent=2) + "\n")))
            steps.append(("note it in ~/.agent-os/projects.json", features.remember_project(root)))

    # 2. undo what global mode changed, newest first
    for u in reversed(mode.get("undo", [])):
        f = Path(u.get("file", ""))
        if u["type"] == "repo_block":
            steps.append((f"put the project's Agent OS block back in {f}", features.put_block(f, u["block"])))
        elif u["type"] == "global_block" and f.is_file() and features.START in f.read_text(encoding="utf-8"):
            steps.append((f"remove the Agent OS block from {f} (your own text stays)", features.drop_block(f)))
        elif u["type"] == "hookspath":
            steps.append(("remove the shared git hooks (git config --global --unset core.hooksPath)", remove_hooks))
        elif u["type"] == "agents":
            steps.append((f"unregister prebuilt agents from {features.agents_registry()}",
                          lambda: features.set_agents(False)))
    steps.append((f"save project mode to {MODE_FILE} (global notes stay in {common.USER_DIR / 'projects'})",
                  save_mode({"mode": "project", "last_global": {"features": feats, "until": date.today().isoformat()}})))
    rc = report("back to per-project mode", steps, [], yes)
    if yes and rc == 0:
        print("\nProject mode is on. Each project keeps its own Agent OS setup again; `aos mode global` to return.")
    return rc


def copy_to(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


# --------------------------------------------------------------------------- per repo, global mode
def where(root: Path) -> Path:
    """This repo's Agent OS folder. In global mode it is created on first use (only under ~/.agent-os),
    adopting the repo's own .agent-os/ if it has one, and seeded for the features that are on."""
    if not common.is_global():
        return root / ".agent-os"
    d = common.central_dir(root)
    feats = common.load_mode().get("features", [])
    d.mkdir(parents=True, exist_ok=True)
    (d / "root.txt").write_text(str(root), encoding="utf-8")
    if (root / ".agent-os").is_dir():
        copy_missing(root / ".agent-os", d)
    scan = envscan.scan(root)
    for rel, text, _ in features.project_files(scan, feats):
        if not (d / rel).exists():
            features.write(d / rel, text)()
    if not (d / "features.json").exists():
        verify = scan["commands"].get("test") or scan["commands"].get("build") or ""
        features.write(d / "features.json", json.dumps({"verify": verify}, indent=2) + "\n")()
    return d


def default_features() -> list[str]:
    """What to switch on when the user doesn't say: the union of what their projects already use,
    else a sensible set for this machine."""
    used = []
    for root in known_projects():
        try:
            used += json.loads((root / ".agent-os" / "features.json").read_text(encoding="utf-8")).get("enabled", [])
        except (OSError, ValueError):
            pass
    if not used:
        used = ["memory", "rules", "quality"]
        if any(e.get("enabled") for e in common.load_registry().get("engines", {}).values()):
            used.append("workers")
        if shutil.which("git") and (not hooks_path_now() or ours(hooks_path_now())):
            used += ["secret-guard", "update-check"]
    return [f for f in features.FEATURES if f in used]


def status() -> str:
    m = common.load_mode()
    if m.get("mode") != "global":
        return "Mode: project (Agent OS is set up per project with `aos enable`). Switch: aos mode global"
    hp = hooks_path_now()
    return (f"Mode: global since {m.get('since')} - every project, features: {', '.join(m.get('features', [])) or 'none'}"
            + (f"\n  shared git hooks: {'on' if ours(hp) else 'off'}" if any(f in m.get('features', []) for f in HOOK_FEATURES) else "")
            + "\n  Switch back: aos mode project")
