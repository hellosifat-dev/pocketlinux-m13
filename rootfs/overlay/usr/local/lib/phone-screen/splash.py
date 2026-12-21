#!/usr/bin/python3
"""The start animation on the phone's screen, 1080 x 2408 at 32 bits.

splash.py               plays it on /dev/fb0 until phone-screen.service stops it
splash.py --first FILE  writes the first picture, gzip-compressed, for init

The maker's brand, CogNova by Sifat, in the style of the maker's other work: near-black ground with
a faint dot grid and a warm glow, warm white type, one rust accent, a tight bold sans and a spaced
monospace label. In order: the mark (a cog with a star) spins in and keeps turning; the name is
typed, each new letter glowing rust before it cools to white; the label slides in; the headline
rises line by line out of a mask and a hand-drawn line runs under its last word. Below, a small list
shows what systemd is starting; at the bottom a light runs along the rule and a clock counts the
seconds since the phone was switched on.
Needs python3-pil, fonts-inter and fonts-jetbrains-mono.
"""
import gzip
import math
import os
import subprocess
import sys
import threading
import time

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brand import BYLINE, MAKER

W, H = 1080, 2408
# the panel shows the bytes of a pixel in this order
ORDER = "RGBA"
INK, PAPER, RUST = (20, 20, 20), (246, 244, 238), (204, 72, 40)
MUTED, RULE, DOT = (139, 136, 128), (46, 45, 42), (40, 40, 38)
INTER = "/usr/share/fonts/opentype/inter/"
MONO = "/usr/share/fonts/truetype/jetbrains-mono/"
MARGIN = 96
MARK_TOP, MARK_BOX = 300, 260          # the mark, a square band at the left margin
NAME_TOP, NAME_H = 590, 190            # the typed name, its letters stand on row 150 of the band
BY_TOP, BY_H = 780, 80                 # the spaced label under it
HEAD_TOP, HEAD_H = 1010, 600           # a small eyebrow line and the headline of three lines
STATUS_TOP, STATUS_H = 1780, 230      # what systemd is starting now
FOOT_TOP, FOOT_H = 2110, 190          # the rule with its running light, the system's name, the clock
EYEBROW = "01 / POCKET SERVER"
HEADLINE = (("A pocket home", None), ("for everything", None), ("you ", "build"))
SYSTEM = "POCKET LINUX 1.0"
FPS, CYCLE = 12, 3.0                   # frames a second, seconds for the mark to turn by one tooth
TEETH = 10
# when things happen, in seconds
MARK_IN, TYPE_AT, LETTER = 1.0, 0.7, 0.11
BY_AT, HEAD_AT, LINE_GAP, RISE = 0.25, 0.45, 0.22, 0.45   # after the name is typed


def ease(x):
    """Fast at first, gentle at the end."""
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def font(path, size):
    return ImageFont.truetype(path, size)


def mix(a, b, t):
    t = min(1.0, max(0.0, t))
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def tracked(draw, x, y, text, face, fill, track):
    """Text with tighter or looser letter spacing; returns where it ends."""
    for letter in text:
        draw.text((x, y), letter, fill, font=face, anchor="ls")
        x += face.getlength(letter) + track
    return x


def tracked_length(text, face, track):
    return sum(face.getlength(letter) + track for letter in text)


