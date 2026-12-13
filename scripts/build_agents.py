"""Build the Claude Code versions of the prebuilt agents from the Antigravity ones.

  python scripts/build_agents.py           rewrite claude-agents/ from agents/
  python scripts/build_agents.py --check   exit 1 if claude-agents/ is out of date (changes nothing)

agents/<name>/agent.md stays the one source. Each becomes claude-agents/aos-<name>.md with
Claude Code tool names, and .claude-plugin/plugin.json lists those files, so the plugin loads
only the Claude Code versions. Edit the Antigravity file, then run this script.
"""
import json
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
SRC = KIT / "agents"
OUT = KIT / "claude-agents"
MANIFEST = KIT / ".claude-plugin" / "plugin.json"
PREFIX = "aos-"
MARK = "<!-- agent-os-kit -->"

# Antigravity tool -> Claude Code tool. None: no Claude Code equivalent, dropped.
TOOLS = {
    "view_file": "Read", "list_dir": "Glob", "find_by_name": "Glob", "grep_search": "Grep",
    "write_to_file": "Write", "replace_file_content": "Edit", "multi_replace_file_content": "Edit",
    "run_command": "Bash", "read_url_content": "WebFetch", "search_web": "WebSearch",
    "invoke_subagent": "Agent", "manage_subagents": None, "send_message": None, "manage_task": None,
}
# Tool names that appear in the prose of an agent body.
BODY = {"read_url_content": "WebFetch", "invoke_subagent": "the Agent tool"}


def parse(text: str) -> tuple[dict, str]:
    """Split an agent.md into (frontmatter, body). Reads only the flat shape these files use."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise ValueError("no frontmatter")
    meta, key = {}, None
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")) and line.strip().startswith("- ") and key:
            meta[key].append(line.strip()[2:].strip())
            continue
        key, _, value = line.partition(":")
        key, value = key.strip(), value.strip()
        meta[key] = value if value else []
    return meta, text[m.end():]


def convert(name: str, text: str) -> str:
    meta, body = parse(text)
    tools = []
    for t in meta.get("tools", []):
        if t not in TOOLS:
            raise ValueError(f"agents/{name}: no Claude Code mapping for tool {t!r}; add it to TOOLS")
        if TOOLS[t] and TOOLS[t] not in tools:
            tools.append(TOOLS[t])
    for old, new in BODY.items():
        body = body.replace(f"`{old}`", new).replace(old, new)
    if "Agent" in tools:   # the lead: its team are the other aos- agents
        body = re.sub(r"^- \*\*(\w+)\*\*", lambda m: f"- **{PREFIX}{m.group(1)}**", body, flags=re.M)
        body = body.replace("## Your team — call them with the Agent tool",
                            "## Your team — call them with the Agent tool (in the plugin their names start "
                            "`agent-os:`, e.g. `agent-os:aos-developer`)")
    desc = meta["description"].replace('"', '\\"')
    head = (f"---\nname: {PREFIX}{name}\n"
            f"# Generated from agents/{name}/agent.md by scripts/build_agents.py - edit that file, not this one.\n"
            f'description: "{desc}"\ntools: {", ".join(tools)}\n---\n{MARK}\n')
    return head + body


def expected() -> dict[str, str]:
    return {f"{PREFIX}{d.name}.md": convert(d.name, (d / "agent.md").read_text(encoding="utf-8"))
            for d in sorted(SRC.iterdir()) if (d / "agent.md").is_file()}


def manifest(files) -> dict:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    data["agents"] = [f"./claude-agents/{f}" for f in sorted(files)]
    return data


def stale() -> list[str]:
    want = expected()
    out = [f for f, text in want.items()
           if not (OUT / f).is_file() or (OUT / f).read_text(encoding="utf-8") != text]
    out += [p.name + " (no source)" for p in OUT.glob("*.md") if p.name not in want] if OUT.is_dir() else []
    if json.loads(MANIFEST.read_text(encoding="utf-8")).get("agents") != manifest(want)["agents"]:
        out.append("plugin.json agents list")
    return out


def build() -> None:
    want = expected()
    OUT.mkdir(exist_ok=True)
    for p in OUT.glob("*.md"):
        if p.name not in want:
            p.unlink()
    for f, text in want.items():
        (OUT / f).write_text(text, encoding="utf-8", newline="\n")
    MANIFEST.write_text(json.dumps(manifest(want), indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if "--check" in sys.argv:
        s = stale()
        print("claude-agents/ is up to date." if not s else "Out of date: " + ", ".join(s)
              + "\nRun: python scripts/build_agents.py")
        sys.exit(1 if s else 0)
    build()
    print(f"Wrote {len(expected())} agents to {OUT.relative_to(KIT)} and listed them in plugin.json.")
