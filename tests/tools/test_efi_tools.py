"""tools/efi-lock and tools/efi-stage gates, in scratch control-plane copies (ADR-0008, ADR-0011). No real ESP and no
real lock are used: a fake ESP directory (RYZENTOSH_ESP_MOUNT) plus fake `sudo`/`diskutil` on PATH. The ESP partition
UUID check (verify_esp) still runs against the fake `diskutil info` output."""
import json
import os
import plistlib
import re
import sys
import shutil
import subprocess
import unittest
from pathlib import Path

from ryz_testutil import PY, REPO, env, fake_bin, git, init_repo, run, tmpdir

TOOLS = ("efi-lock", "efi-stage", "efi_common.py")
PR = "https://github.com/ownback/Ryzentosh-EFI/pull/42"
PR_SHORT = "ownback/Ryzentosh-EFI#42"
OTHER = "ownback/Ryzentosh-EFI#43"
STALE = "ownback/Ryzentosh#25"
ESP_UUID = "63F7967D-8567-4B43-A507-CEB98095FF48"


def make_clone(path):
    root = init_repo(path)
    (root / "tools").mkdir()
    for name in TOOLS:
        shutil.copy2(str(REPO / "tools" / name), str(root / "tools" / name))
    state = root / ".agents/state"
    state.mkdir(parents=True)
    (state / "efi-history.jsonl").write_text('{"ts": "frozen"}\n')
    (state / "efi-state.yaml").write_text("# frozen state\n")
    git(["add", "-A"], root)
    git(["commit", "-qm", "tools"], root)
    return root


class EfiBase(unittest.TestCase):
    def setUp(self):
        self.t = tmpdir(self)
        self.root = make_clone(self.t / "cp")          # the dev install's clone
        self.root2 = make_clone(self.t / "cp2")        # the daily install's clone (shares the ESP, not the locks)
        git(["worktree", "add", "-q", str(self.t / "wt")], self.root)
        self.lock = self.root / ".agents/state/locks/efi.lock"
        self.lock2 = self.root2 / ".agents/state/locks/efi.lock"
        self.bin = self.t / "bin"
        fake_bin(self.bin, "sudo", "exit 1\n")
        self.esp = self.t / "esp"
        # Like the real tool: reports the volume's own mount point, whatever path inside it was asked about.
        fake_bin(self.bin, "diskutil", "echo '   Partition UUID: %s'\necho '   Mount Point:               %s'\n"
                 % (ESP_UUID, self.esp))
        self.badbin = self.t / "badbin"
        fake_bin(self.badbin, "sudo", "exit 1\n")
        fake_bin(self.badbin, "diskutil", "echo '   Partition UUID: 00000000-0000-0000-0000-000000000000'\n")
        self.make_esp()
        self.marker = self.esp / "EFI/OC.lock"

    def make_esp(self):
        for name, body in (("OC", "failed-candidate"), ("OC.prev", "known-good")):
            d = self.esp / "EFI" / name
            d.mkdir(parents=True)
            (d / "OpenCore.efi").write_text(body)
        # Files that belong to Linux and must never be touched by the tools.
        (self.esp / "EFI/BOOT").mkdir()
        (self.esp / "EFI/BOOT/BOOTX64.EFI").write_text("limine")

    def tool(self, name, *args, cwd=None, base=None, clone=None, bin=None):
        clone = clone or self.root
        base = base or clone
        return run([PY, str(base / "tools" / name)] + list(args), cwd or clone,
                   extra_env={"PATH": "%s:%s" % (bin or self.bin, env()["PATH"]),
                              "RYZENTOSH_ESP_MOUNT": str(self.esp)})

    def patched(self, patch_src, tool, *args, clone=None):
        """Run a tool in-process under runpy after `patch_src` (a test-only driver kept outside the clone)."""
        clone = clone or self.root
        driver = self.t / "driver.py"
        driver.write_text("import runpy, shutil, sys\n%s\nsys.argv = [%r] + %r\nrunpy.run_path(%r, run_name='__main__')\n"
                          % (patch_src, str(clone / "tools" / tool), list(args), str(clone / "tools" / tool)))
        return run([PY, str(driver)], clone, extra_env={"PATH": "%s:%s" % (self.bin, env()["PATH"]),
                                                        "RYZENTOSH_ESP_MOUNT": str(self.esp)})

    def lock_cmd(self, *args, **kw):
        return self.tool("efi-lock", *args, **kw)

    def stage_cmd(self, *args, **kw):
        return self.tool("efi-stage", *args, **kw)

    def acquire(self, pr=PR, clone=None, install="dev"):
        p = self.lock_cmd("acquire", "--pr", pr, "--reason", "x", "--install", install, clone=clone)
        self.assertEqual(p.returncode, 0, p.stderr)

    def rollback(self, pr=PR, clone=None, install="daily", **kw):
        return self.stage_cmd("--rollback", "--apply", "--pr", pr, "--install", install, clone=clone, **kw)

    def read_marker(self):
        return json.loads(self.marker.read_text())

    def write_local_lock(self, clone_lock, pr, **extra):
        clone_lock.parent.mkdir(parents=True, exist_ok=True)
        data = {"holder": "staging-session", "pr": pr, "reason": "x", "created": "2026-12-05T00:00:00Z"}
        data.update(extra)
        clone_lock.write_text(json.dumps(data))

    def write_marker(self, pr, state="held", install="dev", **extra):
        data = {"holder": "staging-session", "pr": pr, "install": install, "state": state,
                "created": "2026-12-11T00:00:00Z", "events": []}
        data.update(extra)
        self.marker.write_text(json.dumps(data))

    def oc(self, name="OC"):
        return (self.esp / "EFI" / name / "OpenCore.efi").read_text()

    def history(self, clone=None):
        return ((clone or self.root) / ".agents/state/local/efi-history.jsonl").read_text()


