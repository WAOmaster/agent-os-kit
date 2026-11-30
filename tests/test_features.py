"""Self-check: scan reads a codebase, features preview without writing, apply and remove cleanly."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
os.environ["AGENT_OS_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(KIT / "scripts"))
import envscan
import features

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / "package.json").write_text('{"scripts": {"test": "vitest", "build": "vite build"},'
                                       ' "dependencies": {"react": "19"}}')
    (root / "App.tsx").write_text("export default 1")
    own = "# My rules\nKeep this line.\n"
    (root / "AGENTS.md").write_text(own)

    s = envscan.scan(root)
    assert s["commands"] == {"test": "npm test", "build": "npm run build"}, s["commands"]
    assert s["domain"] == "web" and "TypeScript" in s["languages"] and s["instructions"] == ["AGENTS.md"]

    # preview writes nothing
    assert features.run(root, ["memory", "rules", "quality"], [], yes=False) == 0
    assert not (root / ".agent-os").exists() and (root / "AGENTS.md").read_text() == own

    # unknown or unavailable features are refused, nothing written
    assert features.run(root, ["nonsense"], [], yes=True) == 2
    assert features.run(root, ["workers"], [], yes=True) == 2, "no engine set up yet"
    assert not (root / ".agent-os").exists()

    assert features.run(root, ["memory", "rules", "quality", "secret-guard"], [], yes=True) == 0
    text = (root / "AGENTS.md").read_text()
    assert text.startswith(own.rstrip()) and features.START in text and ".agent-os/STATE.md" in text
    assert "knowledge/web/quality.md" in text and (root / ".agent-os/knowledge/web/stack.md").is_file()
    assert (root / ".git/hooks/pre-commit").is_file()
    assert not (root / "CLAUDE.md").exists(), "existing instruction file is used, no new one invented"

    # enabling again only updates the block, never duplicates it
    features.run(root, ["memory"], [], yes=True)
    assert (root / "AGENTS.md").read_text().count(features.START) == 1

    # disabling rules removes only our block; disabling memory keeps the notes
    assert features.run(root, ["rules", "memory", "secret-guard"], [], yes=False) == 0
    features.run(root, [], ["rules", "memory", "secret-guard"], yes=True)
    assert (root / "AGENTS.md").read_text().strip() == own.strip()
    assert (root / ".agent-os/STATE.md").is_file()
    assert not (root / ".git/hooks/pre-commit").exists()

    # someone else's hook is never replaced
    (root / ".git/hooks/pre-commit").write_text("#!/bin/sh\necho theirs\n")
    assert features.run(root, ["secret-guard"], [], yes=True) == 2
    assert "theirs" in (root / ".git/hooks/pre-commit").read_text()
print("ok")
