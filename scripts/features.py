"""Opt-in features. Every change is shown first; nothing is written without --yes.

Features never overwrite a user's file: instruction files get a marked block that can be removed
cleanly, an existing git hook is left alone, and disabling keeps the user's notes.
"""
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common
import envscan

START, END = "<!-- agent-os:start -->", "<!-- agent-os:end -->"
HOOK_TAG = "# agent-os secret-guard"
UPDATE_TAG = "# agent-os update-check"
UPDATE_HOOKS = ("post-merge", "post-checkout")

FEATURES = {
    "memory": "Project memory: STATE / decisions / lessons notes the agent reads and updates each session",
    "rules": "Agent OS rules added to this project's agent instruction file (CLAUDE.md / AGENTS.md / GEMINI.md)",
    "workers": "Send tasks to cheaper worker engines, with automatic checks and a record of every run",
    "quality": "Quality and security checklists (plus a domain pack when one fits) the agent reviews against",
    "secret-guard": "Git pre-commit hook that blocks commits containing API keys",
    "update-check": "Git hooks that check once a day (no AI) for a newer Agent OS and tell the agent to suggest it",
    "agents": "Six prebuilt Antigravity agents (developer, fixer, tester, researcher, scraper, lead)",
    "command-guard": "Claude Code hook that stops rm -rf on wide paths, force pushes and SQL DROP / TRUNCATE "
                     "before they run",
}
GUARDED = "rm -rf on wide paths, force pushes and SQL DROP / TRUNCATE"


class Plan:
    """A list of file changes that can be printed (preview) or applied."""

    def __init__(self):
        self.steps, self.blocked = [], []

    def add(self, desc: str, fn):
        self.steps.append((desc, fn))

    def block(self, reason: str):
        self.blocked.append(reason)


def availability(feature: str, root: Path, scan: dict) -> tuple[bool, str]:
    if feature == "workers":
        reg = common.load_registry()
        on = [n for n, e in reg.get("engines", {}).items() if e.get("enabled")]
        return (bool(on), f"engines on: {', '.join(on)}" if on else "no engine set up yet: run `aos engines --apply`")
    if feature == "secret-guard":
        if not scan["is_git"]:
            return False, "not a git repository"
        hook = root / ".git" / "hooks" / "pre-commit"
        if hook.is_file() and HOOK_TAG not in hook.read_text(encoding="utf-8", errors="replace"):
            return False, "this repo already has its own pre-commit hook (left alone)"
        return True, ""
    if feature == "update-check":
        if not scan["is_git"]:
            return False, "not a git repository"
        for name in UPDATE_HOOKS:
            hook = root / ".git" / "hooks" / name
            if hook.is_file() and UPDATE_TAG not in hook.read_text(encoding="utf-8", errors="replace"):
                return False, f"this repo already has its own {name} hook (left alone)"
        return True, ""
    if feature == "agents":
        return (bool(shutil.which("agy")), "" if shutil.which("agy") else "Antigravity (agy) is not installed")
    return True, ""


def recommended(scan: dict, doctor: dict) -> list[str]:
    rec = ["memory", "rules", "quality"]
    if any(e["ready"] for e in doctor["engines"].values()):
        rec.append("workers")
    if scan["is_git"] and not scan["pre_commit_hook"]:
        rec.append("secret-guard")
    if availability("update-check", Path(scan["root"]), scan)[0]:
        rec.append("update-check")
    if doctor["hosts"].get("claude", {}).get("installed"):
        rec.append("command-guard")
    return rec


def as_plugin() -> bool:
    """True when this copy of the kit is the Claude Code plugin (its hooks then load with the plugin)."""
    return ".claude" in common.KIT.parts and "plugins" in common.KIT.parts


# --------------------------------------------------------------------------- helpers
def write(path: Path, text: str):
    def fn():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return fn


def save_features(root: Path, data: dict):
    return write(common.project_dir(root) / "features.json", json.dumps(data, indent=2) + "\n")


