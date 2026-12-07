#!/bin/bash
# Ramdisk and DTB analysis — run inside WSL2 Ubuntu-24.04
BROOT="/mnt/c/Users/hello/Projects/m13-linux-port"
EXTRACT="$BROOT/backups/boot_extracted"
BACKUPS="$BROOT/backups"

echo "=== RAMDISK ANALYSIS ==="
RDISK="$EXTRACT/ramdisk.cpio.gz"
echo "Size: $(wc -c < "$RDISK") bytes"
echo "Magic bytes:"
head -c 16 "$RDISK" | xxd

MAGIC=$(head -c 2 "$RDISK" | od -A n -t x1 | tr -d ' \n')
echo "Magic (hex): $MAGIC"

if [ "$MAGIC" = "1f8b" ]; then
    echo "FORMAT: gzip-compressed CPIO archive"
    echo ""
    echo "Top-level ramdisk contents:"
    gzip -dc "$RDISK" 2>/dev/null | cpio -t 2>/dev/null | sort | head -80
elif [ "$MAGIC" = "3037" ]; then
    echo "FORMAT: Raw CPIO (magic 070701)"
    cpio -t < "$RDISK" 2>/dev/null | sort | head -40
else
    echo "Trying LZ4..."
    lz4 -dc "$RDISK" 2>/dev/null | cpio -t 2>/dev/null | head -20 || echo "Not lz4"
    echo "Trying raw CPIO..."
    cpio -t < "$RDISK" 2>/dev/null | head -20 || echo "Not raw cpio"
fi

echo ""
echo "=== KERNEL BLOB FORMAT DETAIL ==="
KBLOB="$EXTRACT/kernel_blob"
echo "Size: $(wc -c < "$KBLOB") bytes"
echo "First 64 bytes (ARM64 Image header):"
head -c 64 "$KBLOB" | xxd
echo ""
echo "Bytes 0x38-0x40 (ARM64 magic field):"
dd if="$KBLOB" bs=1 skip=56 count=8 2>/dev/null | xxd
echo "ARM64 magic should be: 41 52 4d 64 = 'ARMd' or 64 4d 52 41 = 'dMRA'"

# Scan for ARM64 image magic (0x644d5241 at offset 0x38 in LE)
echo ""
echo "Checking ARM64 header magic at offset 0x38:"
ARM64_MAGIC=$(dd if="$KBLOB" bs=1 skip=56 count=4 2>/dev/null | xxd -p)
echo "Found: $ARM64_MAGIC (expected: 644d5241)"
if [ "$ARM64_MAGIC" = "644d5241" ]; then
    echo "CONFIRMED: Valid ARM64 Image header"
fi

echo ""
echo "=== DTB PARTITION ANALYSIS ==="
DTB="$BACKUPS/dtb/dtb_M135FUXXU5DXA1.img"
echo "DTB file size: $(wc -c < "$DTB") bytes"
echo "Magic:"
head -c 4 "$DTB" | xxd -p
DTB_MAGIC=$(head -c 4 "$DTB" | xxd -p)
if [ "$DTB_MAGIC" = "d00dfeed" ]; then
    echo "FORMAT: Single FDT blob (big-endian magic d00dfeed)"
    echo ""
    echo "Decompiling DTB to DTS (extracting key nodes)..."
    dtc -I dtb -O dts -q "$DTB" 2>/dev/null | \
      grep -A2 -E '"model"|"compatible"|"clock-frequency"' | head -40
elif [ "$DTB_MAGIC" = "edfed00d" ]; then
    echo "FORMAT: Single FDT blob (little-endian)"
else
    echo "FORMAT: Multi-DTB or unknown (magic: $DTB_MAGIC)"
    echo "Scanning for FDT blobs within partition..."
    python3 << 'PYEOF'
import struct
with open("/mnt/c/Users/hello/Projects/m13-linux-port/backups/dtb/dtb_M135FUXXU5DXA1.img", "rb") as f:
    data = f.read()
FDT_MAGIC = b'\xd0\x0d\xfe\xed'
offset = 0
count = 0
while True:
    idx = data.find(FDT_MAGIC, offset)
    if idx < 0 or count > 10:
        break
    # Read totalsize field (4 bytes at offset +4, big-endian)
    if idx + 8 <= len(data):
        totalsize = struct.unpack('>I', data[idx+4:idx+8])[0]
        print(f"  FDT blob at offset {idx:#010x}: totalsize={totalsize} bytes ({totalsize//1024} KB)")
    offset = idx + 1
    count += 1
