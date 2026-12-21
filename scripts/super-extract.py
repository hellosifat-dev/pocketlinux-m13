#!/usr/bin/env python3
"""Writes one logical partition out of an Android super image (liblp format, unsparsed).

  super-extract.py super.img vendor vendor.img

For the speaker and the sensor setup: from the phone's own stock AP file take super.img.lz4,
then  lz4 -d super.img.lz4 super.sparse && simg2img super.sparse super.img,  extract vendor,
mount it read-only and copy vendor/firmware/* to /vendor/firmware on the phone and
vendor/etc/mixer_paths.xml to /vendor/etc. These are Samsung's files: never put them in this repository.
"""
import struct
import sys

src, want, out = sys.argv[1:4]
f = open(src, "rb")
f.seek(4096)
magic, _size = struct.unpack("<II", f.read(8))
assert magic == 0x616C4467, hex(magic)
f.seek(4096 + 40)
max_size, slots, block = struct.unpack("<III", f.read(12))
base = 4096 + 4096 * 2
f.seek(base)
head = f.read(256)
magic, major, minor, hsize = struct.unpack("<IHHI", head[:12])
assert magic == 0x414C5030, hex(magic)
tables = struct.unpack("<12I", head[80:128])
parts, extents = tables[0:3], tables[3:6]
f.seek(base + hsize)
body = f.read(max_size)
names = []
for i in range(parts[1]):
    e = body[parts[0] + i * parts[2]:][:parts[2]]
    name = e[:36].rstrip(b"\0").decode()
    _attr, first, count, _group = struct.unpack("<4I", e[36:52])
    names.append(name)
    if name != want:
        continue
    with open(out, "wb") as o:
        for j in range(first, first + count):
            x = body[extents[0] + j * extents[2]:][:extents[2]]
            sectors, kind, data, _src = struct.unpack("<QIQI", x[:24])
            if kind == 0:
                f.seek(data * 512)
                left = sectors * 512
                while left:
                    chunk = f.read(min(left, 1 << 24))
                    o.write(chunk)
                    left -= len(chunk)
            else:
                o.write(b"\0" * sectors * 512)
    print("wrote", name)
print("partitions:", names)
