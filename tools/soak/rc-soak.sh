#!/bin/sh
# RC soak sampler (release 0.1, Ryzentosh-EFI#37). Runs on the dev bench as the logged-in user, no sudo.
# Read-only except for its own log directory. One sample per call; the loop mode samples every INTERVAL seconds.
#   sh rc-soak.sh sample              # one sample, appended to $OUT/samples.log
#   nohup sh rc-soak.sh loop 1800 >/dev/null 2>&1 &
# Each sample is one block starting with "=== <UTC time>". Pass rules (judged by the PR thread's tester):
#   boottime constant (an unexpected reboot = panic signal under csr 0 + DisableVariableWrite), boot state and kext set
#   unchanged, no new panic/crash/hang reports, WindowServer pid constant, Wi-Fi associated, BT on, usbmap ok, CPU
#   p-checks 0 failed. Identity data is never printed: no MACs, serials, SSIDs or addresses.
set -u
OUT="$HOME/rc-soak"
PLAT="$HOME/e1-tests/plat"          # RyzentoshPlatform v0.1.0-rc1 tools (usbmap.py)
PCHK="$HOME/e1-tests/pc/tools/pcheck/p-checks.sh"   # RyzentoshCPU 99fb2dd
mkdir -p "$OUT" && chmod 700 "$OUT"

sample() {
  {
    echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "boottime: $(sysctl -n kern.boottime | sed -E 's/^\{ sec = ([0-9]+),.*/\1/')"
    echo "uptime: $(uptime | sed -E 's/^ *//')"
    echo "last-reboot-lines: $(last reboot | grep -c '^reboot')"
    echo "bootargs: $(sysctl -n kern.bootargs)"
    echo "nvram-bootargs: $(nvram boot-args 2>/dev/null | cut -f2)"
    echo "csr: $(csrutil status | head -1 | sed 's/.*status: //')"
    echo "sbpolicy: $(nvram 94B73556-2197-4702-82A8-3E1337DAFBFB:AppleSecureBootPolicy 2>/dev/null | cut -f2)"
    echo "auxkc: $(shasum -a 256 /Library/KernelCollections/AuxiliaryKernelExtensions.kc | cut -c1-16)"
    echo "kexts: $(kmutil showloaded --list-only 2>/dev/null | grep -vi com.apple | grep -oE '(as|com|org)\.[A-Za-z0-9.-]+' | sort | tr '\n' ' ')"
    echo "windowserver-pid: $(pgrep -x WindowServer | head -1)"
    echo "reports-since-boot: $(find /Library/Logs/DiagnosticReports "$HOME/Library/Logs/DiagnosticReports" -type f -newer /var/run/bootstrap.pid 2>/dev/null | grep -vE 'shutdown_stall' | sed 's|.*/||' | tr '\n' ' ')"
    echo "panic-files: $(ls /Library/Logs/DiagnosticReports 2>/dev/null | grep -ci panic)"
    echo "wifi-active: $(ifconfig en1 2>/dev/null | grep -c 'status: active')"
    gw=$(route -n get default 2>/dev/null | awk '/gateway:/{print $2}')
    if [ -n "$gw" ]; then echo "gw-ping: $(ping -c 10 -i 0.5 -q "$gw" 2>/dev/null | grep -oE '[0-9.]+% packet loss')"; else echo "gw-ping: no default route"; fi
    echo "inet-ping: $(ping -c 3 -q 1.1.1.1 2>/dev/null | grep -oE '[0-9.]+% packet loss')"
    echo "bt: $(system_profiler SPBluetoothDataType 2>/dev/null | grep -m1 'State:' | sed 's/.*State: //')"
    echo "display-sleep-preventer: $(pmset -g assertions | grep -c 'Display_boot')"
    echo "usbmap: $(cd "$PLAT" 2>/dev/null && python3 -I tools/usbmap.py verify-live 2>&1 | tail -1)"
    echo "cpu: $(PCHECK_NO_LOAD=1 sh "$PCHK" 2>&1 | grep -E 'P4 idle:|summary' | tr '\n' ' ')"
    echo "nvme-internal: $(diskutil info / 2>/dev/null | grep -c 'Device Location: *Internal')"
    echo "mem-pressure: $(memory_pressure 2>/dev/null | grep -oE 'free percentage: [0-9]+%')"
    echo "swap: $(sysctl -n vm.swapusage)"
    echo "disk-free: $(df -h / | awk 'NR==2{print $4}')"
    echo "klog-errors-30m: $(/usr/bin/log show --last 30m --style compact --predicate 'process == "kernel" AND (eventMessage CONTAINS[c] "IONVMe" OR eventMessage CONTAINS[c] "IOPCI" OR eventMessage CONTAINS[c] "MtkWireless" OR eventMessage CONTAINS[c] "hang" OR eventMessage CONTAINS[c] "timeout")' 2>/dev/null | grep -viE 'chang(e|ing)|log show|awdl' | grep -ciE 'error|fail|timeout|reset|hang')"
  } >> "$OUT/samples.log" 2>&1
}

case "${1:-sample}" in
  sample) sample ;;
  loop)   iv="${2:-1800}"; echo $$ > "$OUT/loop.pid"; while :; do sample; sleep "$iv"; done ;;
  *)      echo "usage: rc-soak.sh sample | loop [seconds]" >&2; exit 2 ;;
esac
