"""tools/efi-lock and tools/efi-stage gates, in scratch control-plane copies (ADR-0008, ADR-0011, ADR-0012). No real
ESP, USB or lock is used: fake ESP and USB directories (RYZENTOSH_ESP_MOUNT, RYZENTOSH_USB_MOUNT) plus fake
`sudo`/`diskutil`/`ocvalidate` on PATH. The UUID and mount-point checks still run against the fake `diskutil info`
output, which answers by its argument (the USB path gets the USB's volume UUID, anything else the ESP's)."""
import hashlib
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
USB_UUID = "09529A66-EA62-3722-B753-6172ED2D3E2F"
ZERO_UUID = "00000000-0000-0000-0000-000000000000"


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
        self.usb = self.t / "usb"        # the known-good USB volume (created by the promote tests only)
        self.usb_mount = self.usb        # what RYZENTOSH_USB_MOUNT points to
        self.write_diskutil()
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

    def write_diskutil(self, esp_uuid=ESP_UUID, usb_uuid=USB_UUID, usb_mount=None, esp_label="Partition UUID"):
        # Like the real tool: reports the volume's own mount point, whatever path inside it was asked about. The USB is
        # an MBR FAT32 volume: its UUID is the `Volume UUID`, next to an unrelated partition UUID.
        fake_bin(self.bin, "diskutil",
                 "echo \"$@\" >> '%s'\n" % (self.t / "diskutil.log") +
                 "case \"$2\" in\n"
                 "  '%s'|'%s'/*) echo '   Volume Name:               BIOS'\n"
                 "    echo '   Disk / Partition UUID:     %s'\n"
                 "    echo '   Volume UUID:               %s'\n"
                 "    echo '   Mount Point:               %s' ;;\n"
                 "  *) echo '   %s: %s'\n    echo '   Mount Point:               %s' ;;\n"
                 "esac\n" % (self.usb, self.usb, "C0FFEE00-0000-4000-8000-000000000001", usb_uuid,
                             usb_mount or self.usb, esp_label, esp_uuid, self.esp))

    def tool_env(self, bin=None):
        return {"PATH": "%s:%s" % (bin or self.bin, env()["PATH"]), "RYZENTOSH_ESP_MOUNT": str(self.esp),
                "RYZENTOSH_USB_MOUNT": str(self.usb_mount)}

    def tool(self, name, *args, cwd=None, base=None, clone=None, bin=None):
        clone = clone or self.root
        base = base or clone
        return run([PY, str(base / "tools" / name)] + list(args), cwd or clone, extra_env=self.tool_env(bin))

    def patched(self, patch_src, tool, *args, clone=None):
        """Run a tool in-process under runpy after `patch_src` (a test-only driver kept outside the clone)."""
        clone = clone or self.root
        driver = self.t / "driver.py"
        driver.write_text("import runpy, shutil, sys\n%s\nsys.argv = [%r] + %r\nrunpy.run_path(%r, run_name='__main__')\n"
                          % (patch_src, str(clone / "tools" / tool), list(args), str(clone / "tools" / tool)))
        return run([PY, str(driver)], clone, extra_env=self.tool_env())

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
                          'USB_MOUNT = Path(os.environ.get("RYZENTOSH_USB_MOUNT") or USB_MOUNT_DEFAULT)'])
        # the only other environment read: the per-role test override of those two mount points
        self.assertEqual([l.strip() for l in text.splitlines() if "environ" in l and "RYZENTOSH" not in l],
                         ["override = bool(os.environ.get(var))",
                          "return len({bool(os.environ.get(v[4])) for v in VOLUMES.values()}) > 1"])
        self.assertIn('"RYZENTOSH_ESP_MOUNT", "internal")', text)
        self.assertIn('"RYZENTOSH_USB_MOUNT", "usb")', text)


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


# --- tools/efi-stage --promote (ADR-0012): the known-good USB gets the daily profile ------------------------------------
IDENT = {"SystemProductName": "TestMac1,1", "SystemSerialNumber": "TESTSERIAL001", "MLB": "TESTMLB0000000001",
         "SystemUUID": "11111111-2222-3333-4444-555555555555", "ROM": "a1b2c3d4e5f6"}
CSR_GUID = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
OC_BUILD = b"\x00OpenCore REL-108-2025-06-02\x00"
KG_KEYS = ["utc", "action", "pr", "sha_tree", "opencore_version", "previous_sha_tree", "daily_config", "profile_delta"]
KG_HEADER = ["Ryzentosh known-good EFI", "Contains SMBIOS identity: do not publish.",
             "# Written by tools/efi-stage --promote (ADR-0012). Verify: cd EFI && shasum -a 256 -c KNOWN-GOOD.sha256"]
USB_EFI = ["._KNOWN-GOOD.txt", "BOOT", "KNOWN-GOOD.sha256", "KNOWN-GOOD.txt", "OC", "OC.prev"]


def kg_manifest(boot, oc):
    """The confirmed real-USB format: `<hex>  ./BOOT/<rel>` and `./OC/<rel>` lines sorted by path (no `._*`)."""
    lines = [("./BOOT/" + k, v) for k, v in boot.items() if not Path(k).name.startswith("._")] + \
        [("./OC/" + k, v) for k, v in oc.items()]
    return "".join("%s  %s\n" % (hashlib.sha256(v).hexdigest(), path) for path, v in sorted(lines))


def oc_digest(oc):
    """sha_tree: sha256 of the sorted `<hex>  OC/<rel>` lines of the OC tree (independent of KNOWN-GOOD.sha256)."""
    return hashlib.sha256("".join("%s  OC/%s\n" % (hashlib.sha256(oc[k]).hexdigest(), k)
                                  for k in sorted(oc)).encode()).hexdigest()


def kg_fields(text):
    lines = text.splitlines()
    return lines[:3], dict(l.split(": ", 1) for l in lines[3:]), [l.split(": ", 1)[0] for l in lines[3:]]


def oc_config(profile, timeout=5, instance=None, boot_args="keepsyms=1", ident=False):
    dev = profile == "dev"
    cfg = {"Kernel": {"Patch": []},
           "Misc": {"Boot": {"Timeout": timeout, "InstanceIdentifier": "RZTEST" if dev else ""},
                    "Security": {"ScanPolicy": 0x80103 if dev else 0x10F0103, "AllowSetDefault": not dev,
                                 "SecureBootModel": "Disabled"},
                    "Debug": {"AppleDebug": dev, "Target": 67 if dev else 3}},
           "NVRAM": {"Add": {CSR_GUID: {"csr-active-config": bytes.fromhex("030a0000"), "boot-args": boot_args}}},
           "DeviceProperties": {"Add": {"PciRoot(0x0)/Pci(0x8,0x1)/Pci(0x0,0x0)": {"model": "x"}}},
           "PlatformInfo": {"Generic": {}}}
    if instance is not None:
        cfg["Misc"]["Boot"]["InstanceIdentifier"] = instance
    if ident:
        gen = cfg["PlatformInfo"]["Generic"]
        gen.update({k: v for k, v in IDENT.items() if k != "ROM"})
        gen["ROM"] = bytes.fromhex(IDENT["ROM"])
    return cfg


def write_payload(oc, opencore=b"payload " + OC_BUILD, kext=b"lilu-binary"):
    (oc / "Kexts/Lilu.kext/Contents/MacOS").mkdir(parents=True, exist_ok=True)
    (oc / "Drivers").mkdir(exist_ok=True)
    (oc / "OpenCore.efi").write_bytes(opencore)
    (oc / "Kexts/Lilu.kext/Contents/MacOS/Lilu").write_bytes(kext)
    (oc / "Drivers/OpenRuntime.efi").write_bytes(b"runtime")


def snap(root):
    """{relative path: bytes} of every file under root (missing root -> {})."""
    root = Path(root)
    return {str(f.relative_to(root)): f.read_bytes() for f in sorted(root.rglob("*")) if f.is_file()} \
        if root.exists() else {}


