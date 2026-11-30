"""Where things live. Three places, never mixed:

  KIT        this package: scripts, skills, knowledge, engine template. Read-only at run time.
  USER_DIR   ~/.agent-os (or $AGENT_OS_HOME): engines.json, secrets.env, usage log. Never in a repo.
  project    <repo>/.agent-os: memory, briefs, run records, features.json. Only features the user enabled.
"""
import json
import os
import subprocess
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
USER_DIR = Path(os.environ.get("AGENT_OS_HOME") or Path.home() / ".agent-os")
TEMPLATE = KIT / "config" / "engines.template.json"


def user_engines_file() -> Path:
    return USER_DIR / "engines.json"


def load_registry() -> dict:
    """The user's engines.json if it exists, else the kit template (everything off)."""
    f = user_engines_file() if user_engines_file().is_file() else TEMPLATE
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise SystemExit(f"Could not read {f}: {e}")


def secrets() -> dict:
    """Keys live in ~/.agent-os/secrets.env (outside every repo), or the environment."""
    out = {}
    try:
        for line in (USER_DIR / "secrets.env").read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                name, _, value = line.partition("=")
                out[name.strip()] = value.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


def has_secret(name: str) -> bool:
    return bool(secrets().get(name) or os.environ.get(name))


def project_root(start=None) -> Path:
    """The git root containing `start`, or `start` itself outside git."""
    start = Path(start or os.getcwd()).resolve()
    try:
        out = subprocess.run(["git", "-C", str(start), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=20)
        if out.returncode == 0 and out.stdout.strip():
            return Path(out.stdout.strip()).resolve()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return start


def project_dir(root: Path) -> Path:
    return Path(root) / ".agent-os"


def load_features(root: Path) -> dict:
    try:
        return json.loads((project_dir(root) / "features.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"enabled": [], "verify": ""}
