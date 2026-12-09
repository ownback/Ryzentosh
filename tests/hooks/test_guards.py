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
    (bash('cp "/Volumes/NO NAME/EFI/OC/config.plist" temp/'), 2, "copy from ESP (sources are checked too)"),
    (bash('cat "/Volumes/NO NAME/EFI/OC/config.plist" > temp/config.plist'), 0, "read ESP with cat"),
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
    (bash('rsync -a "/Volumes/NO NAME/EFI/OC/" backups-local/x/'), 2, "rsync from ESP (sources are checked too)"),
    (bash('cp -R "/Volumes/NO NAME/RYZENTOSH-BRIDGE/files/rb0010" temp/'), 0, "copy from bridge"),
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
    # Parser edge cases that used to raise (and fail open) or were missed.
    (bash('tar -xf a.tar -C; cp x "/Volumes/BIOS/EFI/OC/x"'), 2, "trailing tar -C, then USB write"),
    (bash("diskutil " + "eraseVolume FAT32 X disk9s1; tar -xf a.tar -C"), 2, "destructive, then trailing tar -C"),
    (bash("tar -xf a.tar -C"), 0, "trailing tar -C alone"),
    (bash("unzip a.zip -d"), 0, "trailing unzip -d alone"),
    (bash("cp -t"), 0, "cp -t with nothing after"),
    (bash('tar -xf a.tar -C "/Volumes/NO NAME/EFI/OC"'), 2, "tar -C into ESP"),
    (bash('cp -t "/Volumes/BIOS/EFI/OC" a b'), 2, "cp -t USB"),
    (bash("cp --target-directory=/Volumes/BIOS/EFI/OC a"), 2, "cp --target-directory USB"),
    (bash('rsync -a -- src "/Volumes/BIOS/EFI/OC/"'), 2, "rsync -- to USB"),
    (bash('rsync -t "/Volumes/BIOS/EFI/OC/config.plist" backups-local/'), 2, "rsync -t from USB (sources checked)"),
    (bash("rsync -t staging/a backups-local/"), 0, "rsync -t, unprotected paths"),
    # Bundled short options and GNU long-option abbreviations (every path argument is checked).
    (bash("cp -vt /Volumes/BIOS/EFI/OC f"), 2, "cp -vt USB"),
    (bash("cp -vt/Volumes/BIOS/EFI/OC f"), 2, "cp -vt attached value USB"),
    (bash("cp --target=/Volumes/BIOS/EFI/OC f"), 2, "cp --target= abbreviation USB"),
    (bash('tar -xvC "/Volumes/NO NAME/EFI/OC" -f a.tar'), 2, "tar -xvC internal ESP"),
    (bash('tar -x --direc="/Volumes/NO NAME/EFI/OC" -f a.tar'), 2, "tar --direc= abbreviation internal ESP"),
    (bash("install -Dt /Library/Extensions k.kext"), 2, "install -Dt /Library/Extensions"),
    (bash('dd if=x.efi of="/Volumes/NO NAME/EFI/OC/OpenCore.efi"'), 2, "dd of= internal ESP"),
    (bash('dd if=x.efi of="/Volumes/NO NAME/EFI/BOOT/BOOTX64.EFI"'), 2, "dd of= Limine"),
    (bash("cp -vt temp/out f"), 0, "cp -vt unprotected"),
    (bash("cp --target=temp/out f"), 0, "cp --target= unprotected"),
    (bash("tar -xvC temp/out -f a.tar"), 0, "tar -xvC unprotected"),
    (bash("install -Dt temp/kexts k.kext"), 0, "install -Dt unprotected"),
    (bash("dd if=a.img of=temp/b.img bs=1m"), 0, "dd of= unprotected"),
    (bash('cp -vt "/Volumes/NO NAME/RYZENTOSH-BRIDGE/outbox" r.md'), 0, "cp -vt into bridge"),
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

    def test_fails_closed_on_internal_error(self):
        fault = {"RYZENTOSH_GUARD_TEST_FAULT": "1"}
        for inp in (bash("ls -la"), write("docs/notes.md")):
            p = run([PY, str(HOOK)], REPO, extra_env=fault, inp=json.dumps(inp))
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn("blocked for safety", p.stderr)
        # A parse error never skips the destructive check (its own message wins).
        p = run([PY, str(HOOK)], REPO, extra_env=fault, inp=json.dumps(bash("diskutil " + "eraseVolume FAT32 X d9")))
        self.assertEqual(p.returncode, 2)
        self.assertIn("Destructive", p.stderr)

    def test_benign_payloads_not_blocked(self):
        for raw in ("not json", "[1, 2]", json.dumps({"tool_name": "Bash", "tool_input": {}}),
                    json.dumps({"tool_name": "Read", "tool_input": {"file_path": "/Volumes/BIOS/x"}}),
                    json.dumps(bash("git status")), json.dumps(write("docs/notes.md"))):
            with self.subTest(raw[:40]):
                p = run([PY, str(HOOK)], REPO, inp=raw)
                self.assertEqual(p.returncode, 0, p.stderr)

    def test_destructive_message_scopes_prefix(self):
        p = run([PY, str(HOOK)], REPO, inp=json.dumps(bash("diskutil " + "eraseVolume FAT32 X disk9s1")))
        self.assertEqual(p.returncode, 2)
        self.assertIn("never unlocks", p.stderr)


if __name__ == "__main__":
    unittest.main()
