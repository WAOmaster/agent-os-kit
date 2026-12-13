"""Self-check: command-guard blocks what it should, allows everyday commands, and is off until enabled."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
os.environ["AGENT_OS_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(KIT / "scripts"))
import features
import guard

BLOCKED = [
    "rm -rf /", "rm -rf /*", "rm -fr ~", "rm -Rf ~/", "rm -r -f $HOME", 'rm -rf "$HOME"/*', "rm -rf .", "rm -rf ..",
    "rm -rf *", "rm -rf ./", "rm --recursive --force /usr", "rm -rf /home/user", "rm -rf /Users/*",
    'rm -rf "$BUILD_DIR/"', "rm -rf ${OUT}/*", "rm -rf /tmp/../", "sudo rm -rf /var", "rm --no-preserve-root -rf /x",
    "cd app && rm -rf * && ls", "FOO=1 nohup rm -rf ~/*", "bash -c 'rm -rf /'", "sh -c \"git push -f\"",
    "git push --force", "git push -f origin main", "git push -uf origin dev", "git push origin +main",
    "git push --force-with-lease", "git push --force-with-lease=main:abc origin main", "git -C repo push --force",
    "git push --mirror", "psql -c 'DROP TABLE users;'", "mysql -e \"drop database shop\"",
    "echo 'TRUNCATE TABLE orders' | psql", "sqlite3 app.db 'truncate logs'", "psql <<EOF\nDROP SCHEMA public;\nEOF",
]
ALLOWED = [
    "", "ls -la", "rm -rf node_modules", "rm -rf ./dist build/", "rm -rf /tmp/agent-os-test", "rm file.txt",
    "rm -f ~/.cache/x.lock", "rm -f ./*", "rm -rf ~/projects/app/tmp", 'rm -rf "$BUILD_DIR/out"', "git push",
    "git push -u origin feat/guard", "git push origin main", "git pull --force", "git fetch -f",
    "echo dropping the old plan", "grep -r push .", "psql -c 'SELECT 1'", "npm run build && npm test",
    "echo 'unterminated", "python -c 'print(1)'",
]

for cmd in BLOCKED:
    assert guard.reason(cmd), f"should block: {cmd!r}"
for cmd in ALLOWED:
    assert not guard.reason(cmd), f"should allow: {cmd!r} ({guard.reason(cmd)})"


def hook(payload, cwd) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(KIT / "scripts" / "guard.py"), "--hook"], input=payload,
                          capture_output=True, text=True, cwd=cwd, env=dict(os.environ), timeout=60)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    call = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push --force"}, "cwd": str(root)})

    # off until the user enables it: the plugin hook ships with the kit but does nothing on its own
    assert hook(call, root).returncode == 0
    assert features.run(root, ["command-guard"], [], yes=False) == 0
    assert not (root / ".agent-os").exists(), "preview writes nothing"
    assert features.run(root, ["command-guard"], [], yes=True) == 0

    p = hook(call, root)
    assert p.returncode == 2 and "command-guard" in p.stderr and "git push --force" in p.stderr, p
    ok = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push"}, "cwd": str(root)})
    assert hook(ok, root).returncode == 0
    other = json.dumps({"tool_name": "Write", "tool_input": {"content": "rm -rf /"}, "cwd": str(root)})
    assert hook(other, root).returncode == 0, "only Bash calls are checked"
    assert hook("not json", root).returncode == 0, "fails open on input it can't read"

    # the rules block tells the agent what the guard means; disabling turns it off again
    assert features.run(root, ["rules"], [], yes=True) == 0
    assert "Command guard" in next(root.glob("*.md")).read_text()
    assert features.run(root, [], ["command-guard"], yes=True) == 0
    assert hook(call, root).returncode == 0
    assert "Command guard" not in next(root.glob("*.md")).read_text()

# global mode: one switch covers every repo on the machine, and it survives the switch back
import globalmode
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    call = json.dumps({"tool_name": "Bash", "tool_input": {"command": "rm -rf ~"}, "cwd": str(root)})
    assert globalmode.to_global(["command-guard"], yes=True) == 0
    assert hook(call, root).returncode == 2
    assert globalmode.to_project(yes=True) == 0

# the plugin registers the hook for Bash calls
hooks = json.loads((KIT / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
pre = [h for entry in hooks.get("PreToolUse", []) if entry.get("matcher") == "Bash" for h in entry["hooks"]]
assert any("guard.py" in h["command"] and "--hook" in h["command"] for h in pre), "PreToolUse Bash hook missing"
print("ok")
