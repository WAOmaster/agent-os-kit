"""Self-check: the Claude Code agents match their Antigravity sources and the plugin loads only them."""
import io
import json
import os
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
os.environ["AGENT_OS_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(KIT / "scripts"))
import aos
import build_agents as ba

CLAUDE_TOOLS = {"Read", "Glob", "Grep", "Write", "Edit", "Bash", "WebFetch", "WebSearch", "Agent"}
sources = sorted(d.name for d in (KIT / "agents").iterdir() if (d / "agent.md").is_file())
built = sorted(p.stem for p in (KIT / "claude-agents").glob("*.md"))

# 1. in sync: one Claude Code agent per Antigravity agent, same content as a fresh build, listed in plugin.json
assert ba.stale() == [], f"run python scripts/build_agents.py: {ba.stale()}"
assert built == [f"aos-{n}" for n in sources], built
plugin = json.loads((KIT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
assert plugin["agents"] == [f"./claude-agents/aos-{n}.md" for n in sources], plugin["agents"]
assert all((KIT / a).is_file() for a in plugin["agents"])

# 2. each file is a valid Claude Code agent with only Claude Code tool names
for stem in built:
    text = (KIT / "claude-agents" / f"{stem}.md").read_text(encoding="utf-8")
    meta, body = ba.parse(text)
    assert meta["name"] == stem
    assert meta["description"].startswith('"') and len(meta["description"]) > 20
    tools = [t.strip() for t in meta["tools"].split(",")]
    assert tools and set(tools) <= CLAUDE_TOOLS, (stem, tools)
    assert ba.MARK in body
    for old in ba.TOOLS:
        assert old not in text, f"{stem} still names Antigravity tool {old}"
    assert "inheritCustomizations" not in text
lead = (KIT / "claude-agents" / "aos-lead.md").read_text(encoding="utf-8")
assert "Agent" in ba.parse(lead)[0]["tools"]
for n in sources:
    if n != "lead":
        assert f"**aos-{n}**" in lead, n

# 3. an unmapped tool stops the build instead of being dropped silently
try:
    ba.convert("x", "---\nname: x\ndescription: d\ntools:\n    - teleport\n---\nbody\n")
    raise AssertionError("unmapped tool accepted")
except ValueError as e:
    assert "teleport" in str(e)

# 4. a hand edit to a built file is reported as out of date
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / "claude-agents"
    shutil.copytree(KIT / "claude-agents", copy)
    (copy / "aos-tester.md").write_text("edited by hand\n", encoding="utf-8")
    real, ba.OUT = ba.OUT, copy
    try:
        assert ba.stale() == ["aos-tester.md"], ba.stale()
    finally:
        ba.OUT = real

# 5. git installs: copy to ~/.claude/agents, update our own copies, never overwrite someone else's
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp) / "agents"
    steps = aos.claude_agent_steps(dest)
    assert len(steps) == len(sources) and all(d.startswith("add agent") for d, _ in steps)
    assert not dest.exists(), "a preview must write nothing"
    for _, fn in steps:
        fn()
    assert sorted(p.stem for p in dest.glob("*.md")) == built
    (dest / "aos-tester.md").write_text("---\nname: aos-tester\n---\nmine\n", encoding="utf-8")
    out = io.StringIO()
    with redirect_stdout(out):
        steps = aos.claude_agent_steps(dest)
    assert len(steps) == len(sources) - 1 and all(d.startswith("update agent") for d, _ in steps)
    assert "skip" in out.getvalue() and "aos-tester" in out.getvalue()

print(f"ok: {len(built)} Claude Code agents in sync")