def asterisk(draw, cx, cy, radius, turn, width, fill, arms=6):
    """The star of the brand, with round ends."""
    for k in range(arms // 2):
        a = math.radians(turn + 360 / arms * k)
        dx, dy = radius * math.cos(a), radius * math.sin(a)
        draw.line((cx - dx, cy - dy, cx + dx, cy + dy), fill=fill, width=width)
        for sx in (1, -1):
            x, y, r = cx + sx * dx, cy + sx * dy, width / 2
            draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def backdrop():
    """The ground: near black, a faint dot grid and a warm glow behind the mark."""
    image = Image.new("RGB", (W, H), INK)
    glow = Image.radial_gradient("L").point(lambda v: round(255 * max(0, 1 - v / 128) ** 2.2))
    cx, cy = MARGIN + 100, MARK_TOP + MARK_BOX // 2
    image.paste(mix(INK, RUST, 0.13), (cx - 700, cy - 700), glow.resize((1400, 1400), Image.BICUBIC))
    draw = ImageDraw.Draw(image)
    for y in range(24, H, 44):
        for x in range(24, W, 44):
            draw.rectangle((x, y, x + 1, y + 1), fill=mix(image.getpixel((x, y)), DOT, 0.8))
    return image


def mark(turn, size=1.0, strength=1.0):
    """The mark with transparency: the cog turned by turn degrees, the star turning the other way."""
    scale = 2
    box = MARK_BOX * scale
    image = Image.new("RGBA", (box, box))
    d = ImageDraw.Draw(image)
    c = box / 2
    outer, root, hole = 112 * scale * size, 90 * scale * size, 66 * scale * size
    pitch = 360 / TEETH
    points = []
    for k in range(TEETH):
        a = turn + k * pitch
        for share, radius in ((0.0, root), (0.16, root), (0.30, outer), (0.62, outer), (0.76, root)):
            angle = math.radians(a + share * pitch)
            points.append((c + radius * math.cos(angle), c + radius * math.sin(angle)))
    alpha = round(255 * strength)
    d.polygon(points, fill=PAPER + (alpha,))
    d.ellipse((c - hole, c - hole, c + hole, c + hole), fill=(0, 0, 0, 0))
    asterisk(d, c, c, 40 * scale * size, -12 * turn, max(1, round(15 * scale * size)), RUST + (alpha,))
    return image.resize((MARK_BOX, MARK_BOX), Image.LANCZOS)


def raw(image):
    return image.convert("RGBA").tobytes("raw", ORDER)


class Screen:
    def __init__(self):
        self.fd = os.open("/dev/fb0", os.O_RDWR)
        self.stride = int(open("/sys/class/graphics/fb0/stride").read())
        # the Samsung framebuffer takes no write(), only mmap
        import mmap
        self.map = mmap.mmap(self.fd, self.stride * H)
        # the display controller draws nothing until it is unblanked, and sends a picture to the
        # panel only when asked to pan; the first of its two pages is the one drawn on
        import fcntl
        import struct
        self.fcntl = fcntl
        fcntl.ioctl(self.fd, 0x4611, 0)                 # FBIOBLANK, unblank
        self.info = bytearray(fcntl.ioctl(self.fd, 0x4600, bytes(160)))     # FBIOGET_VSCREENINFO
        struct.pack_into("II", self.info, 16, 0, 0)     # xoffset, yoffset

    def flush(self):
        try:
            self.fcntl.ioctl(self.fd, 0x4606, bytes(self.info))     # FBIOPAN_DISPLAY
        except OSError:
            pass

    def write(self, data, offset):
        self.map[offset:offset + len(data)] = data

    def put(self, data, top, width=W, left=0):
        row = width * 4
        for y in range(len(data) // row):
            self.write(data[y * row:(y + 1) * row], (top + y) * self.stride + left * 4)

    def restore(self, ground, bands, hole):
        """Paint the ground again, but not where a band is drawn in every frame anyway, so that nothing
        flickers; hole is (top, height, left, width), a band narrower than the screen."""
        row = W * 4
        skip = set()
        for top, height in bands:
            skip.update(range(top, top + height))
        top, height, left, width = hole
        for y in range(H):
            if y in skip:
                continue
            line = ground[y * row:(y + 1) * row]
            if top <= y < top + height:
                self.write(line[:left * 4], y * self.stride)
                self.write(line[(left + width) * 4:], y * self.stride + (left + width) * 4)
            else:
                self.write(line, y * self.stride)


def uptime():
    try:
        return float(open("/proc/uptime").read().split()[0])
    except (OSError, ValueError):
        return None


class Artist:
    def __init__(self):
        self.ground = backdrop()
        self.big = font(INTER + "Inter-ExtraBold.otf", 156)
        self.head = font(INTER + "Inter-Bold.otf", 112)
        self.label = font(MONO + "JetBrainsMono-Medium.ttf", 34)
        self.small = font(MONO + "JetBrainsMono-Regular.ttf", 30)
        self.mark_left = MARGIN - 30

    def piece(self, top, height, left=0, width=W):
        image = self.ground.crop((left, top, left + width, top + height))
        return image, ImageDraw.Draw(image)

    def mark_band(self, turn, size=1.0, strength=1.0):
        image, _ = self.piece(MARK_TOP, MARK_BOX, self.mark_left, MARK_BOX)
        picture = mark(turn, size, strength)
        image.paste(picture, (0, 0), picture)
        return raw(image)

    def name(self, now, cursor):
        """The name at a moment of its typing: letters that came recently are still warm."""
        image, d = self.piece(NAME_TOP, NAME_H)
        whole = "".join(MAKER)
        x = MARGIN
        for i, letter in enumerate(whole):
            age = now - (TYPE_AT + LETTER * i)
            if age < 0:
                break
            d.text((x, 150), letter, mix(RUST, PAPER, age / 0.4), font=self.big, anchor="ls")
            x += self.big.getlength(letter) - 5
        else:
            dot = ease((now - (TYPE_AT + LETTER * len(whole))) / 0.3)
            if dot > 0:
                r, cx = 16 * dot, x + 24
                d.ellipse((cx - r, 134 - r, cx + r, 134 + r), fill=RUST)
                x += 50
        if cursor:
            d.rectangle((x + 10, 38, x + 22, 156), fill=RUST)
        return raw(image)

    def byline(self, share):
        image, d = self.piece(BY_TOP, BY_H)
        colour = mix(INK, RUST, share)
        shift = round(-24 * (1 - share))
        asterisk(d, MARGIN + 13 + shift, 38, 13, 90 * (1 - share), 3, colour, 8)
        spaced = "  ".join(" ".join(word) for word in BYLINE.upper().split())
        d.text((MARGIN + 46 + shift, 50), spaced, colour, font=self.label, anchor="ls")
        return raw(image)

    def headline(self, later):
        """The eyebrow and the headline, `later` seconds after they began to come in."""
        image, d = self.piece(HEAD_TOP, HEAD_H)
        lead, first = 128, 100
        share = ease(later / 0.4)          # the eyebrow: a short rust line, then the label
        if share > 0:
            d.line((MARGIN, 52, MARGIN + 44 * share, 52), fill=RUST, width=3)
            d.text((MARGIN + 64, 63), EYEBROW, mix(INK, MUTED, share), font=self.small, anchor="ls")
        for i, (text, accent) in enumerate(HEADLINE):
            share = ease((later - 0.2 - i * LINE_GAP) / RISE)
            if share <= 0:
                continue
            # each line rises inside its own box, which hides it until it comes up
            line = Image.new("RGBA", (W, lead + 12))
            ld = ImageDraw.Draw(line)
            y = 108 + round(lead * 0.9 * (1 - share))
            x = tracked(ld, MARGIN, y, text, self.head, PAPER, -3)
            if accent:
                x = tracked(ld, x, y, accent, self.head, RUST, -3)
                tracked(ld, x, y, ".", self.head, PAPER, -3)
            image.paste(line, (0, first + i * lead), line)
        drawn = ease((later - 0.2 - 2 * LINE_GAP - RISE) / 0.55)
        if drawn > 0:
            left = MARGIN + tracked_length(HEADLINE[2][0], self.head, -3)
            width = tracked_length(HEADLINE[2][1], self.head, -3)
            base, steps = first + 2 * lead + 108 + 32, 40
            points = [(left + 4 + s / steps * (width - 8), base + 10 * (2 * s / steps - 1) ** 2 - 6 * s / steps)
                      for s in range(max(2, round(drawn * steps)) + 1)]
            d.line(points, fill=RUST, width=8, joint="curve")
            for x, y in (points[0], points[-1]):
                d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=RUST)
        return raw(image)

    def foot(self, now):
        """The rule with a running light, the system's name, and the seconds since power on."""
        image, d = self.piece(FOOT_TOP, FOOT_H)
        x0, x1 = MARGIN, W - MARGIN
        d.line((x0, 12, x1, 12), fill=RULE, width=3)
        if now is not None:
            span = 220
            head = x0 - span + ((now * 0.45) % 1) * (x1 - x0 + span)
            for k in range(10):         # a light with a fading tail
                a, b = head + span * k / 10, head + span * (k + 1) / 10
                if b > x0 and a < x1:
                    d.line((max(x0, a), 12, min(x1, b), 12), fill=mix(RULE, RUST, (k + 1) / 10), width=3)
        d.text((x0, 96), SYSTEM, MUTED, font=self.small, anchor="ls")
        seconds = uptime()
        if now is not None and seconds is not None:
            clock = f"BOOT  {int(seconds // 60):02d}:{seconds % 60:04.1f}"
            d.text((x1, 96), clock, MUTED, font=self.small, anchor="rs")
        return raw(image)

    def status(self, now, jobs):
        """A small live list: what is starting now, newest first."""
        image, d = self.piece(STATUS_TOP, STATUS_H)
        share = ease(now / 0.6)
        lit = int(now * 2) % 2 == 0
        d.rectangle((MARGIN, 26, MARGIN + 12, 38), fill=RUST if lit else mix(INK, RUST, 0.35))
        if jobs.count is None:
            title = "STARTING"
        elif jobs.count:
            title = f"STARTING  {jobs.count} JOB{'S' if jobs.count != 1 else ''}"
        else:
            title = "ALL SERVICES UP"
        d.text((MARGIN + 30, 40), title, mix(INK, MUTED, share), font=self.small, anchor="ls")
        for i, unit in enumerate(jobs.units):
            colour = mix(INK, PAPER if i == 0 else MUTED, share * (1 - 0.3 * i))
            d.text((MARGIN + 30, 100 + i * 50), unit[:44], colour, font=self.small, anchor="ls")
        return raw(image)

    def first_picture(self):
        image = self.ground.copy()
        foot = Image.frombytes("RGBA", (W, FOOT_H), self.foot(None), "raw", ORDER).convert("RGB")
        image.paste(foot, (0, FOOT_TOP))
        return image


class Jobs(threading.Thread):
    """What systemd is starting now, asked once a second beside the drawing."""

    def __init__(self):
        super().__init__(daemon=True)
        self.units, self.count = [], None

    def run(self):
        while True:
            try:
                out = subprocess.run(["systemctl", "list-jobs", "--no-legend", "--no-pager", "--plain"],
                                     capture_output=True, text=True, timeout=3).stdout
                rows = [line.split() for line in out.splitlines() if len(line.split()) >= 4]
                rows.sort(key=lambda r: r[3] != "running")
                self.units = [r[1] for r in rows if r[1].endswith((".service", ".mount", ".socket"))][:3]
                self.count = len(rows)
            except (OSError, subprocess.SubprocessError):
                pass
            time.sleep(1)


def hide_cursor():
    """The kernel's console blinks its cursor in the corner once it takes the screen."""
    try:
        with open("/dev/tty1", "w") as tty:
            tty.write("\033[?25l")
    except OSError:
        pass


def play():
    screen, art, jobs = Screen(), Artist(), Jobs()
    jobs.start()
    ground = raw(art.first_picture())
    screen.put(ground, 0)
    screen.flush()
    count = int(FPS * CYCLE)
    turning = [None] * count
    typed = TYPE_AT + LETTER * len("".join(MAKER)) + 0.3     # the name and its dot are there
    done = {}
    start, frame, refreshed = time.monotonic(), 0, 0.0
    while True:
        now = time.monotonic() - start
        if now - refreshed > 2:     # the kernel's console may have painted over us; the bands follow at once
            refreshed = now
            hide_cursor()
            bands = [(NAME_TOP, NAME_H), (FOOT_TOP, FOOT_H)]
            if now > typed:
                bands += [(BY_TOP, BY_H), (STATUS_TOP, STATUS_H)]
            if now > typed + HEAD_AT:
                bands.append((HEAD_TOP, HEAD_H))
            screen.restore(ground, bands, (MARK_TOP, MARK_BOX, art.mark_left, MARK_BOX))
        # the mark spins in, then turns by one tooth in each cycle
        i = frame % count
        if now < MARK_IN:
            e = ease(now / MARK_IN)
            band = art.mark_band(360 / TEETH * i / count - 140 * (1 - e), 0.55 + 0.45 * e, e)
        else:
            if turning[i] is None:
                turning[i] = art.mark_band(360 / TEETH * i / count)
            band = turning[i]
        screen.put(band, MARK_TOP, MARK_BOX, art.mark_left)

        if now < typed:
            screen.put(art.name(now, True), NAME_TOP)
        else:
            after = now - typed
            cursor = after < 1.6 and int(after * 2.5) % 2 == 0
            if ("name", cursor) not in done:
                done["name", cursor] = art.name(typed + 1, cursor)
            screen.put(done["name", cursor], NAME_TOP)
            by = ease((after - BY_AT) / 0.4)
            if by < 1:
                screen.put(art.byline(by), BY_TOP)
            else:
                done.setdefault("by", art.byline(1))
                screen.put(done["by"], BY_TOP)
            later = after - HEAD_AT
            if 0 < later < 2.2:
                screen.put(art.headline(later), HEAD_TOP)
            elif later >= 2.2:
                if "head" not in done:
                    done["head"] = art.headline(5)
                screen.put(done["head"], HEAD_TOP)
        if now > typed:
            screen.put(art.status(now - typed, jobs), STATUS_TOP)
        screen.put(art.foot(now), FOOT_TOP)
        screen.flush()
        frame += 1
        time.sleep(max(0, start + frame / FPS - time.monotonic()))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--first"]:
        with open(sys.argv[2], "wb") as f:
            f.write(gzip.compress(raw(Artist().first_picture()), 9, mtime=0))
    else:
        play()
