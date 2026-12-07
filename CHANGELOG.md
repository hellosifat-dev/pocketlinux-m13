# Changelog — PocketLinux M13

All notable changes to this project.

Format follows [Keep a Changelog](https://keepachangelog.com/).

---

## [Unreleased]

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

### Known Issues
- Mali GPU disabled in validation build (clang 18 incompatibility)
- pmos patches (IPC_NS, DEVTMPFS_MOUNT, SQUASHFS) not yet in built kernel
- Dropbear SSH not yet built for ARM64 static
- EFS and super partition backups pending
- No device boot test yet performed
