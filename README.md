# PocketLinux M13

**Native Debian ARM64 Linux on the Samsung Galaxy M13 — SSH-First, Server-First**

> ⚠️ **EXPERIMENTAL.** This project is in active early development. It is designed for one specific hardware unit. It is **not** supported on other devices without independent porting effort. Proceed only if you understand the risks.

---

## Vision

PocketLinux M13 transforms a Samsung Galaxy M13 (SM-M135FU) smartphone into a standalone native ARM64 Linux computer. The operating system runs directly on the hardware, independent of Android.

The initial target is a headless Debian ARM64 server, remotely administered via SSH over USB networking. A touch-friendly mobile desktop (Phosh) will follow once the core server is stable.

This is not a chroot, proot, or Android-hosted Linux. It is a native kernel boot replacing the Android boot image.

---

## Target Device

| Property | Value |
|---|---|
| Device | Samsung Galaxy M13 |
| Model | SM-M135FU |
| Codename | m13 |
| SoC | Samsung Exynos 850 / Exynos3830 |
| CPU | 8× ARM Cortex-A55 |
| GPU | ARM Mali-G52 MP1 |
| RAM | 6 GB |
| Storage | 128 GB |
| Bootloader | Unlocked |
| Android | 14 (M135FUXXU5DXA1) |

---

## Development Milestones

| Version | Milestone | Status |
|---|---|---|
| v0.1.0 | First native Linux boot | 🔄 In progress |
| v0.2.0 | First native SSH connection | ⏳ Planned |
| v0.3.0 | Functional Debian ARM64 | ⏳ Planned |
| v0.4.0 | Portable server environment | ⏳ Planned |
| v0.5.0 | Stable networking | ⏳ Planned |
| v0.6.0 | Initial graphical interface | ⏳ Planned |
| v1.0.0 | Validated stable installation | ⏳ Future |

---

## Current State

**Phase 3 — Minimal Native Linux Boot (in progress)**

Completed:
- Full hardware diagnostic and characterization
- Feasibility research (postmarketOS, mainline, Halium)
- Backup of critical partitions (boot, recovery, vbmeta, dtb, dtbo)
- Boot image analysis and device tree extraction (7,362-line base DTS, 8,173-line overlay)
- Downstream Samsung kernel compilation (4.19.198, ARM64, Image.gz 16 MB)
- Minimal ARM64 initramfs (BusyBox 1.36.1 static, 382 KB CPIO)

Pending approval:
- Device-side partition hash verification
- First experimental boot image assembly and flash

See [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md) for full detail.

---

## Repository Structure

```
PocketLinux-M13/
├── docs/               Documentation and status
├── kernel/configs/     Kernel defconfigs and patches
├── device-tree/        Extracted M13 device tree sources (DTS)
├── patches/            Kernel and system patches
├── initramfs/          Stage 1 minimal initramfs source
├── rootfs/             Debian rootfs build scripts (future)
├── networking/         USB gadget and network configuration
├── server/             Server software configuration
├── desktop/            Phosh/graphical environment (future)
├── scripts/            Build and utility scripts
├── configs/            System configuration files
├── tests/              Test procedures and results
└── artifacts/          Build artifact checksums and metadata
```

**Private (not in this repository):**
- Raw partition backup images (EFS, boot, super, etc.)
- Private SSH keys
- Device-specific identity data

---

## Safety Warning

Modifying a device bootloader or boot partition carries real risk.

- Always maintain a complete backup of all critical partitions before experimenting.
- Ensure Samsung Download Mode is accessible (hardware-level recovery).
- Never modify EFS, modem, or identity partitions.
- Never flash images built for a different Samsung model.
- Recovery is possible but NOT guaranteed.

Read [docs/RECOVERY_GUIDE.md](docs/RECOVERY_GUIDE.md) before modifying the device.

---

## Building

See [docs/BUILD_GUIDE.md](docs/BUILD_GUIDE.md) for the full reproducible build process.

**Quick reference:**
- Host: Ubuntu 24.04 (WSL2 on Windows or native Linux)
- Kernel: Samsung downstream 4.19.198 (physwizz/M135FU-U-s8)
- Compiler: Android Clang r383902b (or system Clang 18 with `-w` for validation builds)
- initramfs: BusyBox 1.36.1 static ARM64

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Issues and discussions are open.

This is a community effort. If you have a Samsung Galaxy M13 and kernel development experience, your contributions are welcome.

---

## License

Original project scripts and tools: MIT  
Linux kernel: GPL-2.0-only  
BusyBox: GPL-2.0-only  
See [LICENSES/](LICENSES/) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for full attribution.

---

*PocketLinux M13 is not affiliated with Samsung or Google.*
