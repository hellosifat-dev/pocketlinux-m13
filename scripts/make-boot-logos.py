#!/usr/bin/python3
"""Replaces Samsung's pictures in the up_param partition with Pocket Linux ones (CogNova style).

Usage: make-boot-logos.py UP_PARAM_IN UP_PARAM_OUT

up_param is a plain tar of baseline JPEG files that the Samsung bootloader shows. Only these are
replaced, at the same size: logo.jpg (start picture), svb_orange.jpg (the "unlocked" screen that
waits for the Power key) and booting_warning.jpg (the "not official software" note). Everything else
is copied unchanged. Keep a copy of the original partition: writing it back undoes this.
"""
import io
import math
import os
import sys
import tarfile

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "rootfs", "overlay", "usr", "local", "lib", "phone-screen"))
from brand import HULL, MAKER, NAME, SAIL, logo  # noqa: E402

GROUND, WHITE, RUST, DIM = (20, 20, 20), (246, 244, 238), (195, 68, 36), (120, 116, 108)
# the bootloader draws the smaller pictures on black, so those use a black ground
BLACK = (0, 0, 0)
FONTS = "/usr/share/fonts/opentype/inter"
MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"


def font(weight, size):
    return ImageFont.truetype(f"{FONTS}/Inter-{weight}.otf", size)


def mark(size, ground=GROUND):
    """The cog with the star, drawn at 4x and scaled down for smooth edges."""
    big = size * 4
    im = Image.new("RGB", (big, big), ground)
    px = im.load()
    for y in range(big):
        for x in range(big):
            part = logo(x * 100 / big, y * 100 / big)
            if part:
                px[x, y] = WHITE if part == HULL else RUST
    return im.resize((size, size), Image.LANCZOS)


def centred(draw, y, text, fnt, fill, width):
    w = draw.textlength(text, font=fnt)
    draw.text(((width - w) / 2, y), text, font=fnt, fill=fill)


def two_tone(draw, y, words, fnt, width):
    """'Pocket Linux' with the second word in rust."""
    gap = fnt.size * 0.28
    total = sum(draw.textlength(w, font=fnt) for w in words) + gap
    x = (width - total) / 2
    for word, colour in zip(words, (WHITE, RUST)):
        draw.text((x, y), word, font=fnt, fill=colour)
        x += draw.textlength(word, font=fnt) + gap


def start_picture(w, h):
    im = Image.new("RGB", (w, h), GROUND)
    m = mark(int(w * 0.42))
    im.paste(m, ((w - m.width) // 2, int(h * 0.30)))
    d = ImageDraw.Draw(im)
    two_tone(d, int(h * 0.30) + m.height + int(h * 0.04), NAME, font("SemiBold", int(w * 0.085)), w)
    centred(d, int(h * 0.90), f"{MAKER[0]}{MAKER[1]} by Sifat", ImageFont.truetype(MONO, int(w * 0.03)), DIM, w)
    return im


def power_screen(w, h):
    im = Image.new("RGB", (w, h), BLACK)
    m = mark(int(w * 0.34), BLACK)
    top = int(h * 0.30)
    im.paste(m, ((w - m.width) // 2, top))
    d = ImageDraw.Draw(im)
    two_tone(d, top + m.height + int(h * 0.035), NAME, font("SemiBold", int(w * 0.08)), w)
    body = font("Regular", int(w * 0.036))
    y = top + m.height + int(h * 0.11)
    for line in ("The bootloader is unlocked:", "this phone runs its own system."):
        centred(d, y, line, body, DIM, w)
        y += int(body.size * 1.5)
    # the Power symbol and the request, where Samsung's screen had it
    cta = font("Medium", int(w * 0.042))
    text = "Press Power to start"
    tw = d.textlength(text, font=cta)
    r = cta.size * 0.45
    x0 = (w - tw - r * 2 - cta.size * 0.6) / 2
    cy = int(h * 0.94)
    d.arc((x0, cy - r, x0 + 2 * r, cy + r), 300, 240, fill=RUST, width=max(2, int(r / 5)))
    d.line((x0 + r, cy - r * 1.25, x0 + r, cy - r * 0.15), fill=RUST, width=max(2, int(r / 5)))
    d.text((x0 + 2 * r + cta.size * 0.6, cy - cta.size * 0.62), text, font=cta, fill=WHITE)
    return im


def note(w, h):
    im = Image.new("RGB", (w, h), BLACK)
    d = ImageDraw.Draw(im)
    centred(d, int(h * 0.42), "Pocket Linux", font("Medium", int(h * 0.09)), DIM, w)
    return im


def jpeg(im):
    out = io.BytesIO()
    im.save(out, "JPEG", quality=92, optimize=False, progressive=False, subsampling=2)
    return out.getvalue()


MAKERS = {"logo.jpg": start_picture, "svb_orange.jpg": power_screen, "booting_warning.jpg": note}


def main(src, dst):
    size = os.path.getsize(src)
    with tarfile.open(src) as tin:
        members = [(m, tin.extractfile(m).read()) for m in tin.getmembers()]
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.USTAR_FORMAT) as tout:
        for m, data in members:
            if m.name in MAKERS:
                w, h = Image.open(io.BytesIO(data)).size
                data = jpeg(MAKERS[m.name](w, h))
                m.size = len(data)
                print(f"{m.name}: {w}x{h}, {len(data)} bytes")
            tout.addfile(m, io.BytesIO(data))
    blob = out.getvalue()
    if len(blob) > size:
        sys.exit(f"too large: {len(blob)} > {size}")
    with open(dst, "wb") as f:
        f.write(blob + b"\0" * (size - len(blob)))


if __name__ == "__main__":
    main(*sys.argv[1:3])
