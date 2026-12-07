# Checksums plan: 0.1.0-alpha

Nothing here uploads, tags or publishes. `tools/release/release.py` only reads local files and writes local files. Publishing (`gh release create`) is a separate step that needs the owner's OK after the soak.

## What gets a checksum
| Release asset | Built by | Reproducible? |
|---|---|---|
| `Ryzentosh-0.1.0-alpha.zip` | `release.py zip` | yes: stored (no compression), sorted names, fixed timestamp (2026-12-07 00:00:00), fixed modes (0644, 0755 for `prepare-config.py` and `fetch-wireless.py`). Two builds of the same stage tree gave the same bytes (verified 2026-12-07) |
| `MANIFEST.json` | `release.py manifest` | yes: sorted, no timestamps. It is also inside the zip |
| `NVMeFix-1.1.3-source.tar.gz`, `BrcmPatchRAM-2.7.2-source.tar.gz` (GPL source offer, `LICENSES.md` section 2; no MtkWireless archive, because MtkWireless is fetched, not shipped) | `release.py source` = `git archive` of the pinned commit piped to `gzip -n -9`, written to a temporary file first so a bad revision leaves nothing behind | yes with GNU gzip (two runs identical). A different gzip build may give other bytes; the published `SHA256SUMS` is the record of what was uploaded |
| `SHA256SUMS` | `release.py sums` | text file, one `sha256  name` line per asset above |

`SHA256SUMS` covers the zip, `MANIFEST.json` and the two source archives. It is the only place the zip's own hash is written; the zip cannot contain it.

## The build, in order
All commands run from the control-plane checkout with `python3 -I`. Inputs are pinned in `components.json` (`inputs`).

1. **Freeze the inputs.** Done for 0.1.0-alpha: Ryzentosh-EFI PR #37 is squash-merged as `cacd04d73383dafd4142cf2a71597c4d35aaa757` (tree `7d282c60…`, `EFI/OC/config.plist` sha256 `2a03d962…`), written into `components.json` `inputs.efi_commit`. The soak ran 12 h 27 min (the owner ended it early), and the release config (with the picker `Timeout` 0) was booted afterwards. Check out the EFI repo at that commit (for example `git archive cacd04d… | tar -x -C EFI-AT-COMMIT`) and pass it as `--efi-repo`. The RC tree `temp/rc-a` must still have `sha_tree` `1edbb245bb53657e9192c0454272c6e6ce99295330d3fddaf4627c15f10c8d7f` (the tree that ran the soak). If anything in the tree or the config changed after the soak, the release is a new RC, not this one.
2. **Stage.**
   ```
   python3 -I tools/release/release.py stage --out STAGE --components docs/Releases/0.1.0-alpha/components.json --rc-tree Ryzentosh-EFI/temp/rc-a --efi-repo EFI-AT-COMMIT \
       --oc-zip OpenCore-1.0.8-RELEASE.zip --docs docs/Releases/0.1.0-alpha \
       --config-sha256 2a03d962a05eb6eaf88864d7fbabadb12c15caea849e046e0e0f746ce586e2cd
   ```
   The stage step first checks that the RC tree's `EFI/OC` has the pinned `sha_tree` (`inputs.rc_tree_sha_tree`), so a tree that changed after the soak cannot be staged. It leaves out `EFI/OC/Kexts/MtkWireless*` (fetched by the user), copies `tools/release/fetch-wireless.py` into the zip, and writes a user-facing `kernel-patches.json` (the EFI repo file with the control-plane `local` path dropped and a new `_comment`; `source` and `edits` unchanged; the EFI file's hash is pinned). It refuses unless `overlay.py check release` passes on the config (so the rc overlay cannot ship), the config hash matches, the OpenCore zip is the pinned one (hashed before it is opened), and the four OpenCore files in the RC tree equal the zip's. The RC overlay `config.plist` of `rc-a` is dropped and the release config is used.
