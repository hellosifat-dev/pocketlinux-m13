#!/bin/bash
# Usage: build-initramfs-v2.sh BUSYBOX DROPBEAR PUBKEY OUT.cpio.gz
# BUSYBOX/DROPBEAR: static aarch64 binaries. PUBKEY: SSH public key allowed to log in as root.
set -e
BB=$1; DB=$2; KEY=$3; OUT=$4
HERE=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T"/{bin,sbin,dev,proc,sys,run,tmp,etc/dropbear,root/.ssh,mnt/root,config,var/run,var/lib/misc}
install -s --strip-program=aarch64-linux-gnu-strip -m755 "$BB" "$T/bin/busybox"; ln -s busybox "$T/bin/sh"
install -s --strip-program=aarch64-linux-gnu-strip -m755 "$DB" "$T/sbin/dropbear"
install -m755 "$HERE/initramfs-v2/init" "$T/init"
[ -n "$WITH_NSS" ] && { mkdir -p "$T/lib/aarch64-linux-gnu" "$T/lib"; for l in libnss_files.so.2 libc.so.6; do cp -L /usr/aarch64-linux-gnu/lib/$l "$T/lib/aarch64-linux-gnu/"; done; cp -L /usr/aarch64-linux-gnu/lib/ld-linux-aarch64.so.1 "$T/lib/"; }
echo "passwd: files" > "$T/etc/nsswitch.conf"; echo "group: files" >> "$T/etc/nsswitch.conf"
echo 'root:x:0:0:root:/root:/bin/sh' > "$T/etc/passwd"; echo 'root:x:0:' > "$T/etc/group"; echo /bin/sh > "$T/etc/shells"
install -m600 "$KEY" "$T/root/.ssh/authorized_keys"; chmod 700 "$T/root" "$T/root/.ssh"
(cd "$T" && find . | cpio -o -H newc --owner 0:0 2>/dev/null | xz --check=crc32 -9e) > "$OUT"
ls -la "$OUT"
