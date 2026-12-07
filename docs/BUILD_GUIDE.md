# Build Guide — PocketLinux M13

## Prerequisites

### Host System
- Ubuntu 24.04 LTS (bare metal or WSL2)
- Or equivalent Debian-based Linux with build tools

### Required Packages (Ubuntu 24.04)
```bash
sudo apt-get install -y \
  git build-essential bc bison flex \
  libssl-dev libncurses-dev libelf-dev \
  gcc-aarch64-linux-gnu g++-aarch64-linux-gnu \
  binutils-aarch64-linux-gnu \
  device-tree-compiler \
  clang lld \
  python3 python3-pip \
  cpio lz4 xz-utils gzip \
  mkbootimg abootimg \
  curl wget
```

### Android Clang r383902b (Required for Mali-enabled builds)
```bash
# Sparse git checkout from AOSP (~3 GB)
mkdir -p ~/toolchains && cd ~/toolchains
git clone --filter=blob:none --sparse \
  https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86
cd linux-x86
git sparse-checkout set clang-r383902b
export CLANG_DIR=~/toolchains/linux-x86/clang-r383902b/bin
```

---

## Kernel Build (Samsung Downstream 4.19.198)

### Source
```bash
git clone --depth 1 https://github.com/physwizz/M135FU-U-s8 \
  /root/m13-build/M135FU-U-s8
cd /root/m13-build/M135FU-U-s8
```

Commit: `69ab7cf3c52c7f31e1f77015119aa73b92b4b855`

### Known Fixes Required

**1. CRLF in Kconfig:**
```bash
find . -name "Kconfig" -exec sed -i 's/\r$//' {} \;
```

**2. Samsung $(PLATFORM_VERSION) Kconfig extension:**
```bash
# In drivers/gpu/arm/Kconfig, replace conditional defaults for Android 14:
sed -i 's/\tdefault MALI_BIFROST_R32P1 if \$(PLATFORM_VERSION) <= 12/\t# disabled/' \
  drivers/gpu/arm/Kconfig
sed -i 's/\tdefault MALI_BIFROST_R38P1 if \$(PLATFORM_VERSION) >= 13/\tdefault MALI_BIFROST_R38P1/' \
  drivers/gpu/arm/Kconfig
```

### Configure
```bash
make ARCH=arm64 CC=clang CROSS_COMPILE=aarch64-linux-gnu- \
  CLANG_TRIPLE=aarch64-linux-gnu- LD=ld.lld \
  exynos850-m13ins_defconfig
```

### Apply pmos Patches
```bash
# Required for postmarketOS initramfs compatibility
cat >> .config << 'EOF'
CONFIG_DEVTMPFS_MOUNT=y
CONFIG_IPC_NS=y
CONFIG_SQUASHFS=y
CONFIG_SQUASHFS_ZLIB=y
CONFIG_USB_ETH=y
EOF
make ARCH=arm64 CC=clang olddefconfig 2>/dev/null || true
```

### Build (Validation — System Clang 18)
```bash
# Mali GPU disabled; -w bypasses clang 18 strictness
# NOT suitable for production — use clang r383902b for Mali-enabled builds
make ARCH=arm64 CC=clang CROSS_COMPILE=aarch64-linux-gnu- \
  CLANG_TRIPLE=aarch64-linux-gnu- LD=ld.lld \
  KCFLAGS="-w" -j$(nproc)
```

### Build (Production — Android Clang r383902b)
```bash
# Full build with Mali GPU, no warning suppression
make ARCH=arm64 CC=$CLANG_DIR/clang CROSS_COMPILE=aarch64-linux-gnu- \
  CLANG_TRIPLE=aarch64-linux-gnu- LD=$CLANG_DIR/ld.lld \
  -j$(nproc)
```

**Expected output:**
```
arch/arm64/boot/Image      (~33 MB)
arch/arm64/boot/Image.gz   (~16 MB)
```

---

## initramfs Build

### BusyBox 1.36.1 (ARM64 Static)
```bash
cd /root/m13-build
curl -sL https://busybox.net/downloads/busybox-1.36.1.tar.bz2 | tar xj
cd busybox-1.36.1
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig
sed -i 's/# CONFIG_STATIC is not set/CONFIG_STATIC=y/' .config
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc)
# Output: busybox (ARM64 static)
```

### Assemble CPIO
```bash
cd initramfs/
find . | cpio -o -H newc 2>/dev/null | gzip -9 > ../artifacts/initramfs.cpio.gz
```

---

## Boot Image Assembly

```bash
# M13-specific parameters (from live device analysis)
mkbootimg \
  --header_version 2 \
  --pagesize 2048 \
  --board SRPVA26A005 \
  --base 0x10000000 \
  --kernel_offset 0x00008000 \
  --ramdisk_offset 0x01000000 \
  --tags_offset 0x00000100 \
  --cmdline "androidboot.hardware=exynos850 androidboot.selinux=enforce loop.max_part=7" \
  --kernel artifacts/Image.gz \
  --ramdisk artifacts/initramfs.cpio.gz \
  --dtb device-tree/m13_base_devicetree.dtb \
  -o artifacts/boot_pmos_v0.1.img

sha256sum artifacts/boot_pmos_v0.1.img
```

---

## Flash Boot Image (Requires Explicit Approval)

> ⚠️ **Never execute this without approval.** Back up EFS and all critical partitions first.

```bash
ADB="C:/Users/hello/AppData/Local/Android/Sdk/platform-tools/adb.exe"
SERIAL="<your-device-serial>"   # adb devices

# Transfer and flash (requires Magisk su access)
"$ADB" -s $SERIAL push boot_pmos_v0.1.img /sdcard/boot_pmos.img
"$ADB" -s $SERIAL exec-out 'su -c "dd if=/sdcard/boot_pmos.img of=/dev/block/by-name/boot bs=4096"'
"$ADB" -s $SERIAL shell rm /sdcard/boot_pmos.img
# DO NOT REBOOT until approved
```

---

## Artifact Checksums

| File | SHA-256 | Notes |
|---|---|---|
| Image.gz (validation build) | eb2b3fed...4367 | clang 18, Mali disabled |
| initramfs.cpio.gz | 5b5ae1b3...ae | BusyBox 1.36.1, 24 applets |
| exynos3830.dtb | 2eb3f6f4...af2 | Generic; use embedded M13 FDT |
