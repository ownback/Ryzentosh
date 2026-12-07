#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause
"""Build, check and checksum a Ryzentosh release (0.1.0-alpha). Never uploads or tags anything.

  stage     assemble the zip tree from the RC tree, the release config and the docs (checks the RC tree digest)
  manifest  hash every staged file and write MANIFEST.json (checks coverage, privacy, licences, fetch pins)
  verify    re-hash a staged tree or an unzipped zip against MANIFEST.json
  zip       verify, then write a byte-reproducible zip (stored, sorted, fixed timestamp and modes)
  source    write a reproducible source archive of a git revision (GPL source offer assets)
  sums      write SHA256SUMS for the given files
  sha-tree  print the efi-stage style digest of an EFI/OC folder

Run it with `python3 -I`. Everything is standard library. The order is stage, manifest, verify, zip, source, sums:
see docs/Releases/0.1.0-alpha/CHECKSUMS.md.
"""
import argparse
import hashlib
import json
import os
import plistlib
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ZIP_TIME = (2026, 12, 7, 0, 0, 0)  # fixed: the zip must not depend on the build time
EXEC = {"prepare-config.py", "fetch-wireless.py"}
HERE = Path(__file__).resolve().parent
PRIVACY = [  # patterns that must not appear in any text file of the zip, nor in the printable strings of a binary
    (re.compile(r"/home/[a-z][\w.-]*"), "home path"),
    (re.compile(r"/Users/(?!runner\b)[A-Za-z][\w.-]*"), "user path"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "e-mail address"),
    (re.compile(r"\b[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}\b"), "MAC address"),
]
BINARY_PRIVACY = PRIVACY[:2]  # binaries: only paths (upstream CI paths `/Users/runner/...` are expected)
# third-party authors' addresses inside verbatim upstream copyright texts (LICENSES/*); not ours
PRIVACY_ALLOW = {"yaroshchuk2000@gmail.com", "gsomlo@gmail.com", "aquynh@gmail.com", "jloup@gzip.org",
                 "madler@alumni.caltech.edu", "press@helixcommunity.org"}
KERNEL_PATCHES_COMMENT = (
    "Pins the AMD_Vanilla kernel patches. AMD-OSX/AMD_Vanilla publishes no licence, so they are not in this zip: "
    "prepare-config.py downloads patches.plist at this commit, checks its SHA-256, sets the core count (edits) and puts "
    "the 25 patches in front of config.plist's own Kernel/Patch entry. See NOTES.md, install step 4."
)


def die(msg):
    sys.exit("release: " + msg)


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def files_of(root):
    root = Path(root)
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())


def tree_digest(oc_dir):
    """efi-stage style digest of an EFI/OC folder: sha256 of the sorted '<sha256>  <path>' lines."""
    oc = Path(oc_dir)
    lines = ["%s  %s\n" % (sha256(oc / r), r) for r in files_of(oc) if not Path(r).name.startswith("._")]
    return sha256_bytes("".join(lines).encode())


def load_components(path):
    return json.loads(Path(path).read_text())


def component_of(comps, rel):
    best, blen = None, -1
    for c in comps["components"]:
        for pref in c["paths"]:
            if (rel == pref or (pref.endswith("/") and rel.startswith(pref)) or rel.startswith(pref + "/")) and len(pref) > blen:
                best, blen = c, len(pref)
    return best


def fetch_module():
    return runpy.run_path(str(HERE / "fetch-wireless.py"))


