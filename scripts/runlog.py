"""One markdown record per dispatched run, in <project>/.agent-os/runs/YYYY-MM-DD/
(or ~/.agent-os/runs/ when the project has not enabled the workers feature).

The aos-tune skill reads these to find briefs and engines that keep failing.
"""
import re
from datetime import datetime
from pathlib import Path

RUNS: Path | None = None   # set by the caller; tests point it at a temp folder


def slug(text: str, limit: int = 40) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (text or "run").lower()).strip("-")
    return (s[:limit].rstrip("-")) or "run"


def write_run(label: str, engine: str, status: str, *, runs_dir: Path | None = None, model: str = "",
              project: str = "", brief: str = "", output: str = "",
              duration: float | None = None, returncode: int | None = None) -> Path:
    now = datetime.now()
    day = Path(runs_dir or RUNS) / now.strftime("%Y-%m-%d")
    day.mkdir(parents=True, exist_ok=True)
    stem = f"{now.strftime('%H%M%S')}-{slug(label)}"
    path, n = day / f"{stem}.md", 2
    while path.exists():   # parallel dispatches land in the same second
        path, n = day / f"{stem}-{n}.md", n + 1

    def block(title: str, body: str, limit: int, tail: bool = False) -> str:
        body = (body or "").strip()
        if not body:
            return ""
        clipped = body[-limit:] if tail else body[:limit]
        if len(body) > limit:
            note = f"... truncated, {len(body) - limit} more characters"
            clipped = f"{note}\n{clipped}" if tail else f"{clipped}\n{note}"
        return f"\n## {title}\n\n```\n{clipped}\n```\n"

    doc = (f"---\nrun: {now.isoformat(timespec='seconds')}\nlabel: {label}\nengine: {engine}\n"
           f"model: {model}\nproject: {project}\nstatus: {status}\n"
           f"duration_s: {'' if duration is None else round(duration, 1)}\n"
           f"returncode: {'' if returncode is None else returncode}\n---\n\n# {label}\n\n"
           f"**{status}** · {engine}{f' · {model}' if model else ''}\n")
    doc += block("Brief", brief, 4000)
    doc += block("Output", output, 6000, tail=True)   # workers put EVIDENCE last: keep the end
    path.write_text(doc, encoding="utf-8")
    return path
