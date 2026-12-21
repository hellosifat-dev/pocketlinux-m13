#!/usr/bin/env python3
"""Make an M13 boot image from the stock one: keeps Samsung's header, DTB and layout, swaps kernel,
ramdisk and command line.   make-bootimg.py STOCK_BOOT.img KERNEL_Image RAMDISK.cpio.gz OUT.img "cmdline"
"""
import struct, sys, hashlib
stock, kern, rd, out, cmd = sys.argv[1:6]
d = bytearray(open(stock, 'rb').read())
ks, ka, rs, ra, ss, sa, ta, pg, hv = struct.unpack('<9I', d[8:44])
assert d[:8] == b'ANDROID!' and hv == 2 and ss == 0, 'unexpected stock image'
hsz, dtbsz = struct.unpack('<II', d[1632+12:1632+20])
up = lambda n: (n + pg - 1) // pg * pg
o = pg + up(ks) + up(rs)
dtb = bytes(d[o:o+dtbsz])
tail = bytes(d[o+up(dtbsz):]).rstrip(b'\0')   # e.g. SEANDROIDENFORCE marker
k = open(kern, 'rb').read(); r = open(rd, 'rb').read()
hdr = bytearray(d[:pg])
struct.pack_into('<I', hdr, 8, len(k)); struct.pack_into('<I', hdr, 16, len(r))
c = cmd.encode(); assert len(c) < 512
hdr[64:576] = c.ljust(512, b'\0')
sha = hashlib.sha1(); 
for blob in (k, r, b'', dtb): sha.update(blob); sha.update(struct.pack('<I', len(blob)))
hdr[576:608] = sha.digest().ljust(32, b'\0')
pad = lambda b: b + b'\0' * (up(len(b)) - len(b))
img = bytes(hdr) + pad(k) + pad(r) + pad(dtb) + tail
open(out, 'wb').write(img)
print('kernel', len(k), 'ramdisk', len(r), 'dtb', len(dtb), 'tail', tail[:16], 'total', len(img))
