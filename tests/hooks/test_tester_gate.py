"""tester_gate.py (SubagentStop) from the checkout under test, with fixture transcripts in temp dirs."""
import json
import unittest

from ryz_testutil import PY, REPO, run, tmpdir

HOOK = REPO / ".claude/hooks/tester_gate.py"


def tool_use(cmd, name="Bash"):
    return {"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "text", "text": "running"}, {"type": "tool_use", "id": "t1", "name": name, "input": {"command": cmd}}]}}


class TesterGate(unittest.TestCase):
    def setUp(self):
        self.t = tmpdir(self)

    def transcript(self, *lines):
        p = self.t / "agent.jsonl"
        p.write_text("\n".join(l if isinstance(l, str) else json.dumps(l) for l in lines) + "\n")
        return str(p)

    def gate(self, payload, raw=None):
        p = run([PY, str(HOOK)], REPO, extra_env={"RYZ_HOOK_DEBUG": "", "RYZ_HOOK_DEBUG_LOG": ""},
                inp=raw if raw is not None else json.dumps(payload))
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout) if p.stdout.strip() else None

    def payload(self, path, agent_type="tester", active=False):
        return {"hook_event_name": "SubagentStop", "agent_type": agent_type, "stop_hook_active": active,
                "agent_transcript_path": path, "session_id": "s"}

    def test_blocks_without_test_run(self):
        path = self.transcript(tool_use("git status"), tool_use("cat tests/x.py"), "not json",
                               tool_use("python3 -m unittest", name="Write"), tool_use("grep -rn unittest docs/"),
                               tool_use("echo 'run make test later'"), tool_use("rg 'cargo test' -n"),
                               tool_use("ssh mac 'grep -c kextstat notes.txt'"),
                               tool_use("cat > /tmp/notes <<'EOF'\nmake test\nkextstat\nEOF\necho done"),
                               tool_use("git commit -F - <<-EOF\n\tpytest -q\n\tEOF"),
                               tool_use("bash -lc 'grep -rn pytest docs/'"))
        out = self.gate(self.payload(path))
        self.assertEqual(out["decision"], "block")
        self.assertIn("Tester gate: no test run found", out["reason"])
        self.assertIsNotNone(self.gate(self.payload(path, agent_type="ryzentosh:tester")))

    def test_allows_with_test_run(self):
        for cmd in ("tools/ci.sh", "/usr/bin/python3 -m unittest discover -s tests", "cd x && pytest -q",
                    "make -j4 check", "make test", "xcodebuild -scheme X -destination y test", "swift test",
                    "cargo test --release", "ctest --output-on-failure", "npm test", "npm run test", "go test ./...",
                    "ssh bench 'cd ~/Projects/Ryzentosh-GPU && xcodebuild -scheme Y test'",
                    "xcodebuild -scheme X build", "make", "swift build", "cargo build", "timeout 600 make -C k",
                    "env FOO=1 python3 -m pytest", "bash -c 'tools/ci.sh'", "ssh mac 'kextstat | grep Ryz'",
                    "ssh mac 'kmutil showloaded'", "ssh mac 'log show --last 5m'", "ssh mac 'ioreg -l | head'",
                    "ssh -p 22 mac 'sudo system_profiler SPDisplaysDataType'", "cd build && ninja",
                    "kextstat | head", "ioreg -l | grep Ryz", "sudo kmutil showloaded", "log show --last 5m",
                    "system_profiler SPDisplaysDataType", "bash -lc 'make test'", "zsh -ic 'tools/ci.sh'",
                    "cat <<EOF > /tmp/x\nnotes\nEOF\nmake test", "(( n = 1 << 4 ))\nmake"):
            with self.subTest(cmd):
                path = self.transcript(tool_use("ls"), tool_use(cmd))
                self.assertIsNone(self.gate(self.payload(path)))

    def test_allows_other_agents_active_and_errors(self):
        path = self.transcript(tool_use("git status"))
        self.assertIsNone(self.gate(self.payload(path, agent_type="developer")))
        self.assertIsNone(self.gate(self.payload(path, agent_type="attester")))
        self.assertIsNone(self.gate(self.payload(path, active=True)))
        self.assertIsNone(self.gate(self.payload(str(self.t / "missing.jsonl"))))
        self.assertIsNone(self.gate({"agent_type": "tester"}))
        self.assertIsNone(self.gate(None, raw="not json"))
        self.assertIsNone(self.gate(None, raw="[1]"))

    def test_debug_log_only_when_enabled(self):
        # RYZ_HOOK_DEBUG unset: the hook writes nothing under the checkout's logs-local/.
        log = REPO / "logs-local/hook-debug.jsonl"
        before = log.read_text() if log.exists() else None
        self.gate(self.payload(self.transcript(tool_use("ls"))))
        self.assertEqual(log.read_text() if log.exists() else None, before)


class TesterGateDebugLog(unittest.TestCase):
    def test_debug_log_path_from_env(self):
        t = tmpdir(self)
        log = t / "sub/debug.jsonl"
        path = t / "agent.jsonl"
        path.write_text(json.dumps(tool_use("ls")) + "\n")
        payload = {"agent_type": "tester", "agent_transcript_path": str(path), "secret_value": "do-not-log"}
        p = run([PY, str(HOOK)], REPO, extra_env={"RYZ_HOOK_DEBUG_LOG": str(log)}, inp=json.dumps(payload))
        self.assertEqual(p.returncode, 0, p.stderr)
        entry = json.loads(log.read_text().splitlines()[0])
        self.assertEqual(entry["keys"], sorted(payload))
        self.assertNotIn("do-not-log", log.read_text())


if __name__ == "__main__":
    unittest.main()