def profile(scan: dict) -> str:
    parts = [", ".join(scan["languages"]) or "no source files yet"]
    if scan["commands"]:
        parts.append("commands: " + "; ".join(f"{k} `{v}`" for k, v in scan["commands"].items()))
    if scan["ci"]:
        parts.append(f"CI: {scan['ci'][0]}")
    if scan["domain"]:
        parts.append(f"domain pack: {scan['domain']}")
    return " · ".join(parts)


GLOBAL_NOTE = ("**Global mode:** these rules apply in every project. At the start of a session in a codebase, run "
               "`aos where`: it prints this project's Agent OS folder (and sets it up, adopting any existing "
               "`.agent-os/`). Wherever these rules or the aos skills say `.agent-os/`, use that folder. Run "
               "`aos scan` for the project's languages and test command.")


def rules_block(root, enabled: list[str], scan, verify: str, glob: bool = False) -> str:
    text = (common.KIT / "rules" / "agent-os-rules.md").read_text(encoding="utf-8")
    for name in FEATURES:
        pat = re.compile(rf"<!-- if:{re.escape(name)} -->\n(.*?)<!-- endif -->\n?", re.S)
        text = pat.sub(lambda m: m.group(1) if name in enabled else "", text)
    if glob:
        text = (text.replace("**Project profile:** {profile}", GLOBAL_NOTE)
                .replace("`{verify}`", "the one `aos where` prints for the project")
                .replace("{domain_gate}", " and the project's domain pack `quality.md`, if it has one"))
        return f"{START}\n{text.strip()}\n{END}\n"
    domain = scan["domain"]
    gate = f" and `.agent-os/knowledge/{domain}/quality.md`" if domain and "quality" in enabled else ""
    text = (text.replace("{profile}", profile(scan)).replace("{verify}", verify or "none set")
            .replace("{domain_gate}", gate))
    return f"{START}\n{text.strip()}\n{END}\n"


def rules_targets(root: Path, scan: dict, host: str) -> list[Path]:
    existing = [root / f for f in ("CLAUDE.md", "AGENTS.md", "GEMINI.md") if (root / f).is_file()]
    if existing:
        return existing
    return [root / envscan.HOSTS.get(host, {"rules": "AGENTS.md"})["rules"]]


def project_files(scan: dict, which: list[str]) -> list[tuple[str, str, str]]:
    """(relative path, text, kind) of the per-project files the given features create. Project mode writes them
    into <repo>/.agent-os; global mode writes them into the repo's central folder."""
    out = []
    if "memory" in which:
        today = date.today().isoformat()
        out += [("STATE.md", "# Project state\n\n> Read first each session. One line per item; keep it under a page.\n\n"
                             f"**Profile ({today}):** {profile(scan)}\n\n## In flight\n\n| Item | Status / next action |\n|---|---|\n",
                 "memory"),
                ("decisions.md", "# Decisions\n\nAppend, dated: what was decided and why.\n", "memory"),
                ("lessons.md", "# Lessons\n\nAppend, dated: what failed, why, and the fix. Read before similar tasks.\n",
                 "memory")]
    if "workers" in which:
        out.append(("briefs/.gitkeep", "", "workers"))
    if "quality" in which:
        src = common.KIT / "knowledge"
        for name in ("quality-checklist.md", "security.md", "brief-template.md", "roles.md"):
            out.append((f"knowledge/{name}", (src / "core" / name).read_text(encoding="utf-8"), "checklist"))
        dom = scan["domain"]
        if dom and (src / "domains" / dom).is_dir():
            for f in sorted((src / "domains" / dom).glob("*.md")):
                out.append((f"knowledge/{dom}/{f.name}", f.read_text(encoding="utf-8"), "domain pack"))
    return out


def remember_project(root: Path):
    """Project-mode repos are listed in ~/.agent-os/projects.json so a later move to global mode can adopt them."""
    def fn():
        f = common.USER_DIR / "projects.json"
        try:
            known = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            known = []
        if str(root) not in known:
            write(f, json.dumps(known + [str(root)], indent=2) + "\n")()
    return fn


