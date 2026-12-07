# PocketLinux M13 — Roadmap

## v0.1.0 — First Native Linux Boot
**Goal:** Native ARM64 Linux kernel boots on the M13 from a custom boot image.

Tasks:
- [x] Hardware diagnostic and characterization
- [x] Downstream Samsung kernel compilation (4.19.198)
- [x] Minimal ARM64 initramfs (BusyBox)
- [ ] EFS and critical partition backup (required before flash)
- [ ] Device-side backup hash verification
- [ ] Boot image assembly
- [ ] First experimental boot (approval required)
- [ ] Kernel log collection and verification

## v0.2.0 — First Native SSH Connection
**Goal:** SSH connection from PC to native Linux on the M13 over USB.

Tasks:
- [ ] USB RNDIS/CDC gadget networking
- [ ] Dropbear SSH (ARM64 static)
- [ ] SSH key authentication
- [ ] Stable USB network interface on host PC
- [ ] Verified SSH login

## v0.3.0 — Functional Debian ARM64
**Goal:** Debian 12 ARM64 rootfs running natively on the M13.

Tasks:
- [ ] debootstrap Debian 12 ARM64 rootfs
- [ ] systemd integration
- [ ] udev
- [ ] APT working
- [ ] Persistent storage on userdata partition
- [ ] Non-root administrative user
- [ ] sudo
- [ ] OpenSSH server
- [ ] Network configuration

## v0.4.0 — Portable Server Environment
**Goal:** Core server software running and accessible via SSH.

Tasks:
- [ ] Git
- [ ] Python 3
- [ ] Nginx
- [ ] SQLite
- [ ] tmux
- [ ] System monitoring
- [ ] Service management (systemd)
- [ ] Firewall

## v0.5.0 — Stable Networking
**Goal:** Wi-Fi and stable network operation.

Tasks:
- [ ] Wi-Fi (SCSC driver) in Debian
- [ ] NetworkManager or wpa_supplicant
- [ ] SSH over Wi-Fi
- [ ] Network stability validation

## v0.6.0 — Initial Graphical Interface
**Goal:** Basic display output from Linux.

Tasks:
- [ ] DRM/KMS display driver (exynos-drm/DSI)
- [ ] Framebuffer output
- [ ] Basic Wayland compositor

## v0.7.0 — Mobile Desktop and Server Profile Switching
**Goal:** Phosh mobile desktop with SSH still functional.

Tasks:
- [ ] Phosh installation
- [ ] Touchscreen input
- [ ] On-screen keyboard
- [ ] Server/desktop mode switching

## v1.0.0 — Validated Stable Installation
**Goal:** Reproducible, documented, community-verified installation.

Tasks:
- [ ] Full installation documentation
- [ ] Reproducible build scripts
- [ ] Community testing
- [ ] Thermal and charging safety validation
- [ ] Release packaging