class EfiPromote(EfiBase):
    def setUp(self):
        super().setUp()
        self.sudo_log = self.t / "sudo.log"
        fake_bin(self.bin, "sudo", 'echo "$@" >> %s\nexit 1\n' % self.sudo_log)
        fake_bin(self.bin, "ocvalidate", "exit 0\n")
        priv = self.root / ".private"
        priv.mkdir()
        (priv / "smbios.json").write_text(json.dumps(IDENT))
        # The PR's tested candidate (dev profile) and its Ryzentosh-EFI release config (daily profile, no overlay).
        self.cand = self.t / "cand/EFI/OC"
        self.cand.mkdir(parents=True)
        write_payload(self.cand)
        (self.cand / "config.plist").write_bytes(plistlib.dumps(oc_config("dev")))
        self.daily = self.root / "Ryzentosh-EFI/EFI/OC/config.plist"
        self.daily.parent.mkdir(parents=True)
        self.write_daily()
        # The USB: OpenCore 1.0.8 bootstrap, the current daily tree (Timeout 10), old KNOWN-GOOD files.
        uefi = self.usb / "EFI"
        (uefi / "BOOT").mkdir(parents=True)
        (uefi / "BOOT/BOOTx64.efi").write_bytes(b"bootstrap " + OC_BUILD)
        (uefi / "BOOT/.contentVisibility").write_text("Disabled")  # dotfiles are part of the manifest
        (uefi / "BOOT/.contentFlavour").write_text("Auto")
        (uefi / "BOOT/._BOOTx64.efi").write_bytes(b"appledouble")      # AppleDouble: never hashed or copied
        (uefi / "._KNOWN-GOOD.txt").write_bytes(b"appledouble")
        (uefi / "OC").mkdir()
        write_payload(uefi / "OC", opencore=b"old-usb " + OC_BUILD, kext=b"old-lilu")
        (uefi / "OC/config.plist").write_bytes(plistlib.dumps(oc_config("daily", timeout=10, ident=True)))
        (uefi / "KNOWN-GOOD.txt").write_text("old known-good\n")
        (uefi / "KNOWN-GOOD.sha256").write_text("old manifest\n")
        self.acquire()
        p = self.stage_cmd(str(self.cand), "--apply", "--pr", PR, "--no-kernel-patches")
        self.assertEqual(p.returncode, 0, p.stderr + p.stdout)
        self.usb_before = snap(self.usb)

    def write_daily(self, **kw):
        self.daily.write_bytes(plistlib.dumps(oc_config("daily", **kw)))

    def promote(self, *extra, apply=True, daily=True, **kw):
        args = ["--promote", "--pr", PR] + (["--daily-config", str(self.daily), "--no-kernel-patches"] if daily else [])
        return self.stage_cmd(*(args + (["--apply"] if apply else []) + list(extra)), **kw)

    def usb_cfg(self, name="OC"):
        return plistlib.loads((self.usb / "EFI" / name / "config.plist").read_bytes())

    def out(self, p):
        return p.stdout + p.stderr

    def assert_refused(self, p, *needles):
        self.assertNotEqual(p.returncode, 0, self.out(p))
        for n in needles:
            self.assertIn(n, self.out(p))
        self.assertEqual(snap(self.usb), self.usb_before)  # nothing on the USB changed
        self.assertFalse(list((self.root / "staging").glob("promote-*")))  # the identity-bearing work copy is gone

    def before(self, name):
        """The snapshot of USB EFI/<name> taken before the action, keyed like snap(EFI/<name>)."""
        pre = "EFI/%s/" % name
        return {k[len(pre):]: v for k, v in self.usb_before.items() if k.startswith(pre)}

    def history_entries(self):
        return [json.loads(l) for l in self.history().splitlines()]

    # 1 -----------------------------------------------------------------------------------------------------------------
    def test_01_happy_path_dry_run_then_apply(self):
        esp_before, lock_before = snap(self.esp), self.lock.read_text()
        dry = self.promote(apply=False)
        self.assertEqual(dry.returncode, 0, self.out(dry))
        for s in ("diff of the new USB tree vs USB EFI/OC:", " ~ OpenCore.efi", " ~ config.plist",
                  " ~ Kexts/Lilu.kext/Contents/MacOS/Lilu", "* Misc/Boot/Timeout: 5 | 10 | 5",
                  "Misc/Boot/InstanceIdentifier: \"RZTEST\" | \"\" | \"\"", "identity equal to the USB's: yes",
                  "OpenCore.efi (new tree): 1.0.8; USB bootstrap EFI/BOOT/BOOTx64.efi: 1.0.8", "USB free space:",
                  "WARNING: OpenCore.efi changes; bootstrap compatibility is proven only by the F8 boot",
                  "ocvalidate: OK", "daily config: Ryzentosh-EFI/EFI/OC/config.plist", "DRY RUN: --apply would pass"):
            self.assertIn(s, dry.stdout)
        self.assertNotIn("NOTE: this changes SIP", dry.stdout)
        self.assertEqual(snap(self.usb), self.usb_before)
        self.assertFalse(list((self.root / "temp/efi-dryrun").glob("promote-*")))
        self.assertFalse(self.sudo_log.exists())  # an already mounted USB (FSKit) is used as it is, never remounted

        p = self.promote()
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertIn("The EFI lock stays held", p.stdout)
        uefi = self.usb / "EFI"
        self.assertEqual(sorted(x.name for x in uefi.iterdir()), USB_EFI)  # no OC.new, no .tmp
        old_oc = self.before("OC")
        self.assertEqual(snap(uefi / "OC.prev"), old_oc)
        internal, new = snap(self.esp / "EFI/OC"), snap(uefi / "OC")
        self.assertEqual(sorted(internal), sorted(new))
        for k in internal:  # the payload is the tested bytes; only config.plist carries the daily profile
            if k != "config.plist":
                self.assertEqual(new[k], internal[k], k)
        self.assertEqual(self.usb_cfg(), oc_config("daily", ident=True))
        self.assertEqual(snap(uefi / "BOOT"), self.before("BOOT"))
        # KNOWN-GOOD.sha256: the real USB's format (./BOOT and ./OC lines), checkable with shasum -c from EFI/
        manifest = (uefi / "KNOWN-GOOD.sha256").read_text()
        self.assertEqual(manifest, kg_manifest(self.before("BOOT"), new))
        self.assertTrue(manifest.startswith(hashlib.sha256(b"Auto").hexdigest() + "  ./BOOT/.contentFlavour\n"))
        self.assertNotIn("._", manifest)
        self.assertEqual((uefi / "._KNOWN-GOOD.txt").read_bytes(), b"appledouble")  # left alone
        checker = shutil.which("sha256sum") or shutil.which("shasum")
        if checker:
            cmd = [checker, "-c", "KNOWN-GOOD.sha256"] if checker.endswith("sha256sum") else \
                [checker, "-a", "256", "-c", "KNOWN-GOOD.sha256"]
            c = subprocess.run(cmd, cwd=str(uefi), capture_output=True, text=True)
            self.assertEqual(c.returncode, 0, c.stdout + c.stderr)
        sha_tree = oc_digest(new)  # OC-only, independent of the manifest file
        head, kv, keys = kg_fields((uefi / "KNOWN-GOOD.txt").read_text())
        self.assertEqual(head, KG_HEADER)
        self.assertEqual(keys, KG_KEYS)
        self.assertRegex(kv["utc"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual((kv["action"], kv["pr"], kv["sha_tree"], kv["opencore_version"], kv["previous_sha_tree"],
                          kv["daily_config"], kv["profile_delta"]),
                         ("promote", PR, sha_tree, "1.0.8", oc_digest(old_oc),
                          "Ryzentosh-EFI/EFI/OC/config.plist", '{"Misc/Boot/Timeout": [10, 5]}'))
        # history: the stage entry carries the tree hash; the promote entry has exactly the ADR-0012 shape
        hist = self.history_entries()
        stage = [e for e in hist if e.get("action") == "stage"][-1]
        self.assertEqual((stage["pr"], stage["sha_tree"]),
                         (PR, hashlib.sha256("".join("%s  OC/%s\n" % (hashlib.sha256(internal[k]).hexdigest(), k)
                                                     for k in sorted(internal)).encode()).hexdigest()))
        self.assertRegex(stage["utc"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        rec = hist[-1]
        self.assertEqual(sorted(rec), sorted(["utc", "action", "pr", "sha_tree_internal", "sha_tree_usb_new",
                                              "sha_tree_usb_prev", "daily_config", "profile_delta", "backup",
                                              "known_good", "state"]))
        self.assertEqual(rec["state"], "done")
        self.assertEqual((rec["action"], rec["pr"], rec["sha_tree_internal"], rec["sha_tree_usb_new"],
                          rec["sha_tree_usb_prev"], rec["daily_config"], rec["profile_delta"], rec["known_good"]),
                         ("promote", PR, stage["sha_tree"], sha_tree, kv["previous_sha_tree"],
                          "Ryzentosh-EFI/EFI/OC/config.plist", {"Misc/Boot/Timeout": [10, 5]}, "written"))
        self.assertRegex(rec["backup"], r"^backups-local/usb-known-good/\d{8}T\d{6}Z$")
        backup = snap(self.root / rec["backup"])
        self.assertEqual(backup, {k[4:]: v for k, v in self.usb_before.items()
                                  if not k.startswith(("EFI/BOOT/", "EFI/._"))})  # never BOOT, never ._*
        # promote never touches the internal ESP, the marker or the lock; the work copy is gone
        self.assertEqual(snap(self.esp), esp_before)
        self.assertEqual(self.lock.read_text(), lock_before)
        self.assertFalse(list((self.root / "staging").glob("promote-*")))

    # 2-5 ---------------------------------------------------------------------------------------------------------------
    def test_02_usb_not_attached_or_helper_fails(self):
        self.usb_mount = self.t / "no-usb"
        for apply in (True, False):
            p = self.promote(apply=apply)
            self.assert_refused(p, "not attached or could not be mounted")
        self.assertIn("/usr/local/libexec/ryzentosh-priv mount usb", self.sudo_log.read_text())  # the existing verb
        self.assertFalse(self.usb_mount.exists())

    def test_03_wrong_usb_volume_uuid(self):
        self.write_diskutil(usb_uuid=ZERO_UUID)
        for args in ((), ("--rollback",)):
            p = self.promote(*args, daily=not args)
            self.assert_refused(p, "is not the known-good USB (volume UUID %s not found)" % USB_UUID)

    def test_03b_disk_partition_uuid_label_is_accepted(self):
        self.write_diskutil(esp_label="Disk / Partition UUID")  # the label of current macOS diskutil
        p = self.promote(apply=False)
        self.assertEqual(p.returncode, 0, self.out(p))

    def test_04_second_volume_mount_point_mismatch(self):
        self.write_diskutil(usb_mount="%s 1" % self.usb)  # a second "BIOS" volume mounted at /Volumes/BIOS 1
        p = self.promote()
        self.assert_refused(p, "is not the mount point of the known-good USB")

    def test_05_internal_partition_uuid_wrong(self):
        self.write_diskutil(esp_uuid=ZERO_UUID)
        p = self.promote()
        self.assert_refused(p, "is not the internal ESP")

    # 6-9 ---------------------------------------------------------------------------------------------------------------
    def test_06_worktree_copy_and_cwd(self):
        p = self.promote(cwd=self.t / "wt", base=self.t / "wt")
        self.assert_refused(p, "worktree copy")
        p = self.promote(cwd=self.t)
        self.assert_refused(p, "run from the control-plane main checkout")

    def test_07_lock_gate_apply_refuses_dry_run_still_runs(self):
        self.lock.unlink()
        p = self.promote()
        self.assert_refused(p, "EFI lock not held")
        dry = self.promote(apply=False)
        self.assertEqual(dry.returncode, 1)
        for s in ("diff of the new USB tree", "profile keys", "--apply would refuse", "EFI lock not held"):
            self.assertIn(s, dry.stdout)
        self.assertEqual(snap(self.usb), self.usb_before)
        self.write_local_lock(self.lock, OTHER)
        self.assert_refused(self.promote(), "held for %s" % OTHER)

    def test_08_marker_gate(self):
        cases = ((lambda: self.marker.unlink(), "no ESP lock marker"),
                 (lambda: self.write_marker(OTHER), "marker names %s" % OTHER),
                 (lambda: self.marker.write_text("{not json"), "corrupt"),
                 (lambda: self.write_marker(PR, state="rolled-back"), "says rolled-back: restage first"))
        for make, needle in cases:
            with self.subTest(needle):
                make()
                self.assert_refused(self.promote(), needle)
                self.write_marker(PR)

    def test_09_internal_tree_must_be_the_last_staged_one(self):
        (self.esp / "EFI/OC/Drivers/OpenRuntime.efi").write_bytes(b"changed after staging")
        self.assert_refused(self.promote(), "is not the tree last staged for", "restage first")
        (self.esp / "EFI/OC/Drivers/OpenRuntime.efi").write_bytes(b"runtime")
        log = self.root / ".agents/state/local/efi-history.jsonl"
        lines = [json.loads(l) for l in log.read_text().splitlines()]
        for e in lines:
            e.pop("sha_tree", None)  # a stage entry from before ADR-0012
        log.write_text("".join(json.dumps(e) + "\n" for e in lines))
        self.assert_refused(self.promote(), "has no sha_tree", "restage first")
        log.write_text('{"ts": "frozen"}\n')
        self.assert_refused(self.promote(), "no stage entry for", "restage first")

    def test_09b_finder_litter_on_the_internal_tree_is_ignored(self):
        # Finder litter on the ESP does not change the staged digest, and it never reaches the USB
        (self.esp / "EFI/OC/.DS_Store").write_bytes(b"finder")
        (self.esp / "EFI/OC/Kexts/._Lilu.kext").write_bytes(b"appledouble")
        p = self.promote()
        self.assertEqual(p.returncode, 0, self.out(p))
        names = [Path(k).name for k in snap(self.usb / "EFI/OC")]
        self.assertFalse([n for n in names if n == ".DS_Store" or n.startswith("._")])

    # 10-14 -------------------------------------------------------------------------------------------------------------
    def test_10_payload_byte_differs(self):
        patch = ("orig = shutil.copytree\n"
                 "def ct(src, dst, *a, **k):\n    r = orig(src, dst, *a, **k)\n"
                 "    if 'promote-' in str(dst) and str(dst).endswith('/OC'):\n"
                 "        open(str(dst) + '/Kexts/Lilu.kext/Contents/MacOS/Lilu', 'wb').write(b'flipped')\n"
                 "    return r\n"
                 "shutil.copytree = ct\n")
        p = self.patched(patch, "efi-stage", "--promote", "--pr", PR, "--daily-config", str(self.daily),
                         "--no-kernel-patches", "--apply")
        self.assert_refused(p, "payload differs from the tested internal EFI/OC: Kexts/Lilu.kext/Contents/MacOS/Lilu")

    def test_11_daily_config_differs_outside_profile_keys(self):
        self.write_daily(boot_args="debug=0x100 secret-looking-value-x9")
        p = self.promote()
        self.assert_refused(p, "outside PROFILE_KEYS at: NVRAM/Add/%s/boot-args" % CSR_GUID)
        self.assertNotIn("secret-looking-value-x9", self.out(p))  # names only, never values
        cfg = oc_config("daily")
        cfg["Kernel"]["Patch"] = [{"Comment": "extra", "Find": b"\x01", "Replace": b"\x02"}]
        cfg["DeviceProperties"]["Add"]["PciRoot(0x0)/Pci(0x8,0x1)/Pci(0x0,0x0)"]["model"] = "y"
        self.daily.write_bytes(plistlib.dumps(cfg))
        p = self.promote()
        self.assert_refused(p, "Kernel/Patch", "DeviceProperties/Add/PciRoot(0x0)/Pci(0x8,0x1)/Pci(0x0,0x0)/model")

    def test_12_instance_identifier_must_equal_the_usbs(self):
        self.write_daily(instance="RZTEST")
        self.assert_refused(self.promote(), 'InstanceIdentifier "RZTEST" differs from the USB\'s current ""')
        # without --daily-config the internal (dev, RZTEST) config is used: refused the same way
        p = self.promote(daily=False)
        self.assert_refused(p, 'InstanceIdentifier "RZTEST"', "daily config: internal")

    def test_13_identity_differs_names_only_never_values(self):
        cfg = oc_config("daily", timeout=10, ident=True)
        usb_vals = {"SystemSerialNumber": "USBSERIAL0099", "MLB": "USBMLB000000000099"}
        cfg["PlatformInfo"]["Generic"].update(usb_vals)
        (self.usb / "EFI/OC/config.plist").write_bytes(plistlib.dumps(cfg))
        self.usb_before = snap(self.usb)
        for apply in (False, True):
            p = self.promote(apply=apply)
            self.assert_refused(p, "identity equal to the USB's: no (differs: SystemSerialNumber, MLB)",
                                "SMBIOS identity differs from the USB's at SystemSerialNumber, MLB (values not shown)")
            for v in list(IDENT.values()) + list(usb_vals.values()):
                self.assertNotIn(v, self.out(p))

    def test_13b_no_identity_value_in_output_known_good_or_history(self):
        p = self.promote()
        self.assertEqual(p.returncode, 0, self.out(p))
        texts = {"stdout": p.stdout, "stderr": p.stderr, "KNOWN-GOOD.txt": (self.usb / "EFI/KNOWN-GOOD.txt").read_text(),
                 "history": self.history()}
        for name, text in texts.items():
            for v in IDENT.values():
                self.assertNotIn(v, text, name)
            self.assertNotIn(str(Path.home()), text, name)
        self.assertIn(IDENT["SystemSerialNumber"], self.usb_cfg()["PlatformInfo"]["Generic"]["SystemSerialNumber"])

    def test_14_usb_oc_missing(self):
        shutil.rmtree(str(self.usb / "EFI/OC"))
        self.usb_before = snap(self.usb)
        self.assert_refused(self.promote(), "the USB has no EFI/OC")

    # 15-18 -------------------------------------------------------------------------------------------------------------
    def test_15_leftover_oc_new_is_removed_and_reported(self):
        (self.usb / "EFI/OC.new").mkdir()
        (self.usb / "EFI/OC.new/half-copied").write_text("x")
        dry = self.promote(apply=False)
        self.assertIn("leftover EFI/OC.new on the USB: will be removed", dry.stdout)
        self.assertTrue((self.usb / "EFI/OC.new/half-copied").exists())  # a dry run removes nothing
        p = self.promote()
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertIn("removed a leftover EFI/OC.new", p.stdout)
        self.assertFalse((self.usb / "EFI/OC.new").exists())
        self.assertNotIn("half-copied", (self.usb / "EFI/KNOWN-GOOD.sha256").read_text())

    def test_16_copy_failure_leaves_oc_intact_and_no_oc_new(self):
        patch = ("orig = shutil.copytree\n"
                 "def ct(src, dst, *a, **k):\n    r = orig(src, dst, *a, **k)\n"
                 "    if str(dst).endswith('OC.new'):\n        raise OSError('simulated copy failure')\n"
                 "    return r\n"
                 "shutil.copytree = ct\n")
        p = self.patched(patch, "efi-stage", "--promote", "--pr", PR, "--daily-config", str(self.daily),
                         "--no-kernel-patches", "--apply")
        self.assert_refused(p, "simulated copy failure", "EFI/OC untouched, EFI/OC.new removed")

    def test_16b_failed_final_rename_restores_oc(self):
        patch = ("import os\norig = os.rename\n"
                 "def rn(a, b):\n    if a.endswith('OC.new'):\n        raise OSError('simulated rename failure')\n"
                 "    return orig(a, b)\n"
                 "os.rename = rn\n")
        p = self.patched(patch, "efi-stage", "--promote", "--pr", PR, "--daily-config", str(self.daily),
                         "--no-kernel-patches", "--apply")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("EFI/OC was renamed back from EFI/OC.prev", p.stderr)
        self.assertEqual(snap(self.usb / "EFI/OC"), self.before("OC"))
        self.assertFalse((self.usb / "EFI/OC.new").exists())

    def test_17_insufficient_free_space(self):
        patch = ("import collections\nU = collections.namedtuple('U', 'total used free')\n"
                 "shutil.disk_usage = lambda p: U(100, 90, 10)\n")
        p = self.patched(patch, "efi-stage", "--promote", "--pr", PR, "--daily-config", str(self.daily),
                         "--no-kernel-patches", "--apply")
        self.assert_refused(p, "not enough free space on the USB")

    def test_18_version_rule_and_opencore_change_warning(self):
        # binaries without a real REL stamp (only the template): the template is never parsed as a version
        (self.usb / "EFI/BOOT/BOOTx64.efi").write_bytes(b"bootstrap without a stamp")
        tmpl = b"x\x00REL-XXX-YYYY-MM-DD\x00"
        (self.cand / "OpenCore.efi").write_bytes(tmpl)
        shutil.rmtree(str(self.root / "backups-local/efi"))  # a re-stage within the same second reuses the backup name
        st = self.stage_cmd(str(self.cand), "--apply", "--pr", PR, "--no-kernel-patches")
        self.assertEqual(st.returncode, 0, self.out(st))
        dry = self.promote(apply=False)
        self.assertIn("OpenCore.efi (new tree): unknown (no REL stamp); USB bootstrap EFI/BOOT/BOOTx64.efi: unknown "
                      "(no REL stamp)", dry.stdout)
        self.assertIn("WARNING: OpenCore.efi changes; bootstrap compatibility is proven only by the F8 boot", dry.stdout)
        # the same OpenCore.efi bytes as the USB's: no warning; the warning never refuses
        (self.usb / "EFI/OC/OpenCore.efi").write_bytes(tmpl)
        self.usb_before = snap(self.usb)
        p = self.promote()
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertNotIn("WARNING", p.stdout)
        self.assertEqual(kg_fields((self.usb / "EFI/KNOWN-GOOD.txt").read_text())[1]["opencore_version"], "unknown")
        self.assertEqual(snap(self.usb / "EFI/BOOT"), self.before("BOOT"))

    # 19-20 -------------------------------------------------------------------------------------------------------------
    def test_19_promote_rollback(self):
        self.assertEqual(self.promote().returncode, 0)
        uefi = self.usb / "EFI"
        promoted, old = snap(uefi / "OC"), snap(uefi / "OC.prev")
        esp_before = snap(self.esp)
        dry = self.stage_cmd("--promote", "--rollback", "--pr", PR)
        self.assertEqual(dry.returncode, 0, self.out(dry))
        self.assertIn("EFI/OC.prev is the tree the promote of %s replaced (checked via EFI/KNOWN-GOOD.txt)" % PR,
                      dry.stdout)
        self.assertEqual(snap(uefi / "OC"), promoted)
        p = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR_SHORT)
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertEqual(snap(uefi / "OC"), old)
        self.assertEqual(snap(uefi / "OC.bad"), promoted)
        self.assertFalse((uefi / "OC.prev").exists())
        self.assertEqual(snap(self.esp), esp_before)  # the internal ESP and its marker are untouched
        manifest = (uefi / "KNOWN-GOOD.sha256").read_text()
        self.assertEqual(manifest, kg_manifest(self.before("BOOT"), old))
        head, kv, keys = kg_fields((uefi / "KNOWN-GOOD.txt").read_text())
        self.assertEqual((head, keys), (KG_HEADER, KG_KEYS + ["note"]))
        self.assertEqual((kv["action"], kv["sha_tree"], kv["note"]),
                         ("promote-rollback", oc_digest(old),
                          "restored by rollback of promote for %s" % PR_SHORT))
        rec = self.history_entries()[-1]
        self.assertEqual(sorted(rec), ["action", "known_good", "pr", "sha_tree_usb_bad", "sha_tree_usb_restored", "state",
                                       "utc"])
        self.assertEqual(rec["state"], "done")
        self.assertEqual((rec["action"], rec["known_good"], rec["sha_tree_usb_restored"]),
                         ("promote-rollback", "written", kv["sha_tree"]))
        # a second rollback: refused by history even if an OC.prev reappears; refused without OC.prev anyway
        p = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR)
        self.assertIn("no EFI/OC.prev to roll back to", p.stderr)
        shutil.copytree(str(uefi / "OC"), str(uefi / "OC.prev"))
        self.usb_before = snap(self.usb)
        p = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR)
        self.assert_refused(p, "already a rollback")
        self.assertEqual(snap(uefi / "OC.bad"), promoted)

    def test_19b_promote_rollback_gates(self):
        self.assert_refused(self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR),
                            "no EFI/OC.prev to roll back to")
        shutil.copytree(str(self.usb / "EFI/OC"), str(self.usb / "EFI/OC.prev"))
        self.usb_before = snap(self.usb)
        # no promote record anywhere (old-format KNOWN-GOOD.txt, no history entry): refused, owner restores by hand
        self.assert_refused(self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR),
                            "is not the tree the promote of %s replaced" % PR, "Owner step",
                            "backups-local/usb-known-good/ in the clone that promoted")
        self.write_marker(OTHER)
        self.assert_refused(self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR), "marker names")
        p = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR, "--daily-config", str(self.daily))
        self.assert_refused(p, "takes no --daily-config")

    def test_20_siblings_never_in_a_hash_or_copy(self):
        for vol in (self.esp, self.usb):
            for sib in ("OC.bad", "OC.new", "OC.lock.d"):
                (vol / "EFI" / sib).mkdir(exist_ok=True)
                (vol / "EFI" / sib / "sibling-file").write_text("sibling")
        (self.usb / "EFI/OC.lock").write_text("not a USB file")
        self.usb_before = snap(self.usb)
        p = self.promote()
        self.assertEqual(p.returncode, 0, self.out(p))
        uefi = self.usb / "EFI"
        manifest = (uefi / "KNOWN-GOOD.sha256").read_text()
        self.assertNotIn("sibling", manifest)
        self.assertTrue(all(l.split("  ", 1)[1].startswith(("./OC/", "./BOOT/")) for l in manifest.splitlines()))
        self.assertNotIn("OC.", manifest)
        for tree in (uefi / "OC", uefi / "OC.prev"):
            self.assertFalse([f for f in tree.rglob("*") if "sibling" in f.name or f.name.startswith("OC.")])
        self.assertEqual(snap(uefi / "OC.bad"), {"sibling-file": b"sibling"})  # untouched by a promote
        self.assertEqual((uefi / "OC.lock").read_text(), "not a USB file")
        backup = self.root / self.history_entries()[-1]["backup"]
        self.assertEqual(sorted(x.name for x in backup.iterdir()), ["KNOWN-GOOD.sha256", "KNOWN-GOOD.txt", "OC"])

    def test_promote_flag_combinations(self):
        for args, needle in ((["--promote", "--pr", PR, str(self.cand)], "takes no a candidate directory"),
                             (["--promote", "--pr", PR, "--install", "dev"], "takes no --install"),
                             (["--promote", "--pr", PR, "--accept-issues", "x"], "takes no --accept-issues"),
                             (["--promote", "--pr", PR, "--no-kernel-patches"], "--daily-config only"),
                             (["--promote", "--pr", PR, "--daily-config", str(self.daily), "--no-kernel-patches",
                               "--kernel-patches", "/nonexistent"], "mutually exclusive"),
                             (["--promote", "--apply"], "--promote needs --pr"),
                             (["--daily-config", str(self.daily)], "--daily-config goes with --promote only")):
            with self.subTest(args):
                self.assert_refused(self.stage_cmd(*args), needle)

    def test_ocvalidate_missing_or_failing_refuses(self):
        (self.bin / "ocvalidate").unlink()
        if shutil.which("ocvalidate", path=env()["PATH"]):
            self.skipTest("a real ocvalidate is on PATH")
        self.assert_refused(self.promote(), "ocvalidate not found")
        fake_bin(self.bin, "ocvalidate", "echo 'SystemSerialNumber %s is borked'\nexit 1\n" % IDENT["SystemSerialNumber"])
        p = self.promote()
        self.assert_refused(p, "ocvalidate reported issues")
        self.assertIn("<identity> is borked", p.stdout)
        self.assertNotIn(IDENT["SystemSerialNumber"], self.out(p))

    def test_sip_change_is_refused_and_listed_in_the_dry_run(self):
        # A SIP/SecureBootModel change on the daily install is an owner step: no flag lifts it (ADR-0011, ADR-0012).
        msg = ("this changes SIP/SecureBootModel on the daily install: an owner step (approval matrix); the tool will "
               "not do it")
        cases = ((("NVRAM", "Add", CSR_GUID, "csr-active-config"), bytes(4),
                  "* NVRAM/Add/%s/csr-active-config: <030a0000> | <030a0000> | <00000000>" % CSR_GUID),
                 (("Misc", "Security", "SecureBootModel"), "Default",
                  '* Misc/Security/SecureBootModel: "Disabled" | "Disabled" | "Default"'))
        for path, value, row in cases:
            with self.subTest(path[-1]):
                cfg = oc_config("daily")
                node = cfg
                for k in path[:-1]:
                    node = node[k]
                node[path[-1]] = value
                self.daily.write_bytes(plistlib.dumps(cfg))
                dry = self.promote(apply=False)
                self.assertEqual(dry.returncode, 1, self.out(dry))
                self.assertIn(row, dry.stdout)  # the table is still printed
                self.assertIn(msg, dry.stdout)
                self.assert_refused(self.promote(), msg)

    def test_no_sip_delta_passes(self):
        # the expected dev -> daily delta (ScanPolicy, AllowSetDefault, Debug, InstanceIdentifier) is not gated
        p = self.promote()
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertNotIn("SIP/SecureBootModel", self.out(p))
        self.assertNotIn("sip", (self.usb / "EFI/KNOWN-GOOD.txt").read_text() + self.history())

    # A: one promote per PR until it is rolled back -------------------------------------------------------------------
    def test_re_promote_refused_until_rolled_back(self):
        self.assertEqual(self.promote().returncode, 0)
        self.usb_before = snap(self.usb)
        msg = ("PR %s already promoted and not rolled back: after the F8 daily boot is confirmed release the lock; "
               "otherwise tools/efi-stage --promote --rollback --apply --pr %s first" % (PR, PR))
        self.assert_refused(self.promote(), msg, "nothing to promote")
        dry = self.promote(apply=False)
        self.assertEqual(dry.returncode, 1)
        self.assertIn(msg, dry.stdout)
        # without the history entry (another clone) the USB itself still says there is nothing to promote
        log = self.root / ".agents/state/local/efi-history.jsonl"
        log.write_text("".join(l + "\n" for l in log.read_text().splitlines() if '"promote"' not in l))
        p = self.promote()
        self.assert_refused(p, "nothing to promote: the USB EFI/OC already is this tree")
        self.assertNotIn("already promoted", self.out(p))

    def test_promote_rollback_then_promote_again(self):
        self.assertEqual(self.promote().returncode, 0)
        p = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR)
        self.assertEqual(p.returncode, 0, self.out(p))
        p = self.promote()
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertEqual(self.history_entries()[-1]["action"], "promote")

    KG_FAIL = ("import os\norig = os.replace\n"
               "def rp(a, b):\n    if 'KNOWN-GOOD' in a:\n        raise OSError('simulated manifest failure')\n"
               "    return orig(a, b)\n"
               "os.replace = rp\n")

    def promote_args(self):
        return ("efi-stage", "--promote", "--pr", PR, "--daily-config", str(self.daily), "--no-kernel-patches", "--apply")

    def test_known_good_write_failure_names_rollback_then_repromote(self):
        # S3: non-zero exit, no .tmp left, no success/F8 text, only the rollback-then-repromote next step
        p = self.patched(self.KG_FAIL, *self.promote_args())
        self.assertNotEqual(p.returncode, 0, self.out(p))
        self.assertIn("Next: tools/efi-stage --promote --rollback --apply --pr %s, fix the cause, then promote again"
                      % PR, p.stderr)
        self.assertNotIn("F8 ->", self.out(p))
        self.assertNotIn("promoted to the USB", self.out(p))
        uefi = self.usb / "EFI"
        self.assertEqual(sorted(x.name for x in uefi.iterdir()), USB_EFI)
        self.assertEqual((uefi / "KNOWN-GOOD.txt").read_text(), "old known-good\n")
        rec = self.history_entries()[-1]
        self.assertEqual((rec["action"], rec["known_good"], rec["state"]), ("promote", "failed", "failed"))
        self.assertIn("already promoted and not rolled back", self.promote().stderr)
        # the stale KNOWN-GOOD.txt is not a promote of this PR: the rollback is verified through this clone's history
        p = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR)
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertIn("checked via this clone's history", p.stdout)

    def test_rollback_known_good_write_failure(self):
        self.assertEqual(self.promote().returncode, 0)
        p = self.patched(self.KG_FAIL, "efi-stage", "--promote", "--rollback", "--apply", "--pr", PR)
        self.assertNotEqual(p.returncode, 0, self.out(p))
        self.assertIn("the rollback itself succeeded", p.stderr)
        self.assertIn("then promote again", p.stderr)
        self.assertNotIn("F8 ->", self.out(p))
        self.assertNotIn("rolled back the USB", self.out(p))
        self.assertFalse(list((self.usb / "EFI").glob("*.tmp")))
        self.assertEqual(snap(self.usb / "EFI/OC"), self.before("OC"))  # the restored tree is in place
        rec = self.history_entries()[-1]
        self.assertEqual((rec["action"], rec["known_good"], rec["state"]), ("promote-rollback", "failed", "failed"))

    # B1: a failure or kill after the swap always leaves a record; rollback works; a rerun is refused --------------
    AFTER_SWAP = ("import os, pathlib\norig = os.rename\nstate = {'swapped': False}\n"
                  "def rn(a, b):\n    r = orig(a, b)\n    if a.endswith('%s'):\n        state['swapped'] = True\n"
                  "    return r\n"
                  "os.rename = rn\norb = pathlib.Path.read_bytes\n"
                  "def rb(self):\n    if state['swapped'] and '/usb/EFI/OC/' in str(self):\n        %s\n"
                  "    return orb(self)\n"
                  "pathlib.Path.read_bytes = rb\n")

    def check_promote_record_then_rollback(self, p, needle):
        self.assertNotEqual(p.returncode, 0)
        self.assertNotIn("Traceback", p.stderr)
        self.assertIn(needle, p.stderr)
        self.assertIn("USB state: EFI/OC = the unverified new tree", p.stderr)
        self.assertIn("Next: tools/efi-stage --promote --rollback --apply --pr %s" % PR, p.stderr)
        rec = self.history_entries()[-1]
        self.assertEqual((rec["action"], rec["state"], rec["known_good"]), ("promote", "failed", "not-written"))
        self.assertFalse(list((self.root / "staging").glob("promote-*")))
        old = snap(self.usb / "EFI/OC.prev")
        self.assertEqual(old, self.before("OC"))
        r = self.promote()  # a rerun would delete the only known-good EFI/OC.prev: gate A refuses it
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("already promoted and not rolled back", r.stderr)
        self.assertEqual(snap(self.usb / "EFI/OC.prev"), old)
        r = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR)
        self.assertEqual(r.returncode, 0, self.out(r))
        self.assertEqual(snap(self.usb / "EFI/OC"), old)

    def test_b1_io_error_at_step5(self):
        p = self.patched(self.AFTER_SWAP % ("OC.new", "raise OSError(5, 'Input/output error')"), *self.promote_args())
        self.check_promote_record_then_rollback(p, "Input/output error")

    def test_b1_hash_mismatch_at_step5(self):
        p = self.patched(self.AFTER_SWAP % ("OC.new", "return b'flipped'"), *self.promote_args())
        self.check_promote_record_then_rollback(p, "hash mismatch on EFI/OC")

    def test_b1_kill_after_the_swap_leaves_a_swapping_record(self):
        patch = ("import os\norig = os.rename\n"
                 "def rn(a, b):\n    r = orig(a, b)\n    if a.endswith('OC.new'):\n        os._exit(9)\n    return r\n"
                 "os.rename = rn\n")
        p = self.patched(patch, *self.promote_args())
        self.assertEqual(p.returncode, 9)
        rec = self.history_entries()[-1]
        self.assertEqual((rec["action"], rec["state"]), ("promote", "swapping"))
        self.assertIn("already promoted and not rolled back", self.promote().stderr)
        r = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR)
        self.assertEqual(r.returncode, 0, self.out(r))
        self.assertEqual(snap(self.usb / "EFI/OC"), self.before("OC"))

    def test_s1_rollback_from_the_other_clone_then_re_promote(self):
        self.assertEqual(self.promote().returncode, 0)
        r = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR, clone=self.root2)
        self.assertEqual(r.returncode, 0, self.out(r))
        p = self.promote()  # this clone's history still ends with the promote; the USB's KNOWN-GOOD.txt says rollback
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertNotIn("already promoted", self.out(p))

    def test_s2_daily_config_outside_the_checkout_never_shows_the_home_path(self):
        home = self.t / "home/someone"
        home.mkdir(parents=True)
        daily = home / "config.plist"
        daily.write_bytes(self.daily.read_bytes())
        e = self.tool_env()
        e["HOME"] = str(home)
        p = run([PY, str(self.root / "tools/efi-stage"), "--promote", "--pr", PR, "--daily-config", str(daily),
                 "--no-kernel-patches", "--apply"], self.root, extra_env=e)
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertIn("daily config: outside-checkout:config.plist", p.stdout)
        kg = (self.usb / "EFI/KNOWN-GOOD.txt").read_text()
        self.assertIn("daily_config: outside-checkout:config.plist", kg)
        self.assertEqual(self.history_entries()[-1]["daily_config"], "outside-checkout:config.plist")
        for text in (p.stdout, p.stderr, kg, self.history()):
            self.assertNotIn(str(home), text)

    # S5: every failure-table row leaves the USB in the stated state --------------------------------------------------
    def test_s5_backup_failure_and_backup_mismatch(self):
        for action in ("raise OSError('simulated backup failure')",
                       "open(str(dst) + '/OpenCore.efi', 'wb').write(b'bad'); return r"):
            with self.subTest(action):
                patch = ("orig = shutil.copytree\n"
                         "def ct(src, dst, *a, **k):\n    r = orig(src, dst, *a, **k)\n"
                         "    if 'usb-known-good' in str(dst):\n        %s\n    return r\n"
                         "shutil.copytree = ct\n" % action)
                p = self.patched(patch, *self.promote_args())
                self.assert_refused(p, "the backup to backups-local/usb-known-good/", "USB state: EFI/OC untouched")

    def test_s5_first_rename_failure(self):
        older = self.usb / "EFI/OC.prev"
        older.mkdir()
        (older / "OpenCore.efi").write_bytes(b"older")
        self.usb_before = snap(self.usb)
        patch = ("import os\norig = os.rename\n"
                 "def rn(a, b):\n    if b.endswith('OC.prev'):\n        raise OSError('simulated rename failure')\n"
                 "    return orig(a, b)\n"
                 "os.rename = rn\n")
        p = self.patched(patch, *self.promote_args())
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("USB state: EFI/OC untouched, EFI/OC.new removed, the older EFI/OC.prev was removed",
                      p.stderr)
        self.assertEqual(sorted(x.name for x in (self.usb / "EFI").iterdir()),
                         ["._KNOWN-GOOD.txt", "BOOT", "KNOWN-GOOD.sha256", "KNOWN-GOOD.txt", "OC"])
        self.assertEqual(snap(self.usb / "EFI/OC"), self.before("OC"))
        self.assertEqual(self.history_entries()[-1]["state"], "aborted")
        self.assertEqual(self.promote().returncode, 0)  # an aborted promote does not block the rerun

    def test_s5_double_rename_failure_is_an_owner_step(self):
        patch = ("import os\norig = os.rename\n"
                 "def rn(a, b):\n    if a.endswith('OC.new') or a.endswith('OC.prev'):\n"
                 "        raise OSError('simulated rename failure')\n    return orig(a, b)\n"
                 "os.rename = rn\n")
        p = self.patched(patch, *self.promote_args())
        self.assertNotEqual(p.returncode, 0)
        backup = self.history_entries()[-1]["backup"]
        self.assertIn("OWNER STEP: the USB has no EFI/OC now", p.stderr)
        self.assertIn("%s/OC" % backup, p.stderr)
        uefi = self.usb / "EFI"
        self.assertFalse((uefi / "OC").exists())
        self.assertEqual(snap(uefi / "OC.prev"), self.before("OC"))
        self.assertEqual(sorted(snap(uefi / "OC.new")), sorted(snap(self.esp / "EFI/OC")))  # the new tree
        self.assertEqual(self.history_entries()[-1]["state"], "failed")

    def test_s5_rollback_rename_failure_puts_oc_back(self):
        self.assertEqual(self.promote().returncode, 0)
        promoted = snap(self.usb / "EFI/OC")
        patch = ("import os\norig = os.rename\n"
                 "def rn(a, b):\n    if a.endswith('OC.prev'):\n        raise OSError('simulated rename failure')\n"
                 "    return orig(a, b)\n"
                 "os.rename = rn\n")
        p = self.patched(patch, "efi-stage", "--promote", "--rollback", "--apply", "--pr", PR)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("EFI/OC was put back. USB state: unchanged", p.stderr)
        self.assertEqual(snap(self.usb / "EFI/OC"), promoted)
        self.assertEqual(snap(self.usb / "EFI/OC.prev"), self.before("OC"))
        r = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR)  # the aborted attempt does not count
        self.assertEqual(r.returncode, 0, self.out(r))

    def test_s5_rollback_double_rename_failure_is_an_owner_step(self):
        self.assertEqual(self.promote().returncode, 0)
        promoted = snap(self.usb / "EFI/OC")
        patch = ("import os\norig = os.rename\n"
                 "def rn(a, b):\n    if a.endswith('OC.prev') or a.endswith('OC.bad'):\n"
                 "        raise OSError('simulated rename failure')\n    return orig(a, b)\n"
                 "os.rename = rn\n")
        p = self.patched(patch, "efi-stage", "--promote", "--rollback", "--apply", "--pr", PR)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("OWNER STEP: the USB has no EFI/OC now", p.stderr)
        self.assertFalse((self.usb / "EFI/OC").exists())
        self.assertEqual(snap(self.usb / "EFI/OC.prev"), self.before("OC"))
        self.assertEqual(snap(self.usb / "EFI/OC.bad"), promoted)

    def test_s5_rollback_verify_failure(self):
        self.assertEqual(self.promote().returncode, 0)
        promoted = snap(self.usb / "EFI/OC")
        p = self.patched(self.AFTER_SWAP % ("OC.prev", "return b'flipped'"),
                         "efi-stage", "--promote", "--rollback", "--apply", "--pr", PR)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("OWNER STEP: the restored USB EFI/OC could not be verified", p.stderr)
        self.assertIn("EFI/OC = the unverified restored tree, EFI/OC.bad = the failed tree, no EFI/OC.prev", p.stderr)
        self.assertEqual(snap(self.usb / "EFI/OC"), self.before("OC"))
        self.assertEqual(snap(self.usb / "EFI/OC.bad"), promoted)
        self.assertFalse((self.usb / "EFI/OC.prev").exists())

    # S7: signals ---------------------------------------------------------------------------------------------------
    def test_s7_sigterm_before_the_swap_removes_the_work_dir(self):
        import signal
        import time
        started = self.t / "ocvalidate-started"
        fake_bin(self.bin, "ocvalidate", "touch '%s'\nsleep 30\nexit 0\n" % started)
        proc = subprocess.Popen([PY, str(self.root / "tools/efi-stage")] + list(self.promote_args()[1:]),
                                cwd=str(self.root), env=env(self.tool_env()), stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)
        deadline = time.monotonic() + 30
        while not started.exists() and time.monotonic() < deadline:
            time.sleep(0.1)
        self.assertTrue(list((self.root / "staging").glob("promote-*")))  # the identity-bearing work copy exists
        proc.send_signal(signal.SIGTERM)
        _, err = proc.communicate(timeout=20)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("interrupted by signal %d before the USB swap" % signal.SIGTERM, err)
        self.assertFalse(list((self.root / "staging").glob("promote-*")))
        self.assertEqual(snap(self.usb), self.usb_before)

    def test_s7_signal_during_the_swap_is_deferred(self):
        import signal
        patch = ("import os, signal\norig = os.rename\n"
                 "def rn(a, b):\n    r = orig(a, b)\n    if a.endswith('OC.new'):\n"
                 "        os.kill(os.getpid(), signal.SIGTERM)\n    return r\n"
                 "os.rename = rn\n")
        p = self.patched(patch, *self.promote_args())
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("promotion completed; signal %d received after the swap" % signal.SIGTERM, p.stderr)
        rec = self.history_entries()[-1]
        self.assertEqual((rec["state"], rec["known_good"]), ("done", "written"))
        self.assertIn("action: promote", (self.usb / "EFI/KNOWN-GOOD.txt").read_text())

    # Round 3 --------------------------------------------------------------------------------------------------------
    KILL_AT = ("import os\norig = os.rename\n"
               "def rn(a, b):\n    if %s:\n        os._exit(137)\n    r = orig(a, b)\n%s    return r\n"
               "os.rename = rn\n")

    def test_n1_killed_rollback_does_not_count_as_a_rollback(self):
        self.assertEqual(self.promote().returncode, 0)
        promoted = snap(self.usb / "EFI/OC")
        # killed after its pre-swap record, before the first rename
        r = self.patched(self.KILL_AT % ("b.endswith('OC.bad')", ""), "efi-stage", "--promote", "--rollback",
                         "--apply", "--pr", PR)
        self.assertEqual(r.returncode, 137)
        self.assertEqual((self.history_entries()[-1]["action"], self.history_entries()[-1]["state"]),
                         ("promote-rollback", "swapping"))
        self.assertEqual(snap(self.usb / "EFI/OC"), promoted)
        p = self.promote()  # the promote is still live: refused
        self.assertIn("already promoted and not rolled back", p.stderr)
        r = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR)  # the rerun succeeds
        self.assertEqual(r.returncode, 0, self.out(r))
        self.assertEqual(snap(self.usb / "EFI/OC"), self.before("OC"))
        self.assertEqual(self.history_entries()[-1]["state"], "done")
        again = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR)
        self.assertNotEqual(again.returncode, 0)
        self.assertIn("already a rollback", self.out(again))

    def test_n2_signal_inside_a_rename_with_a_closed_stderr(self):
        import signal
        driver = self.t / "drv.py"
        tool = str(self.root / "tools/efi-stage")
        driver.write_text(
            "import runpy, os, signal, sys\norig = os.rename\n"
            "def rn(a, b):\n    r = orig(a, b)\n    if b.endswith('OC.prev'):\n        os.kill(os.getpid(), signal.SIGTERM)\n"
            "    return r\n"
            "os.rename = rn\nsys.argv = [%r] + %r\nrunpy.run_path(%r, run_name='__main__')\n"
            % (tool, list(self.promote_args()[1:]), tool))
        rfd, wfd = os.pipe()
        proc = subprocess.Popen([PY, str(driver)], cwd=str(self.root), env=env(self.tool_env()),
                                stdout=subprocess.PIPE, stderr=wfd)
        os.close(wfd)
        os.close(rfd)  # the reader is gone: writes to stderr fail with EPIPE
        proc.communicate(timeout=60)
        self.assertNotEqual(proc.returncode, 0)
        self.assertTrue((self.usb / "EFI/OC").is_dir())  # the swap finished: never a USB without EFI/OC
        self.assertEqual(snap(self.usb / "EFI/OC.prev"), self.before("OC"))
        self.assertEqual(self.history_entries()[-1]["state"], "done")

    def test_n2_failure_inside_the_first_rename_is_judged_from_the_disk(self):
        # the rename succeeds and then an error is raised (as a signal handler once could): EFI/OC is already gone
        patch = self.KILL_AT % ("False", "    if b.endswith('OC.prev'):\n        raise OSError('late failure')\n")
        p = self.patched(patch, *self.promote_args())
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("EFI/OC was renamed back from EFI/OC.prev", p.stderr)
        self.assertEqual(snap(self.usb / "EFI/OC"), self.before("OC"))
        self.assertFalse((self.usb / "EFI/OC.new").exists())
        self.assertEqual(self.history_entries()[-1]["state"], "aborted")

    def test_n3_rollback_recovers_a_usb_without_efi_oc(self):
        p = self.patched(self.KILL_AT % ("False", "    if b.endswith('OC.prev'):\n        os._exit(137)\n"),
                         *self.promote_args())
        self.assertEqual(p.returncode, 137)
        uefi = self.usb / "EFI"
        self.assertFalse((uefi / "OC").exists())
        new_tree = snap(uefi / "OC.new")
        dry = self.stage_cmd("--promote", "--rollback", "--pr", PR)
        self.assertEqual(dry.returncode, 0, self.out(dry))
        self.assertIn("the USB has no EFI/OC (an interrupted promote)", dry.stdout)
        r = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR)
        self.assertEqual(r.returncode, 0, self.out(r))
        self.assertEqual(snap(uefi / "OC"), self.before("OC"))
        self.assertEqual(snap(uefi / "OC.bad"), new_tree)
        self.assertFalse((uefi / "OC.new").exists() or (uefi / "OC.prev").exists())
        self.assertTrue(self.history_entries()[-1].get("recovered"))

    def test_n3_recovery_refuses_an_oc_prev_that_does_not_match(self):
        self.patched(self.KILL_AT % ("False", "    if b.endswith('OC.prev'):\n        os._exit(137)\n"),
                     *self.promote_args())
        (self.usb / "EFI/OC.prev/OpenCore.efi").write_bytes(b"something else")
        for d in (self.root / "staging").glob("promote-*"):  # os._exit skipped the cleanup of the killed run
            shutil.rmtree(str(d))
        self.usb_before = snap(self.usb)
        backup = self.history_entries()[-1]["backup"]
        r = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR)
        self.assert_refused(r, "is not the tree the promote of %s replaced" % PR, "Owner step", backup)

    def test_sighup_during_the_swap_is_deferred(self):
        import signal
        patch = ("import os, signal\norig = os.rename\n"
                 "def rn(a, b):\n    r = orig(a, b)\n    if b.endswith('OC.prev'):\n"
                 "        os.kill(os.getpid(), signal.SIGHUP)\n    return r\n"
                 "os.rename = rn\n")
        p = self.patched(patch, *self.promote_args())
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("promotion completed; signal %d received after the swap" % signal.SIGHUP, p.stderr)
        self.assertEqual(self.history_entries()[-1]["state"], "done")
        self.assertFalse(list((self.root / "staging").glob("promote-*")))

    def test_known_good_manifest_is_re_verified(self):
        patch = ("import os\norig = os.replace\n"
                 "def rp(a, b):\n    if a.endswith('KNOWN-GOOD.sha256.tmp'):\n"
                 "        t = open(a).read()\n        open(a, 'w').write('0' * 64 + t[64:])\n"
                 "    return orig(a, b)\n"
                 "os.replace = rp\n")
        p = self.patched(patch, *self.promote_args())
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("KNOWN-GOOD.sha256 does not verify: ./BOOT/.contentFlavour", p.stderr)
        self.assertEqual(self.history_entries()[-1]["known_good"], "failed")

    # Mount hygiene: unmount only what this run mounted ------------------------------------------------------------
    def unmounted_volumes(self, *roles):
        """Take the given volumes "off line" and give the fake helper mount/unmount verbs that bring them back/away."""
        cases = []
        for role in roles:
            vol = {"internal": self.esp, "usb": self.usb}[role]
            away = self.t / ("away-" + role)
            vol.rename(away)
            cases.append("  'mount %s') mv '%s' '%s' ;;\n  'unmount %s') mv '%s' '%s' ;;\n"
                         % (role, away, vol, role, vol, away))
        fake_bin(self.bin, "sudo", 'printf "%%s\\n" "$*" >> \'%s\'\ncase "$3 $4" in\n%s  *) exit 1 ;;\nesac\n'
                 % (self.sudo_log, "".join(cases)))

    def helper_calls(self):
        log = self.sudo_log.read_text().splitlines() if self.sudo_log.exists() else []
        return [" ".join(l.split()[2:]) for l in log]  # "-n <helper> mount usb" -> "mount usb"

    def test_mount_this_run_mounted_is_unmounted(self):
        self.unmounted_volumes("internal", "usb")
        p = self.promote(apply=False)
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertEqual(self.helper_calls(), ["mount internal", "mount usb", "unmount usb", "unmount internal"])
        self.assertFalse(self.esp.exists() or self.usb.exists())
        self.assertIn("efi-stage: unmounted what this run mounted: known-good USB (%s), internal ESP (%s)."
                      % (self.usb, self.esp), p.stderr)

    def test_mount_unmounted_after_apply_refusal_and_exception_with_the_exit_code_kept(self):
        self.unmounted_volumes("internal", "usb")
        p = self.promote()  # a full --apply
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertIn("F8 ->", p.stdout)
        self.assertEqual(self.helper_calls()[-2:], ["unmount usb", "unmount internal"])
        self.sudo_log.unlink()
        p = self.promote()  # refused (already promoted): same exit code as always
        self.assertEqual(p.returncode, 1)
        self.assertIn("already promoted and not rolled back", p.stderr)
        self.assertEqual(self.helper_calls(), ["mount internal", "mount usb", "unmount usb", "unmount internal"])
        self.sudo_log.unlink()
        p = self.patched("def boom(*a, **k):\n    raise RuntimeError('boom')\n"
                         "shutil.disk_usage = boom\n", *self.promote_args()[:-1])  # dry run, uncaught exception
        self.assertIn("RuntimeError: boom", p.stderr)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(self.helper_calls(), ["mount internal", "mount usb", "unmount usb", "unmount internal"])
        self.assertFalse(self.esp.exists() or self.usb.exists())

    def test_mount_already_mounted_is_never_unmounted(self):
        p = self.promote(apply=False)  # both already mounted (setUp)
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertEqual(self.helper_calls(), [])
        self.assertNotIn("unmount", p.stderr)
        # FSKit auto-mounted the USB, the internal ESP was not mounted: only the internal ESP is unmounted again
        self.unmounted_volumes("internal")
        p = self.stage_cmd("--promote", "--rollback", "--pr", PR)
        self.assertEqual(self.helper_calls(), ["mount internal", "unmount internal"])
        self.assertTrue(self.usb.is_dir())
        self.assertFalse(self.esp.exists())

    def test_mount_failed_unmount_is_reported_and_keeps_the_exit_code(self):
        self.unmounted_volumes("usb")
        fake_bin(self.bin, "sudo", 'printf "%%s\\n" "$*" >> \'%s\'\ncase "$3 $4" in\n  \'mount usb\') mv \'%s\' \'%s\' ;;\n'
                 '  *) exit 1 ;;\nesac\n' % (self.sudo_log, self.t / "away-usb", self.usb))
        p = self.promote(apply=False)
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertIn("could not unmount known-good USB (%s)" % self.usb, p.stderr)

    # C: the USB rollback restores only the tree the promote replaced -------------------------------------------------
    def test_rollback_from_a_clone_without_history_uses_known_good_txt(self):
        self.assertEqual(self.promote().returncode, 0)
        old = snap(self.usb / "EFI/OC.prev")
        p = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR, clone=self.root2)
        self.assertEqual(p.returncode, 0, self.out(p))
        self.assertIn("checked via EFI/KNOWN-GOOD.txt", p.stdout)
        self.assertEqual(snap(self.usb / "EFI/OC"), old)

    def test_rollback_refuses_an_oc_prev_that_is_not_the_replaced_tree(self):
        self.assertEqual(self.promote().returncode, 0)
        (self.usb / "EFI/OC.prev/Drivers/OpenRuntime.efi").write_bytes(b"swapped since the promote")
        self.usb_before = snap(self.usb)
        backup = self.history_entries()[-1]["backup"]
        for clone in (self.root, self.root2):
            p = self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR, clone=clone)
            self.assert_refused(p, "is not the tree the promote of %s replaced" % PR, "Owner step")
        self.assertIn(backup, self.out(self.stage_cmd("--promote", "--rollback", "--apply", "--pr", PR)))

    # B: a test override can never reach a real volume ----------------------------------------------------------------
    def test_overrides_under_volumes_are_refused_before_any_helper_call(self):
        link = self.t / "link-to-bios"
        os.symlink("/Volumes/BIOS", str(link))
        log = self.t / "diskutil.log"
        if log.exists():
            log.unlink()
        for var, path in (("usb_mount", "/Volumes/BIOS"), ("usb_mount", "/volumes/BIOS"), ("usb_mount", str(link)),
                          ("usb_mount", "/System/Volumes/Data/Volumes/BIOS"), ("usb_mount", "/"),
                          ("esp", "/Volumes/NO NAME"), ("esp", "/volumes/NO NAME/EFI"), ("esp", "/")):
            with self.subTest((var, path)):
                if log.exists():
                    log.unlink()
                saved = getattr(self, var)
                setattr(self, var, Path(path))
                try:
                    runs = [self.promote(apply=False), self.promote()]
                    if var == "esp":  # efi-lock reaches the same check through esp_problem (it never uses the USB)
                        runs.append(self.lock_cmd("release", "--pr", PR))
                    for p in runs:
                        self.assertNotEqual(p.returncode, 0)
                        self.assertIn("is under /Volumes or a mount point", p.stderr)
                finally:
                    setattr(self, var, saved)
                self.assertFalse(self.sudo_log.exists())
                calls = log.read_text().splitlines() if log.exists() else []
                self.assertNotIn("info %s" % path, calls)  # no diskutil call for the refused path either
                if var == "esp":
                    self.assertEqual(calls, [])  # the internal check runs first: nothing was asked at all

    def test_s4_promote_needs_both_overrides_or_neither(self):
        for unset in ("RYZENTOSH_ESP_MOUNT", "RYZENTOSH_USB_MOUNT"):
            e = self.tool_env()
            e[unset] = ""
            for extra in ([], ["--apply"]):
                with self.subTest((unset, extra)):
                    p = run([PY, str(self.root / "tools/efi-stage"), "--promote", "--pr", PR, "--daily-config",
                             str(self.daily), "--no-kernel-patches"] + extra, self.root, extra_env=e)
                    self.assert_refused(p, "set both test-only mount overrides")


if __name__ == "__main__":
    unittest.main()