def cmd_stage(a):
    comps = load_components(a.components)
    out = Path(a.out)
    if out.exists() and any(out.iterdir()):
        die("%s is not empty" % out)
    rc, efi, docs = Path(a.rc_tree), Path(a.efi_repo), Path(a.docs)
    want_tree = comps["inputs"]["rc_tree_sha_tree"]
    got_tree = tree_digest(rc / "EFI/OC")
    if got_tree != want_tree:
        die("the RC tree's EFI/OC digest is %s, components.json pins %s (the tree that ran the soak). If the tree changed, "
            "this is a new RC, not this release." % (got_tree, want_tree))
    if sha256(efi / "EFI/OC/config.plist") != a.config_sha256:
        die("release config sha256 is %s, expected %s" % (sha256(efi / "EFI/OC/config.plist"), a.config_sha256))
    r = subprocess.run([sys.executable, "-I", "release/overlay.py", "check", "release", "EFI/OC/config.plist"], cwd=efi)
    if r.returncode:
        die("overlay.py check release failed: the config is not the release config")
    oc_pin = next(c for c in comps["components"] if c["id"] == "opencorepkg")["source"]["archive_sha256"]
    oc_zip = Path(a.oc_zip).read_bytes()
    if sha256_bytes(oc_zip) != oc_pin:  # hash before opening it as a zip
        die("OpenCore zip sha256 mismatch (pinned %s)" % oc_pin)
    kp = (efi / "kernel-patches.json").read_bytes()
    if sha256_bytes(kp) != comps["inputs"]["kernel_patches_json_sha256"]:
        die("kernel-patches.json differs from the pinned EFI repo file")
    out.mkdir(parents=True, exist_ok=True)
    for rel in files_of(rc / "EFI"):
        dst = out / "EFI" / rel
        if rel == "OC/config.plist":
            continue  # the rc overlay config is bench-only; the release config replaces it
        if rel.startswith("OC/Kexts/MtkWireless"):
            continue  # not redistributed: the user fetches these with fetch-wireless.py (LICENSES.md section 3)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(rc / "EFI" / rel, dst)
    shutil.copyfile(efi / "EFI/OC/config.plist", out / "EFI/OC/config.plist")
    recipe = json.loads(kp)
    recipe.pop("local", None)  # a path into the control plane: meaningless to a user
    recipe["_comment"] = KERNEL_PATCHES_COMMENT
    (out / "kernel-patches.json").write_text(json.dumps(recipe, indent=2, ensure_ascii=False) + "\n")
    shutil.copyfile(efi / "release/prepare-config.py", out / "prepare-config.py")
    shutil.copyfile(efi / "LICENSE", out / "LICENSE")
    shutil.copyfile(HERE / "fetch-wireless.py", out / "fetch-wireless.py")
    with zipfile.ZipFile(__import__("io").BytesIO(oc_zip)) as z:
        (out / "EFI/BOOT").mkdir(parents=True, exist_ok=True)
        (out / "EFI/BOOT/BOOTx64.efi").write_bytes(z.read("X64/EFI/BOOT/BOOTx64.efi"))
        for name in ("OpenCore.efi", "Drivers/OpenRuntime.efi", "Drivers/OpenHfsPlus.efi", "Tools/OpenShell.efi"):
            if z.read("X64/EFI/OC/" + name) != (out / "EFI/OC" / name).read_bytes():
                die("%s differs from the OpenCorePkg 1.0.8 zip" % name)
    shutil.copyfile(docs / "NOTES.md", out / "NOTES.md")
    shutil.copyfile(docs / "LICENSES.md", out / "LICENSES.md")
    (out / "LICENSES").mkdir(exist_ok=True)
    for p in sorted((docs / "licenses").iterdir()):
        shutil.copyfile(p, out / "LICENSES" / p.name)
    print("staged %d files in %s; sha-tree of the staged EFI/OC: %s" % (len(files_of(out)), out, tree_digest(out / "EFI/OC")))


def strings_of(data, minlen=5):
    return re.findall(rb"[\x20-\x7e]{%d,}" % minlen, data)


def privacy_scan(root, rels):
    bad = []
    for rel in rels:
        data = (Path(root) / rel).read_bytes()
        if b"\0" in data[:4096]:  # binary: scan the printable strings for paths
            text, pats = b"\n".join(strings_of(data)).decode("ascii", "replace"), BINARY_PRIVACY
        else:
            text, pats = data.decode("utf8", "replace"), PRIVACY
        for rx, what in pats:
            for m in rx.finditer(text):
                if m.group(0) not in PRIVACY_ALLOW:
                    bad.append("%s: %s %r" % (rel, what, m.group(0)))
    return bad


