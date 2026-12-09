"""guard_paths.py from the checkout under test (relative to this file), independent of any live EFI lock.

Since ADR-0008 the internal ESP (except RYZENTOSH-BRIDGE), the USB and /Library writes are blocked for every session,
so no case depends on a lock file.
"""
import json
import unittest

from ryz_testutil import PY, REPO, run

HOOK = REPO / ".claude/hooks/guard_paths.py"


def bash(cmd):
    return {"tool_name": "Bash", "cwd": str(REPO), "tool_input": {"command": cmd}}


def write(path):
    return {"tool_name": "Write", "cwd": str(REPO), "tool_input": {"file_path": path}}


CASES = [
    (bash('cp "/Volumes/NO NAME/EFI/OC/config.plist" temp/'), 0, "read copy from ESP"),
    (bash('cp x.efi "/Volumes/NO NAME/EFI/BOOT/BOOTX64.EFI"'), 2, "write Limine"),
    (bash("rm -rf /Volumes/NO\\ NAME/EFI/OC"), 2, "rm OC"),
    (bash('mkdir -p "/Volumes/NO NAME/RYZENTOSH-BRIDGE/inbox"'), 0, "bridge mkdir"),
    (write("/Volumes/NO NAME/RYZENTOSH-BRIDGE/inbox/0009-task.md"), 0, "bridge write"),
    (write("/Volumes/NO NAME/limine.conf"), 2, "write limine.conf"),
    (write("/Volumes/NO NAME/EFI/OC/config.plist"), 2, "write internal EFI/OC"),
    (write("/Volumes/BIOS/EFI/OC/config.plist"), 2, "write USB"),
    (write("/Library/Extensions/X.kext/Contents/Info.plist"), 2, "write /Library/Extensions"),
    (bash("diskutil " + "eraseVolume FAT32 X disk9s1"), 2, "destructive diskutil"),
    (bash("ls /Volumes/BIOS > temp/x.txt; cat /System/Library/x"), 0, "reads only"),
    (bash("echo hi > /System/Library/foo"), 2, "redirect into /System"),
    (bash("git status && echo ok | tee -a temp/log"), 0, "harmless tee"),
    (bash('rsync -a "/Volumes/NO NAME/EFI/OC/" backups-local/x/'), 0, "rsync from ESP"),
    (bash('rsync -a staging/OC/ "/Volumes/NO NAME/EFI/OC/"'), 2, "rsync to ESP"),
    (bash("ssh bench 'rsync -a staging/OC/ \"/Volumes/NO NAME/EFI/OC/\"'"), 2, "remote rsync to ESP"),
    (bash("ssh bench 'cp a \"/Volumes/BIOS/EFI/OC/b\"'"), 2, "remote write USB"),
    (bash("/usr/libexec/PlistBuddy -c 'Print :PlatformInfo' \"/Volumes/NO NAME/EFI/OC/config.plist\""), 0,
     "PlistBuddy print"),
    (bash("/usr/libexec/PlistBuddy -c 'Set :Misc:Boot:Timeout 5' \"/Volumes/NO NAME/EFI/OC/config.plist\""), 2,
     "PlistBuddy set"),
    (bash('plutil -p "/Volumes/BIOS/EFI/OC/config.plist"'), 0, "plutil read"),
    (bash('sed -n 1,5p "/Volumes/NO NAME/limine.conf"'), 0, "sed read limine"),
    (bash("sed -i '' s/a/b/ \"/Volumes/NO NAME/limine.conf\""), 2, "sed -i limine"),
    # RYZENTOSH_OWNER_APPROVED=1 covers only the destructive-command check, never a path block.
    (bash('RYZENTOSH_OWNER_APPROVED=1 cp x "/Volumes/BIOS/EFI/OC/config.plist"'), 2, "approved prefix, USB write"),
    (bash('RYZENTOSH_OWNER_APPROVED=1 rm "/Volumes/NO NAME/limine.conf"'), 2, "approved prefix, limine"),
    (bash('RYZENTOSH_OWNER_APPROVED=1 cp a.kext "/Library/Extensions/a.kext"'), 2, "approved prefix, /Library"),
    (bash("RYZENTOSH_OWNER_APPROVED=1 diskutil " + "eraseVolume FAT32 X disk9s1"), 0, "approved destructive"),
]


class GuardPaths(unittest.TestCase):
    def test_cases(self):
        for inp, expected, label in CASES:
            with self.subTest(label):
                p = run([PY, str(HOOK)], REPO, inp=json.dumps(inp))
                self.assertEqual(p.returncode, expected, "%s: %s" % (label, p.stderr.strip()))

    def test_messages_point_to_policy(self):
        p = run([PY, str(HOOK)], REPO, inp=json.dumps(write("/Volumes/BIOS/EFI/OC/config.plist")))
        self.assertIn("efi-and-boot.md", p.stderr)
        self.assertNotIn("Root Orchestrator", p.stderr)
        self.assertNotIn("RYZENTOSH_OWNER_APPROVED", p.stderr)  # the prefix is never suggested for path blocks

    def test_destructive_message_scopes_prefix(self):
        p = run([PY, str(HOOK)], REPO, inp=json.dumps(bash("diskutil " + "eraseVolume FAT32 X disk9s1")))
        self.assertEqual(p.returncode, 2)
        self.assertIn("never unlocks", p.stderr)


if __name__ == "__main__":
    unittest.main()
