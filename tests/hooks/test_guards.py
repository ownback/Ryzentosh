"""guard_paths.py from the checkout under test (relative to this file), independent of any live EFI lock.

Since ADR-0008 the internal ESP (except RYZENTOSH-BRIDGE), the USB and /Library writes are blocked for every session,
so no case depends on a lock file.
"""
import json
import os
import unittest

from ryz_testutil import PY, REPO, run, tmpdir

HOOK = REPO / ".claude/hooks/guard_paths.py"


def bash(cmd, cwd=None):
    return {"tool_name": "Bash", "cwd": cwd or str(REPO), "tool_input": {"command": cmd}}


def write(path, cwd=None):
    return {"tool_name": "Write", "cwd": cwd or str(REPO), "tool_input": {"file_path": path}}


CASES = [
    (bash('cp "/Volumes/NO NAME/EFI/OC/config.plist" temp/'), 0, "backup copy from ESP (destination unambiguous)"),
    (bash('cp -t temp/ "/Volumes/NO NAME/EFI/OC/config.plist"'), 0, "cp -t DIR: the operands are sources"),
    (bash('cp -t "/Volumes/NO NAME/EFI/OC" x'), 2, "cp -t DIR is the destination"),
    (bash('cp "/Volumes/NO NAME/EFI/OC/config.plist" temp/ -v'), 0, "known option after operands: still a source"),
    (bash('cp --frobnicate "/Volumes/NO NAME/EFI/OC/config.plist" temp/'), 2, "unknown option: sources checked"),
    (bash("(( `cp a /Volumes/BIOS/y ))"), 2, "unparseable (( )) body blocks"),
    (bash('mv "/Volumes/NO NAME/EFI/OC/x" temp/'), 2, "mv modifies its source"),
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
    (bash('rsync -a "/Volumes/NO NAME/EFI/OC/" backups-local/x/'), 0, "rsync backup from ESP"),
    (bash('rsync -a --remove-source-files "/Volumes/NO NAME/EFI/OC/" b/'), 2, "rsync --remove-source-files"),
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
    (bash('rsync -t "/Volumes/BIOS/EFI/OC/config.plist" backups-local/'), 0, "rsync -t (times) backup from USB"),
    (bash('tar czf - -C "/Volumes/NO NAME" EFI/OC > backups-local/oc.tgz'), 0, "tar create from ESP to stdout"),
    (bash('tar --remove-files -czf b.tgz "/Volumes/NO NAME/EFI/OC"'), 2, "tar --remove-files"),
    (bash('tar czf "/Volumes/BIOS/x.tgz" src'), 2, "tar archive into USB"),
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

# ADR-0010: relative targets after cd/pushd, hook-input cwd, sudo/env prefixes, Linux mounts. Must BLOCK.
BYPASS = [
    (bash("cd /Volumes/EFI && cp a EFI/OC/b"), "cd unlabelled ESP, relative cp"),
    (bash("cd /Volumes/EFI; echo x > EFI/OC/config.plist"), "cd ;, relative redirect"),
    (bash("pushd /Volumes/BIOS && touch EFI/OC/x"), "pushd USB, relative touch"),
    (bash('cd "/Volumes/NO NAME" && cp a EFI/OC/b'), "cd internal ESP, relative cp"),
    (bash('cd "/Volumes/NO NAME/EFI" && rm -rf BOOT'), "cd ESP/EFI, rm Limine"),
    (bash('cd /Volumes && cp a "NO NAME/EFI/OC/b"'), "cd /Volumes, relative into ESP"),
    (bash("cd /Volumes/BIOS/EFI && cd OC && touch x"), "chained relative cd"),
    (bash('cd /tmp || cd "/Volumes/NO NAME" && mkdir x'), "|| then cd ESP"),
    (bash("pushd /Volumes/BIOS && pushd /tmp && popd && touch x"), "popd back into USB"),
    (bash("(cd /Volumes/BIOS && touch x)"), "subshell cd"),
    (bash("if true; then cp x /Volumes/BIOS/x; fi"), "then keyword prefix"),
    (bash("touch x", cwd="/Volumes/BIOS"), "hook cwd is the USB"),
    (bash("echo x > EFI/OC/config.plist", cwd="/Volumes/NO NAME"), "hook cwd is the ESP, relative redirect"),
    (write("EFI/OC/config.plist", cwd="/Volumes/NO NAME"), "Write relative file_path, cwd ESP"),
    (write("x.plist", cwd="/Volumes/BIOS/EFI/OC"), "Write relative file_path, cwd USB"),
    (bash("sudo cp x /Volumes/EFI/EFI/OC/"), "sudo cp"),
    (bash("sudo -S cp x /Volumes/BIOS/EFI/OC/"), "sudo -S cp"),
    (bash("sudo -p '' cp x \"/Volumes/NO NAME/EFI/OC/\""), "sudo -p '' cp"),
    (bash("sudo -u root env FOO=1 cp x /Volumes/BIOS/x"), "sudo -u env cp"),
    (bash("env -i X=Y cp x /Volumes/BIOS/x"), "env -i cp"),
    (bash("nohup timeout 5 cp x /Volumes/BIOS/x"), "nohup timeout cp"),
    (bash('cd "$ESP" && cp a EFI/OC/b'), "unknown cwd ($VAR), EFI-like target"),
    (bash("cd `pwd` && touch efi/oc/x"), "unknown cwd (backticks), EFI-like target, lower case"),
    (bash("cd ~someone && touch EFI/OC/x"), "unknown cwd (~user)"),
    (bash("cd - && cp a EFI/b"), "unknown cwd (cd -)"),
    (bash("cd \"$D\" && rm -rf EFI"), "unknown cwd, rm EFI"),
    (bash("ssh bench 'cd \"/Volumes/NO NAME\" && cp a EFI/OC/b'"), "remote cd ESP, relative cp"),
    (bash("ssh bench 'cd ../../Volumes && cp a EFI/OC/b'"), "remote cd climbs out of home"),
    (bash("/usr/libexec/PlistBuddy -c 'Set :Misc:Boot:Timeout 5' config.plist", cwd="/Volumes/BIOS/EFI/OC"),
     "PlistBuddy set, relative, cwd USB"),
    # Linux mounts of the same ESPs (findmnt: the shared ESP is vfat on /boot; the USB lands in /run/media/<user>/BIOS).
    (bash("cd /boot && cp a EFI/OC/b"), "Linux ESP: cd /boot, relative cp"),
    (bash("echo x > /boot/limine.conf"), "Linux ESP: redirect limine.conf"),
    (bash("cd /boot && sed -i s/a/b/ limine.conf"), "Linux ESP: sed -i limine.conf"),
    (bash("cp x /boot/EFI/OC/OpenCore.efi"), "Linux ESP: cp into EFI/OC"),
    (write("/boot/EFI/BOOT/BOOTX64.EFI"), "Linux ESP: Write Limine"),
    (bash("rm -rf /efi/EFI/OC"), "Linux /efi mount"),
    (bash("cp x /run/media/someone/BIOS/EFI/OC/"), "Linux USB mount"),
    (write("/run/media/someone/BIOS/EFI/OC/config.plist"), "Linux USB mount, Write"),
    (bash("cd /media/someone/BIOS && touch x"), "Linux /media USB mount"),
    (write("/Volumes/EFI/EFI/OC/config.plist"), "Write unlabelled ESP"),
    (write("/Volumes/EFI/RYZENTOSH-BRIDGE/x"), "unlabelled ESP: even the bridge name is blocked"),
    # Fix round 1 (security review). 1: redirects on cd/pushd/popd segments.
    (bash("cd /tmp > /boot/EFI/OC/x"), "redirect on a cd segment"),
    (bash("pushd /tmp 2>/Volumes/EFI/EFI/OC/x"), "stderr redirect on a pushd segment"),
    (bash("popd > /Volumes/BIOS/x"), "redirect on a popd segment"),
    # 2: a cd that may not run keeps the old cwd as a candidate (hook cwd = Linux ESP).
    (bash("false && cd /tmp; cp x EFI/OC/y", cwd="/boot"), "cd behind &&"),
    (bash("(cd /tmp); cp x EFI/OC/y", cwd="/boot"), "cd in a subshell"),
    (bash("{ cd /tmp; }; cp x EFI/OC/y", cwd="/boot"), "cd in a brace group"),
    (bash("cd /tmp | true; cp x EFI/OC/y", cwd="/boot"), "cd in a pipeline"),
    (bash("cd /tmp || exit; cp x EFI/OC/y", cwd="/boot"), "cd || exit"),
    (bash("if cd /tmp; then :; fi; cp x EFI/OC/y", cwd="/boot"), "cd as an if condition"),
    (bash("cd /tmp & cp x EFI/OC/y", cwd="/boot"), "backgrounded cd"),
    (bash("true & cp x /boot/EFI/OC/y"), "write after a background &"),
    (bash("cd /boot && cd /tmp; cp x EFI/OC/y"), "after the && list ends every cwd stays a candidate"),
    (bash("cd /tmp; cp x EFI/OC/y", cwd="/boot"), "cd X; keeps the old cwd (a failed cd stays put)"),
    # 3: >&file, &>file, &>>file, >|file.
    (bash("echo x >& /boot/EFI/OC/x"), ">& file"),
    (bash("echo x >&/Volumes/BIOS/x"), ">&file attached"),
    (bash("make &> /Volumes/BIOS/log"), "&> file"),
    (bash('make &>> "/Volumes/NO NAME/EFI/OC/log"'), "&>> file"),
    (bash("echo x >| /boot/limine.conf"), ">| file"),
    # 4: sh -c strings, $(...), backticks, process substitution, eval.
    (bash("sh -c 'cp x /boot/EFI/OC/y'"), "sh -c"),
    (bash("sudo sh -c 'cp x /boot/EFI/OC/y'"), "sudo sh -c"),
    (bash('env FOO=1 bash -lc "cd /Volumes/BIOS && touch x"'), "env bash -lc with cd"),
    (bash("zsh -c \"dash -c 'rm -rf /boot/EFI/OC'\""), "nested shells"),
    (bash("bash -c 'cp x EFI/OC/y'", cwd="/boot"), "sh -c starts in the current cwd"),
    (bash("echo $(cp x /Volumes/BIOS/y)"), "$(...) substitution"),
    (bash("echo `touch /Volumes/BIOS/x`"), "backtick substitution"),
    (bash('cat "$(touch /Volumes/BIOS/x)"'), "$(...) inside double quotes"),
    (bash("x=$(cd /boot && cp a EFI/OC/b)"), "cd inside $(...)"),
    (bash("diff <(cat a) >(tee /Volumes/BIOS/x)"), "process substitution"),
    (bash("eval 'cp x /Volumes/BIOS/y'"), "eval"),
    # 5: per-command directory changes.
    (bash("env -C /Volumes/BIOS touch x"), "env -C"),
    (bash("env --chdir=/boot cp a EFI/OC/b"), "env --chdir="),
    (bash("sudo -D /Volumes/BIOS touch x"), "sudo -D"),
    (bash('env -C "$d" cp a EFI/OC/b'), "env -C unresolvable, EFI-like target"),
    (bash("git -C /Volumes/BIOS checkout ."), "git -C checkout"),
    (bash('git -C "/Volumes/NO NAME" clean -fdx'), "git -C clean"),
    (bash("cd /boot && git init"), "git init in the ESP"),
    (bash("git clone https://example.invalid/r /Volumes/BIOS/r"), "git clone into the USB"),
    (bash("git --work-tree=/Volumes/BIOS checkout -- ."), "git --work-tree="),
    # 6: remote home must stay inside ~; ~user is unknown.
    (bash("ssh mac 'cp x ~/../../Volumes/EFI/EFI/OC/y'"), "remote ~/.. climbs out of the home"),
    (bash("ssh mac 'cp x ~root/EFI/OC/y'"), "remote ~user"),
    (bash("cp x ~nosuchuser-ryz/EFI/OC/y"), "local unknown ~user"),
    # 7: unknown cwd blocks every ESP and mount-root name.
    (bash('cd "$d" && sed -i s/a/b/ limine.conf'), "unknown cwd, limine"),
    (bash('cd "$d" && cp a loader/entries/x'), "unknown cwd, loader/"),
    (bash('cd "$d" && cp a Volumes/BIOS/x'), "unknown cwd, Volumes/"),
    (bash('cd "$d" && rm -rf BOOT/x'), "unknown cwd, BOOT/"),
    (bash('cd "$d" && touch boot/x'), "unknown cwd, boot/"),
    # Fix round 2. F1: quote-aware lexing (operators only when unquoted).
    (bash('echo ">" >/boot/limine.conf'), "quoted > before a real redirect"),
    (bash("echo x>/Volumes/BIOS/x"), "redirect glued to a word"),
    (bash("printf '%s' \"a b\" >\"/Volumes/BIOS/EFI/OC/x\""), "quoted target"),
    # F2: a group's redirect resolves against the cwd outside the group.
    (bash("(cd /tmp && ls) > EFI/OC/x", cwd="/boot"), "subshell redirect, outer cwd"),
    (bash("{ cd /tmp; ls; } > limine.conf", cwd="/boot"), "brace group redirect, outer cwd"),
    # F3: local redirects of ssh; wrappers before ssh.
    (bash("ssh mac 'ls' > /boot/limine.conf"), "local redirect on an ssh command"),
    (bash("sudo ssh mac 'cp x \"/Volumes/NO NAME/EFI/OC/y\"'"), "sudo ssh"),
    (bash("nice ssh mac 'cp a /Volumes/BIOS/x'"), "nice ssh"),
    # F4: literal assignments in the same command.
    (bash("x=/boot/limine.conf; echo hi > $x"), "assigned redirect target"),
    (bash('ESP=/Volumes/EFI; cp x "$ESP/EFI/OC/"'), "assigned copy destination"),
    (bash("export U=/Volumes/BIOS && touch $U/x"), "export assignment"),
    (bash('V="/Volumes/NO NAME"; cd "$V" && rm -rf EFI/OC'), "assigned cd target"),
    (bash('M="/Volumes/NO NAME" && for f in "$M"/x*; do :; done && rm -rf "$M/EFI/OC.bad"'),
     "assignment behind && becomes unknown after the list"),
    # Unknown values ($(...), unset variables) are UNKNOWN regardless of cwd.
    (bash("cp x $(get_esp)/EFI/OC/"), "substitution + EFI path"),
    (bash('echo > "$(pwd)/../EFI/OC/x"'), "substitution in a redirect target"),
    (bash('cp x "$UNSET_ESP/EFI/OC/"'), "unknown variable + EFI path"),
    (bash('cd /tmp && rm -rf "$(get)/limine.conf"'), "substitution + limine"),
    # Wrappers, shell options, find/xargs, git work trees, scp remote paths.
    (bash("setsid cp x /Volumes/BIOS/x"), "setsid"),
    (bash("flock /tmp/l cp x /Volumes/BIOS/x"), "flock file cmd"),
    (bash("flock -x /tmp/l -c 'cp x /boot/EFI/OC/y'"), "flock -c string"),
    (bash("ionice -c3 cp x /Volumes/BIOS/x"), "ionice"),
    (bash("stdbuf -oL cp x /Volumes/BIOS/x"), "stdbuf"),
    (bash("time -p cp x /Volumes/BIOS/x"), "time -p"),
    (bash("timeout -s KILL 5 cp x /Volumes/BIOS/x"), "timeout -s"),
    (bash("busybox cp x /Volumes/BIOS/x"), "busybox applet"),
    (bash("env -S 'cp x /Volumes/BIOS/x'"), "env -S string"),
    (bash("bash -o pipefail -c 'cp x /boot/EFI/OC/y'"), "bash -o value before -c"),
    (bash("find /Volumes/BIOS -name '*.txt' -delete"), "find -delete in the USB"),
    (bash("find . -exec cp {} /Volumes/BIOS/ \\;"), "find -exec absolute target"),
    (bash("find /boot/EFI -name x -exec rm {} +"), "find -exec rm {} in the ESP"),
    (bash("ls | xargs -I{} cp {} /Volumes/BIOS/"), "xargs absolute target"),
    (bash("GIT_WORK_TREE=/Volumes/BIOS git checkout ."), "GIT_WORK_TREE prefix"),
    (bash("git -c core.worktree=/Volumes/BIOS checkout ."), "git -c core.worktree"),
    (bash("export GIT_DIR=/boot/x; GIT_DIR=$GIT_DIR git init"), "GIT_DIR"),
    (bash("scp x mac:\"/Volumes/NO NAME/EFI/OC/y\""), "scp to a remote ESP path"),
    # Fix round 3. B1: heredoc bodies inside $(...) are skipped when matching the closing paren.
    (bash("git commit -m \"$(cat <<'EOF'\nit's done\nEOF\n)\" && cp x /Volumes/BIOS/y"), "quote in heredoc body"),
    (bash("gh pr create --title t --body \"$(cat <<'EOF'\nWhat's new (1\nEOF\n)\" && rm -rf /boot/EFI/OC"),
     "PR body heredoc, then ESP rm"),
    (bash("x=\"$(cat <<EOF\nit's\nEOF\n)\"; cp x /Volumes/BIOS/y"), "unquoted heredoc delimiter"),
    (bash("x=\"$(cat <<-EOF\n\tit's )\n\tEOF\n)\"; cp x /Volumes/BIOS/y"), "<<- heredoc"),
    # S1: unknown parts inside or above a protected root.
    (bash("cp x /boot/RYZENTOSH-BRIDGE/$X/../EFI/OC/y"), ".. after an unknown inside the bridge"),
    (bash('cp x "/boot/RYZENTOSH-BRIDGE/$T/EFI/BOOT/x"'), "literal EFI component after an unknown"),
    (bash("cp x /boot/$X"), "unknown component directly under the ESP root"),
    (bash('cp x "/Volumes/$V/EFI/OC/"'), "unknown volume name"),
    (bash('cp x "/run/media/$USER/BIOS/EFI/OC/"'), "unknown user under /run/media"),
    # S2: tar extraction writes into the cwd or -C; abbreviations and unknown long options fail closed.
    (bash("cd /boot && tar -xzf /tmp/esp.tgz"), "tar extract into the ESP cwd"),
    (bash("tar --ext -f /tmp/a.tar -C /Volumes/BIOS"), "tar --ext abbreviation"),
    (bash('tar --cr --rem -f /tmp/a.tar "/Volumes/NO NAME/EFI/OC"'), "tar --cr --rem abbreviations"),
    (bash("tar --frobnicate -f /tmp/a.tar", cwd="/boot"), "unknown tar long option"),
    # S3: sed/perl file operands.
    (bash("sed -i -e 's/x/y/' \"/Volumes/NO NAME/limine.conf\""), "sed -i -e on limine"),
    (bash("perl -pi -e 's/a/b/' /boot/limine.conf"), "perl -pi on limine"),
    # S5: functions, globs, braces, wrappers, zsh redirections, //.
    (bash("f() { cp x /Volumes/BIOS/y; }; f"), "function body"),
    (bash("function g { rm -rf /boot/EFI/OC; }"), "function keyword body"),
    (bash("rm -rf /Volumes/*/EFI/OC"), "glob under /Volumes"),
    (bash("rm -rf /Vol*"), "glob covering /Volumes"),
    (bash("cp x /Volumes/{BIOS,EFI}/y"), "brace expansion"),
    (bash("caffeinate -i cp x /Volumes/BIOS/y"), "caffeinate"),
    (bash("sudo --user root cp x /Volumes/BIOS/y"), "sudo --user"),
    (bash("sudo -u root cp x /Volumes/BIOS/y"), "sudo -u"),
    (bash("echo x >! /boot/limine.conf"), "zsh >!"),
    (bash("echo x >>! /Volumes/BIOS/x"), "zsh >>!"),
    (bash("ssh mac 'cp x //Volumes/BIOS/y'"), "remote //Volumes"),
    (bash("cp x //Volumes/BIOS/y"), "local //Volumes"),
    # Round-2 regressions: ln options, value-taking copy options.
    (bash("ln --target-directory=/Volumes/BIOS x"), "ln --target-directory="),
    (bash("ln -t/Volumes/BIOS x"), "ln -tDIR"),
    (bash("rsync -a --backup-dir /Volumes/BIOS/bak src/ dst/"), "rsync --backup-dir"),
    (bash("rsync -a -T /Volumes/BIOS/tmp src/ dst/"), "rsync -T"),
    (bash("rsync --partial-dir /boot/EFI/p src dst"), "rsync --partial-dir"),
    (bash("rsync --log-file /Volumes/BIOS/log src dst"), "rsync --log-file"),
    (bash("rsync --write-batch /boot/b src dst"), "rsync --write-batch"),
    (bash('cp -S .bak x "/Volumes/NO NAME/EFI/OC/x"'), "cp -S value consumed, destination checked"),
    (bash('cp --suffix .bak x "/Volumes/BIOS/x"'), "cp --suffix value consumed, destination checked"),
    # Nits: $HOME, $PWD.
    (bash('cp x "$PWD/limine.conf"', cwd="/boot"), "$PWD in the ESP"),
    # Round 4 (S1): `cd /abs &&` drops old cwds only for a local, existing directory and only inside its chain.
    (bash("cd /nonexistent-ryz && ls; cp x EFI/OC/y", cwd="/boot"), "failed abs cd: old cwd after the chain"),
    (bash("cd /boot; cd /tmp/nonexistent-ryz && ls; rm -rf EFI"), "pre-chain cwds merged back"),
    (bash("cd /tmp && ls; cp x EFI/OC/y", cwd="/boot"), "existing abs cd: old cwd after the chain"),
    (bash("ssh mac 'cd /Volumes/BIOS; cd /private/tmp && ls; cp x EFI/OC/y'"), "remote abs cd never drops"),
    # Round 4 (S2): copy option values consumed; path-valued ones checked.
    (bash("rsync -a --backup-dir=/boot/x src/ dst/"), "rsync --backup-dir= in the ESP"),
    (bash("rsync -a src/ /boot/EFI/"), "rsync destination in the ESP"),
    (bash("rsync -a --exclude .DS_Store src/ /boot/EFI/"), "rsync --exclude value consumed, destination checked"),
    (bash("scp -o HostKeyAlias=h x /Volumes/BIOS/y"), "scp -o value consumed, destination checked"),
    # Round 4 (12): link-making copies check every argument.
    (bash("cp -s /boot/limine.conf l && echo x > l"), "cp -s links to the source"),
    (bash("cp -al /boot/EFI backups-local/esp/"), "cp -l hard links to the source"),
    (bash("cp --symbolic-link /Volumes/BIOS/EFI/OC/x l"), "cp --symbolic-link"),
    (bash("rsync -a --link-dest=/boot/EFI src/ dst/"), "rsync --link-dest"),
    (bash("rsync -a --copy-dest /boot/EFI src/ dst/"), "rsync --copy-dest"),
    # Round 4 (S3): arithmetic is not a heredoc.
    (bash("(( n = 1 << 4 ))\ncp a /Volumes/BIOS/y"), "(( << )) is a shift"),
    (bash("echo $(( 1 << 4 ))\ncp a /Volumes/BIOS/y"), "$(( << )) is a shift"),
    (bash("x=$( (( n = 1 << 4 )); echo ok)\ncp a /Volumes/BIOS/y"), "(( << )) inside $(...)"),
    (bash("(( $(cp a /Volumes/BIOS/y) ))"), "substitution inside (( ))"),
    # Round 4 (sed/perl): attached scripts and the BSD suffix heuristic.
    (bash("sed -i -e's/x/y/' /boot/limine.conf"), "sed attached -e script"),
    (bash("perl -pi -es/a/b/ /boot/limine.conf"), "perl attached -e script"),
    (bash("sed -e s/a/b/ -i ./limine.conf", cwd="/boot"), "sed -i ./file is not a suffix"),
    (bash("sed -i .bak s/a/b/ limine.conf", cwd="/boot"), "BSD sed -i .bak"),
    (bash("sed -ni.bak -f /tmp/s.sed /boot/limine.conf"), "sed bundle with attached suffix"),
    # Round 4 ($HOME/$PWD assigned).
    (bash("for HOME in /boot; do cp x $HOME/limine.conf; done"), "$HOME as a for target"),
    (bash("read PWD < /tmp/p; cp x $PWD/EFI/OC/y"), "$PWD as a read target"),
    (bash("HOME=/boot sh -c 'cp x $HOME/limine.conf'"), "$HOME from an env prefix"),
    (bash("HOME=/boot; cp x ~/limine.conf"), "~ follows an assigned $HOME"),
    # Round 4 (git toplevel redirected).
    (bash("export GIT_WORK_TREE=/boot; cp x $(git rev-parse --show-toplevel)/EFI/OC/y"), "GIT_WORK_TREE set"),
    (bash("git config core.worktree /boot; cp x $(git rev-parse --show-toplevel)/limine.conf"), "core.worktree"),
    # Round 4 (11): $'...' and $"..." are unknown values.
    (bash("cp x $'/boot/limine.conf'"), "ANSI-C quoted target"),
    (bash("cd /boot && cp x $'\\x45FI'/OC/y"), "ANSI-C quoted component in the ESP"),
    (bash('cp x $"/Volumes/BIOS/y"'), "locale-quoted target"),
    # Round 4 (13): copy option arity; a misread value must not shift the destination.
    (bash("rsync -a src/ /boot/EFI/ --info progress2"), "rsync --info takes a value"),
    (bash("rsync -a src/ /boot/EFI/ --debug ALL"), "rsync --debug takes a value"),
    (bash("cp x /boot/EFI/y --sparse always"), "cp --sparse takes a value"),
    (bash("cp x /boot/EFI/y --no-preserve mode"), "cp --no-preserve takes a value"),
    (bash("cp a /Volumes/BIOS/x -Q b"), "unknown short letter: every operand checked"),
    # Round 4 (14): substitutions inside (( )).
    (bash("(( `cp a /Volumes/BIOS/y` ))"), "backticks inside (( ))"),
    # Round 4 (15): names set through quoting or a dynamic name.
    (bash('export "HO"ME=/boot; cp x $HOME/limine.conf'), "quoted HOME name"),
    (bash('n=HO; read "${n}ME" < /tmp/p; cp x $HOME/limine.conf'), "read with a dynamic name"),
    (bash('printf -v "$v" /boot; cp x $PWD/limine.conf'), "printf -v with a dynamic name"),
    (bash('declare "$v"=/boot; cp x $(git rev-parse --show-toplevel)/limine.conf'), "declare dynamic: toplevel"),
    (bash("sh -c 'HOME=/boot; cp x $HOME/limine.conf'"), "HOME assigned inside sh -c"),
    # Round 4 (abs cd): a later || runs where the head cd may have failed; remote cd never drops.
    (bash("cd /tmp && false || cp x EFI/OC/y", cwd="/boot"), "|| after an abs cd"),
    (bash("ssh mac 'cd /Volumes/BIOS; cd /tmp && ls || cp x EFI/OC/y'"), "remote abs cd, then ||"),
    # Round 5: $(( )) substitutions, `((` as nested subshells, install -l, sed/perl backup paths, sponge, setters.
    (bash("y=$(( `touch /Volumes/BIOS/x` + 1 ))"), "backticks inside $(( ))"),
    (bash("echo $(( $(touch /boot/EFI/OC/x; echo 1) + 1 ))"), "$(...) inside $(( ))"),
    (bash('echo "$(( $(touch /boot/EFI/OC/x; echo 1) + 1 ))"'), "$(...) inside quoted $(( ))"),
    (bash("sh -c '((cd /boot && touch EFI/OC/x))'"), "(( )) read as nested subshells"),
    (bash("((cd /boot; cp x EFI/OC/y))"), "(( )) as subshells at the top level"),
    (bash("install -l s /Volumes/BIOS/EFI/OC/x l"), "install -l links to the source"),
    (bash("sed -i'/boot/EFI/*' f"), "sed -i suffix with / puts the backup in the ESP"),
    (bash("perl -pi'/Volumes/BIOS/*.bak' -e 's/a/b/' f"), "perl -i suffix with /"),
    (bash("sed --in-place=/boot/EFI/* -e s/a/b/ f"), "sed --in-place= suffix with /"),
    (bash("cat a | sponge /boot/limine.conf"), "sponge FILE"),
    (bash("unset HOME; cp x ~/limine.conf"), "unset HOME"),
    (bash("let HOME=1; cp x $HOME/limine.conf"), "let HOME"),
    (bash("declare -n r=x; cp x $HOME/limine.conf"), "nameref"),
    (bash('eval "$cmd"; cp x $HOME/limine.conf'), "eval with a dynamic argument"),
    (bash("getopts ab PWD; cp x $PWD/EFI/OC/y"), "getopts PWD"),
    (bash("read 'HOME[0]' < /tmp/p; cp x $HOME/limine.conf"), "setter base name: HOME[0]"),
    (bash("printf -v HOME[0] /boot; cp x $HOME/limine.conf"), "printf -v base name"),
    # Round 6.
    (bash("sed --in s/a/b/ /boot/limine.conf"), "sed --in-place abbreviation"),
    (bash("sed --in-p=.bak s/a/b/ /boot/limine.conf"), "sed --in-p= abbreviation"),
    (bash("echo ${x:-$(touch /boot/EFI/OC/x)}"), "$(...) inside ${...}"),
    (bash('echo "${x:-`touch /Volumes/BIOS/x`}"'), "backticks inside quoted ${...}"),
    (bash("eval true; cp x $HOME/limine.conf"), "eval with a literal argument: HOME unknown"),
    (bash(". ./env.sh; cp x $PWD/EFI/OC/y"), "source: PWD unknown"),
    (bash("wait -p HOME; cp x $HOME/limine.conf"), "wait -p"),
    (bash("(( HOME = 1 )); cp x $HOME/limine.conf"), "(( )) assigns HOME"),
    (bash("command read HOME < /tmp/p; cp x $HOME/limine.conf"), "command before the setter"),
    # Round 4 (braces): past the cap a word is a glob.
    (bash("cp x /{%s,boot}/limine.conf" % ",".join("a%d" % k for k in range(80))), "brace cap: glob, fails closed"),
    (bash("cp x /{a,b}{c,d}{e,f}{g,h}{i,j}{k,l}{m,n}/EFI/OC/y"), "brace product past the cap"),
]

_SRV = "/srv/x/Projects/Ryzentosh/feat-foo"  # any non-protected absolute path (no home paths in commits)
# Everyday commands that must stay allowed.
ALLOWED = [
    bash("git status"), bash("git commit -m x"), bash("gh pr view 83"), bash("ls /Volumes/EFI"),
    bash("cat /Volumes/EFI/EFI/OC/config.plist"), bash("ls /boot /boot/EFI"), bash("cat /boot/limine.conf"),
    bash("findmnt /boot"), bash("python3 -m unittest discover -s tests"), bash("tools/ci.sh"),
    bash("tools/efi-stage staging/OC"),  # dry run is the default (no --apply); efi-stage has no --dry-run flag
    bash("cd %s && make" % _SRV), bash('cd "$dir" && make'), bash('cd "$dir" && cp a b'),
    bash("echo x > /tmp/f"), bash("cp a /tmp/b"), bash("cd /tmp && cp a b && echo x > y"),
    bash("cd"), bash("cd -"), bash("cd .."), bash("cd -P /tmp && touch x"), bash("popd"), bash("pushd"),
    bash("popd && touch x"), bash('echo "unbalanced'), bash("cd /boot && ls"), bash("cd /Volumes/BIOS && ls -la 2>&1"),
    bash("ls 2>&1"), bash("mkdir -p /boot/RYZENTOSH-BRIDGE/outbox/x"),
    bash("cd /boot/RYZENTOSH-BRIDGE && touch outbox/DONE"), write("/boot/RYZENTOSH-BRIDGE/outbox/r.md"),
    bash("sudo -n /usr/local/libexec/ryzentosh-priv mount"),
    bash("ssh bench 'cd ~/Projects/Ryzentosh && git pull --ff-only'"),
    bash("ssh bench 'cd ~/Projects/Ryzentosh/Ryzentosh-EFI && cp build/x EFI/OC/Kexts/'"),
    bash("cd Ryzentosh-EFI && cp a EFI/OC/b"), bash("cp a EFI/OC/b"),
    write(str(REPO / "docs/x.md")), write("docs/x.md"), write("/tmp/x.md"),
    bash("cd /tmp && touch x", cwd="/Volumes/BIOS"),
    # Fix round 1: common forms that must keep working.
    bash('cd "$wt" && git commit -m x'), bash("cd %s && python3 -m unittest discover -s tests" % REPO),
    bash("(cd tests && make)"), bash("bash -c 'ls /boot'"), bash('bash -c "cat /boot/limine.conf"'),
    bash("$(git rev-parse --show-toplevel)/tools/ci.sh"), bash("ssh mac 'cp x ~/Projects/Ryzentosh/staging/y'"),
    bash("make 2>&1"), bash("make >&2"), bash("exec 3>&-"), bash("ls /boot >/dev/null 2>&1"),
    bash('git -C "$wt" commit -m x'), bash("git -C %s status" % REPO), bash("git checkout -b x"),
    bash("cd /boot && git status"), bash("sh -c 'cd /tmp && cp a b'"), bash('echo "$(date)" > /tmp/x'),
    bash("env -C /tmp touch x"), bash("false && cd /tmp; cp x y"), bash('cd "$d" && cp a b/c'),
    bash("x=$(ls /boot)"), bash("git log --format='%h -> %s' | head"), bash("echo a &"),
    bash("cd /tmp || exit 1; make"), bash("git commit -m \"a > b\""),
    # Fix round 2: redacted shapes of the replay-corpus false positives (FP1-7) and common idioms.
    bash('echo "x >| /boot/limine.conf"'), bash('git commit -m "guard: handle >| and &> on /boot/limine.conf"'),
    bash('(cd "/Volumes/NO NAME/EFI/OC" && find . -type f -exec shasum {} +) > out.sha256'),
    bash("ssh mac 'cd ~/R && D=logs/t-$(date +%s) && mkdir -p $D && (cd \"/Volumes/NO NAME/EFI/OC\" && find . -type f "
         "| sort | xargs -I{} shasum -a 256 \"{}\") > $D/live.sha256'"),
    bash('V="/Volumes/NO NAME"; cd "$V/EFI" && plutil -convert json -o - OC/config.plist'),
    bash('M="/Volumes/NO NAME" && A=backups-local/esp && mkdir -p $A && (cd "$M" && tar czf - opencore-*.txt) > '
         '$A/logs.tgz && cp -Rp "$M/EFI/OC.bad" $A/OC.bad'),
    bash("D=/tmp/scratch/oc; mkdir -p $D && cd $D && unzip -q -o X.zip 'X64/EFI/OC/OpenCore.efi'"),
    bash('cp x "$(mktemp -d)/y"'), bash("cp x $(git rev-parse --show-toplevel)/staging/"),
    bash("T=$(mktemp -d) && cd $T && unzip -o x.zip EFI/OC/OpenCore.efi"),
    bash("bash -o pipefail -c 'make | tee /tmp/log'"), bash("find . -name '*.pyc' -delete"),
    bash("find tests -exec grep -l x {} +"), bash("ls | xargs -I{} cp {} /tmp/out/"),
    bash("cat > /tmp/n.md <<'EOF'\ncp a /Volumes/BIOS/x\necho y > /boot/limine.conf\nEOF\necho done"),
    bash("flock /tmp/l make"), bash("env -S 'FOO=1 make'"), bash("stdbuf -oL make"), bash("time -p make"),
    bash('ssh mac \'cat "/Volumes/NO NAME/EFI/OC/config.plist"\' > /tmp/config.plist'),
    bash("scp mac:\"/Volumes/NO NAME/EFI/OC/config.plist\" /tmp/"),
    bash("mkdir -p /boot/RYZENTOSH-BRIDGE/outbox/$TASK && cp r.md /boot/RYZENTOSH-BRIDGE/outbox/$TASK/"),
    # Fix round 3.
    bash("git commit -m \"$(cat <<'EOF'\nnotes\n1) `cp x /Volumes/BIOS/y` is blocked\nEOF\n)\""),
    bash("gh pr create --title t --body \"$(cat <<'EOF'\n## Summary\n- 1) guard: `rm -rf /boot/EFI` is blocked\n"
         "- it's fine (really\nEOF\n)\""),
    bash('cp -R /boot/EFI "backups-local/esp-$(date +%F)/EFI"'), bash('cp a "staging/EFI/OC/Kexts/$name"'),
    bash("for k in A B; do cp -R build/$k.kext staging/EFI/OC/Kexts/$k.kext; done"),
    bash("mkdir -p /tmp/stage-$$/EFI/OC"), bash("cp r.md /boot/RYZENTOSH-BRIDGE/outbox/$T/r.md"),
    # Round 4: backup forms with option values, link-free copies, arithmetic, sed/perl bundles, braces.
    bash('scp -q -r -o HostKeyAlias=h -i ~/.ssh/k ryzentosh-mac:"/Volumes/BIOS/EFI/OC" backups-local/usb/'),
    bash('rsync -avz -e ssh ryzentosh-mac:"/Volumes/NO NAME/EFI/OC/" backups-local/esp/'),
    bash("rsync -a --exclude .DS_Store /boot/EFI/ backups-local/esp/"), bash("cp -a /boot/EFI backups-local/esp/"),
    bash("rsync -a --filter '- .Trash*' --chmod u+w /boot/EFI/ backups-local/esp/"),
    bash('cp -S .bak "/Volumes/NO NAME/EFI/OC/x" b'), bash("cd /tmp && cp x EFI/OC/y", cwd="/boot"),
    bash("(( n = 1 << 4 ))\necho ok > /tmp/n"), bash("echo $(( 1 << 4 )) > /tmp/n"),
    bash("sed -i '' s/a/b/ docs/x.md"), bash("perl -0777 -pi -e 's/a/b/' docs/x.md"), bash("sed -i.bak -n p f"),
    bash("cp x /tmp/{%s}" % ",".join("a%d" % k for k in range(200))), bash("cp x {a,b}.txt"),
    bash("echo $HOME > /tmp/h"), bash("cp a b && cp c d"), bash('read -r line < /tmp/x; cp x "$HOME/tmp/y"'),
    bash("cp --sparse=always --preserve=mode /boot/EFI/x backups-local/esp/"),
    bash("rsync -a --info=progress2 /boot/EFI/ backups-local/esp/"), bash("cp -R --backup /boot/EFI backups-local/"),
    bash("cd /Volumes/BIOS && cp x /tmp/y", cwd="/tmp"),
    bash('git commit -m "explain the HOME variable" && cp x ~/Projects/Ryzentosh/staging/EFI/OC/y'),
    bash("echo HOME PWD; cp x ~/Projects/Ryzentosh/staging/EFI/OC/y"), bash("(( n > 3 )) && echo big"),
    bash("x=$(( (a + b) * 2 )); echo $x"), bash("sed -i.orig s/a/b/ docs/x.md"), bash("cat a | sponge /tmp/b"),
    bash("perl -i'bak/*' -pe 's/a/b/' docs/x.md"),
    bash("echo $(( 2 > 1 ))", cwd="/boot"), bash('echo "$(( n << 2 ))" > /tmp/n', cwd="/boot"),
    bash("echo ${x:-$(date)} > /tmp/d"), bash("sed --in s/a/b/ docs/x.md"),
    bash("sed -i '/boot/d' docs/x.md"), bash("sed -i -e '/efi/d' f"), bash("sed -i '' 's#/Volumes/BIOS#X#' docs/x.md"),
    bash("perl -pi -e 's#/boot/EFI#x#' docs/x.md"), bash("cd /tmp && tar -xzf /tmp/esp.tgz"),
    bash("tar -C /tmp/x -xzf a.tgz"), bash("rsync -av src/ dst/"), bash('cp -Rp "/Volumes/NO NAME/EFI/OC" backups-local/oc'),
    bash('cp x "$HOME/tmp/y"'), bash('cp x "$(git rev-parse --show-toplevel)/staging/"'), bash("rm -f /tmp/ryz-*"),
    bash("rm -rf build/*"), bash("echo x >! /tmp/x"), bash("f() { cp x /tmp/y; }; f"),
]


class GuardPaths(unittest.TestCase):
    def test_cases(self):
        for inp, expected, label in CASES:
            with self.subTest(label):
                p = run([PY, str(HOOK)], REPO, inp=json.dumps(inp))
                self.assertEqual(p.returncode, expected, "%s: %s" % (label, p.stderr.strip()))

    def test_bypass_matrix_blocks(self):
        for inp, label in BYPASS:
            with self.subTest(label):
                p = run([PY, str(HOOK)], REPO, inp=json.dumps(inp))
                self.assertEqual(p.returncode, 2, "%s: not blocked" % label)
                self.assertIn("[ryzentosh-guard]", p.stderr)
                self.assertNotIn("guard error", p.stderr, label)

    def test_still_allowed_corpus(self):
        for inp in ALLOWED:
            label = inp["tool_input"].get("command") or inp["tool_input"].get("file_path")
            with self.subTest(label):
                p = run([PY, str(HOOK)], REPO, inp=json.dumps(inp))
                self.assertEqual(p.returncode, 0, "%s: %s" % (label, p.stderr.strip()))

    def test_symlink_into_protected_root(self):
        # The link target need not exist: os.path.realpath follows the link text and appends the rest.
        t = tmpdir(self)
        for name, target in (("usb", "/Volumes/BIOS"), ("esp", "/boot/EFI")):
            os.symlink(target, str(t / name))
        cases = [bash("cp a %s/usb/EFI/OC/x" % t), bash("cd %s/usb && touch x" % t),
                 bash("echo x > %s/esp/OC/config.plist" % t), write("%s/usb/EFI/OC/config.plist" % t),
                 write("OC/config.plist", cwd=str(t / "esp")), bash("cd %s && cp a usb/x" % t)]
        for inp in cases:
            with self.subTest(json.dumps(inp["tool_input"])):
                p = run([PY, str(HOOK)], REPO, inp=json.dumps(inp))
                self.assertEqual(p.returncode, 2, p.stderr)
        p = run([PY, str(HOOK)], REPO, inp=json.dumps(bash("cd %s && touch plain" % t)))
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_efi_lock_marker_paths(self):
        # ADR-0011: EFI/OC.lock (+ its .tmp) are inside the EFI/OC* write boundary, reachable only through
        # tools/efi-lock and tools/efi-stage. A direct write is still blocked for every session; the block message is
        # the "only through tools/efi-stage" one, not "outside the writable ESP paths". EFI/BOOT stays "never allowed".
        for base in ("/Volumes/NO NAME", "/boot"):
            for name in ("EFI/OC.lock", "EFI/OC.lock.tmp"):
                for inp in (write("%s/%s" % (base, name)), bash("echo x > '%s/%s'" % (base, name)),
                            bash("rm -f '%s/%s'" % (base, name))):
                    with self.subTest(json.dumps(inp["tool_input"])):
                        p = run([PY, str(HOOK)], REPO, inp=json.dumps(inp))
                        self.assertEqual(p.returncode, 2, p.stderr)
                        self.assertIn("only through tools/efi-stage", p.stderr)
                        self.assertNotIn("outside the writable", p.stderr)
            p = run([PY, str(HOOK)], REPO, inp=json.dumps(write("%s/EFI/BOOT/BOOTX64.EFI" % base)))
            self.assertEqual(p.returncode, 2)
            self.assertIn("never allowed", p.stderr)
            # no history file was added to the allow-list (decision (d): history lives in the marker)
            p = run([PY, str(HOOK)], REPO, inp=json.dumps(write("%s/EFI/OC.history" % base)))
            self.assertEqual(p.returncode, 2)
            self.assertIn("outside the writable", p.stderr)
        p = run([PY, str(HOOK)], REPO, inp=json.dumps(write("/Volumes/BIOS/EFI/OC.lock")))
        self.assertEqual(p.returncode, 2)
        self.assertIn("known-good USB", p.stderr)
        for cmd in ("tools/efi-lock acquire --pr ownback/Ryzentosh#84 --reason x --install dev",
                    "tools/efi-lock status", "tools/efi-lock release --pr ownback/Ryzentosh#84",
                    "tools/efi-stage --rollback --apply --pr ownback/Ryzentosh#84 --install daily"):
            with self.subTest(cmd):
                p = run([PY, str(HOOK)], REPO, inp=json.dumps(bash(cmd)))
                self.assertEqual(p.returncode, 0, p.stderr)

    def test_promote_tool_allowed_direct_usb_copy_blocked(self):
        # ADR-0012: the USB is written only in-process by tools/efi-stage --promote; the guard logic is unchanged.
        for cmd in ("tools/efi-stage --promote --pr O/R#1",
                    "tools/efi-stage --promote --pr O/R#1 --apply",
                    "tools/efi-stage --promote --pr O/R#1 --daily-config ../Ryzentosh-EFI/EFI/OC/config.plist --apply",
                    "tools/efi-stage --promote --rollback --apply --pr O/R#1"):
            with self.subTest(cmd):
                p = run([PY, str(HOOK)], REPO, inp=json.dumps(bash(cmd)))
                self.assertEqual(p.returncode, 0, p.stderr)
        for inp in (bash("cp -R x /Volumes/BIOS/EFI/OC"), bash("cp -R x /run/media/someone/BIOS/EFI/OC"),
                    write("/Volumes/BIOS/EFI/KNOWN-GOOD.txt")):
            p = run([PY, str(HOOK)], REPO, inp=json.dumps(inp))
            self.assertEqual(p.returncode, 2, inp)
            self.assertIn("known-good USB", p.stderr)
            self.assertIn("only through tools/efi-stage --promote", p.stderr)
            self.assertNotIn("until a", p.stderr)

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

    def test_large_brace_words_are_linear(self):
        # Unbalanced or huge brace words once took ~47 s on a 40 KB argument; each must finish well under 5 s.
        import time
        for arg in ("{" * 40000, "{a," * 13000, "{a,b}" * 8000, "x{" * 20000 + "}"):
            with self.subTest(arg[:12]):
                t0 = time.monotonic()
                p = run([PY, str(HOOK)], REPO, inp=json.dumps(bash("touch /tmp/" + arg)))
                self.assertLess(time.monotonic() - t0, 5.0)  # was ~47 s when quadratic
                self.assertNotIn("guard error", p.stderr)

    def test_destructive_message_scopes_prefix(self):
        p = run([PY, str(HOOK)], REPO, inp=json.dumps(bash("diskutil " + "eraseVolume FAT32 X disk9s1")))
        self.assertEqual(p.returncode, 2)
        self.assertIn("never unlocks", p.stderr)


if __name__ == "__main__":
    unittest.main()