def check_config(path):
    cfg = plistlib.loads(Path(path).read_bytes())
    g = cfg["PlatformInfo"]["Generic"]
    errs = []
    if g.get("SystemProductName") != "MacPro7,1":
        errs.append("SystemProductName is not MacPro7,1")
    if "PLACEHOLDER" not in g.get("SystemSerialNumber", "") or "PLACEHOLDER" not in g.get("MLB", ""):
        errs.append("SystemSerialNumber/MLB are not placeholders")
    if g.get("SystemUUID") != "00000000-0000-0000-0000-000000000000":
        errs.append("SystemUUID is not the zero placeholder")
    if g.get("ROM") not in (b"", bytes(6)):
        errs.append("ROM is not a placeholder")
    errs += fetch_module()["check_config"](path)  # the two fetched kexts' Kernel/Add entries match fetch-wireless.py
    return errs


def fetched_files(rc_tree):
    """The files fetch-wireless.py installs: pinned in the script, cross-checked against the soaked RC tree."""
    mod = fetch_module()
    out, errs = [], []
    for rel, (want, _) in sorted(mod["PINS"].items()):
        got = sha256(Path(rc_tree) / "EFI/OC/Kexts" / rel)
        if got != want:
            errs.append("fetch-wireless.py pin for %s is not the RC tree's file" % rel)
        out.append({"path": "EFI/OC/Kexts/" + rel, "sha256": want, "component": "mtkwireless-fetched"})
    return mod["URL"], mod["ZIP_SHA256"], out, errs


def cmd_manifest(a):
    comps = load_components(a.components)
    root = Path(a.stage)
    rels = [r for r in files_of(root) if r != "MANIFEST.json"]
    errs = check_config(root / "EFI/OC/config.plist") + privacy_scan(root, rels)
    furl, fzip, ffiles, ferrs = fetched_files(a.rc_tree)
    errs += ferrs
    if any("MtkWireless" in r for r in rels):
        errs.append("a MtkWireless file is inside the zip tree; it must be fetched, not shipped")
    entries = []
    for rel in rels:
        c = component_of(comps, rel)
        if c is None:
            errs.append("%s belongs to no component" % rel)
            continue
        entries.append({"path": rel, "size": (root / rel).stat().st_size, "sha256": sha256(root / rel),
                        "component": c["id"], "licence": c["licence"]})
    for c in comps["components"]:
        for lf in c["licence_files"]:
            if "LICENSES/" + lf not in rels:
                errs.append("component %s names licence file %s, not in the zip" % (c["id"], lf))
    if errs:
        die("manifest not written:\n  " + "\n  ".join(errs))
    manifest = {
        "release": comps["release"],
        "stage": "alpha",
        "zip_root": comps["zip_root"],
        "target": {"board": "ASUS ROG STRIX B650E-I (BIOS 4005)", "cpu": "Ryzen 9 7900X3D", "macos": "26.7.1 (25G241)",
                   "opencore": "1.0.8", "smbios_model": "MacPro7,1", "sip": "enabled", "secure_boot_model": "Default (j160)"},
        "inputs": comps["inputs"],
        "note": "MANIFEST.json lists every other file of the zip. Its own sha256 is in SHA256SUMS.",
        "components": [{k: c[k] for k in c if k in ("id", "name", "version", "licence", "source", "distribution", "source_offer", "note")}
                       for c in comps["components"]],
        "fetched_at_install": {"tool": "fetch-wireless.py", "archive": furl, "archive_sha256": fzip, "files": ffiles,
                               "note": "Not in the zip. The user's copy must match these hashes; the script checks them."},
        "files": entries,
    }
    Path(a.out).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    print("MANIFEST.json: %d files, %d components" % (len(entries), len(comps["components"])))


def verify_tree(stage, manifest_path):
    root = Path(stage)
    man = json.loads(Path(manifest_path).read_text())
    want = {f["path"]: f for f in man["files"]}
    have = set(r for r in files_of(root) if r != "MANIFEST.json")
    bad = ["missing: " + p for p in sorted(set(want) - have)] + ["unlisted: " + p for p in sorted(have - set(want))]
    for p in sorted(set(want) & have):
        if sha256(root / p) != want[p]["sha256"]:
            bad.append("sha256 differs: " + p)
    return bad, len(want)


def cmd_verify(a):
    bad, n = verify_tree(a.stage, a.manifest)
    if bad:
        die("verify failed:\n  " + "\n  ".join(bad))
    print("verify ok: %d files match %s" % (n, a.manifest))