def agents_registry() -> Path:
    return Path.home() / ".gemini" / "config" / "agents.json"


def set_agents(on: bool) -> None:
    """Add or remove the kit's agents/ folder in Antigravity's agent registry (user-wide)."""
    reg, path = agents_registry(), (common.KIT / "agents").as_posix()
    data = json.loads(reg.read_text(encoding="utf-8")) if reg.is_file() else {"entries": []}
    data["entries"] = [e for e in data.get("entries", []) if e.get("path") != path]
    if on:
        data["entries"].append({"path": path})
    write(reg, json.dumps(data, indent=2) + "\n")()


def put_block(path: Path, block: str):
    def fn():
        path.parent.mkdir(parents=True, exist_ok=True)
        old = path.read_text(encoding="utf-8") if path.is_file() else ""
        if START in old and END in old:
            new = old[:old.index(START)] + block + old[old.index(END) + len(END):].lstrip("\n")
        else:
            new = (old.rstrip() + "\n\n" if old.strip() else "") + block
        path.write_text(new, encoding="utf-8")
    return fn


def drop_block(path: Path):
    def fn():
        old = path.read_text(encoding="utf-8")
        new = (old[:old.index(START)].rstrip() + "\n" + old[old.index(END) + len(END):].lstrip("\n")).strip()
        path.write_text(new + "\n" if new else "", encoding="utf-8")
    return fn


def gitignore_line(root: Path, line: str):
    def fn():
        gi = root / ".gitignore"
        old = gi.read_text(encoding="utf-8") if gi.is_file() else ""
        if line not in old.splitlines():
            gi.write_text(old + ("" if old.endswith("\n") or not old else "\n") + line + "\n", encoding="utf-8")
    return fn


