"""Self-check: project -> global -> project round trip, in a throwaway home and git config.

Proves: preview writes nothing; projects already set up are adopted (notes copied, rules block lifted);
user-level rules files keep the user's text; shared hooks guard every repo and still run each repo's
own hooks; notes made while global come back; switching back restores exactly what was there;
someone else's global hooksPath is never taken over.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
HOME = Path(tempfile.mkdtemp())
os.environ.update(HOME=str(HOME), USERPROFILE=str(HOME), AGENT_OS_HOME=str(HOME / ".agent-os"),
                  GIT_CONFIG_GLOBAL=str(HOME / ".gitconfig"), GIT_CONFIG_NOSYSTEM="1", CLAUDECODE="1")
os.environ.pop("AGENT_OS_NO_UPDATE_CHECK", None)
os.environ["AGENT_OS_NO_UPDATE_CHECK"] = "1"   # no network from the hooks during the test
(HOME / ".gitconfig").write_text("")
mine = "# My global rules\nAlways be kind.\n"
(HOME / ".claude").mkdir()
(HOME / ".claude" / "CLAUDE.md").write_text(mine)
sys.path.insert(0, str(KIT / "scripts"))
import common
import features
import globalmode as gm

assert Path.home() == HOME, "test must not touch the real home"


def git(repo, *a, check=True):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", *a],
                          capture_output=True, text=True, check=check)


def new_repo(name):
    r = HOME / "code" / name
    r.mkdir(parents=True)
    git(r, "init", "-q")
    (r / "main.py").write_text("print(1)\n")
    return r.resolve()


a, b = new_repo("alpha"), new_repo("beta")
(a / "AGENTS.md").write_text("# Alpha rules\n")
assert features.run(a, ["memory", "rules"], [], yes=True) == 0
with open(a / ".agent-os" / "decisions.md", "a") as f:
    f.write("- decision made in project mode\n")
agents_before = (a / "AGENTS.md").read_text()
(b / ".git/hooks/pre-commit").write_text("#!/bin/sh\necho ran > \"$(git rev-parse --show-toplevel)/own-hook-ran\"\n")
(b / ".git/hooks/pre-commit").chmod(0o755)

FEATS = ["memory", "rules", "quality", "secret-guard", "update-check"]
# preview: nothing written anywhere
assert gm.to_global(FEATS, yes=False) == 0
assert not gm.MODE_FILE.exists() and (HOME / ".claude/CLAUDE.md").read_text() == mine
assert gm.hooks_path_now() == "" and (a / "AGENTS.md").read_text() == agents_before

# move to global
assert gm.to_global(FEATS, yes=True) == 0
assert common.is_global()
claude = (HOME / ".claude/CLAUDE.md").read_text()
assert claude.startswith(mine.rstrip()) and features.START in claude and "aos where" in claude
assert features.START not in (a / "AGENTS.md").read_text(), "per-project block lifted (no duplicate rules)"
ca = common.central_dir(a)
assert "decision made in project mode" in (ca / "decisions.md").read_text(), "existing notes adopted"
assert (a / ".agent-os/decisions.md").is_file(), "the original stays"
assert gm.ours(gm.hooks_path_now())
assert features.run(a, ["agents"], [], yes=False) in (0, 2)   # enable in global mode goes machine-wide

# a repo never set up gets its folder on first use, outside the repo
cb = gm.where(b)
assert (cb / "STATE.md").is_file() and (cb / "knowledge/quality-checklist.md").is_file()
assert not (b / ".agent-os").exists(), "repo stays untouched in global mode"
assert common.load_features(b)["verify"] == "" and common.project_dir(b) == cb

# shared hooks: the repo's own hook still runs, a key is still blocked
git(b, "add", "main.py")
assert git(b, "commit", "-qm", "clean", check=False).returncode == 0
assert (b / "own-hook-ran").is_file(), "repo's own pre-commit hook must still run"
(b / "cfg.py").write_text("TOKEN = '" + "ghp_" + "a1B2" * 9 + "'\n")
git(b, "add", "cfg.py")
assert git(b, "commit", "-qm", "leak", check=False).returncode != 0, "secret guard must block the key"
git(b, "rm", "-q", "--cached", "cfg.py")

# work while global; the repo copy of one file also changes (both kept on the way back)
time.sleep(0.05)
with open(ca / "decisions.md", "a") as f:
    f.write("- decision made in global mode\n")
(ca / "lessons.md").write_text("# Lessons\n- global lesson\n")
(a / ".agent-os/lessons.md").write_text("# Lessons\n- edited in the repo meanwhile\n")

# switch back: preview first, then apply
assert gm.to_project(yes=False) == 0 and common.is_global()
assert gm.to_project(yes=True) == 0
assert not common.is_global()
assert (HOME / ".claude/CLAUDE.md").read_text().strip() == mine.strip(), "user's own rules text intact"
assert (a / "AGENTS.md").read_text() == agents_before, "project block put back exactly"
d = (a / ".agent-os/decisions.md").read_text()
assert "project mode" in d and "global mode" in d, "notes made while global come back"
assert "meanwhile" in (a / ".agent-os/lessons.md").read_text(), "repo edit not overwritten"
assert "global lesson" in (a / ".agent-os/lessons.md.from-global").read_text()
assert (b / ".agent-os/STATE.md").is_file() and json.loads((b / ".agent-os/features.json").read_text())["enabled"]
assert gm.hooks_path_now() == "" and not gm.HOOKS_DIR.exists()
assert gm.to_project(yes=True) == 0   # second time: nothing to do

# round trip again works, and someone else's global hooks are never taken over
git(a, "config", "--global", "core.hooksPath", str(HOME / "company-hooks"))
assert gm.to_global(FEATS, yes=True) == 2 and not common.is_global()
assert gm.to_global(["memory", "rules"], yes=True) == 0 and common.is_global()
assert gm.hooks_path_now().endswith("company-hooks")
assert gm.to_project(yes=True) == 0
assert gm.hooks_path_now().endswith("company-hooks"), "their setting left alone on the way back too"
assert "meanwhile" in (a / ".agent-os/lessons.md").read_text(), "second round trip must not bring back stale notes"
assert (HOME / ".claude/CLAUDE.md").read_text().strip() == mine.strip()
print("ok")
