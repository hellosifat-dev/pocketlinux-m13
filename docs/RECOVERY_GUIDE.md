# Recovery Guide — PocketLinux M13

> **Read this before modifying the device.**

## Recovery Architecture

Three independent layers, in order of ease:

### Layer 1 — Magisk Image Restore (Fastest)
- **When:** Android still boots (Magisk is running)
- **Method:** Open Magisk Manager app → Direct Install → Restore Images
- **Time:** ~30 seconds
- **Requires:** Nothing except the phone working
- **Restores:** Original stock boot.img (Magisk stored it internally when first installed)

### Layer 2 — ADB Exec-Out Restore (~2 min)
- **When:** Android boots, ADB is accessible, Magisk is running
- **Method:**
```bash
ADB="C:/Users/hello/AppData/Local/Android/Sdk/platform-tools/adb.exe"
# Push backup to phone
"$ADB" push boot_backup.img /sdcard/boot_restore.img
# Write to boot partition (needs approval before execution)
"$ADB" exec-out 'su -c "dd if=/sdcard/boot_restore.img of=/dev/block/by-name/boot bs=4096"'
"$ADB" shell rm /sdcard/boot_restore.img
"$ADB" reboot
```

### Layer 3 — Odin3 Full Flash (Nuclear, ~5-10 min)
- **When:** Android cannot boot; Layer 1 and 2 unavailable
- **Method:** Download Mode → Odin3 → Flash AP only
- **Preserves:** User data (flash AP slot only, not CSC)
- **Stock firmware:** M135FUXXS5DXD6 (binary 5, same anti-rollback level)
- **Source:** https://samfw.com/firmware/SM-M135FU/INS/M135FUXXS5DXD6

### Download Mode Entry (Hardware Level — Always Available)
1. Power off the device completely
2. Hold **Volume Down + Volume Up** simultaneously
3. While holding, plug in USB cable
4. Press **Volume Up** when warning screen appears
5. Device enters Download Mode (blue screen with download icon)

## Recovery Limitations

- ⚠️ Knox warranty bit is **permanently tripped** (eFuse) — cannot be cleared
- ⚠️ If bootloader is re-locked after Magisk, AVB will reject patched boot.img → brick
- ⚠️ **DO NOT re-lock the bootloader** while Magisk or any custom boot.img is installed
- ⚠️ Stock recovery may refuse to boot if AVB verification fails (orange state warning)
- ⚠️ Odin3 is not guaranteed — USB issues or sboot incompatibility can interrupt flashing

## Critical Partitions (Never Modify)

| Partition | Purpose | Risk |
|---|---|---|
| EFS (p1) | IMEI, RF calibration | Brick or no cellular if corrupted |
| SEC_EFS (p2) | Secondary EFS | Same risk |
| CPEFS (p4) | Modem EFS | Affects cellular |
| ldfw (p8) | ARM TrustZone firmware | Low-level security |
| tzsw (p9) | TrustZone software | Low-level security |
| param (p6) | Boot parameters | Affects boot process |
| vbmeta (p24) | AVB metadata | Anti-rollback enforcement |

## Anti-Rollback Warning

Current device state:
- Rollback Protection level: **5** (from `/proc/cmdline androidboot.rp=5`)
- Binary: U5 (M135FUXXU5DXA1)

**Safe:** Any binary 5 firmware (M135FUXXU5DXA1, DXB1, DXD6)  
**UNSAFE:** Binary 6+ firmware permanently raises RP counter — cannot be undone

## Backup Status

See `docs/PROJECT_STATUS.md` for the current backup status and what's missing.

The most critical missing backup is **EFS (mmcblk0p1)** which contains the IMEI and RF calibration unique to this device.
