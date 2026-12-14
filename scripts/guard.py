"""command-guard: stop a few commands that can't be taken back, before the agent runs them.

    python guard.py --hook          Claude Code PreToolUse hook: reads the tool call as JSON on stdin
    python guard.py "<command>"     check one command by hand: prints why it would be blocked, or "allowed"

Blocked (only while the command-guard feature is on for the project, or in global mode):
  - rm with -r / -R / --recursive on a wide target: /, ~, $HOME, ., .., *, a top-level folder such as /usr,
    a home folder such as /home/<name>, or a bare $VAR that would become / if the variable is empty;
    and any rm with --no-preserve-root
  - git push --force, -f, --force-with-lease, --force-if-includes, a +refspec, or --mirror (which deletes
    remote branches the local repo doesn't have)
  - SQL DROP TABLE / DATABASE / SCHEMA and TRUNCATE, anywhere in the command (psql -c, mysql -e, heredocs)

It reads only the command text. It never runs anything, and it fails open: input it can't read is allowed,
so a broken guard never stops ordinary work. The agent is told why and that the user can run the command
themselves; there is no flag that lets an agent skip it.
"""
import json
import os
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

FEATURE = "command-guard"
SEPARATORS = {";", "&&", "||", "|", "&", "|&", ";;", "(", ")", "\n"}
WRAPPERS = {"sudo", "doas", "env", "command", "builtin", "nohup", "time", "nice", "ionice", "exec", "xargs"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
QUICK = re.compile(r"\brm\b|\bpush\b|\bdrop\b|\btruncate\b", re.I)
SQL = re.compile(r"\b(DROP\s+(?:TABLE|DATABASE|SCHEMA)|TRUNCATE(?:\s+TABLE)?\s+[\w\"`\[])", re.I)
WIDE = {"/", "/*", "~", "~/", "~/*", ".", "./", "./*", "*", ".*", "..", "../", "../*",
        "$HOME", "${HOME}", "$HOME/", "${HOME}/", "$HOME/*", "${HOME}/*", ""}
HOME_ROOTS = {"home", "Users"}


def segments(command: str) -> list[list[str]]:
    """Split a shell command into simple commands (argv lists). Unparseable text returns [] (fail open)."""
    lex = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    try:
        tokens = list(lex)
    except ValueError:
        return []
    out, cur = [], []
    for t in tokens:
        if t in SEPARATORS:
            if cur:
                out.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        out.append(cur)
    return out


def strip_prefix(argv: list[str]) -> list[str]:
    """Drop VAR=value assignments and wrappers (sudo, env, nohup, ...) and their options."""
    i = 0
    while i < len(argv):
        word = argv[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", word):
            i += 1
        elif os.path.basename(word) in WRAPPERS:
            i += 1
            while i < len(argv) and argv[i].startswith("-"):
                i += 1
        else:
            break
    return argv[i:]


def wide(target: str) -> bool:
    t = target.strip()
    if t in WIDE:
        return True
    if re.fullmatch(r"\$\{?\w+\}?/?\*?", t):           # $DIR, $DIR/, $DIR/*: becomes / if DIR is empty
        return True
    if t.startswith("/"):
        parts = [p for p in t.split("/") if p and p != "."]
        if ".." in parts:
            return True
        if len(parts) <= 1 or (len(parts) == 2 and parts[0] in HOME_ROOTS):   # /usr, /home/<name>, /Users/*
            return True
    if t.startswith(("~/", "$HOME/", "${HOME}/")):
        rest = t.split("/", 1)[1].strip("/")
        return rest in ("", "*", ".*")
    return False


def check_rm(args: list[str]) -> str:
    recursive, targets, opts_done = False, [], False
    for a in args:
        if not opts_done and a == "--":
            opts_done = True
        elif not opts_done and a == "--no-preserve-root":
            return "rm --no-preserve-root"
        elif not opts_done and a in ("--recursive", "-r", "-R"):
            recursive = True
        elif not opts_done and re.fullmatch(r"-[A-Za-z]+", a):
            recursive = recursive or bool(set(a[1:]) & {"r", "R"})
        elif not opts_done and a.startswith("--"):
            continue
        else:
            targets.append(a)
    hits = [t for t in targets if wide(t)]
    if recursive and hits:
        return f"recursive rm on a wide path ({hits[0] or 'an empty path'})"
    return ""


def check_git(args: list[str]) -> str:
    i = 0
    while i < len(args) and args[i].startswith("-"):     # git -C path, -c key=value, --no-pager ...
        i += 2 if args[i] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") else 1
    if i >= len(args) or args[i] != "push":
        return ""
    for a in args[i + 1:]:
        if a in ("--force", "--force-with-lease", "--force-if-includes", "--mirror") or \
                a.startswith(("--force-with-lease=", "--force-if-includes=")):
            return f"git push {a.split('=')[0]}"
        if re.fullmatch(r"-[A-Za-z]+", a) and "f" in a[1:]:
            return "git push -f"
        if a.startswith("+") and len(a) > 1:
            return "git push with a +refspec (a force push)"
    return ""


def reason(command: str, depth: int = 0) -> str:
    """Why this command is blocked, or "" if it is allowed."""
    if not command or not QUICK.search(command):
        return ""
    m = SQL.search(command)
    if m:
        return f"SQL {' '.join(m.group(1).split()[:2]).upper()}"
    for argv in segments(command):
        argv = strip_prefix(argv)
        if not argv:
            continue
        name = os.path.basename(argv[0])
        if name == "rm":
            why = check_rm(argv[1:])
        elif name == "git":
            why = check_git(argv[1:])
        elif name in SHELLS and depth < 3 and "-c" in argv[1:]:
            rest = argv[argv.index("-c") + 1:]
            why = reason(rest[0], depth + 1) if rest else ""
        else:
            why = ""
        if why:
            return why
    return ""


def enabled(cwd: str) -> bool:
    import common
    return FEATURE in common.load_features(common.project_root(cwd or None)).get("enabled", [])


def message(why: str) -> str:
    return (f"Agent OS command-guard stopped this command: {why}. It can't be taken back, so it is the user's "
            "call. Tell the user what you wanted to run and why; if they agree, they run it themselves. "
            "Do not look for another way to do the same thing.")


def hook() -> int:
    try:
        data = json.load(sys.stdin)
        if data.get("tool_name") != "Bash":
            return 0
        command = (data.get("tool_input") or {}).get("command") or ""
        why = reason(command)
        if not why or not enabled(data.get("cwd") or os.getcwd()):
            return 0
    except Exception:
        return 0   # fail open: a broken guard must never block ordinary work
    print(message(why), file=sys.stderr)
    return 2       # Claude Code: exit 2 blocks the tool call and shows stderr to the agent


def main(argv: list[str]) -> int:
    if argv[:1] == ["--hook"]:
        return hook()
    if not argv:
        print(__doc__)
        return 2
    why = reason(" ".join(argv) if len(argv) > 1 else argv[0])
    print(f"blocked: {why}" if why else "allowed")
    return 2 if why else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
