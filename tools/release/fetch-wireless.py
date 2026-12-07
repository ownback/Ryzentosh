#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause
# Copyright (c) 2026 ownback and the Ryzentosh contributors.
"""Fetch the Wi-Fi and Bluetooth kexts for the MediaTek MT7922 card. The user runs this once, before the first boot.

The Ryzentosh 0.1.0-alpha zip does not contain MtkWirelessWifi.kext or MtkWirelessBT.kext. They are third-party
(Dino-VN/MtkWireless 1.1.3, GPL-2.0-only and GPL-3.0-only) and embed MediaTek firmware that is only redistributable under
MediaTek's own licence, so the zip leaves redistribution to the upstream project. config.plist already lists both kexts
in Kernel/Add. Run this BEFORE the first boot, on the unzipped folder, before copying anything to an EFI partition.

If the kexts are missing, OpenCore 1.0.8 skips them: with the shipped config (Misc/Debug/Target 0) silently, and the Mac
has no Wi-Fi or Bluetooth. WARNING: if you turn on OpenCore logging while the two kexts are missing (Target with bit 0
set), the shipped HaltLevel 0x80000000 makes OpenCore stop with "Halting on critical error". Run this script first, or
disable the two Kernel/Add entries.

  python3 fetch-wireless.py EFI/OC/Kexts --download
  python3 fetch-wireless.py EFI/OC/Kexts --zip MtkWireless-1.1.3-RELEASE.zip     # a copy you downloaded yourself

It downloads the upstream release zip, checks its SHA-256, checks the SHA-256 of every file it copies, and writes
the two kexts into the folder you name. It refuses to overwrite anything. It also reads the config.plist next to the Kexts
folder (EFI/OC/config.plist, or --config) and refuses if that config's Kernel/Add entries for the two kexts do not name
exactly the paths this script installs (BundlePath, ExecutablePath, PlistPath).
Source: https://github.com/Dino-VN/MtkWireless/tree/v1.1.3 (commit 424f976f85b606f6b73b05e9a1f3db6c9c0fa30c).
"""
import argparse
import hashlib
import io
import plistlib
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://github.com/Dino-VN/MtkWireless/releases/download/v1.1.3/MtkWireless-1.1.3-RELEASE.zip"
ZIP_SHA256 = "1e6a2403a58ea630521b77f9d054e67d9a078f6188d9d1eee532a78d0ddaf65b"
TOP = "MtkWireless-1.1.3-RELEASE/"
# path inside the kext folder -> (sha256, executable)
PINS = {
    "MtkWirelessWifi.kext/Contents/Info.plist": ("f811e70604d416ab7abf63c7eba250d61556d098ca7a7852e9b798632607191a", False),
    "MtkWirelessWifi.kext/Contents/MacOS/MtkWirelessWifi": ("e7ec7308231027fda4c368e6f83bf067ffc02fee8677da53fca21f29b08a397d", True),
    "MtkWirelessBT.kext/Contents/Info.plist": ("3b753e1c623952f77425102dfeec4e6c2ee52098f8c5188a9d992f40f6612676", False),
    "MtkWirelessBT.kext/Contents/MacOS/MtkWirelessBT": ("745088f189cc4a1ae29c3987ad7bb947f194f02a60c762f19745b2cbdba1c8c3", True),
    "MtkWirelessBT.kext/Contents/Resources/google-libsbc-LICENSE.txt": ("cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30", False),
    "MtkWirelessBT.kext/Contents/Resources/google-libsbc-NOTICE.txt": ("0d35853326ead63533d124c9cf3c4098dd718bc5f82aa76386fff2dd39b120d9", False),
}


# what the shipped config.plist's Kernel/Add must say for each kext: bundle -> (ExecutablePath, PlistPath)
EXPECT = {
    "MtkWirelessWifi.kext": ("Contents/MacOS/MtkWirelessWifi", "Contents/Info.plist"),
    "MtkWirelessBT.kext": ("Contents/MacOS/MtkWirelessBT", "Contents/Info.plist"),
}


def check_config(path):
    """Return a list of problems; an empty list means config.plist's Kernel/Add matches what we install."""
    try:
        cfg = plistlib.loads(Path(path).read_bytes())
    except OSError as e:
        return ["cannot read %s (%s); pass --config" % (path, e)]
    add = {e.get("BundlePath"): e for e in cfg.get("Kernel", {}).get("Add", [])}
    bad = []
    for bundle, (exe, plist) in EXPECT.items():
        e = add.get(bundle)
        if e is None:
            bad.append("Kernel/Add has no entry with BundlePath %s" % bundle)
        elif (e.get("ExecutablePath"), e.get("PlistPath")) != (exe, plist):
            bad.append("Kernel/Add %s names %r / %r, this script installs %r / %r"
                       % (bundle, e.get("ExecutablePath"), e.get("PlistPath"), exe, plist))
    return bad


def die(msg):
    sys.exit("fetch-wireless: " + msg)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("kexts_dir", help="EFI/OC/Kexts of the unzipped release")
    ap.add_argument("--download", action="store_true", help="download the upstream release zip")
    ap.add_argument("--zip", help="a local copy of MtkWireless-1.1.3-RELEASE.zip (checked against the pinned SHA-256)")
    ap.add_argument("--config", help="config.plist to check (default: ../config.plist next to the Kexts folder)")
    a = ap.parse_args()
    if a.zip and a.download:
        die("give --download or --zip, not both")
    dest = Path(a.kexts_dir)
    if not dest.is_dir():
        die("%s is not a folder" % dest)
    problems = check_config(a.config or dest.resolve().parent / "config.plist")
    if problems:
        die("config.plist does not match what this script installs:\n  " + "\n  ".join(problems))
    if a.zip:
        data = Path(a.zip).read_bytes()
    elif a.download:
        print("downloading " + URL)
        with urllib.request.urlopen(URL, timeout=120) as r:
            data = r.read()
    else:
        die("give --download or --zip <file>")
    got = hashlib.sha256(data).hexdigest()
    if got != ZIP_SHA256:
        die("the zip's SHA-256 is %s, expected %s. Refusing." % (got, ZIP_SHA256))
    clash = [p for p in PINS if (dest / p.split("/")[0]).exists()]
    if clash:
        die("%s already exists; remove it first (this script never overwrites)" % ", ".join(sorted({p.split('/')[0] for p in clash})))
    z = zipfile.ZipFile(io.BytesIO(data))
    blobs = {}
    for rel, (want, _) in PINS.items():
        blob = z.read(TOP + rel)  # exact member names only: no extraction of anything else
        if hashlib.sha256(blob).hexdigest() != want:
            die("%s differs from the pinned SHA-256. Refusing." % rel)
        blobs[rel] = blob
    for rel, blob in blobs.items():
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(blob)
        out.chmod(0o755 if PINS[rel][1] else 0o644)
    print("wrote MtkWirelessWifi.kext and MtkWirelessBT.kext (%d files) to %s" % (len(blobs), dest))
    print("Licences: the Wi-Fi kext is GPL-2.0-only, the Bluetooth kext GPL-3.0-only. The MediaTek firmware inside both is under")
    print("MediaTek's own licence (linux-firmware LICENCE.mediatek), not the GPL. Source: https://github.com/Dino-VN/MtkWireless/tree/v1.1.3")


if __name__ == "__main__":
    main()
