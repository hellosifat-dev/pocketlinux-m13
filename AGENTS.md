# AGENTS.md — Instructions for AI Coding Agents

> **Current state (2026-12-22):** the port is done and in daily use. Ubuntu 24.04 runs from
> `userdata`, an own 4.19 kernel from `boot`; Docker, Wi-Fi (with a setup hotspot away from home),
> USB network, the phone screen with a button menu, the microSD card, the motion sensor, speaker,
> flashlight and vibration work. Vendor firmware for sound lives in `/vendor` on the phone only.
> Start from [README.md](README.md), [CHANGELOG.md](CHANGELOG.md) and [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md).
> Never wipe the Android partitions (the bootloader then stops in Download Mode), and never test a
> boot image without `pocket-bootonce`. The device notes below describe the start of the project.


**Project:** PocketLinux M13  
**Purpose:** Enable any AI agent to continue development without restarting previous work.

---

## What This Project Is

PocketLinux M13 is a native ARM64 Linux port for the Samsung Galaxy M13 (SM-M135FU). The goal is a headless Debian ARM64 server accessible via SSH over USB, running natively without Android.

**NOT** a chroot, proot, or Android-hosted Linux. The kernel boots directly, replacing Android's boot image.

---

## Critical Safety Rules (Mandatory)

1. **Never flash without explicit user approval.** Always present the exact command, partition, checksum, and risk.
2. **Never modify EFS (mmcblk0p1), SEC_EFS (p2), CPEFS (p4), or modem (p22).** These contain IMEI and RF calibration.
3. **Never upload partition backups, EFS data, IMEI, or serial numbers to GitHub.**
4. **Never disable CRLF check** — all ADB binary captures on Windows are CRLF-contaminated unless using `adb exec-out`.
5. **Never assume a compiled kernel boots.** Build success ≠ device compatibility.
6. **Stop if EFS backup is not complete before any device modification.**

---

## Current Device State

```
Model:          SM-M135FU (m13ins codename: m13)
SoC:            Exynos3830 (Exynos 850)
CPU:            8× Cortex-A55
RAM:            6 GB
Firmware:       M135FUXXU5DXA1 (binary U5, Android 14)
Bootloader:     UNLOCKED (orange AVB, rp=5)
Knox:           TRIPPED (eFuse, permanent)
Magisk:         v25.2 installed
ADB:            Authorized (serial kept in private notes)
ADB path:       C:/Users/hello/AppData/Local/Android/Sdk/platform-tools/adb.exe
su access:      Works via Magisk
```

---

## Windows/WSL Environment

```
ADB:            C:/Users/hello/AppData/Local/Android/Sdk/platform-tools/adb.exe
Fastboot:       Same dir (not used — Samsung uses Odin/LOKE, not standard fastboot)
WSL2:           Ubuntu-24.04 installed (also docker-desktop)
Project (Win):  E:\Projects\PocketLinux-M13
Project (WSL):  /mnt/e/Projects/PocketLinux-M13
Backups (priv): E:\Projects\m13-linux-port\backups\ (gitignored, local only)
Kernel source:  /root/m13-build/M135FU-U-s8  (WSL2 Linux filesystem)
Build output:   /root/m13-build/M135FU-U-s8/arch/arm64/boot/
GitHub account: hellosifat-dev
```

---

## Critical Technical Facts

### Flashing Method
Samsung Exynos devices do NOT support standard fastboot. Use:
- `adb exec-out 'su -c "dd if=... of=/dev/block/by-name/boot bs=4096 count=N"'` for surgical boot.img writes
- Odin3 (Windows) for full firmware via Download Mode
- Download Mode: Vol↓ + Vol↑ → plug USB → Vol↑ to confirm

### Backup Method (Binary-Safe)
```bash
# CORRECT — binary safe (exec-out sets binary mode on Windows)
adb exec-out 'su -c "dd if=/dev/block/by-name/boot bs=4096 count=11264 2>/dev/null"' > boot.img

# WRONG — CRLF corrupted (adb shell text-mode stdout)
adb shell 'su -c "dd ..."' > boot.img   # DO NOT USE FOR BINARY
```

### Boot Image Format
```
Version:    Android Boot Image Header v2 (Samsung-extended 1660 bytes)
Page size:  2048 bytes
Board:      SRPVA26A005
Kernel:     Image.gz (gzip at kernel+0x2BD4)
Ramdisk:    gzip+CPIO (Magisk-modified Android init)
Embedded:   DTBO table → 140,188-byte FDT (base device tree)
Free space: 10,627,072 bytes in boot partition
```

### Device Tree Architecture
```
Boot image v2 embedded DTBO → Base FDT (140,188 bytes)
DTBO partition (p21) → Board overlay (165,120 bytes), dtbo_idx=0
DTB partition (p20) → EMPTY (not used)
```

### mkbootimg Parameters
```bash
mkbootimg \
  --header_version 2 --pagesize 2048 \
  --board SRPVA26A005 \
  --base 0x10000000 --kernel_offset 0x00008000 \
  --ramdisk_offset 0x01000000 --tags_offset 0x00000100 \
  --cmdline "androidboot.hardware=exynos850 androidboot.selinux=enforce loop.max_part=7" \
  --kernel Image.gz --ramdisk initramfs.cpio.gz \
  --dtb m13_base.dtb --dtb_offset 0x00000000 \
  -o boot_pmos.img
```

### Anti-Rollback
- Current RP level: 5 (from /proc/cmdline androidboot.rp=5)
- Unlocked bootloader: anti-rollback not enforced at boot
- Do NOT flash binary 6+ full firmware (raises RP counter permanently)

### Kernel Build
```bash
# Working build command (WSL2 Ubuntu-24.04)
cd /root/m13-build/M135FU-U-s8
make ARCH=arm64 CC=clang CROSS_COMPILE=aarch64-linux-gnu- \
  CLANG_TRIPLE=aarch64-linux-gnu- LD=ld.lld \
  KCFLAGS="-w" -j$(nproc)
# Note: Mali GPU disabled; -w suppresses clang 18 strictness
# For production: use Android Clang r383902b
```

---

## Recovery Layers

1. **Magisk → Restore Images** (fastest, no PC) — only works if Android boots
2. **adb exec-out dd restore** — requires ADB + root access
3. **Odin3 + stock firmware AP slot** — requires Download Mode; preserves data

Download Mode is hardware-level (always accessible): Vol↓ + Vol↑ → plug USB → Vol↑

---

## What To Continue

**Next task (Phase 3):**
1. Get user approval for device-side SHA-256 hash verification
2. Back up EFS (p1) — MUST be done before any device modification
3. Apply pmos config patches (IPC_NS, DEVTMPFS_MOUNT, SQUASHFS) and rebuild kernel
4. Build Dropbear SSH for ARM64 static (try musl-static toolchain)
5. Assemble boot image (needs approval)
6. Flash experimental boot image (needs approval)
7. Collect serial/kernel log output
8. If successful → proceed to Phase 4 (SSH)

**Do NOT restart** kernel builds, backup operations, or research that is already marked complete in PROJECT_STATUS.md.
