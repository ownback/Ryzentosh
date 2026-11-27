# Hardware profile (reference machine). Hardware is locked: no part swaps.

Read from the machine on 2026-11-27 (`tools/inventory.py`) unless marked "owner".

| Part | Identity | IDs / notes |
|---|---|---|
| CPU | AMD Ryzen 9 7900X3D, Zen 4 Raphael, 12C/24T, family 25 model 97 | V-Cache on one CCD |
| iGPU | Raphael Radeon (gfx1036, 2 CU) | **Disabled in BIOS** (`1002:164e` absent) |
| dGPU | AMD Radeon RX 7900 XTX (Navi 31), XFX board (owner: Mercury Magnetic Air) | `1002:744c` rev `c8`, subsys `1eae:7901`, PCI 3:0:0 behind switch `1002:1478/1479`; HDMI/DP audio `1002:ab30` |
| Board | ASUS ROG STRIX B650E-I Gaming WiFi, BIOS 4005 (owner) | subsys `1043:8877` |
| Wi-Fi | MediaTek RZ616 / MT7922 | `14c3:0616`, subsys `105b:e0cd` (Foxconn), PCI 11:0:0 |
| Bluetooth | MediaTek (Foxconn) over USB | `0489:e0e2` "Wireless_Device" |
| Ethernet | Intel I225-V 2.5 GbE | `8086:15f3`, subsys `1043:87d2` |
| Audio | ASUS USB Audio (ALC4080-class) | USB `0b05:1a5c`. Speakers: 2× Canton musicbox xs via AUX |
| RAM | Corsair Vengeance DDR5-6000 CL30, 2×24 GiB | 48 GiB |
| SSD | Corsair MP700 Pro 1 TB, Phison E26, PCIe 5.0 | `1987:5026`. Partitions: ESP (shared with Linux), Omarchy LUKS/btrfs 890 GB, APFS 107 GB |
| USB/SATA | Promontory 21 (`1022:43f7` xHCI, `1022:43f6` SATA, ASMedia subsys) + CPU xHCI `1022:15b6/15b7/15b8` | |
| Monitor | LG UltraGear OLED 27", 2560×1440 @ 240 Hz, HDR, Adaptive-Sync | EDID PNP `GSM`, product `5c7c`, name "LG ULTRAGEAR+". Model: **27GR95QE-B** (owner, no speakers). EDID manufacture date 2024-W03, before the 27GS95QE launch. Vermilion docs said 27GS95QE-B, which looks wrong |
| Input | Hama CK-200 keyboard `1c4f:0151`, gaming mouse `1bcf:08b8` | |
| PSU / case / cooling | RM1000x SHIFT · XTIA X-Proto L V2 (open air) · ID-Cooling IS-67 XT · TG contact frame + M4 backplate · XFX Mercury Magnetic Air · XTIA×HAO memory jacket · ASUS M.2 cooler (owner) | thermals only |
| GPU riser | Linkup PCIe 5.0 (owner) | check link speed/width and AER |

SMBIOS: MacPro7,1 (rationale is due in ADR-0003). Identity values are private.
