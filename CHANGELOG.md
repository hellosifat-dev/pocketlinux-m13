# Changelog — PocketLinux M13

All notable changes to this project.

Format follows [Keep a Changelog](https://keepachangelog.com/).

---

## [1.0] — 2026-12-22

The phone is a working pocket server. Everything below runs on the phone today.

### Added
- **Native Ubuntu 24.04** from `userdata`, own 4.19 kernel with Docker support from `boot`;
  safe kernel tests with `pocket-bootonce`. The Android partitions stay in place.
- **Server basics** matching the Poco M3: SSH over Wi-Fi and USB network, Docker with
  Compose and capped logs, zram swap, firewall, LAN name lookups, watchdog, charge limit.
- **Phone screen**: CogNova start animation, then tabs Home, Apps, Monitor, Network, Logs
  and Help. Power switches the light, the volume keys change tabs.
- **microSD card** mounted at boot as extra storage.
- **`pocket-update`** updates the system and Docker apps; `--self` also updates the
  Pocket Linux programs from the repository.
- **Wi-Fi away from home** (`pocket-wifi`): when no known network is in range the phone
  opens its own setup hotspot with a page to choose a network; name, password and a QR
  code show in the Network tab. Networks can also be added with `pocket-wifi add`.
- **Menu on the buttons** (hold Power): join or forget Wi-Fi with an on-screen keyboard,
  setup hotspot, flashlight, motion sensor, beep and vibrate, screen light, restart and
  switch off. No SSH needed.
- **Hardware** (`pocket-hw`): Samsung sensor hub started at boot, motion sensor and
  compass (Monitor tab shows the tilt), speaker through the stock mixer paths,
  flashlight and vibration. `scripts/super-extract.py` takes the needed vendor files
  out of the stock firmware; they stay on the phone and never go in this repository.

### Changed
- The fixed home address applies only on the home network; other networks use DHCP.

### Known issues
- No touch, camera, microphone, mobile network, Bluetooth or GPU.
- Speaker, flashlight and vibration answer correctly but are not yet confirmed by ear and eye.

## [0.1] — project start

### Added
- Initial project structure and documentation
- Downstream Samsung kernel 4.19.198 compiled for M13 (ARM64)
- Minimal ARM64 initramfs (BusyBox 1.36.1 static)
- M13 device tree sources extracted from firmware
- Hardware diagnostic results and compatibility matrix
- Recovery guide and backup procedures

### Technical Findings
- Exynos3830 (Exynos 850) SoC confirmed
- Bootloader unlocked (orange AVB, rp=5)
- Boot image format: Android Header v2 (Samsung-extended 1660 bytes)
- ARM64 kernel confirmed (CONFIG_64BIT=y, 32-bit userspace via COMPAT)
- CRLF corruption discovered in Windows ADB binary streams; binary-safe method documented
- EFS partition empty (DTB embedded in boot.img v2 dtb field)

### Known issues at the start
- Mali GPU disabled in validation build (clang 18 incompatibility)
- pmos patches (IPC_NS, DEVTMPFS_MOUNT, SQUASHFS) not yet in built kernel
- Dropbear SSH not yet built for ARM64 static
- EFS and super partition backups pending
- No device boot test yet performed
