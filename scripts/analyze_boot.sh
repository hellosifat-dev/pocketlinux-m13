#!/bin/bash
# Boot image analysis script
# Run inside WSL2 Ubuntu-24.04 as:
#   wsl -d Ubuntu-24.04 bash /mnt/c/Users/hello/Projects/m13-linux-port/build/tools/analyze_boot.sh

BROOT="/mnt/c/Users/hello/Projects/m13-linux-port"
BTOOLS="$BROOT/build/tools"
BACKUPS="$BROOT/backups"
BOOT="$BACKUPS/partitions/boot_M135FUXXU5DXA1_magisk_patched.img"
EXTRACT="$BACKUPS/boot_extracted"
mkdir -p "$EXTRACT"

echo "=============================================="
echo "BOOT IMAGE ANALYSIS — SM-M135FU M135FUXXU5DXA1"
echo "=============================================="
echo ""

echo "=== 1. BASIC IMAGE INFO (abootimg) ==="
abootimg -i "$BOOT"
echo ""

echo "=== 2. EXTRACTING COMPONENTS ==="
abootimg -x "$BOOT" "$EXTRACT/bootimg.cfg" "$EXTRACT/kernel_blob" "$EXTRACT/ramdisk.cpio.gz" "$EXTRACT/second.img" 2>&1
ls -lh "$EXTRACT/"
echo ""

echo "=== 3. KERNEL BLOB COMPRESSION FORMAT ==="
file "$EXTRACT/kernel_blob"
KERNEL_MAGIC=$(head -c 4 "$EXTRACT/kernel_blob" | xxd -p)
echo "First 32 bytes:"
head -c 32 "$EXTRACT/kernel_blob" | xxd
echo "Magic: $KERNEL_MAGIC"

# Detect compression
if echo "$KERNEL_MAGIC" | grep -q "^1f8b"; then
    echo "COMPRESSION: gzip (1f 8b)"
elif echo "$KERNEL_MAGIC" | grep -q "^027f4c5a"; then
    echo "COMPRESSION: lz4 legacy"
elif echo "$KERNEL_MAGIC" | grep -q "^4c5a3434"; then
    echo "COMPRESSION: lz4 frame"
elif echo "$KERNEL_MAGIC" | grep -q "^fd377a58"; then
    echo "COMPRESSION: xz"
