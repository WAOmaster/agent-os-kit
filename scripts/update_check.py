"""No-AI update check: is a newer Agent OS Kit published?

    python update_check.py           check (uses the once-a-day cache), print a notice if newer
    python update_check.py --force   ignore the cache
    python update_check.py --hook    for git / session hooks: quiet, never fails, never blocks

Sends nothing about you: one GET for the kit's VERSION file on GitHub, 2-second timeout,
at most once a day. Turn off with AGENT_OS_NO_UPDATE_CHECK=1.
"""
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

DAY = 86400
CACHE = common.USER_DIR / "update.json"


def local_version() -> str:
    return (common.KIT / "VERSION").read_text(encoding="utf-8").strip()


def source() -> dict:
    return json.loads((common.KIT / "config" / "update.json").read_text(encoding="utf-8"))


def remote_version(timeout: float = 2.0) -> str | None:
    src = source()
    url = os.environ.get("AGENT_OS_UPDATE_URL")   # forks, mirrors, tests
    if not url:
        if "OWNER" in src["repo"]:   # not published yet
            return None
        url = f"https://raw.githubusercontent.com/{src['repo']}/{src.get('branch', 'main')}/VERSION"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "agent-os-update-check"}),
                                    timeout=timeout) as r:
            v = r.read(64).decode().strip()
            return v if parse(v) else None
    except Exception:
        return None


def parse(v: str) -> tuple | None:
    try:
        return tuple(int(x) for x in v.split("."))
    except (ValueError, AttributeError):
        return None


def newer(latest: str | None, local: str) -> bool:
    a, b = parse(latest or ""), parse(local)
    return bool(a and b and a > b)


def check(force: bool = False) -> tuple[str, str | None]:
    """(local, latest-or-None). Network at most once a day unless forced."""
    local = local_version()
    if os.environ.get("AGENT_OS_NO_UPDATE_CHECK"):
        return local, None
    try:
        cache = json.loads(CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    if not force and time.time() - cache.get("checked", 0) < DAY:
        return local, cache.get("latest")
    latest = remote_version()
    try:
        common.USER_DIR.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps({"checked": time.time(), "latest": latest}), encoding="utf-8")
    except OSError:
        pass
    return local, latest


def install_kind() -> str:
    parts = common.KIT.parts   # ~/.claude/plugins/cache/... (or under CLAUDE_CONFIG_DIR)
    if os.environ.get("CLAUDE_PLUGIN_ROOT") or ("plugins" in parts and "cache" in parts):
        return "plugin"
    return "git" if (common.KIT / ".git").exists() else "copy"


def notice(local: str, latest: str) -> str:
    how = {"plugin": "in Claude Code run: /plugin marketplace update agent-os-kit",
           "git": "run: aos update   (shows what changed, then asks)",
           "copy": f"download the new version from github.com/{source()['repo']}"}[install_kind()]
    return (f"Agent OS update available: {local} -> {latest}. Tell the user in one line and offer to update; "
            f"never update without their yes. To update, {how}.")


def main() -> int:
    hook = "--hook" in sys.argv
    try:
        local, latest = check(force="--force" in sys.argv)
        if newer(latest, local):
            print(notice(local, latest))
        elif not hook:
            print(f"Agent OS {local} is up to date." if latest else
                  f"Agent OS {local}; could not reach the update source (offline, or not published yet).")
    except Exception as e:
        if not hook:
            print(f"update check failed: {e}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
