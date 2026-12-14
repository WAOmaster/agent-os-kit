"""Self-check: add-ons are listed only for hosts on this machine, with a source page and an install line, and
nothing from them is copied into the kit."""
import os
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
os.environ["AGENT_OS_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(KIT / "scripts"))
import addons

for name, a in addons.ADDONS.items():
    assert a["url"].startswith("https://"), name
    assert a["what"] and a["fits"] and a["licence"] and a["install"], name
    assert all(lines and all(isinstance(l, str) and l for l in lines) for lines in a["install"].values()), name


def doctor(hosts, tools=()):
    return {"host": "", "hosts": {h: {"installed": h in hosts, "name": h} for h in ("claude", "codex", "agy")},
            "tools": {t: {"installed": t in tools} for t in ("node", "git")}}


only_agy = addons.for_machine(doctor(["agy"]))
assert only_agy == {}, "no add-on has an Antigravity install line, so none is offered there"
both = addons.for_machine(doctor(["claude", "codex"], ["node"]))
assert set(both) == set(addons.ADDONS)
assert set(both["context-mode"]["install"]) == {"claude", "codex"}
assert set(both["claude-code-setup"]["install"]) == {"claude"}
assert both["context7"]["missing"] == ""
assert addons.for_machine(doctor(["claude"]))["context7"]["missing"], "Node missing is said out loud"
text = addons.render(both, {"claude": "Claude Code"})
assert "never installs" in text and "Elastic License 2.0" in text and "Claude Code:" in text

# Context Mode is Elastic 2.0: the MIT kit links to it and must never carry a copy of it
assert not any("context-mode" in p.name or "context_mode" in p.name for p in KIT.rglob("*") if ".git" not in p.parts)
print("ok")
