"""Self-check: skills stay few and short, their descriptions parse, and retired skills are cleaned up."""
import io
import os
import re
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
os.environ["AGENT_OS_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(KIT / "scripts"))
import aos

skills = sorted(d for d in (KIT / "skills").iterdir() if d.is_dir())
total = 0
for d in skills:
    text = (d / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", text)
    assert m, f"{d.name}: frontmatter must be name then description, one line each"
    name, desc = m.groups()
    assert name == d.name, (name, d.name)
    # a plain YAML value: ": " or a leading quote/dash/bracket would change how it parses
    assert ": " not in desc and not desc.startswith(("'", '"', "-", "[", "{", "#")), d.name
    words = len(desc.split())
    assert 15 <= words <= 50, f"{d.name}: description is {words} words (keep it 15-50)"
    assert "Use " in desc, f"{d.name}: description must say when to use it"
    assert aos.KIT_MARK in text, d.name
    for ref in re.findall(r"`([\w-]+\.md)` beside this file", text):
        assert (d / ref).is_file(), f"{d.name} points to missing {ref}"
    total += words

# descriptions load in every session, so the whole set has a budget
assert total <= 360, f"skill descriptions total {total} words (budget 360)"
assert len(skills) <= 9, f"{len(skills)} skills; merge before adding"
setup = (KIT / "skills" / "agent-os" / "SKILL.md").read_text(encoding="utf-8")
assert len(setup.split()) <= 700, f"agent-os SKILL.md is {len(setup.split())} words; move detail to reference.md"
assert (KIT / "skills" / "agent-os" / "reference.md").is_file()

# retired skills are gone from the kit and nothing still sends people to them
names = {d.name for d in skills}
assert not names & set(aos.RETIRED_SKILLS)
for p in list(KIT.rglob("*.md")) + list((KIT / "scripts").glob("*.py")):
    if p.name in ("CHANGELOG.md", "aos.py") or ".git" in p.parts:
        continue
    for old in aos.RETIRED_SKILLS:
        assert old not in p.read_text(encoding="utf-8"), f"{p.relative_to(KIT)} still names {old}"

# aos install removes our old copies of retired skills, and nobody else's
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp)
    ours, theirs = dest / aos.RETIRED_SKILLS[0], dest / aos.RETIRED_SKILLS[1]
    ours.mkdir()
    (ours / "SKILL.md").write_text(f"---\nname: x\n---\n{aos.KIT_MARK}\n", encoding="utf-8")
    theirs.mkdir()
    (theirs / "SKILL.md").write_text("---\nname: x\n---\nmy own\n", encoding="utf-8")
    out = io.StringIO()
    with redirect_stdout(out):
        steps = aos.retired_skill_steps(dest)
    assert [d for d, _ in steps] == [f"remove retired skill {ours.name} from {dest}"], steps
    assert ours.exists(), "a preview must remove nothing"
    assert "keep" in out.getvalue() and theirs.name in out.getvalue()
    for _, fn in steps:
        fn()
    assert not ours.exists() and theirs.exists()
    assert aos.retired_skill_steps(Path(tmp) / "missing") == []

print(f"ok: {len(skills)} skills, descriptions {total} words")
