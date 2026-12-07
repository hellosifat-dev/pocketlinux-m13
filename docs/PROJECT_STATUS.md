# Project Status — PocketLinux M13

**Last updated:** 2026-12-07  
**Current phase:** Phase 3 — Minimal Native Linux Boot

---

## Summary

| Category | Status |
|---|---|
| Device backups | ⚠️ Partial — critical partitions backed up; super/EFS/modem pending |
| Recovery readiness | ⚠️ Odin3 path documented; device-side hash verification pending |
| Kernel source | ✅ physwizz/M135FU-U-s8 cloned and compiled |
| Kernel compilation | ✅ Image.gz 16 MB built (clang 18, Mali disabled) |
| initramfs | ✅ 382 KB CPIO.gz (BusyBox 1.36.1 static ARM64) |
| Boot image assembly | ❌ Pending approval |
| SSH | ❌ Not yet started |
| Debian rootfs | ❌ Not yet started |

---

## Completed Work

### Phase 1 — Diagnostics (Complete)
- Full hardware characterization via ADB
- SoC confirmed: Exynos3830 (= Exynos 850)
- Kernel confirmed ARM64 (CONFIG_64BIT=y, CONFIG_ARM64=y, CONFIG_COMPAT=y)
- Bootloader confirmed unlocked (orange AVB, flash.locked=0, rp=5)
- Magisk v25.2 confirmed installed
- Knox warranty bit = 1 (permanent, eFuse)
- Display: BOE_4B6230 (from /proc/cmdline lcdtype=4940336)
- Touchscreen: sec_touchscreen (Samsung Universal TSP)
- WiFi/BT: Samsung SCSC (Shannon LSI, scsc_wlan)
- USB: Synopsys DWC3
- Charger: SM5714
- Audio: Samsung ABox (not in mainline)
- NFC: PN547

### Phase 2 — Feasibility Research (Complete)
- postmarketOS: samsung-m13 page exists (Nura wiki), untested
- Mainline Linux: Exynos 850 in mainline since v5.18 (exynos850.dtsi)
- exynos850-mainline GitHub org: A135F booting mainline 7.3
- Strategy selected: postmarketOS (downstream Samsung kernel) → mainline
- Samsung OSRC: Only U8 source available for SM-M135FU (U5 not published)
- physwizz/M135FU-U-s8: Exact model, U8 source, same Clang r383902b as U5

### Phase 3 — Backups (Partial)
Backed up (CRLF-recovered and verified):
- boot (46,137,344 bytes) — Magisk-patched
- recovery (55,574,528 bytes) — Stock Samsung
- vbmeta (524,288 bytes)
- vbmeta_system (524,288 bytes)
- dtb (8,388,608 bytes) — Empty partition, base DTS is in boot.img
- dtbo (8,388,608 bytes) — Android DTBO table, 1 overlay

Extracted from boot.img:
- Embedded base FDT (140,188 bytes) → device-tree/m13_base_devicetree.dts (7,362 lines)
- DTBO overlay → device-tree/m13_dtbo_overlay.dts (8,173 lines)
- Kernel config from /proc/config.gz (173,643 bytes)

**NOT yet backed up:**
- EFS (mmcblk0p1) — IMEI and RF calibration ← CRITICAL
- SEC_EFS (mmcblk0p2)
- CPEFS (mmcblk0p4) — CP EFS
- prism (mmcblk0p32)
- optics (mmcblk0p33)
- radio/modem (mmcblk0p22)
- super (mmcblk0p31, 6 GB) — Contains system/vendor/product/odm
- cache (mmcblk0p34)
- param (mmcblk0p6)

### Phase 3 — Boot Image Analysis (Complete)
- Format: Android Boot Image Header v2
- Samsung-extended header: 1660 bytes (standard = 1648)
- Page size: 2048 bytes
- Kernel: Image.gz (gzip at kernel+0x2BD4)
- Ramdisk: gzip+CPIO, Magisk-modified Android init
- Embedded DTB: 140,252-byte DTBO table wrapping 140,188-byte FDT
- DTBO partition: 1 overlay (165,120 bytes), active at index 0
- Boot partition free space: 10,627,072 bytes (~10.1 MB)
- ARM64 magic: 0x644D5241 ✅ (corrected from CRLF-corrupted analysis)

### Phase 3 — Kernel Build (Complete, Partial)
Source: physwizz/M135FU-U-s8 (commit 69ab7cf3)
Defconfig: arch/arm64/configs/exynos850-m13ins_defconfig
Compiler: Ubuntu clang 18.1.3 + KCFLAGS=-w

**Fixes applied:**
1. CRLF in drivers/vision/npu/Kconfig → sed fix
2. Samsung $(PLATFORM_VERSION) in drivers/gpu/arm/Kconfig → patched
3. Mali Bifrost R38P1 incompatible with clang 18 → CONFIG_MALI_MIDGARD disabled

**Build result:** ✅ SUCCESS
- Image: 33 MB (sha256: 67ed2a98...0926b)
- Image.gz: 16 MB (sha256: eb2b3fed...4367)
- exynos3830.dtb: 137 KB

**pmos patches NOT applied to this build:**
- CONFIG_IPC_NS=y
- CONFIG_DEVTMPFS_MOUNT=y
- CONFIG_SQUASHFS=y

### Phase 3 — initramfs (Complete)
- BusyBox 1.36.1 ARM64 static (776 KB, 24 applets)
- initramfs.cpio.gz: 382 KB (sha256: 5b5ae1b3...ae)
- init script: mounts proc/sys/dev, USB RNDIS, drops to shell
- Dropbear SSH: NOT built (cross-static build failed)
- Debug channel: serial console only for first boot

---

## Critical Backup Issues

### CRLF Corruption Discovery
All backups captured via `adb shell 'cmd' > file` on Windows were CRLF-corrupted
(adb.exe text-mode stdout converts 0x0A → 0x0D 0x0A).

**Fix applied:** CRLF reversal on all .orig files. All reversed files land at exact partition size.

**Pending:** Device-side SHA-256 verification via `su` (requires explicit approval).

**Future captures:** Use `adb exec-out 'su -c "dd ..."'` (binary-safe).

---

## Current Blockers

1. **EFS not backed up** — IMEI/RF calibration. Must be backed up before ANY device modification.
2. **Super partition not backed up** — 6 GB dynamic partition. Requires SD card or remote storage.
3. **Device-side hash verification pending** — Need approval for `su` read operations.
4. **Dropbear not built** — No SSH channel for first boot (serial console only).
5. **pmos config patches not in built kernel** — Need IPC_NS, DEVTMPFS_MOUNT, SQUASHFS.
6. **Boot image not assembled** — mkbootimg command prepared, needs approval before execution.
7. **Android Clang r383902b not installed** — Mali GPU disabled in validation build.

---

## Next Actions (In Priority Order)

1. ⬜ Approve device-side hash verification (`su sha256sum` on partitions)
2. ⬜ Back up EFS (mmcblk0p1) — requires explicit approval
3. ⬜ Approve remaining critical partition backups
4. ⬜ Apply pmos config patches and rebuild kernel
5. ⬜ Build Dropbear SSH for ARM64 (musl-static approach)
6. ⬜ Approve boot image assembly proposal
7. ⬜ Approve first experimental boot flash
