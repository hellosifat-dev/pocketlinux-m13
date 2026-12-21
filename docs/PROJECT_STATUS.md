# Project Status — PocketLinux M13

**Last updated:** 2026-12-21  
**Current phase:** Phase 4 — Ubuntu 24.04 server running natively (Android removed)

---

## Summary

| Category | Status |
|---|---|
| Device backups | ✅ All partitions except super/userdata, SHA-256 verified (kept privately, never in this repo) |
| Boot image | ✅ Stock Samsung kernel + PocketLinux initramfs (`initramfs-v2/`), built with `scripts/make-bootimg.py` |
| Rescue system | ✅ USB RNDIS 172.16.43.1, dropbear SSH (key only) + telnet on the cable |
| Root filesystem | ✅ Ubuntu 24.04 arm64 on userdata (`/dev/mmcblk0p38`), built with `rootfs/build-rootfs.sh` |
| SSH | ✅ OpenSSH, key only, no root login; USB cable and Wi-Fi |
| Wi-Fi | ✅ Samsung SCSC driver from the stock kernel, wpa_supplicant@wlan0, DHCP |
| Wi-Fi setup hotspot | ✅ `pocket-wifi`: hostapd on `swlan0` (AP and station at once), dnsmasq, a page at 10.42.0.1; starts after 2 min without a saved network, stops once connected. Tested end to end |
| Button menu | ✅ `screen-button`: Power held opens it (tab Menu, drawn by `phone-screen/menu.py`); Wi-Fi with a password typed by the buttons, flashlight, motion sensor, light, restart, power off |
| Sensor hub | ✅ firmware `sensorhub/shub_nacho_m13.bin` is built into the kernel; `echo 1 > /sys/class/sensors/ssp_sensor/fs_ready` starts it (`pocket-hw boot`). Sensors: LIS2DLC12 accelerometer, MMC5633 compass; no light, proximity or gyro sensor in this model. Enable writes answer with an odd length, so judge by the `enable` mask |
| Speaker | ✅ needs `/vendor/firmware` (calliope, abox_tplg) and `/vendor/etc/mixer_paths.xml` from the stock vendor partition (`scripts/super-extract.py`); the card registers at boot when they exist. `pocket-mixer media-speaker`, then play 48 kHz 16 bit stereo to `hw:0,100` (calliope_0 → DSP mixer → RDMA3 → SMA1303 amp). Writing to RDMA3 directly fails with an I/O error |
| Flashlight, vibration | ✅ `/sys/class/camera/flash/rear_flash`, `/sys/class/timed_output/vibrator/enable` (`pocket-hw`) |
| Firewall | ✅ Legacy iptables (`pocket-firewall`), fail2ban for sshd |
| Server extras | ✅ Same as the Poco M3 server: `pocket` greeting, zram swap, Wi-Fi watchdog, 80 % charge limit, mDNS, unattended upgrades |
| Phone screen | ✅ CogNova start animation, then a terminal with status tabs (ported from the Poco M3); Power = light, Volume = tab |
| Boot logos | ✅ Samsung pictures in `up_param` replaced by Pocket Linux ones (`scripts/make-boot-logos.py`) |
| Own kernel build | ✅ `scripts/build-kernel-docker.sh` (clang 18, `-mstrict-align`): boots, USB, Wi-Fi |
| Docker | ✅ docker.io with legacy iptables on the own kernel; containers, bridge networking and published ports work |

## Phase 4 — how the phone boots now

1. The bootloader shows the orange "unlocked" warning and waits for a **Power key press** on every boot.
   This cannot be skipped in software, so keep the phone on a charger.
2. The initramfs sets up the RNDIS gadget (PC gets 172.16.43.2 by DHCP), starts dropbear and telnet,
   then mounts userdata.
3. Escape hatches before `switch_root`: `touch /run/stay` within 10 s keeps the rescue system; after
   2 boots that never reached `pocket-bootok.service` it also stays in rescue. A new boot image can be
   written to `/dev/mmcblk0p18` from rescue, so Download Mode is only needed if the boot image itself is broken.
