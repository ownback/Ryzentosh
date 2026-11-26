#!/usr/bin/python3
"""Ryzentosh hardware inventory. Re-runnable.

Raw dumps (may contain identity data) go to .private/inventory/<date>/.
Sanitized outputs go to docs/Hardware/DEVICE_INVENTORY.md and .agents/state/machine-state.yaml.
Never writes serials, UUIDs, MAC addresses or SMBIOS identity into the sanitized outputs.
"""
import datetime
import os
import plistlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TODAY = datetime.date.today().isoformat()
RAW = ROOT / ".private/inventory" / TODAY
RAW.mkdir(parents=True, exist_ok=True)

IDENTITY = re.compile(r"serial|uuid|mac.?address|ethernet.?address|IOMACAddress|board-id|MLB|\bROM\b|platform-uuid", re.I)


def run(cmd, raw_name=None, binary=False):
    p = subprocess.run(cmd, capture_output=True, timeout=120)
    if raw_name:
        (RAW / raw_name).write_bytes(p.stdout)
    return p.stdout if binary else p.stdout.decode("utf-8", "replace")


def le_hex(b, n=2):
    if not isinstance(b, (bytes, bytearray)) or not b:
        return None
    return "%0*x" % (n * 2, int.from_bytes(bytes(b[:n]), "little"))


def ioreg_class(cls, raw):
    data = run(["ioreg", "-a", "-r", "-c", cls, "-d", "1", "-w0"], raw, binary=True)
    try:
        return plistlib.loads(data) if data.strip() else []
    except Exception:
        return []


PCI_CLASS = {0x03: "display", 0x02: "network", 0x01: "storage", 0x04: "multimedia", 0x0c: "serial-bus", 0x06: "bridge",
             0x08: "system", 0x10: "crypto", 0x11: "signal-proc", 0x13: "non-essential", 0x12: "processing-accel"}


def pci_devices():
    out = []
    for d in ioreg_class("IOPCIDevice", "ioreg-pci.plist"):
        cc = d.get("class-code")
        ccv = int.from_bytes(bytes(cc[:4]), "little") if isinstance(cc, (bytes, bytearray)) else 0
        out.append({
            "vendor": le_hex(d.get("vendor-id")), "device": le_hex(d.get("device-id")),
            "subsys_vendor": le_hex(d.get("subsystem-vendor-id")), "subsys": le_hex(d.get("subsystem-id")),
            "rev": le_hex(d.get("revision-id"), 1), "class": PCI_CLASS.get(ccv >> 16, "0x%06x" % ccv),
            "name": d.get("IOName", ""), "location": d.get("pcidebug", ""),
            "acpi_path": (d.get("acpi-path") or "").split("/")[-1] if d.get("acpi-path") else "",
            "driver_bound": bool(d.get("IOChildIndex") is not None),
        })
    return out


def usb_devices():
    out = []
    for d in ioreg_class("IOUSBHostDevice", "ioreg-usb.plist"):
        out.append({"vid": "%04x" % d.get("idVendor", 0), "pid": "%04x" % d.get("idProduct", 0),
                    "product": d.get("USB Product Name") or d.get("kUSBProductString", ""),
                    "vendor": d.get("USB Vendor Name") or d.get("kUSBVendorString", ""),
                    "speed": d.get("Device Speed") or d.get("UsbDeviceSpeed", "")})
    return out


def edids():
    txt = run(["ioreg", "-l", "-w0"], "ioreg-full.txt")
    res = []
    for m in re.finditer(r'"(?:IODisplayEDID|EDID)" = <([0-9a-f]+)>', txt):
        e = bytes.fromhex(m.group(1))
        if len(e) < 128 or e[:8] != b"\x00\xff\xff\xff\xff\xff\xff\x00":
            continue
        mfg = int.from_bytes(e[8:10], "big")
        pnp = "".join(chr(((mfg >> s) & 0x1f) + 64) for s in (10, 5, 0))
        prod = "%04x" % int.from_bytes(e[10:12], "little")
        name = ""
        for i in range(54, 126, 18):
            if e[i:i + 3] == b"\x00\x00\x00" and e[i + 3] == 0xFC:
                name = e[i + 5:i + 18].split(b"\x0a")[0].decode("ascii", "replace").strip()
        (RAW / ("edid-%s-%s.bin" % (pnp, prod))).write_bytes(e)
        res.append({"pnp": pnp, "product_code": prod, "name": name, "edid_version": "%d.%d" % (e[18], e[19]),
                    "extensions": e[126], "bytes": len(e)})
    uniq = {(r["pnp"], r["product_code"], r["bytes"]): r for r in res}
    return list(uniq.values())


def kv(cmd):
    return run(cmd).strip()


