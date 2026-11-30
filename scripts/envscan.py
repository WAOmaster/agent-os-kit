"""Read the machine and the codebase. Never changes anything, never reads a key's value.

doctor()  → which agent host is running, which tools are installed, which engines can work
scan()    → what the project is: languages, build/test commands, CI, existing agent instructions
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

HOME = Path.home()

# Agent hosts the kit can install into. "dir" = its user folder; "rules" = the file it reads per project.
HOSTS = {
    "claude": {"exe": "claude", "dir": HOME / ".claude", "rules": "CLAUDE.md", "skills": HOME / ".claude" / "skills",
               "env": ["CLAUDECODE"], "name": "Claude Code"},
    "codex": {"exe": "codex", "dir": HOME / ".codex", "rules": "AGENTS.md", "skills": HOME / ".codex" / "skills",
              "env": ["CODEX_SANDBOX", "CODEX_HOME", "CODEX_MANAGED_BY_NPM"], "name": "OpenAI Codex"},
    "agy": {"exe": "agy", "dir": HOME / ".gemini" / "antigravity", "rules": "GEMINI.md",
            "skills": HOME / ".gemini" / "antigravity" / "skills", "env": ["ANTIGRAVITY_AGENT", "ANTIGRAVITY_CLI"],
            "name": "Google Antigravity"},
}
# The user-level instruction file each host reads in every project (used by global mode).
HOSTS["claude"]["global_rules"] = HOME / ".claude" / "CLAUDE.md"
HOSTS["codex"]["global_rules"] = Path(os.environ.get("CODEX_HOME") or HOME / ".codex") / "AGENTS.md"
HOSTS["agy"]["global_rules"] = HOME / ".gemini" / "GEMINI.md"
TOOLS = {"git": "version control (required)", "gh": "GitHub CLI: pull requests, publishing",
         "node": "JavaScript projects and npm-installed agent CLIs", "npm": "installs Claude Code / Codex / Qwen",
         "uv": "fast Python tooling (optional)", "docker": "containers (optional)", "wsl": "Linux on Windows (optional)"}


def current_host() -> str:
    for name, h in HOSTS.items():
        if any(os.environ.get(v) for v in h["env"]):
            return name
    return "unknown"


def url_alive(url: str, timeout: float = 1.5) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout):
            return True
    except Exception:
        return False


def engine_status(engine: dict) -> tuple[bool, str]:
    """(usable, reason). Only checks presence: a CLI on PATH, a key name set, a local server answering."""
    req = engine.get("requires") or {}
    if "exe" in req and not shutil.which(req["exe"]):
        return False, f"`{req['exe']}` is not installed"
    if "secret" in req and not common.has_secret(req["secret"]):
        return False, f"{req['secret']} is not set"
    if "url" in req and not url_alive(req["url"]):
        return False, "local server is not running"
    if "exe" in req:
        return True, "installed (sign-in not checked: `aos engines --test <name>`)"
    return True, "ready"


def doctor() -> dict:
    hosts = {}
    for name, h in HOSTS.items():
        hosts[name] = {"name": h["name"], "installed": bool(shutil.which(h["exe"])) or h["dir"].is_dir(),
                       "skills_dir": str(h["skills"]), "rules_file": h["rules"]}
    template = json.loads(common.TEMPLATE.read_text(encoding="utf-8"))
    engines = {}
    for name, e in template["engines"].items():
        ok, why = engine_status(e)
        engines[name] = {"ready": ok, "why": why, "edits_files": e.get("edits_files", False),
                         "cost": e.get("cost"), "setup": e.get("setup", ""), "url": e.get("url", "")}
    py_ok = sys.version_info >= (3, 10)
    return {
        "os": f"{platform.system()} {platform.release()}",
        "python": {"version": platform.python_version(), "ok": py_ok},
        "host": current_host(),
        "hosts": hosts,
        "tools": {t: {"installed": bool(shutil.which(t)), "why": why} for t, why in TOOLS.items()},
        "engines": engines,
        "user_dir": str(common.USER_DIR),
        "user_engines": common.user_engines_file().is_file(),
        "secrets_file": (common.USER_DIR / "secrets.env").is_file(),
    }


# --------------------------------------------------------------------------- codebase
LANG = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".ts": "TypeScript",
        ".tsx": "TypeScript", ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin", ".swift": "Swift",
        ".cs": "C#", ".rb": "Ruby", ".php": "PHP", ".dart": "Dart", ".c": "C", ".cpp": "C++", ".gd": "GDScript",
        ".html": "HTML", ".css": "CSS", ".sql": "SQL", ".sh": "Shell", ".ps1": "PowerShell"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", ".next", "target", "__pycache__", ".agent-os"}


def list_files(root: Path, limit: int = 20000) -> list[str]:
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        if out.returncode == 0:
            return out.stdout.splitlines()[:limit]
    except (OSError, subprocess.TimeoutExpired):
        pass
    files = []
    for dirpath, dirnames, names in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        files += [str(Path(dirpath, n).relative_to(root)).replace("\\", "/") for n in names]
        if len(files) >= limit:
            break
    return files[:limit]


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def node_commands(root: Path) -> dict:
    pkg = read_json(root / "package.json")
    scripts = pkg.get("scripts") or {}
    runner = "pnpm" if (root / "pnpm-lock.yaml").exists() else "yarn" if (root / "yarn.lock").exists() \
        else "bun" if (root / "bun.lockb").exists() else "npm"
    cmds = {}
    test = scripts.get("test", "")
    if test and "no test specified" not in test:
        cmds["test"] = f"{runner} test"
    for k in ("build", "lint", "typecheck"):
        if k in scripts:
            cmds[k] = f"{runner} run {k}"
    return cmds


def detect_commands(root: Path, files: set[str]) -> dict:
    cmds = {}
    if "package.json" in files:
        cmds.update(node_commands(root))
    py_cfg = " ".join((root / f).read_text(encoding="utf-8", errors="replace")
                      for f in ("pyproject.toml", "setup.cfg", "requirements.txt", "requirements-dev.txt", "tox.ini")
                      if f in files)
    if "test" not in cmds and ("pytest" in py_cfg or "pytest.ini" in files or "conftest.py" in files):
        cmds["test"] = "python -m pytest -q"
    elif "test" not in cmds and any(f.startswith(("tests/test_", "test/test_")) and f.endswith(".py") for f in files):
        cmds["test"] = "python -m unittest discover -s " + ("tests" if any(f.startswith("tests/") for f in files) else "test")
    if "test" not in cmds:
        for marker, cmd in (("go.mod", "go test ./..."), ("Cargo.toml", "cargo test"), ("pom.xml", "mvn -q test"),
                            ("gradlew", "./gradlew test"), ("pubspec.yaml", "flutter test"), ("mix.exs", "mix test")):
            if marker in files:
                cmds["test"] = cmd
                break
    if "test" not in cmds and any(f.endswith((".sln", ".csproj")) for f in files):
        cmds["test"] = "dotnet test"
    if "test" not in cmds and "Makefile" in files:
        if "\ntest:" in "\n" + (root / "Makefile").read_text(encoding="utf-8", errors="replace"):
            cmds["test"] = "make test"
    return cmds


def guess_domain(root: Path, files: set[str], langs: list[str]) -> str:
    deps = json.dumps(read_json(root / "package.json").get("dependencies") or {}).lower()
    if "pubspec.yaml" in files or "react-native" in deps or '"expo"' in deps or "AndroidManifest.xml" in " ".join(files):
        return "mobile-app"
    if any(k in deps for k in ('"next"', '"react"', '"vue"', '"svelte"', '"vite"', '"express"', '"astro"')) \
            or "index.html" in files:
        return "web"
    if langs and langs[0] in ("Python", "Shell", "PowerShell", "Go"):
        return "automation"
    return ""


def scan(root: Path) -> dict:
    root = Path(root)
    files = list_files(root)
    fset = set(files)
    counts = Counter(LANG[Path(f).suffix.lower()] for f in files if Path(f).suffix.lower() in LANG)
    langs = [l for l, _ in counts.most_common(5)]
    ci = [f for f in files if f.startswith(".github/workflows/") or f in (".gitlab-ci.yml", "azure-pipelines.yml",
                                                                         "Jenkinsfile", ".circleci/config.yml")]
    instructions = [f for f in ("CLAUDE.md", "AGENTS.md", "GEMINI.md", ".cursorrules", ".github/copilot-instructions.md")
                    if (root / f).is_file()]
    hooks_dir = root / ".git" / "hooks"
    return {
        "root": str(root),
        "is_git": (root / ".git").exists(),
        "files": len(files),
        "languages": langs,
        "commands": detect_commands(root, fset),
        "ci": ci[:10],
        "instructions": instructions,
        "readme": next((f for f in ("README.md", "readme.md", "README") if f in fset), ""),
        "env_example": any(f.endswith(".env.example") for f in files),
        "env_committed": [f for f in files if Path(f).name == ".env" or Path(f).name.startswith(".env.") and
                          not f.endswith(".example")][:5],
        "pre_commit_hook": (hooks_dir / "pre-commit").is_file(),
        "domain": guess_domain(root, fset, langs),
        "features": common.load_features(root),
    }


if __name__ == "__main__":
    print(json.dumps({"doctor": doctor(), "scan": scan(common.project_root())}, indent=2))