3. **Manifest.** `python3 -I tools/release/release.py manifest --stage STAGE --components docs/Releases/0.1.0-alpha/components.json --out docs/Releases/0.1.0-alpha/MANIFEST.json --rc-tree Ryzentosh-EFI/temp/rc-a` (**mandatory**). It fails if the pins in `fetch-wireless.py` are not the RC tree's MtkWireless files, a MtkWireless file is inside the zip tree, or if any file belongs to no component, a component names a licence file that is not in the zip, `config.plist` carries a real identity (model must be MacPro7,1, serial/MLB placeholders, zero UUID, empty ROM), or any text file contains a home path, user path, e-mail address or MAC address, or the printable strings of any binary contain `/home/…` or a `/Users/…` path other than the upstream CI's `/Users/runner/…`. Commit the manifest; copy it into `STAGE/MANIFEST.json`.
4. **Verify.** `python3 -I tools/release/release.py verify --stage STAGE --manifest docs/Releases/0.1.0-alpha/MANIFEST.json` (and again after unzipping the built zip, which checks the final bytes).
5. **Zip.** `python3 -I tools/release/release.py zip --stage STAGE --manifest docs/Releases/0.1.0-alpha/MANIFEST.json --components docs/Releases/0.1.0-alpha/components.json --out Ryzentosh-0.1.0-alpha.zip`. It refuses unless `STAGE/MANIFEST.json` is the committed manifest and every staged file matches it (it runs the verify step itself). Run it twice and `cmp` the results.
6. **Source archives.** One `release.py source --repo REPO --rev COMMIT --prefix NAME --out FILE` per row of `LICENSES.md` section 2.
7. **SHA256SUMS.** `python3 -I tools/release/release.py sums --out SHA256SUMS Ryzentosh-0.1.0-alpha.zip MANIFEST.json NVMeFix-1.1.3-source.tar.gz BrcmPatchRAM-2.7.2-source.tar.gz`.
8. **Publish record.** The release description quotes the zip's SHA-256 and the efi-stage `sha_tree` of the staged `EFI/OC` (`release.py sha-tree STAGE/EFI/OC`, the same digest as `tools/efi-stage`'s `sha_tree`), and links `SHA256SUMS`. The `sha_tree` of the release tree is **not** the soaked tree's `1edbb245…`: the config differs (release vs rc overlay) and `BOOTx64.efi` sits outside `EFI/OC`.

## What a user can check
`grep ' Ryzentosh-0.1.0-alpha.zip$' SHA256SUMS | shasum -a 256 -c` on the downloaded zip (a plain `shasum -c SHA256SUMS` fails on assets you did not download). After unzipping, every file's SHA-256 is in `MANIFEST.json`, together with its source (upstream release URL and archive SHA-256, or repo and commit) and licence.

## The 0.1.0-alpha build (2026-12-07)
Built from the RC tree `1edbb245…`, the release config `2a03d962…` of EFI commit `cacd04d7…`, and the docs of the release PR. The zip is about 3.2 MB stored (the MtkWireless kexts are not inside). The zip SHA-256 changes with any edit to the staged docs, so it is **not recorded in this file**: it is in `SHA256SUMS` and in the release description. Two builds were byte-identical and `verify` passed on the unzipped copy. Source archives (their inputs are fixed):

| Archive | SHA-256 (GNU gzip) |
|---|---|
| `NVMeFix-1.1.3-source.tar.gz` | `85ea27703dbdd2b73ea2ab329bdd28c4e17ea365aa519d11dc5f30487292551d` |
| `BrcmPatchRAM-2.7.2-source.tar.gz` | `41bd78f9581a9a98fa9aa45fdf99a1c8b6744659e5be2e734a5ae41eb240aba7` |

## Known gaps
- `BOOTx64.efi` (shipped unmodified, hash-checked against the official OpenCorePkg zip) was never boot-tested: no spare USB stick on the bench. The `efibootmgr` command in `NOTES.md` install step 7 was not verified on the reference machine. A macOS installer on an HFS+ volume was not tried. All three are stated in `NOTES.md`.
- `fetch-wireless.py --download` was run on macOS and rebuilt the tested tree byte for byte; it is only as stable as GitHub keeping upstream's pinned release asset.
- `components.json` pins the EFI repo at commit `cacd04d7…`. If anything in the staged tree changes, re-run steps 2-7: the zip hash changes.