def main():
    sw = {"product": kv(["sw_vers", "-productVersion"]), "build": kv(["sw_vers", "-buildVersion"]),
          "kernel": kv(["uname", "-v"]).split(";")[0]}
    cpu = {"brand": kv(["sysctl", "-n", "machdep.cpu.brand_string"]), "cores": kv(["sysctl", "-n", "hw.physicalcpu"]),
           "threads": kv(["sysctl", "-n", "hw.logicalcpu"]), "family": kv(["sysctl", "-n", "machdep.cpu.family"]),
           "model": kv(["sysctl", "-n", "machdep.cpu.model"]), "features": kv(["sysctl", "-n", "machdep.cpu.features"])}
    mem_gb = int(kv(["sysctl", "-n", "hw.memsize"]) or 0) // (1 << 30)
    nv = {}
    for var in ("4D1FDA02-38C7-4A6A-9CC6-4BCCA8B30102:opencore-version", "csr-active-config", "boot-args"):
        v = kv(["nvram", var]).split("\t", 1)
        nv[var.split(":")[-1]] = v[1] if len(v) > 1 else None
    run(["kmutil", "showloaded", "--list-only", "--variant-suffix", "release"], "kmutil-showloaded.txt")
    third = sorted(set(re.findall(r"\b((?!com\.apple)[a-z0-9-]+\.[A-Za-z0-9_.-]+)\s+\(", run(["kmutil", "showloaded", "--list-only"]))))
    pmset = run(["pmset", "-g"], "pmset.txt")
    for t in ("SPDisplaysDataType", "SPNVMeDataType", "SPMemoryDataType", "SPAudioDataType", "SPBluetoothDataType",
              "SPAirPortDataType", "SPEthernetDataType", "SPHardwareDataType", "SPUSBHostDataType"):
        run(["system_profiler", "-json", t], "sp-%s.json" % t)
    pci, usb, disp = pci_devices(), usb_devices(), edids()

    def is_ident(s):
        return bool(IDENTITY.search(str(s)))

    md = ["# Device inventory", "",
          "Generated by `tools/inventory.py` on %s from the live machine. Sanitized: no serials, UUIDs, MACs or SMBIOS identity. "
          "Raw dumps are in `.private/inventory/%s/` (never committed)." % (TODAY, TODAY), "",
          "## System", "", "| Item | Value |", "|---|---|",
          "| macOS | %s (%s) |" % (sw["product"], sw["build"]), "| Kernel | %s |" % sw["kernel"],
          "| CPU | %s, %s cores / %s threads (family %s, model %s) |" % (cpu["brand"], cpu["cores"], cpu["threads"], cpu["family"], cpu["model"]),
          "| RAM | %d GiB |" % mem_gb,
          "| OpenCore | %s |" % nv.get("opencore-version"), "| csr-active-config | `%s` |" % nv.get("csr-active-config"),
          "| boot-args | `%s` |" % nv.get("boot-args"), "",
          "## PCI devices", "", "| Vendor:Device | Subsystem | Rev | Class | IOName | Location | ACPI |", "|---|---|---|---|---|---|---|"]
    for d in sorted(pci, key=lambda x: x["location"]):
        md.append("| `%s:%s` | `%s:%s` | %s | %s | %s | %s | %s |" % (d["vendor"], d["device"], d["subsys_vendor"], d["subsys"],
                                                                 d["rev"], d["class"], d["name"], d["location"], d["acpi_path"]))
    md += ["", "## USB devices", "", "| VID:PID | Vendor | Product | Speed |", "|---|---|---|---|"]
    for u in usb:
        md.append("| `%s:%s` | %s | %s | %s |" % (u["vid"], u["pid"], u["vendor"], u["product"], u["speed"]))
    md += ["", "## Displays (EDID)", "", "| PNP | Product code | Name | EDID | Ext blocks |", "|---|---|---|---|---|"]
    for e in disp:
        md.append("| %s | `%s` | %s | %s | %d |" % (e["pnp"], e["product_code"], e["name"], e["edid_version"], e["extensions"]))
    md += ["", "## Third-party kexts loaded", ""] + ["- `%s`" % k for k in third if not is_ident(k)]
    md += ["", "## Power (pmset -g)", "", "```", "\n".join(l for l in pmset.splitlines() if not is_ident(l)).strip(), "```", ""]
    (ROOT / "docs/Hardware/DEVICE_INVENTORY.md").write_text("\n".join(md))

    y = ["# Generated by tools/inventory.py on %s. Sanitized." % TODAY, "macos: {product: '%s', build: '%s'}" % (sw["product"], sw["build"]),
         "cpu: {brand: '%s', cores: %s, threads: %s}" % (cpu["brand"], cpu["cores"], cpu["threads"]), "ram_gib: %d" % mem_gb,
         "opencore: '%s'" % nv.get("opencore-version"), "csr_active_config: '%s'" % nv.get("csr-active-config"),
         "boot_args: '%s'" % nv.get("boot-args"), "pci:"]
    for d in pci:
        if d["class"] in ("display", "network", "storage", "multimedia", "serial-bus"):
            y.append("  - {id: '%s:%s', subsys: '%s:%s', rev: '%s', class: %s, location: '%s'}" % (
                d["vendor"], d["device"], d["subsys_vendor"], d["subsys"], d["rev"], d["class"], d["location"]))
    y.append("usb:")
    for u in usb:
        y.append("  - {id: '%s:%s', product: '%s'}" % (u["vid"], u["pid"], str(u["product"]).replace("'", "")))
    y.append("displays:")
    for e in disp:
        y.append("  - {pnp: %s, product_code: '%s', name: '%s'}" % (e["pnp"], e["product_code"], e["name"]))
    (ROOT / ".agents/state/machine-state.yaml").write_text("\n".join(y) + "\n")
    print("inventory: %d PCI, %d USB, %d displays; raw in %s" % (len(pci), len(usb), len(disp), RAW))


if __name__ == "__main__":
    sys.exit(main())