def cmd_zip(a):
    root, comps = Path(a.stage), load_components(a.components)
    if not (root / "MANIFEST.json").is_file():
        die("%s has no MANIFEST.json: copy the committed manifest into the stage first" % root)
    if (root / "MANIFEST.json").read_bytes() != Path(a.manifest).read_bytes():
        die("%s/MANIFEST.json is not the committed manifest %s" % (root, a.manifest))
    bad, n = verify_tree(root, a.manifest)
    if bad:
        die("refusing to zip, the stage does not match the manifest:\n  " + "\n  ".join(bad))
    top = comps["zip_root"]
    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_STORED) as z:
        for rel in files_of(root):  # sorted, so the byte stream is the same on every run
            zi = zipfile.ZipInfo(top + "/" + rel, ZIP_TIME)
            zi.compress_type = zipfile.ZIP_STORED
            zi.create_system = 3
            zi.external_attr = ((0o100755 if Path(rel).name in EXEC else 0o100644) << 16)
            z.writestr(zi, (root / rel).read_bytes())
    print("%s  %s" % (sha256(a.out), a.out))


def cmd_source(a):
    tmp = tempfile.NamedTemporaryFile(dir=os.path.dirname(os.path.abspath(a.out)), delete=False, suffix=".part")
    try:
        p1 = subprocess.Popen(["git", "-C", a.repo, "archive", "--format=tar", "--prefix=" + a.prefix + "/", a.rev],
                              stdout=subprocess.PIPE)
        p2 = subprocess.run(["gzip", "-n", "-9"], stdin=p1.stdout, stdout=tmp)
        if p1.wait() or p2.returncode:
            die("git archive failed (bad repo or revision?)")
        tmp.close()
        os.chmod(tmp.name, 0o644)
        os.replace(tmp.name, a.out)
    finally:
        tmp.close()
        if os.path.exists(tmp.name):
            os.unlink(tmp.name)
    print("%s  %s" % (sha256(a.out), a.out))


def cmd_sums(a):
    lines = ["%s  %s" % (sha256(f), os.path.basename(f)) for f in a.files]
    Path(a.out).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def cmd_sha_tree(a):
    print(tree_digest(a.oc_dir))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("stage")
    s.add_argument("--out", required=True)
    s.add_argument("--components", required=True)
    s.add_argument("--rc-tree", required=True, help="Ryzentosh-EFI temp/rc-a (the tree that ran the soak; its digest is pinned)")
    s.add_argument("--efi-repo", required=True, help="a Ryzentosh-EFI checkout at the release commit (release config, prepare-config.py)")
    s.add_argument("--oc-zip", required=True, help="OpenCore-1.0.8-RELEASE.zip")
    s.add_argument("--docs", required=True, help="docs/Releases/0.1.0-alpha")
    s.add_argument("--config-sha256", required=True)
    s.set_defaults(f=cmd_stage)
    m = sp.add_parser("manifest")
    m.add_argument("--stage", required=True)
    m.add_argument("--components", required=True)
    m.add_argument("--out", required=True)
    m.add_argument("--rc-tree", required=True, help="Ryzentosh-EFI temp/rc-a: cross-checks the pins in fetch-wireless.py")
    m.set_defaults(f=cmd_manifest)
    v = sp.add_parser("verify")
    v.add_argument("--stage", required=True)
    v.add_argument("--manifest", required=True)
    v.set_defaults(f=cmd_verify)
    z = sp.add_parser("zip")
    z.add_argument("--stage", required=True)
    z.add_argument("--manifest", required=True, help="the committed MANIFEST.json (must equal STAGE/MANIFEST.json)")
    z.add_argument("--components", required=True)
    z.add_argument("--out", required=True)
    z.set_defaults(f=cmd_zip)
    so = sp.add_parser("source")
    so.add_argument("--repo", required=True)
    so.add_argument("--rev", required=True)
    so.add_argument("--prefix", required=True)
    so.add_argument("--out", required=True)
    so.set_defaults(f=cmd_source)
    su = sp.add_parser("sums")
    su.add_argument("--out", required=True)
    su.add_argument("files", nargs="+")
    su.set_defaults(f=cmd_sums)
    st = sp.add_parser("sha-tree")
    st.add_argument("oc_dir")
    st.set_defaults(f=cmd_sha_tree)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