# --------------------------------------------------------------------------- planning
def plan_changes(root: Path, enable: list[str], disable: list[str], *, host: str = "", verify: str | None = None,
                 rules_files: list[Path] | None = None) -> Plan:
    plan = Plan()
    scan = envscan.scan(root)
    feats = dict(scan["features"])
    enabled = [f for f in feats.get("enabled", []) if f not in disable]
    local = common.project_dir(root)
    host = host or envscan.current_host()

    for f in enable + disable:
        if f not in FEATURES:
            plan.block(f"unknown feature {f!r}; choose from: {', '.join(FEATURES)}")
    for f in enable:
        if f in FEATURES and f not in enabled:
            ok, why = availability(f, root, scan)
            if not ok:
                plan.block(f"{f}: {why}")
            else:
                enabled.append(f)
    if plan.blocked:
        return plan

    for rel, text, kind in project_files(scan, enable):
        if kind == "memory" and (local / rel).exists():
            continue
        if kind == "workers":
            if verify is None:
                verify = scan["commands"].get("test") or scan["commands"].get("build") or ""
            desc = f"create .agent-os/briefs/ and .agent-os/runs/ · default check: {verify or '(none found; pass --verify)'}"
        else:
            desc = {"memory": "create", "checklist": "copy checklist", "domain pack": "copy domain pack"}[kind] \
                + f" .agent-os/{rel}"
        plan.add(desc, write(local / rel, text))

    if "workers" in enable:
        if scan["is_git"]:
            plan.add("add `.agent-os/runs/` to .gitignore (run records stay on this machine)",
                     gitignore_line(root, ".agent-os/runs/"))
    if verify is not None:
        feats["verify"] = verify

    hook = root / ".git" / "hooks" / "pre-commit"
    if "secret-guard" in enable:
        script = (common.KIT / "scripts" / "secret_scan.py").as_posix()
        body = f'#!/bin/sh\n{HOOK_TAG}\nexec python "{script}" --staged\n'

        def install_hook():
            write(hook, body)()
            hook.chmod(0o755)
        plan.add(f"create git hook {hook.relative_to(root).as_posix()} (not committed; this machine only)", install_hook)
    if "secret-guard" in disable and hook.is_file() and HOOK_TAG in hook.read_text(encoding="utf-8", errors="replace"):
        plan.add("remove the secret-guard git hook", hook.unlink)

    checker = (common.KIT / "scripts" / "update_check.py").as_posix()
    for name in UPDATE_HOOKS:
        uhook = root / ".git" / "hooks" / name
        if "update-check" in enable:
            body = (f'#!/bin/sh\n{UPDATE_TAG}\n(python3 "{checker}" --hook 2>/dev/null || '
                    f'python "{checker}" --hook) || true\n')

            def put(h=uhook, b=body):
                write(h, b)()
                h.chmod(0o755)
            plan.add(f"create git hook .git/hooks/{name} (update check after pull / branch switch; this machine only)", put)
        if "update-check" in disable and uhook.is_file() and UPDATE_TAG in uhook.read_text(encoding="utf-8", errors="replace"):
            plan.add(f"remove the update-check git hook {name}", uhook.unlink)

    if "command-guard" in enable:
        how = "the Agent OS Claude Code plugin's hook" if as_plugin() else \
            "the Agent OS Claude Code plugin's hook (git install: add the hook in the README unless the plugin is installed)"
        plan.add(f"turn on command-guard: {how} stops {GUARDED} in this project", lambda: None)
    if "command-guard" in disable:
        plan.add("turn off command-guard (the hook stays installed but lets every command through)", lambda: None)

    reg = agents_registry()
    if "agents" in enable:
        plan.add(f"register prebuilt agents with Antigravity in {reg} (user-wide)", lambda: set_agents(True))
    if "agents" in disable:
        plan.add(f"unregister prebuilt agents from {reg}", lambda: set_agents(False))

    targets = rules_files or rules_targets(root, scan, host)
    if "rules" in enabled:
        block = rules_block(root, enabled, scan, feats.get("verify", ""))
        for t in targets:
            verb = "update the Agent OS block in" if t.is_file() and START in t.read_text(encoding="utf-8") \
                else "add an Agent OS block to" if t.is_file() else "create"
            plan.add(f"{verb} {t.name} (marked, removable with `aos disable rules`)", put_block(t, block))
    elif "rules" in disable:
        for t in (root / f for f in ("CLAUDE.md", "AGENTS.md", "GEMINI.md")):
            if t.is_file() and START in t.read_text(encoding="utf-8"):
                plan.add(f"remove the Agent OS block from {t.name}", drop_block(t))

    for f in disable:
        if f in ("memory", "quality", "workers"):
            plan.add(f"stop using {f} (your files in .agent-os/ are kept; delete them yourself if unwanted)",
                     lambda: None)
    feats["enabled"] = enabled
    feats["domain"] = scan["domain"]
    if enable or disable or verify is not None:
        plan.add("save choices to .agent-os/features.json", save_features(root, feats))
        plan.add("note this project in ~/.agent-os/projects.json (so a later move to global mode can adopt it)",
                 remember_project(root))
    return plan


def run(root: Path, enable: list[str], disable: list[str], yes: bool, **kw) -> int:
    if common.is_global():   # global mode: one feature set for every project, changed machine-wide
        import globalmode
        if kw.get("verify") is not None and not enable and not disable:
            return globalmode.set_verify(root, kw["verify"], yes)
        on = [f for f in common.load_mode().get("features", []) if f not in disable]
        return globalmode.to_global(on + [f for f in enable if f not in on], yes)
    plan = plan_changes(root, enable, disable, **kw)
    if plan.blocked:
        for b in plan.blocked:
            print(f"  cannot: {b}")
        return 2
    if not plan.steps:
        print("  nothing to change")
        return 0
    print(("Applying" if yes else "Would make these changes (nothing written yet)") + f" in {root}:")
    for desc, fn in plan.steps:
        print(f"  - {desc}")
        if yes:
            fn()
    if not yes:
        print("\nRe-run with --yes to apply, once the user has agreed.")
    return 0
