# Build Artifacts — PocketLinux M13

This directory contains checksums and metadata for build artifacts.
Large binary files are not committed to this repository.

## Current Artifacts (Validation Build — 2026-12-07)

| File | SHA-256 | Size | Notes |
|---|---|---|---|
| `Image.gz` | `eb2b3fed48292c6589a641aee5770c67a2a7a0f16d7e67be2cecdf9a033a4367` | 16 MB | Samsung downstream 4.19.198, clang 18, Mali disabled |
| `Image` | `67ed2a98ed45ad7aec5aee9d4012447a2e955cd2f1c8544e2cba4d3cc0b0926b` | 33 MB | Uncompressed kernel |
| `initramfs.cpio.gz` | `5b5ae1b38688a54966f00089142a6057f7d88d856ee3d84f6bdd13de5f15a0ae` | 382 KB | BusyBox 1.36.1 ARM64 static |
| `exynos3830.dtb` | `2eb3f6f4f3154010fde8ac3f9016f512b8b91bea3d1aeacb7b433b9b98baeaf2` | 137 KB | Generic Exynos 850 DTB (use embedded M13 FDT for device) |

## Kernel Build Configuration

```
Source:    physwizz/M135FU-U-s8
Commit:    69ab7cf3c52c7f31e1f77015119aa73b92b4b855
Defconfig: exynos850-m13ins_defconfig
Compiler:  Ubuntu clang 18.1.3 + KCFLAGS=-w
Target:    ARM64 (aarch64-linux-gnu-)

Disabled:  CONFIG_MALI_MIDGARD (clang 18 incompatibility)
Missing:   CONFIG_IPC_NS, CONFIG_DEVTMPFS_MOUNT, CONFIG_SQUASHFS
           (pmos patches — apply before next build)

Production build requires: Android Clang r383902b
```

## How to Reproduce

See [docs/BUILD_GUIDE.md](../docs/BUILD_GUIDE.md) for the complete reproducible build process.
