"""Leak gate: the kit must hold no keys, personal paths, emails or private names.

    python tests/test_no_leaks.py
    AGENT_OS_LEAK_MARKERS=/path/to/my-markers.txt python tests/test_no_leaks.py

The markers file (one word per line: your names, usernames, account emails, client names) lives
OUTSIDE the kit, so the list of what must not leak never leaks itself. Run before every publish.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "scripts"))
from secret_scan import PATS

ALLOWED_EMAILS = {"noreply@anthropic.com", "t@t"}
GENERIC = {
    "windows_user_path": re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+(?!<|you|USER|%|\{)[A-Za-z0-9._-]+", re.I),
    "unix_home_path": re.compile(r"/home/(?!<|you|user\b|\{|\$)[a-z0-9._-]+"),
    "mac_home_path": re.compile(r"/Users/(?!<|you|user\b|\{|\$)[A-Za-z0-9._-]+"),
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+"),
}


def kit_files() -> list[Path]:
    out = subprocess.run(["git", "-C", str(KIT), "ls-files", "-co", "--exclude-standard"],
                         capture_output=True, text=True)
    if out.returncode == 0 and out.stdout.strip():
        return [KIT / f for f in out.stdout.splitlines() if (KIT / f).is_file()]
    return [p for p in KIT.rglob("*") if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts]


def markers() -> list[str]:
    f = os.environ.get("AGENT_OS_LEAK_MARKERS")
    if not f:
        return []
    return [l.strip().lower() for l in Path(f).read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]


def scan() -> list[str]:
    words, problems = markers(), []
    for path in kit_files():
        if path.name == "test_no_leaks.py" or path.suffix in (".png", ".jpg", ".ico"):
            continue
        rel = path.relative_to(KIT).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        low = text.lower()
        for kind, rx in {**PATS, **GENERIC}.items():
            for m in rx.finditer(text):
                if kind == "email" and (m.group(0) in ALLOWED_EMAILS or path.name == "test_dispatch.py"):
                    continue
                if path.name == "test_dispatch.py" and kind == "google_api_key":
                    continue   # the deliberately fake key the guard tests use
                problems.append(f"{rel}: {kind}: {m.group(0)[:12]}...")
        problems += [f"{rel}: private marker #{i}" for i, w in enumerate(words) if w in low]
    return problems


if __name__ == "__main__":
    found = scan()
    for p in found:
        print(p)
    print("ok" if not found else f"{len(found)} leak(s)")
    sys.exit(1 if found else 0)