print(f"Total FDT blobs found: {count}")
PYEOF
fi

echo ""
echo "=== DTBO PARTITION ANALYSIS ==="
DTBO="$BACKUPS/dtb/dtbo_M135FUXXU5DXA1.img"
echo "DTBO file size: $(wc -c < "$DTBO") bytes"
DTBO_MAGIC=$(head -c 4 "$DTBO" | xxd -p)
echo "Magic: $DTBO_MAGIC"
python3 << 'PYEOF'
import struct
with open("/mnt/c/Users/hello/Projects/m13-linux-port/backups/dtb/dtbo_M135FUXXU5DXA1.img", "rb") as f:
    data = f.read()
# Android DTBO table header (big-endian)
# magic, total_size, header_size, dt_entry_size, dt_entry_count, dt_entry_start, page_size, ...
try:
    magic, total_sz, hdr_sz, entry_sz, entry_cnt, entry_start, page_sz = \
        struct.unpack('>IIIIIII', data[:28])
    print(f"DTBO table magic:   0x{magic:08X}")
    print(f"Total size:         {total_sz} bytes")
    print(f"Header size:        {hdr_sz} bytes")
    print(f"Entry size:         {entry_sz} bytes")
    print(f"Entry count:        {entry_cnt} overlays")
    print(f"Entry start offset: {entry_start}")
    print(f"Page size:          {page_sz} bytes")
    print()
    print("Overlay entries:")
    for i in range(min(entry_cnt, 20)):
        off = entry_start + i * entry_sz
        dt_size, dt_offset, id_, rev, custom0, custom1, custom2, custom3 = \
            struct.unpack('>IIIIIIII', data[off:off+32])
        # Find FDT within this entry
        entry_data = data[dt_offset:dt_offset+dt_size]
        model = ""
        FDT = data[dt_offset:dt_offset+dt_size]
        idx = FDT.find(b'model')
        if idx >= 0:
            start = idx + 6
            end = FDT.find(b'\x00', start)
            model = FDT[start:end].decode('utf-8', errors='replace') if end > 0 else ""
        print(f"  [{i}] size={dt_size}B offset={dt_offset:#x} id={id_:#x} rev={rev:#x} model={model!r}")
except Exception as e:
    print(f"Parse error: {e}")
PYEOF

echo ""
echo "=== KERNEL CONFIG COMPARISON SUMMARY ==="
CONFIG="$BACKUPS/config/kernel_M135FUXXU5DXA1.config"
echo "Total config options: $(grep -c '=' "$CONFIG" 2>/dev/null)"
echo ""
echo "postmarketOS required options (checking against live config):"
# Check key pmos requirements
declare -A PMOS_REQS=(
    ["CONFIG_DEVTMPFS"]="required"
    ["CONFIG_DEVTMPFS_MOUNT"]="required"
    ["CONFIG_CGROUPS"]="required"
    ["CONFIG_CGROUP_SCHED"]="required"
    ["CONFIG_NAMESPACES"]="required"
    ["CONFIG_NET_NS"]="required"
    ["CONFIG_PID_NS"]="required"
    ["CONFIG_IPC_NS"]="required"
    ["CONFIG_UTS_NS"]="required"
    ["CONFIG_USER_NS"]="optional"
    ["CONFIG_OVERLAY_FS"]="required"
    ["CONFIG_SQUASHFS"]="required"
    ["CONFIG_EXT4_FS"]="required"
    ["CONFIG_F2FS_FS"]="present"
    ["CONFIG_BINFMT_ELF"]="required"
    ["CONFIG_BINFMT_SCRIPT"]="required"
    ["CONFIG_FUTEX"]="required"
    ["CONFIG_TMPFS"]="required"
    ["CONFIG_PROC_FS"]="required"
    ["CONFIG_SYSFS"]="required"
)

for key in "${!PMOS_REQS[@]}"; do
    val=$(grep "^${key}=" "$CONFIG" | cut -d= -f2)
    if [ -z "$val" ]; then
        val=$(grep "^# ${key} is not set" "$CONFIG" | wc -l)
        if [ "$val" -gt 0 ]; then
            val="NOT SET"
        else
            val="MISSING"
        fi
    fi
    printf "  %-40s %s (%s)\n" "$key" "$val" "${PMOS_REQS[$key]}"
done | sort

echo ""
echo "Analysis complete."
