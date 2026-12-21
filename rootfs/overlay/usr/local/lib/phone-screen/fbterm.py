#!/usr/bin/python3
"""Shows a terminal on the phone's screen.

The Samsung kernel has no Linux console (no CONFIG_VT), so this does its job: it runs a program in a
pseudo-terminal, follows its output with pyte and draws the characters on /dev/fb0 with the font
that font.py makes.

fbterm.py FONT_FOLDER COMMAND...
"""
import fcntl
import mmap
import os
import pty
import select
import signal
import struct
import sys
import termios
import time

import pyte
from PIL import Image

FOLDER, COMMAND = sys.argv[1], sys.argv[2:]
LIB = os.path.dirname(os.path.abspath(__file__))
FBIOGET_VSCREENINFO, FBIOGET_FSCREENINFO, FBIOPAN_DISPLAY, FBIOBLANK = 0x4600, 0x4602, 0x4606, 0x4611
# the panel shows the bytes of a pixel in this order
ORDER = os.environ.get("FB_ORDER", "RGBA")
NAMES = ["black", "red", "green", "brown", "blue", "magenta", "cyan", "white"]


def font(path):
    """Glyphs of a PSF2 font and the place of each character."""
    with open(path, "rb") as f:
        data = f.read()
    _, _, size, _, count, each, height, width = struct.unpack_from("<8I", data)
    glyphs = [Image.frombytes("1", (width, height), data[size + i * each:size + (i + 1) * each]) for i in range(count)]
    places, place, rest = {}, 0, data[size + count * each:]
    for entry in rest.split(b"\xff")[:count]:
        for char in entry.decode(errors="ignore"):
            places.setdefault(char, place)
        place += 1
    return glyphs, places, width, height


def theme():
    name = "cognova"
    try:
        with open("/home/sifat/.config/phone-screen-theme") as f:
            name = f.read().strip() or name
    except OSError:
        pass
    with open(f"{LIB}/themes/{name}") as f:
        values = [line for line in f.read().split("\n") if line and not line.startswith("#")][0].split()
    return [tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for v in values]


class Screen:
    def __init__(self):
        self.fd = os.open("/dev/fb0", os.O_RDWR)
        v = fcntl.ioctl(self.fd, FBIOGET_VSCREENINFO, bytes(160))
        self.var = bytearray(v)
        self.w, self.h, _, self.vh = struct.unpack_from("4I", v)
        self.stride = struct.unpack_from("I", fcntl.ioctl(self.fd, FBIOGET_FSCREENINFO, bytes(80)), 48)[0]
        self.map = mmap.mmap(self.fd, self.stride * self.vh)
        fcntl.ioctl(self.fd, FBIOBLANK, 0)      # the display controller draws nothing until it is unblanked

    def show(self, image, top, bottom):
        raw = image.crop((0, top, self.w, bottom)).tobytes("raw", ORDER)
        for y in range(bottom - top):
            o = (top + y) * self.stride
            self.map[o:o + self.w * 4] = raw[y * self.w * 4:(y + 1) * self.w * 4]
        struct.pack_into("II", self.var, 16, 0, 0)
        fcntl.ioctl(self.fd, FBIOPAN_DISPLAY, bytes(self.var))     # sends the picture to the panel


def main():
    glyphs, places, cw, ch = font(f"{FOLDER}/font.psf")
    out = Screen()
    cols, rows = out.w // cw, out.h // ch
    left, top = (out.w - cols * cw) // 2, (out.h - rows * ch) // 2
    colours = theme()
    image = Image.new("RGBA", (out.w, out.h), colours[0] + (255,))

    pid, master = pty.fork()
    if pid == 0:
        os.environ.update(TERM="linux", LANG="C.UTF-8", COLUMNS=str(cols), LINES=str(rows))
        os.execvp(COMMAND[0], COMMAND)
    fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
    signal.signal(signal.SIGTERM, lambda *_: (os.kill(pid, signal.SIGTERM), sys.exit(0)))

    term = pyte.Screen(cols, rows)
    stream = pyte.ByteStream(term)

    def colour(name, bold, default):
        if name == "default":
            return colours[default]
        if name in NAMES:
            return colours[NAMES.index(name) + (8 if bold else 0)]
        if name.startswith("bright") and name[6:] in NAMES:
            return colours[NAMES.index(name[6:]) + 8]
        if len(name) == 6:
            return tuple(int(name[i:i + 2], 16) for i in (0, 2, 4))
        return colours[default]

    out.show(image, 0, out.h)
    while True:
        ready = select.select([master], [], [], 1)[0]
        if not ready:
            continue
        try:
            data = os.read(master, 65536)
        except OSError:
            break
        if not data:
            break
        stream.feed(data)
        # gather the output of a burst before drawing
        while select.select([master], [], [], 0.03)[0]:
            try:
                more = os.read(master, 65536)
            except OSError:
                more = b""
            if not more:
                break
            stream.feed(more)
        if not term.dirty:
            continue
        lines = sorted(term.dirty)
        term.dirty.clear()
        for y in lines:
            row = term.buffer[y]
            for x in range(cols):
                cell = row[x]
                fg = colour(cell.fg, cell.bold, 7)
                bg = colour(cell.bg, False, 0)
                if cell.reverse:
                    fg, bg = bg, fg
                box = (left + x * cw, top + y * ch, left + (x + 1) * cw, top + (y + 1) * ch)
                image.paste(bg + (255,), box)
                char = cell.data or " "
                if char != " " and char in places:
                    image.paste(fg + (255,), box, glyphs[places[char]])
        out.show(image, top + lines[0] * ch, top + (lines[-1] + 1) * ch)
    os.waitpid(pid, 0)


main()