4. Ubuntu (systemd) takes over; networkd configures `rndis0` and `wlan0`.

### Samsung quirks found

- **hung_task panic after ~240 s.** The TEEGRIS (TrustZone) kernel threads wait forever for Android's
  `tzdaemon`; the Samsung kernel panics on hung tasks. Fixed with `hung_task_panic=0` on the cmdline,
  in the init and in `/etc/sysctl.d/90-pocket-hungtask.conf`. Crash reasons are readable in
  `/proc/reset_reason_extra_info` after the next boot.
- **No nf_tables** in the stock kernel, only legacy iptables; fail2ban is set to `iptables-legacy`.
- **No CONFIG_FHANDLE / AUTOFS4.** systemd 255 still boots; root is left out of fstab so it never waits
  for a device unit.
- **The gadget interface is `rndis0`**, not `usb0`.
- **Heimdall over usbipd:** a failed upload hangs the bootloader; it needs a full restart
  (Volume Down + Power) into Download Mode before the next try.
- **The bootloader can lock itself again.** Once every boot ended in Download Mode and every custom
  flash answered `FAIL`; Android later showed `ro.boot.flash.locked=1`. Recovery: download the
  official firmware (e.g. with [samloader-rs](https://github.com/topjohnwu/samloader-rs), which needs
  no IMEI), flash BL/AP/CP/CSC, boot Android once, then unlock again with the buttons (Volume Up +
  Volume Down while plugging in the cable, long press Volume Up). `flash.locked=0` and an orange
  verified-boot state mean it is unlocked.
- **Never test an image built from the boot template in the recovery partition.** It lacks the
  recovery DTBO and leaves the reboot reason on "recovery".
- **fail2ban from the noble release fails** (`No module named 'asynchat'`); `apt full-upgrade` fixes it.
- **`up_param` (logos) is a plain tar of JPEGs** and can be written from Linux (`/dev/mmcblk0p13`).
- **The screen needs an unblank and a pan.** The DECON driver draws nothing from `/dev/fb0` until
  `FBIOBLANK` unblanks it, and sends a picture to the panel only on `FBIOPAN_DISPLAY`; mmap writes
  alone never show. Pixels are RGBA in memory. There is no Linux console (no `CONFIG_VT`), so
  `phone-screen/fbterm.py` runs the tmux status screen in a pseudo-terminal (pyte) and draws it.
  `systemd-backlight` is masked; it fought over the brightness.
- **Flashing BL puts Samsung's logos back** (`up_param`); write the Pocket ones again afterwards.
- **Keep the Android partitions.** Wiping `prism`, `optics`, `cache`, `recovery` and `super` (to reuse
  the space) made the bootloader drop into Download Mode about 7 s after every power-on, before the
  kernel started. The bootloader was still unlocked. Restoring `recovery` or `up_param` alone did not
  help. Flashing BL + AP + CP + HOME_CSC with `--skip BOOT,USERDATA` fixed it and kept Linux intact.
  Treat every partition except `boot` and `userdata` as the bootloader's.
- **Write the boot image in a session that ends with a reboot.** A `--no-reboot` session that hangs can
  leave `boot` half written; the phone then stops at the Samsung logo with no USB device. Flashing the
  image again from Download Mode fixed it.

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

## Testing a kernel safely

`pocket-bootonce.service` makes a test kernel boot only once:

```sh
sudo cp /var/lib/pocket/boot/known-good.img /var/lib/pocket/boot-once.img
sudo dd if=test.img of=/dev/mmcblk0p18 bs=1M conv=fsync
sudo reboot
```

Early in that boot the known good image is written back, so a test kernel that reaches userspace
but is otherwise broken is gone after the next reboot. A kernel that never reaches userspace still
needs Download Mode (buttons).

Docker needs `iptables` and `ip6tables` switched to the legacy alternatives
(`update-alternatives --set iptables /usr/sbin/iptables-legacy`); the kernels have no nf_tables and
no multiport match.

## Open Items

1. ⬜ The earlier self-built kernel (v2c) had no USB gadget; the current one does. Probably the config
   (now the stock one plus Docker options); not investigated further.
