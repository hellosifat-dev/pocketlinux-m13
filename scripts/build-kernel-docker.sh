#!/bin/bash
# Usage: build-kernel-docker.sh KERNEL_SOURCE_DIR OUT_IMAGE
# Builds the Samsung 4.19 kernel (physwizz/M135FU-U-s8) from the stock M13 config, plus what Docker
# needs: namespaces, POSIX message queues, cgroups, bridge, veth, overlayfs. Tested with Ubuntu's
# clang 18 on 2026-12-21: boots, USB gadget, Wi-Fi and Docker containers all work.
# Then build a boot image: scripts/make-bootimg.py STOCK_BOOT OUT_IMAGE INITRAMFS OUT_BOOT "cmdline".
set -e
SRC=$1; OUT=$2
HERE=$(cd "$(dirname "$0")/.." && pwd)
cd "$SRC"
# (a Windows checkout may have CRLF line ends)
tr -d '\r' < "$HERE/kernel/configs/kernel-M135FUXXU5DXA1-u5.config" > .config
S=scripts/config
$S -e POSIX_MQUEUE -e IPC_NS -e USER_NS -e CGROUP_PIDS -e CGROUP_DEVICE -e FHANDLE -e AUTOFS4_FS \
   -e BRIDGE -e BRIDGE_NETFILTER -e NETFILTER_XT_MATCH_ADDRTYPE -e VETH -e OVERLAY_FS -e DEVTMPFS_MOUNT \
   -e SYSVIPC -e BINFMT_MISC -e NETFILTER_XT_MATCH_IPVS -e IP_NF_TARGET_REDIRECT -e NF_NAT_REDIRECT \
   -e NETFILTER_XT_TARGET_CHECKSUM -e DUMMY -e MACVLAN -e IPVLAN -e VXLAN -e NETFILTER_XT_MATCH_COMMENT
# Mali Bifrost r38p1 does not build with clang 18; the server has no use for the GPU
$S -d MALI_MIDGARD
$S --set-str LOCALVERSION "-pocket"
export PATH=/usr/lib/llvm-18/bin:$PATH
M=(make -j"$(nproc)" ARCH=arm64 CC=clang LD=ld.lld CLANG_TRIPLE=aarch64-linux-gnu- \
   CROSS_COMPILE=aarch64-linux-gnu- "KCFLAGS=-w -mstrict-align")
"${M[@]}" olddefconfig
for o in POSIX_MQUEUE IPC_NS USER_NS CGROUP_PIDS BRIDGE VETH OVERLAY_FS; do
  grep -q "^CONFIG_$o=y" .config || { echo "missing CONFIG_$o"; exit 1; }; done
"${M[@]}" Image
cp arch/arm64/boot/Image "$OUT"
ls -l "$OUT"
