"""Self-check: version compare, once-a-day cache, opt-out, hooks never fail, update-check feature."""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
os.environ["AGENT_OS_HOME"] = tempfile.mkdtemp()
os.environ.pop("AGENT_OS_NO_UPDATE_CHECK", None)
sys.path.insert(0, str(KIT / "scripts"))
import features
import update_check as uc

# VERSION and the plugin manifest must agree, or plugin users and git users see different versions
plugin = json.loads((KIT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
assert plugin["version"] == uc.local_version(), "bump VERSION and plugin.json together"

assert uc.newer("0.2.0", "0.1.0") and uc.newer("0.10.0", "0.9.9")
assert not uc.newer("0.1.0", "0.1.0") and not uc.newer("0.0.9", "0.1.0")
assert not uc.newer(None, "0.1.0") and not uc.newer("<html>", "0.1.0")

calls = []
uc.remote_version = lambda timeout=2.0: calls.append(1) or "9.0.0"
local, latest = uc.check()
assert latest == "9.0.0" and len(calls) == 1
uc.check()
assert len(calls) == 1, "second check within a day must use the cache, not the network"
uc.CACHE.write_text(json.dumps({"checked": time.time() - 2 * uc.DAY, "latest": "9.0.0"}))
uc.check()
assert len(calls) == 2, "a day-old cache must be refreshed"
assert "9.0.0" in uc.notice(local, "9.0.0") and "yes" in uc.notice(local, "9.0.0")
os.environ["AGENT_OS_NO_UPDATE_CHECK"] = "1"
assert uc.check(force=True)[1] is None, "opt-out must skip the network"
del os.environ["AGENT_OS_NO_UPDATE_CHECK"]

# a plugin install under a custom CLAUDE_CONFIG_DIR is still a plugin install
real_kit = uc.common.KIT
uc.common.KIT = Path("/x/cfg/plugins/cache/agent-os-kit/agent-os/0.1.0")
assert uc.install_kind() == "plugin"
uc.common.KIT = real_kit
real_kind, uc.install_kind = uc.install_kind, lambda: "plugin"
assert "/plugin marketplace update" in uc.notice("0.1.0", "0.2.0")
uc.install_kind = real_kind

# hook mode: no network and a broken cache must still exit 0 quickly, printing nothing
uc.CACHE.write_text("not json")
p = subprocess.run([sys.executable, str(KIT / "scripts" / "update_check.py"), "--hook"],
                   capture_output=True, text=True, timeout=30, env={**os.environ, "AGENT_OS_NO_UPDATE_CHECK": "1"})
assert p.returncode == 0 and p.stdout == "", p.stdout + p.stderr

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    assert features.run(root, ["update-check"], [], yes=True) == 0
    for name in features.UPDATE_HOOKS:
        assert features.UPDATE_TAG in (root / ".git/hooks" / name).read_text()
    features.run(root, [], ["update-check"], yes=True)
    assert not (root / ".git/hooks/post-merge").exists()
    (root / ".git/hooks/post-merge").write_text("#!/bin/sh\necho theirs\n")
    assert features.run(root, ["update-check"], [], yes=True) == 2, "someone else's hook is never replaced"
    assert "theirs" in (root / ".git/hooks/post-merge").read_text()
print("ok")
