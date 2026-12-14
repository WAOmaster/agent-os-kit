"""Add-ons: other people's tools that suit an Agent OS setup. `aos onboard` lists the ones that fit this
machine. Agent OS never installs, copies or vendors them: the user (or their agent, after the user's yes)
runs the install line, from the add-on's own source, under the add-on's own licence.

Each entry: what it does, why it fits Agent OS, its licence, its page, and an install line per agent host.
Install lines were taken from each project's own docs (checked 2026-12-13); the page is the source of truth.
"""

ADDONS = {
    "context-mode": {
        "what": "Keeps long tool output (logs, test runs, large JSON) out of the agent's context; "
                "the agent asks for only the part it needs",
        "fits": "dispatch and --verify runs produce exactly this kind of output, so sessions last longer",
        "licence": "Elastic License 2.0 (not open source: install it from its own repo, never copy its code)",
        "url": "https://github.com/mksglu/context-mode",
        "install": {
            "claude": ["/plugin marketplace add mksglu/context-mode",
                       "/plugin install context-mode@context-mode"],
            "codex": ["codex plugin marketplace add mksglu/context-mode",
                      "install context-mode from Codex's plugin list"],
        },
    },
    "context7": {
        "what": "MCP server that gives agents current documentation for the libraries a project uses",
        "fits": "workers and the Supervisor read current APIs instead of guessing from old training data",
        "licence": "see its page",
        "url": "https://context7.com/docs/resources/all-clients",
        "needs": "node",
        "install": {
            "claude": ["claude mcp add context7 -- npx -y @upstash/context7-mcp"],
            "codex": ["add a [mcp_servers.context7] entry to ~/.codex/config.toml, as the page shows"],
        },
    },
    "claude-code-setup": {
        "what": "Anthropic's read-only plugin that looks at a codebase and suggests hooks, skills, "
                "subagents and MCP servers",
        "fits": "it gives a second opinion next to `aos onboard` and changes no files",
        "licence": "see its listing",
        "url": "https://claude.com/marketplace/plugins/claude-code-setup",
        "install": {
            "claude": ["/plugin marketplace add anthropics/claude-plugins-official",
                       "/plugin install claude-code-setup@claude-plugins-official"],
        },
    },
}


def for_machine(doctor: dict) -> dict:
    """The add-ons with an install line for an agent host on this machine, each with only those lines."""
    hosts = [n for n, h in doctor["hosts"].items() if h["installed"]] or [doctor.get("host", "")]
    out = {}
    for name, a in ADDONS.items():
        lines = {h: a["install"][h] for h in hosts if h in a["install"]}
        if not lines:
            continue
        need = a.get("needs")
        missing = bool(need) and not doctor["tools"].get(need, {}).get("installed")
        out[name] = {**{k: v for k, v in a.items() if k != "install"}, "install": lines,
                     "missing": f"needs {need}, which is not installed" if missing else ""}
    return out


def render(found: dict, host_names: dict) -> str:
    if not found:
        return ""
    rows = ["Add-ons that suit Agent OS (not part of it; Agent OS never installs them. Each is a separate yes,"
            " installed from its own page):"]
    for name, a in found.items():
        rows.append(f"  - {name}: {a['what']}. Fits because {a['fits']}.")
        rows.append(f"      licence: {a['licence']} · {a['url']}" + (f" · {a['missing']}" if a["missing"] else ""))
        for host, lines in a["install"].items():
            rows.append(f"      {host_names.get(host, host)}: " + "  then  ".join(lines))
    return "\n".join(rows)