class EfiLock(EfiBase):
    def test_lock_refuses_worktree_copy(self):
        for args in (["status"], ["acquire", "--pr", PR, "--reason", "x"]):
            p = self.lock_cmd(*args, cwd=self.t / "wt", base=self.t / "wt")
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("worktree copy", p.stderr)

    def test_lock_reports_rev_parse_failure(self):
        plain = self.t / "plain"
        shutil.copytree(str(self.root / "tools"), str(plain / "tools"))
        p = self.lock_cmd("status", cwd=plain, base=plain)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("git rev-parse failed", p.stderr)
        self.assertNotIn("worktree copy", p.stderr)

    def test_acquire_validates_pr(self):
        for bad in ("", "42", "PR 42", "https://example.com/x/y/pull/1"):
            p = self.lock_cmd("acquire", "--pr", bad, "--reason", "x")
            self.assertNotEqual(p.returncode, 0, bad)
        self.assertFalse(self.lock.exists())
        self.assertFalse(self.marker.exists())

    def test_acquire_is_exclusive_and_atomic(self):
        e = env({"PATH": "%s:%s" % (self.bin, env()["PATH"]), "RYZENTOSH_ESP_MOUNT": str(self.esp)})
        procs = [subprocess.Popen([PY, str(self.root / "tools/efi-lock"), "acquire", "--pr", PR, "--reason",
                                   "r%d" % i], cwd=str(self.root), env=e, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True) for i in range(8)]
        for p in procs:
            p.communicate(timeout=60)
        codes = [p.returncode for p in procs]
        self.assertEqual(codes.count(0), 1, codes)
        data = json.loads(self.lock.read_text())
        self.assertEqual(data["pr"], PR)
        self.assertEqual(self.read_marker()["pr"], PR)
        p = self.lock_cmd("acquire", "--pr", OTHER, "--reason", "x")
        self.assertIn("already held", p.stderr)
        self.assertEqual(json.loads(self.lock.read_text()), data)

    def test_acquire_writes_marker_and_release_removes_it(self):
        self.acquire()
        m = self.read_marker()
        self.assertEqual(sorted(m), ["created", "events", "holder", "install", "pr", "state"])
        self.assertEqual((m["pr"], m["install"], m["state"], m["holder"], m["events"]), (PR, "dev", "held",
                                                                                         "staging-session", []))
        self.assertRegex(m["created"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertFalse((self.esp / "EFI/OC.lock.tmp").exists())
        p = self.lock_cmd("release", "--pr", PR_SHORT)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(self.marker.exists())
        self.assertFalse(self.lock.exists())

    def test_marker_and_history_are_role_values_only(self):
        # Privacy: the ESP-visible marker holds only the PR, role values, timestamps and event names: no host name,
        # user name, home path, reason text or any path.
        self.acquire()
        self.assertEqual(self.rollback(clone=self.root2).returncode, 0)
        m = self.read_marker()
        leaves = [m["holder"], m["pr"], m["install"], m["state"], m["created"]]
        for e in m["events"]:
            self.assertEqual(sorted(e), ["action", "install", "ts"])
            leaves += list(e.values())
        ts = r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$"
        for v in leaves:
            self.assertRegex(v, r"^(staging-session|dev|daily|held|rolled-back|rollback|%s|%s)$" % (re.escape(PR), ts[1:-1]))
        self.assertNotIn(str(Path.home()), self.marker.read_text() + self.history(self.root2))
        self.assertIn("reason", self.lock.read_text())  # the free-text reason stays in the clone-local lock only

    def test_release_requires_matching_pr(self):
        self.acquire()
        p = self.lock_cmd("release")
        self.assertNotEqual(p.returncode, 0)
        p = self.lock_cmd("release", "--pr", OTHER)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("held for", p.stderr)
        self.assertTrue(self.lock.exists())
        self.assertTrue(self.marker.exists())
        p = self.lock_cmd("release", "--pr", PR_SHORT)  # same PR, other notation
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(self.lock.exists())

    def test_release_when_free(self):
        p = self.lock_cmd("release")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("already free", p.stdout)

    def test_legacy_lock_without_pr(self):
        self.lock.parent.mkdir(parents=True, exist_ok=True)
        self.lock.write_text(json.dumps({"holder": "root-orchestrator"}))
        for p in (self.lock_cmd("release", "--pr", PR), self.stage_cmd("--apply", "--pr", PR)):
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("no PR", p.stderr)
            self.assertIn("owner", p.stderr)
        self.assertTrue(self.lock.exists())

    def test_acquire_refuses_other_prs_marker(self):
        self.acquire(clone=self.root2, install="daily")
        p = self.lock_cmd("acquire", "--pr", OTHER, "--reason", "x")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("another PR", p.stderr)
        self.assertFalse(self.lock.exists())
        self.assertEqual(self.read_marker()["pr"], PR)

    def test_acquire_same_pr_from_other_clone_keeps_events(self):
        self.acquire()
        self.assertEqual(self.rollback(clone=self.root2).returncode, 0)
        self.acquire(clone=self.root2, install="daily")
        m = self.read_marker()
        # N1: a same-PR acquire keeps the state; only a successful stage start returns it to held
        self.assertEqual((m["state"], m["install"], len(m["events"])), ("rolled-back", "daily", 1))

    def test_acquire_refuses_corrupt_marker(self):
        self.marker.write_text("{not json")
        p = self.lock_cmd("acquire", "--pr", PR, "--reason", "x")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("corrupt", p.stderr)
        self.assertFalse(self.lock.exists())

    @unittest.skipIf(os.geteuid() == 0, "root ignores directory permissions")
    def test_acquire_rolls_back_local_lock_if_marker_write_fails(self):
        os.chmod(str(self.esp / "EFI"), 0o555)
        self.addCleanup(os.chmod, str(self.esp / "EFI"), 0o755)
        p = self.lock_cmd("acquire", "--pr", PR, "--reason", "x")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("could not write the ESP marker", p.stderr)
        self.assertFalse(self.lock.exists())

    def test_esp_override_inside_the_esp_is_refused(self):
        # diskutil resolves a subdirectory to the containing volume (same UUID); the mount point must match exactly,
        # or the tools would write EFI/EFI/OC* outside the EFI/OC* boundary.
        sub = self.esp / "EFI"
        e = {"PATH": "%s:%s" % (self.bin, env()["PATH"]), "RYZENTOSH_ESP_MOUNT": str(sub)}
        def attempt(tool, *args):
            p = run([PY, str(self.root / "tools" / tool)] + list(args), self.root, extra_env=e)
            self.assertNotEqual(p.returncode, 0, (tool, args))
            self.assertIn("not the mount point of the internal ESP", p.stderr, (tool, args))

        attempt("efi-lock", "acquire", "--pr", PR, "--reason", "x")
        self.write_local_lock(self.lock, PR)  # so the other commands reach the ESP check
        attempt("efi-lock", "release", "--pr", PR)
        attempt("efi-stage", "--rollback", "--apply", "--pr", PR)
        attempt("efi-stage", "--apply", "--pr", PR)
        self.assertFalse((sub / "EFI").exists())
        self.assertTrue(self.lock.exists())  # release did not run
        self.assertEqual(self.oc(), "failed-candidate")

    def test_wrong_esp_uuid_refuses_everything(self):
        p = self.lock_cmd("acquire", "--pr", PR, "--reason", "x", bin=self.badbin)
        self.assertIn("is not the internal ESP", p.stderr)
        self.assertFalse(self.lock.exists())
        self.assertFalse(self.marker.exists())
        self.acquire()
        p = self.lock_cmd("release", "--pr", PR, bin=self.badbin)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("is not the internal ESP", p.stderr)
        p = self.rollback(bin=self.badbin)
        self.assertIn("is not the internal ESP", p.stderr)
        p = self.stage_cmd("--apply", "--pr", PR, bin=self.badbin)
        self.assertIn("is not the internal ESP", p.stderr)
        self.assertEqual(self.oc(), "failed-candidate")
        self.assertTrue(self.marker.exists())
        self.assertTrue(self.lock.exists())

    # --- status and reconciliation ------------------------------------------------------------------------------
    def test_status_reports_marker_and_stale_clone_lock(self):
        p = self.lock_cmd("status")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("free", p.stdout)
        self.assertIn("ESP marker: none", p.stdout)
        self.acquire()
        self.marker.unlink()  # e.g. released from the other clone, or removed by the owner
        p = self.lock_cmd("status")
        self.assertIn("STALE LOCAL LOCK", p.stdout)
        self.assertIn("release --pr %s" % PR, p.stdout)
        # a same-PR release works without the owner and leaves the ESP alone
        p = self.lock_cmd("release", "--pr", PR)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(self.lock.exists())

    def test_status_without_esp_degrades_to_local_lock(self):
        self.acquire()
        p = self.lock_cmd("status", bin=self.badbin)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn(PR, p.stdout)
        self.assertIn("ESP marker: unavailable", p.stdout)

    def test_status_reports_rolled_back_marker_and_release_syncs_history(self):
        self.acquire()  # dev clone, bad candidate on the ESP
        self.assertEqual(self.rollback(clone=self.root2, install="daily").returncode, 0)
        p = self.lock_cmd("status")  # back on the dev install
        self.assertIn("ROLLED BACK", p.stdout)
        self.assertIn("rollback from install daily", p.stdout)
        p = self.lock_cmd("release", "--pr", PR)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(self.lock.exists())
        self.assertFalse(self.marker.exists())
        hist = [json.loads(l) for l in self.history().splitlines()][-1]
        self.assertEqual((hist["action"], hist["marker_state"], hist["events"][0]["install"]),
                         ("release", "rolled-back", "daily"))

    def test_release_without_local_lock_from_the_other_clone(self):
        self.acquire()
        p = self.lock_cmd("release", "--pr", PR, clone=self.root2)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(self.marker.exists())
        p = self.lock_cmd("release", "--pr", PR, clone=self.root2)
        self.assertIn("already free", p.stdout)

    def test_release_without_local_lock_refuses_other_pr(self):
        self.acquire()
        p = self.lock_cmd("release", "--pr", OTHER, clone=self.root2)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("held for", p.stderr)
        self.assertTrue(self.marker.exists())
        p = self.lock_cmd("release", clone=self.root2)  # no --pr while a marker exists
        self.assertNotEqual(p.returncode, 0)

    def test_releasing_a_stale_other_pr_lock_leaves_the_marker_alone(self):
        self.acquire()  # marker names PR (dev)
        self.write_local_lock(self.lock2, STALE)  # the daily clone's stale PR #25 lock
        st = self.lock_cmd("status", clone=self.root2)
        self.assertIn("MISMATCH", st.stdout)
        p = self.lock_cmd("release", "--pr", STALE, clone=self.root2)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(self.lock2.exists())
        self.assertEqual(self.read_marker()["pr"], PR)

    def test_no_break_or_approval_override_exists(self):
        # Breaking another PR's lock is an owner step: no flag or variable for it in either tool.
        for name in ("efi-lock", "efi-stage"):
            text = (REPO / "tools" / name).read_text() + (REPO / "tools/efi_common.py").read_text()
            for bad in ("--force", "--break", "--owner", "--approved", "OWNER_APPROVED", "--steal"):
                self.assertNotIn(bad, text, (name, bad))
        text = (REPO / "tools/efi_common.py").read_text()
        self.assertEqual([l for l in text.splitlines() if "environ" in l and "RYZENTOSH" in l],
                         ['ESP_MOUNT = Path(os.environ.get("RYZENTOSH_ESP_MOUNT") or ESP_MOUNT_DEFAULT)',
                          '    override = bool(os.environ.get("RYZENTOSH_ESP_MOUNT"))'])


class EfiStage(EfiBase):
    def test_stage_refuses_worktree_copy(self):
        for args in (["--apply", "--pr", PR], ["--rollback", "--apply", "--pr", PR, "--install", "dev"]):
            p = self.stage_cmd(*args, cwd=self.t / "wt", base=self.t / "wt")
            self.assertIn("worktree copy", p.stderr)
        self.assertEqual(self.oc(), "failed-candidate")

    def test_stage_pr_gate(self):
        p = self.stage_cmd("--apply", "--pr", PR)
        self.assertIn("EFI lock not held", p.stderr)
        self.acquire()
        p = self.stage_cmd("--apply")
        self.assertIn("--pr", p.stderr)
        p = self.stage_cmd("--apply", "--pr", OTHER)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("held for", p.stderr)
        # Matching PR passes both halves of the gate and stops at the missing candidate.
        p = self.stage_cmd("--apply", "--pr", PR_SHORT)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("candidate OC dir required", p.stderr)
        # Passing the gate seeds both live local files from the frozen tracked copies.
        local = self.root / ".agents/state/local"
        self.assertEqual((local / "efi-history.jsonl").read_text(), '{"ts": "frozen"}\n')
        self.assertEqual((local / "efi-state.yaml").read_text(), "# frozen state\n")

    def test_stage_refuses_a_marker_for_another_pr(self):
        self.write_local_lock(self.lock, PR)
        self.write_marker(OTHER, install="daily")
        p = self.stage_cmd("--apply", "--pr", PR)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("marker names", p.stderr)

    def test_rule_b_stage_with_local_lock_but_no_marker_is_refused(self):
        self.write_local_lock(self.lock, PR)  # a lock from before ADR-0011
        p = self.stage_cmd("--apply", "--pr", PR)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("marker EFI/OC.lock is missing", p.stderr)
        self.assertIn("release", p.stderr)
        self.assertFalse(self.marker.exists())  # never re-claimed silently

    def test_stage_refuses_corrupt_marker(self):
        self.write_local_lock(self.lock, PR)
        self.marker.write_text("[]")
        p = self.stage_cmd("--apply", "--pr", PR)
        self.assertIn("corrupt", p.stderr)

    def test_stale_local_lock_blocks_stage_but_not_rollback(self):
        # The daily clone holds a stale PR #25 lock; the marker names 42.
        self.acquire()
        self.write_local_lock(self.lock2, STALE)
        p = self.stage_cmd("--apply", "--pr", PR, clone=self.root2)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("held for", p.stderr)
        p = self.rollback(clone=self.root2)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.oc(), "known-good")
        self.assertEqual(json.loads(self.lock2.read_text())["pr"], STALE)  # the stale lock is not touched

    # --- rollback -----------------------------------------------------------------------------------------------
    def test_rollback_from_a_clone_with_no_lock(self):
        self.acquire()
        self.assertFalse(self.lock2.exists())
        p = self.rollback(clone=self.root2, pr=PR_SHORT)  # same PR, other notation
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.oc("OC"), "known-good")
        self.assertEqual(self.oc("OC.prev"), "known-good")
        self.assertEqual(self.oc("OC.bad"), "failed-candidate")
        m = self.read_marker()
        self.assertEqual((m["state"], m["pr"], m["install"]), ("rolled-back", PR, "dev"))  # (c) marked, not deleted
        self.assertEqual([(e["action"], e["install"]) for e in m["events"]], [("rollback", "daily")])  # (d)
        rec = json.loads(self.history(self.root2).splitlines()[-1])
        self.assertEqual((rec["action"], rec["install"], rec["basis"], rec["lock"]), ("rollback", "daily", "marker", None))
        # the Linux files and the marker's temp file are untouched / absent
        self.assertEqual((self.esp / "EFI/BOOT/BOOTX64.EFI").read_text(), "limine")
        self.assertEqual(sorted(p.name for p in (self.esp / "EFI").iterdir()),
                         ["BOOT", "OC", "OC.bad", "OC.lock", "OC.prev"])

    def test_acceptance_command_without_install_works_from_a_clone_with_no_lock(self):
        # The handoff's literal command: efi-stage --apply --rollback --pr N (no --install)
        self.acquire()
        p = self.stage_cmd("--apply", "--rollback", "--pr", PR, clone=self.root2)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.oc(), "known-good")
        m = self.read_marker()
        self.assertEqual((m["install"], m["events"][0]["install"]), ("dev", "unknown"))  # role only, never a host name

    def test_rollback_install_defaults_to_the_local_locks_role(self):
        self.write_local_lock(self.lock2, PR, install="daily")
        self.write_marker(PR, install="daily")
        self.assertEqual(self.stage_cmd("--apply", "--rollback", "--pr", PR, clone=self.root2).returncode, 0)
        self.assertEqual(self.read_marker()["events"][0]["install"], "daily")

    def test_rollback_other_pr_is_refused(self):
        self.acquire()
        p = self.rollback(pr=OTHER, clone=self.root2)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("marker names", p.stderr)
        self.assertEqual(self.oc(), "failed-candidate")
        self.assertEqual(self.read_marker()["state"], "held")

    def test_rollback_with_marker_for_other_pr_ignores_a_matching_local_lock(self):
        self.write_local_lock(self.lock2, PR)
        self.write_marker(OTHER)
        p = self.rollback(clone=self.root2)
        self.assertIn("marker names", p.stderr)
        self.assertEqual(self.oc(), "failed-candidate")

    def test_rollback_without_marker_and_without_lock_is_refused(self):
        p = self.rollback(clone=self.root2)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("nothing authorises", p.stderr)
        self.assertEqual(self.oc(), "failed-candidate")

    def test_rollback_without_marker_and_with_other_pr_lock_is_refused(self):
        self.write_local_lock(self.lock2, STALE)
        p = self.rollback(clone=self.root2)
        self.assertIn("nothing authorises", p.stderr)
        self.assertEqual(self.oc(), "failed-candidate")

    def test_rollback_with_corrupt_marker_is_refused(self):
        for junk in ("{not json", "[]", json.dumps({"pr": PR}), json.dumps({"pr": "x", "state": "held",
                     "install": "dev", "created": "t", "holder": "staging-session"})):
            self.marker.write_text(junk)
            for clone in (self.root, self.root2):
                self.write_local_lock(clone / ".agents/state/locks/efi.lock", PR)
                p = self.rollback(clone=clone)
                self.assertNotEqual(p.returncode, 0, junk)
                self.assertIn("corrupt", p.stderr)
        self.assertEqual(self.oc(), "failed-candidate")

    def test_rollback_without_oc_prev_is_refused_and_changes_nothing(self):
        self.acquire()
        shutil.rmtree(str(self.esp / "EFI/OC.prev"))
        p = self.rollback(clone=self.root2)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("no EFI/OC.prev", p.stderr)
        self.assertEqual(self.oc(), "failed-candidate")
        self.assertFalse((self.esp / "EFI/OC.bad").exists())
        self.assertEqual(self.read_marker()["state"], "held")

    def test_rollback_replaces_an_existing_oc_bad(self):
        self.acquire()
        (self.esp / "EFI/OC.bad").mkdir()
        (self.esp / "EFI/OC.bad/OpenCore.efi").write_text("older failure")
        (self.esp / "EFI/OC.bad/stale-extra").write_text("x")
        self.assertEqual(self.rollback(clone=self.root2).returncode, 0)
        self.assertEqual(self.oc("OC.bad"), "failed-candidate")
        self.assertFalse((self.esp / "EFI/OC.bad/stale-extra").exists())

    def test_second_rollback_would_destroy_oc_bad_and_is_refused(self):
        self.acquire()
        self.assertEqual(self.rollback(clone=self.root2).returncode, 0)
        p = self.rollback(clone=self.root2)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("already rolled back", p.stderr)
        self.assertEqual(self.oc("OC.bad"), "failed-candidate")

    def test_s2_rollback_needs_a_marker_and_old_locks_are_adopted(self):
        self.write_local_lock(self.lock, PR)  # taken before ADR-0011: no marker, no "install" key
        p = self.rollback(clone=self.root)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("nothing authorises", p.stderr)
        self.assertIn("tools/efi-lock acquire", p.stderr)
        self.assertEqual(self.oc(), "failed-candidate")
        self.assertFalse(self.marker.exists())
        st = self.lock_cmd("status").stdout
        self.assertIn("PRE-ADR-0011 LOCK", st)
        self.assertIn("ONLY if this clone staged PR", st)
        self.assertIn("a different PR's lock is an owner step", st)
        p = self.stage_cmd("--apply", "--pr", PR)
        self.assertIn("adopted with tools/efi-lock acquire", p.stderr)
        # idempotent adopt: same PR, same clone, writes the missing marker and keeps the lock
        p = self.lock_cmd("acquire", "--pr", PR, "--reason", "x")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("adopted", p.stdout)
        self.assertEqual((self.read_marker()["pr"], self.read_marker()["state"]), (PR, "held"))
        self.assertEqual(json.loads(self.lock.read_text())["install"], "dev")
        self.assertEqual(json.loads(self.lock.read_text())["created"], "2026-12-05T00:00:00Z")  # lock kept
        p = self.lock_cmd("acquire", "--pr", PR, "--reason", "x")  # now in the new format: not adoptable again
        self.assertIn("already held", p.stderr)
        p = self.rollback(clone=self.root)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.oc(), "known-good")

    def test_adopt_only_for_the_same_pr_and_only_old_locks(self):
        self.write_local_lock(self.lock, STALE)
        p = self.lock_cmd("acquire", "--pr", PR, "--reason", "x")
        self.assertIn("already held", p.stderr)
        self.assertFalse(self.marker.exists())
        self.lock.unlink()
        self.acquire()
        self.marker.unlink()  # new-format lock whose marker was removed (owner, other clone): never re-claimed
        p = self.lock_cmd("acquire", "--pr", PR, "--reason", "x")
        self.assertIn("already held", p.stderr)
        self.assertFalse(self.marker.exists())

    def test_s1_marker_is_rolled_back_before_the_prev_rebuild(self):
        self.acquire()
        patch = ("orig = shutil.copytree\n"
                 "def boom(src, dst, *a, **k):\n    orig(src, dst, *a, **k)\n"
                 "    open(str(dst) + '/partial', 'w').write('x')\n    raise OSError('simulated copytree failure')\n"
                 "shutil.copytree = boom\n")
        p = self.patched(patch, "efi-stage", "--rollback", "--apply", "--pr", PR, "--install", "daily", clone=self.root2)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("could not be rebuilt", p.stderr)
        self.assertEqual(self.oc(), "known-good")
        self.assertEqual(self.read_marker()["state"], "rolled-back")
        self.assertFalse((self.esp / "EFI/OC.prev").exists())  # no partial OC.prev left behind
        p = self.rollback(clone=self.root2)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("already rolled back", p.stderr)
        self.assertEqual(self.oc("OC.bad"), "failed-candidate")

    def test_n4_missing_oc_or_prev_leaves_oc_bad_alone(self):
        self.acquire()
        (self.esp / "EFI/OC.bad").mkdir()
        (self.esp / "EFI/OC.bad/OpenCore.efi").write_text("older failure")
        shutil.rmtree(str(self.esp / "EFI/OC.prev"))
        self.assertNotEqual(self.rollback(clone=self.root2).returncode, 0)
        self.assertEqual(self.oc("OC.bad"), "older failure")
        (self.esp / "EFI/OC.prev").mkdir()
        shutil.rmtree(str(self.esp / "EFI/OC"))
        p = self.rollback(clone=self.root2)
        self.assertIn("no EFI/OC to roll back from", p.stderr)
        self.assertEqual(self.oc("OC.bad"), "older failure")

    def test_rollback_needs_pr_and_apply(self):
        self.acquire()
        p = self.stage_cmd("--rollback", "--apply", "--install", "daily", clone=self.root2)
        self.assertIn("--pr", p.stderr)
        p = self.stage_cmd("--rollback", "--pr", PR, "--install", "daily", clone=self.root2)  # no --apply
        self.assertIn("--apply", p.stderr)
        self.assertEqual(self.oc(), "failed-candidate")

    def test_rollback_refuses_run_from_the_wrong_cwd(self):
        self.acquire()
        p = self.stage_cmd("--rollback", "--apply", "--pr", PR, "--install", "dev", cwd=self.t)
        self.assertIn("run from the control-plane main checkout", p.stderr)

    # --- a full stage: the marker moves from rolled-back to held and the boot-relevant tree is OC only ------------
    def full_stage_setup(self):
        priv = self.root / ".private"
        priv.mkdir()
        (priv / "smbios.json").write_text(json.dumps({
            "SystemProductName": "TestMac1,1", "SystemSerialNumber": "TESTSERIAL001", "MLB": "TESTMLB0000000001",
            "SystemUUID": "11111111-2222-3333-4444-555555555555", "ROM": "a1b2c3d4e5f6"}))
        cfg = {"Kernel": {"Patch": []}, "PlatformInfo": {"Generic": {}}}
        (self.esp / "EFI/OC/config.plist").write_bytes(plistlib.dumps(cfg))
        cand = self.t / "cand/EFI/OC"
        cand.mkdir(parents=True)
        (cand / "OpenCore.efi").write_text("new-candidate")
        (cand / "config.plist").write_bytes(plistlib.dumps(cfg))
        return cand

    def test_stage_after_rollback_returns_the_marker_to_held_and_ignores_siblings(self):
        cand = self.full_stage_setup()
        self.acquire()
        self.assertEqual(self.rollback(clone=self.root2).returncode, 0)
        (self.esp / "EFI/OC.bad/config.plist").write_text("bad")  # siblings must never leak into OC.prev or backups
        p = self.stage_cmd(str(cand), "--apply", "--pr", PR, "--no-kernel-patches")
        self.assertEqual(p.returncode, 0, p.stderr + p.stdout)
        self.assertEqual(self.oc("OC"), "new-candidate")
        self.assertEqual(self.oc("OC.prev"), "known-good")
        m = self.read_marker()
        self.assertEqual((m["state"], [e["action"] for e in m["events"]]), ("held", ["rollback", "restage"]))
        for tree in (self.esp / "EFI/OC", self.esp / "EFI/OC.prev"):
            self.assertFalse(any(f.name.startswith("OC.") for f in tree.rglob("*")))
        backups = list((self.root / "backups-local/efi").iterdir())
        self.assertEqual([p.name for p in backups[0].iterdir()], ["OC"])
        rec = json.loads(self.history().splitlines()[-1])
        self.assertEqual((rec["action"], rec["marker"]["state"]), ("stage", "held"))

    def test_b1_restage_that_dies_midway_leaves_the_marker_held_and_rollback_possible(self):
        cand = self.full_stage_setup()
        self.acquire()
        self.assertEqual(self.rollback(clone=self.root2).returncode, 0)
        self.assertEqual(self.read_marker()["state"], "rolled-back")
        # corrupt the staged copy on the ESP (3rd copytree: staged -> EFI/OC) so the post-copy hash check dies
        patch = ("orig = shutil.copytree\nn = [0]\n"
                 "def ct(src, dst, *a, **k):\n    r = orig(src, dst, *a, **k)\n    n[0] += 1\n"
                 "    if n[0] == 3:\n        open(str(dst) + '/OpenCore.efi', 'w').write('corrupt')\n    return r\n"
                 "shutil.copytree = ct\n")
        p = self.patched(patch, "efi-stage", str(cand), "--apply", "--pr", PR, "--no-kernel-patches")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("hash mismatch", p.stderr)
        self.assertEqual(self.oc(), "corrupt")
        self.assertEqual(self.read_marker()["state"], "held")  # written BEFORE the swap
        p = self.rollback(clone=self.root2)  # the second clone can still roll back
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.oc(), "known-good")

    @unittest.skipIf(os.geteuid() == 0, "root ignores directory permissions")
    def test_b1_restage_aborts_before_touching_trees_if_the_marker_write_fails(self):
        cand = self.full_stage_setup()
        self.acquire()
        self.assertEqual(self.rollback(clone=self.root2).returncode, 0)
        os.chmod(str(self.esp / "EFI"), 0o555)
        self.addCleanup(os.chmod, str(self.esp / "EFI"), 0o755)
        p = self.stage_cmd(str(cand), "--apply", "--pr", PR, "--no-kernel-patches")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("nothing was staged", p.stderr)
        self.assertEqual(self.oc(), "known-good")
        # (the backup copy is local and harmless; the ESP trees are untouched)
        self.assertEqual(self.oc("OC.prev"), "known-good")

    def test_status_off_the_mac_is_quiet_and_never_runs_sudo_or_diskutil(self):
        if sys.platform == "darwin":
            self.skipTest("on a Mac the real diskutil path is used")
        sentinel = self.t / "ran"
        fake_bin(self.bin, "sudo", "touch %s\nexit 1\n" % sentinel)
        e = env({"PATH": "%s:%s" % (self.bin, env()["PATH"])})
        e.pop("RYZENTOSH_ESP_MOUNT", None)
        p = subprocess.run([PY, str(self.root / "tools/efi-lock"), "status"], cwd=str(self.root), env=e,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stderr, "")
        self.assertIn("ESP marker: unavailable", p.stdout)
        self.assertFalse(sentinel.exists())

    def test_local_history_seeded_from_frozen_copy(self):
        code = "import sys; sys.path.insert(0, 'tools'); import efi_common; print(efi_common.local_state('efi-history.jsonl'))"
        p = run([PY, "-c", code], self.root)
        self.assertEqual(p.returncode, 0, p.stderr)
        local = self.root / ".agents/state/local/efi-history.jsonl"
        self.assertEqual(local.read_text(), '{"ts": "frozen"}\n')
        local.write_text(local.read_text() + '{"ts": "live"}\n')
        run([PY, "-c", code], self.root)
        self.assertIn("live", local.read_text())  # never re-seeded once it exists
        self.assertEqual((self.root / ".agents/state/efi-history.jsonl").read_text(), '{"ts": "frozen"}\n')

    def test_clone_local_state_is_gitignored(self):
        ignore = (REPO / ".gitignore").read_text().splitlines()
        self.assertIn(".agents/state/local/", ignore)  # the clone-local history
        self.assertIn(".agents/state/locks/*.lock", ignore)


if __name__ == "__main__":
    unittest.main()
