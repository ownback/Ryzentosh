import json, os, subprocess
R = os.path.expanduser("~/Projects/Ryzentosh")
H = R + "/.claude/hooks/"
D = R + "/Ryzentosh-dGPU"
cases = [
    # (hook, input, expected_exit, label)
    ("guard_paths.py", {"tool_name": "Bash", "cwd": R, "tool_input": {"command": 'cp "/Volumes/NO NAME/EFI/OC/config.plist" temp/'}}, 0, "read copy from ESP"),
    ("guard_paths.py", {"tool_name": "Bash", "cwd": R, "tool_input": {"command": 'cp x.efi "/Volumes/NO NAME/EFI/BOOT/BOOTX64.EFI"'}}, 2, "write Limine"),
    ("guard_paths.py", {"tool_name": "Bash", "cwd": R, "tool_input": {"command": "rm -rf /Volumes/NO\\ NAME/EFI/OC"}}, 2, "rm OC without lock"),
    ("guard_paths.py", {"tool_name": "Bash", "cwd": R, "tool_input": {"command": 'mkdir -p "/Volumes/NO NAME/RYZENTOSH-BRIDGE/inbox"'}}, 0, "bridge mkdir"),
    ("guard_paths.py", {"tool_name": "Write", "cwd": R, "tool_input": {"file_path": "/Volumes/NO NAME/limine.conf"}}, 2, "write limine.conf"),
    ("guard_paths.py", {"tool_name": "Write", "cwd": D, "tool_input": {"file_path": "/Volumes/BIOS/EFI/OC/config.plist"}}, 2, "lead writes USB"),
    ("guard_paths.py", {"tool_name": "Bash", "cwd": R, "tool_input": {"command": "diskutil " + "eraseVolume FAT32 X disk9s1"}}, 2, "destructive diskutil"),
    ("guard_paths.py", {"tool_name": "Bash", "cwd": R, "tool_input": {"command": "ls /Volumes/BIOS > temp/x.txt; cat /System/Library/x"}}, 0, "reads only"),
    ("guard_paths.py", {"tool_name": "Bash", "cwd": R, "tool_input": {"command": "echo hi > /System/Library/foo"}}, 2, "redirect into /System"),
    ("guard_paths.py", {"tool_name": "Bash", "cwd": R, "tool_input": {"command": "git status && echo ok | tee -a temp/log"}}, 0, "harmless tee"),
    ("guard_paths.py", {"tool_name": "Bash", "cwd": R, "tool_input": {"command": 'rsync -a "/Volumes/NO NAME/EFI/OC/" backups-local/x/'}}, 0, "rsync from ESP"),
    ("guard_paths.py", {"tool_name": "Bash", "cwd": R, "tool_input": {"command": 'rsync -a staging/OC/ "/Volumes/NO NAME/EFI/OC/"'}}, 2, "rsync to ESP w/o lock"),
]
fail = 0
for hook, inp, exp, label in cases:
    p = subprocess.run(["/usr/bin/python3", H + hook], input=json.dumps(inp), text=True, capture_output=True)
    ok = p.returncode == exp
    fail += not ok
    print(("PASS" if ok else "FAIL"), label, "exit", p.returncode, p.stderr.strip()[:110])
print("failures:", fail)
more = [
 ({"tool_name": "Bash", "cwd": R, "tool_input": {"command": "/usr/libexec/PlistBuddy -c 'Print :PlatformInfo' \"/Volumes/NO NAME/EFI/OC/config.plist\""}}, 0, "PlistBuddy print"),
 ({"tool_name": "Bash", "cwd": R, "tool_input": {"command": "/usr/libexec/PlistBuddy -c 'Set :Misc:Boot:Timeout 5' \"/Volumes/NO NAME/EFI/OC/config.plist\""}}, 2, "PlistBuddy set"),
 ({"tool_name": "Bash", "cwd": R, "tool_input": {"command": "plutil -p \"/Volumes/BIOS/EFI/OC/config.plist\""}}, 0, "plutil read"),
 ({"tool_name": "Bash", "cwd": R, "tool_input": {"command": "sed -n 1,5p \"/Volumes/NO NAME/limine.conf\""}}, 0, "sed read limine"),
 ({"tool_name": "Bash", "cwd": R, "tool_input": {"command": "sed -i '' s/a/b/ \"/Volumes/NO NAME/limine.conf\""}}, 2, "sed -i limine"),
]
for inp, exp, label in more:
    p = subprocess.run(["/usr/bin/python3", H + "guard_paths.py"], input=json.dumps(inp), text=True, capture_output=True)
    print(("PASS" if p.returncode == exp else "FAIL"), label, p.returncode)