else
    # Search for gzip magic within the kernel blob (Image.gz has ARM64 header before gzip)
    echo "Scanning for gzip magic within kernel blob..."
    GZIP_OFFSET=$(python3 -c "
data = open('$EXTRACT/kernel_blob','rb').read()
idx = data.find(b'\x1f\x8b')
print(idx if idx >= 0 else 'not found')
" 2>/dev/null)
    echo "gzip magic found at offset: $GZIP_OFFSET"
    if [ "$GZIP_OFFSET" != "not found" ] && [ -n "$GZIP_OFFSET" ]; then
        echo "COMPRESSION: Image.gz (ARM64 header + gzip) — gzip at byte $GZIP_OFFSET"
        # Extract the gzip portion and test it
        dd if="$EXTRACT/kernel_blob" bs=1 skip="$GZIP_OFFSET" 2>/dev/null | \
            file - 2>/dev/null | head -1
    fi
fi
echo ""

echo "=== 4. RAMDISK COMPRESSION FORMAT ==="
file "$EXTRACT/ramdisk.cpio.gz"
head -c 8 "$EXTRACT/ramdisk.cpio.gz" | xxd
echo ""

echo "=== 5. RAMDISK CONTENTS ==="
RAMDISK_MAGIC=$(head -c 2 "$EXTRACT/ramdisk.cpio.gz" | xxd -p)
if echo "$RAMDISK_MAGIC" | grep -q "^1f8b"; then
    echo "Format: gzip+cpio"
    gzip -dc "$EXTRACT/ramdisk.cpio.gz" 2>/dev/null | cpio -t 2>/dev/null | sort | head -80
elif echo "$RAMDISK_MAGIC" | grep -q "^027f\|^4c5a"; then
    echo "Format: lz4+cpio"
    lz4 -dc "$EXTRACT/ramdisk.cpio.gz" 2>/dev/null | cpio -t 2>/dev/null | sort | head -80
else
    echo "Trying cpio directly..."
    cpio -t < "$EXTRACT/ramdisk.cpio.gz" 2>/dev/null | sort | head -40
fi
echo ""

echo "=== 6. BOOTIMG CONFIG FILE ==="
cat "$EXTRACT/bootimg.cfg" 2>/dev/null
echo ""

echo "=== 7. BOOT IMAGE CAPACITY ANALYSIS ==="
BOOT_PART=46137344
KERNEL_SIZE=$(stat -c %s "$EXTRACT/kernel_blob" 2>/dev/null || wc -c < "$EXTRACT/kernel_blob")
RAMDISK_SIZE=$(stat -c %s "$EXTRACT/ramdisk.cpio.gz" 2>/dev/null || wc -c < "$EXTRACT/ramdisk.cpio.gz")
PAGE=2048

echo "Boot partition:   $BOOT_PART bytes ($(( BOOT_PART / 1024 / 1024 )) MB)"
echo "Kernel blob:      $KERNEL_SIZE bytes ($(( KERNEL_SIZE / 1024 / 1024 )) MB)"
echo "Ramdisk:          $RAMDISK_SIZE bytes ($(( RAMDISK_SIZE / 1024 )) KB)"
echo "Header (1 page):  $PAGE bytes"
echo "Available for custom ramdisk: $(( BOOT_PART - KERNEL_SIZE - RAMDISK_SIZE - PAGE )) bytes"
echo ""

echo "=== 8. AVB FOOTER CHECK ==="
# Check if boot image has an AVB hash footer appended
python3 -c "
import struct
data = open('$BOOT','rb').read()
# AVB footer is 'AVBf' + data, located 64 bytes from partition end
footer_magic = data[-64:-60]
print('Last 64 bytes magic:', footer_magic)
# Also check at standard position: last 64 bytes
print('Raw hex of last 64:', data[-64:].hex())
" 2>/dev/null
echo ""

echo "=== 9. DTB ANALYSIS ==="
DTB="$BACKUPS/dtb/dtb_M135FUXXU5DXA1.img"
echo "DTB magic bytes:"
head -c 8 "$DTB" | xxd
DTB_MAGIC=$(head -c 4 "$DTB" | xxd -p)
echo "Magic: $DTB_MAGIC"
if echo "$DTB_MAGIC" | grep -q "^d00dfeed"; then
    echo "FORMAT: Single FDT blob (device tree)"
    dtc -I dtb -O dts "$DTB" 2>/dev/null | wc -l | xargs echo "DTS lines:"
    # Extract model
    dtc -I dtb -O dts "$DTB" 2>/dev/null | grep -E "model|compatible" | head -5
elif echo "$DTB_MAGIC" | grep -q "^d7b7ab1e"; then
    echo "FORMAT: Multi-DTB table (not single FDT)"
fi
echo ""

echo "=== 10. DTBO ANALYSIS ==="
DTBO="$BACKUPS/dtb/dtbo_M135FUXXU5DXA1.img"
echo "DTBO magic bytes:"
head -c 4 "$DTBO" | xxd
DTBO_MAGIC=$(head -c 4 "$DTBO" | xxd -p)
if echo "$DTBO_MAGIC" | grep -q "^d7b7ab1e"; then
    echo "FORMAT: Android DTBO table (DTO)"
    # Count overlays
    python3 -c "
import struct
data = open('$DTBO','rb').read()
# DTBO table header: magic, total_size, header_size, dt_entry_size, dt_entry_count
magic, total_sz, hdr_sz, entry_sz, entry_cnt = struct.unpack('>IIIII', data[:20])
print(f'  Total size:   {total_sz} bytes')
print(f'  Header size:  {hdr_sz} bytes')
print(f'  Entry size:   {entry_sz} bytes')
print(f'  Entries:      {entry_cnt} overlays')
" 2>/dev/null
fi
echo ""

echo "Analysis complete."
