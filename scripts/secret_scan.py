"""Find keys and credentials. Prints masked findings only; nothing printed = clean.

    python secret_scan.py <repo-dir>...     full git history, all branches
    python secret_scan.py --staged          what is about to be committed (used by the pre-commit hook)
"""
import hashlib
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")
PATS = {
    "google_api_key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "gcp_sa_json": re.compile(r'"type"\s*:\s*"service_account"'),
    "google_oauth_secret": re.compile(r"GOCSPX-[0-9A-Za-z_\-]{20,}"),
    "google_oauth_token": re.compile(r"ya29\.[0-9A-Za-z_\-]{20,}"),
    "github_token": re.compile(r"gh[pousr]_[0-9A-Za-z]{36}|github_pat_[0-9A-Za-z_]{40,}"),
    "openai_key": re.compile(r"sk-(?:proj-)?[0-9A-Za-z_\-]{32,}"),
    "anthropic_key": re.compile(r"sk-ant-[0-9A-Za-z_\-]{30,}"),
    "aws_key_id": re.compile(r"AKIA[0-9A-Z]{16}"),
    "stripe_live": re.compile(r"[sr]k_live_[0-9A-Za-z]{20,}"),
    "slack_token": re.compile(r"xox[baprs]-[0-9A-Za-z\-]{10,}"),
    "groq_key": re.compile(r"gsk_[0-9A-Za-z]{40,}"),
    "nvidia_key": re.compile(r"nvapi-[0-9A-Za-z_\-]{40,}"),
    "openrouter_key": re.compile(r"sk-or-v1-[0-9a-f]{40,}"),
}
WHOLE_FILE = ("private_key", "gcp_sa_json")


def mask(s: str) -> str:
    return f"{s[:6]}…{s[-4:]}#{hashlib.sha256(s.encode()).hexdigest()[:8]}"


def scan_diff(diff: str) -> dict:
    """Added lines of a unified diff → {(kind, value-or-path): path}."""
    seen, path = {}, None
    for line in diff.splitlines():
        if line.startswith("@@COMMIT "):
            continue
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else line[4:]
        elif line.startswith("+"):
            for kind, rx in PATS.items():
                for m in rx.finditer(line):
                    seen[(kind, path if kind in WHOLE_FILE else m.group(0))] = path
    return seen


def git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def report(name: str, found: dict) -> None:
    for (kind, val), path in sorted(found.items(), key=lambda x: str(x)):
        print(f"{name}\t{kind}\t{'-' if kind in WHOLE_FILE else mask(val)}\t{path}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--staged"]:
        found = scan_diff(git(".", "diff", "--cached", "-U0", "--no-color", "--no-ext-diff"))
        if found:
            report("staged", found)
            print("Commit blocked: the changes above contain what looks like a key. Move it to an "
                  "environment variable or .env (gitignored). If it is a false alarm: git commit --no-verify",
                  file=sys.stderr)
            sys.exit(1)
        sys.exit(0)
    for repo in sys.argv[1:]:
        name = os.path.basename(repo.rstrip("/\\"))
        report(name, scan_diff(git(repo, "log", "--all", "-p", "--no-color", "--no-ext-diff", "-U0")))
