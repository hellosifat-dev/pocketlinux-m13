#!/usr/bin/python3
"""Makes the console font from JetBrains Mono, with lines, graph blocks, the logo and the name.

font.py OUTPUT_FOLDER writes font.psf and art.json.
"""
import json
import struct
import sys

from PIL import Image, ImageDraw, ImageFont

from brand import MAKER, SAIL, logo

TTF = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf"
BIG = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
W, H, COUNT = 16, 32, 512
OUT = sys.argv[1]


def typeface(size, path=TTF):
    return ImageFont.truetype(path, size)


def text(string, font, size):
    image = Image.new("1", size)
    draw = ImageDraw.Draw(image)
    draw.fontmode = "1"
    draw.text((0, size[1] * 0.83), string, 1, font=font, anchor="ls")
    return image


glyphs, chars = [bytes(W // 8 * H)] * COUNT, [""] * COUNT
places = [i for i in range(1, COUNT) if not (32 <= i < 127 or 160 <= i < 256)]


def add(char, pixel):
    """Adds a character; pixel(x, y) says whether a point is set."""
    if char in chars:
        place = chars.index(char)
    else:
        place = ord(char) if ord(char) < 256 else places.pop(0)
    chars[place] = char
    glyphs[place] = b"".join(struct.pack(">H", sum(1 << (W - 1 - x) for x in range(W) if pixel(x, y))) for y in range(H))


normal = typeface(26)
for code in [*range(32, 127), *range(160, 256), *map(ord, "–—‘’“”•…€™−≈≤≥π")]:
    add(chr(code), lambda x, y, image=text(chr(code), normal, (W, H)): image.getpixel((x, y)))

# lines: thickness 2, arms up, down, left, right
for char, arms in {"─": "lr", "│": "ud", "┌": "dr", "┐": "dl", "└": "ur", "┘": "ul", "├": "udr", "┤": "udl",
                   "┬": "dlr", "┴": "ulr", "┼": "udlr", "━": "LR"}.items():
    def line(x, y, arms=arms):
        if "L" in arms:
            return 13 <= y <= 18
        return (7 <= x <= 8 and ("u" in arms and y <= 16 or "d" in arms and y >= 15)
                or 15 <= y <= 16 and ("l" in arms and x <= 8 or "r" in arms and x >= 7))
    add(char, line)
for char, sx, sy in (("╭", 1, 1), ("╮", -1, 1), ("╰", 1, -1), ("╯", -1, -1)):
    def arc(x, y, sx=sx, sy=sy):
        dx, dy = (x - 7.5) * sx, (y - 15.5) * sy
        if dx > 8 or dy > 8:
            return abs(dx) <= 1 if dy > 8 else abs(dy) <= 1
        return abs(((8 - dx) ** 2 + (8 - dy) ** 2) ** 0.5 - 8) <= 1
    add(char, arc)
for char, turn in {"↑": lambda x, y: (x, y), "↓": lambda x, y: (x, 31 - y),
                   "←": lambda x, y: (y - 8, x + 8), "→": lambda x, y: (y - 8, 23 - x)}.items():
    def arrow(x, y, turn=turn):
        x, y = turn(x, y)
        return 8 <= y <= 24 and (7 <= x <= 8 or y <= 14 and 5 <= y - abs(x - 7.5) + 0.5 - 2 <= 8)
    add(char, arrow)
for n in range(1, 9):
    add(chr(0x2580 + n), lambda x, y, n=n: y >= H - n * 4)
add("▀", lambda x, y: y < H // 2)
add("▌", lambda x, y: x < W // 2)
add("▐", lambda x, y: x >= W // 2)
add("░", lambda x, y: (x + y * 2) % 4 == 0)
add("▒", lambda x, y: (x + y) % 2 == 0)
add("●", lambda x, y: (x - 7.5) ** 2 + (y - 16.5) ** 2 <= 27)
add("■", lambda x, y: 3 <= x <= 12 and 12 <= y <= 21)
add("✔", lambda x, y: abs(y - 22 + (x - 6 if x >= 6 else 6 - x)) <= 2 and 2 <= x <= 14)
add("✳", lambda x, y: (x - 7.5) ** 2 + (y - 16) ** 2 <= 42 and min(abs(x - 7.5), abs(y - 16), abs(abs(x - 7.5) - abs(y - 16)) / 1.4) <= 1.1)

used = set()


def cells(width, height, pixel):
    """Cuts a picture into characters. They are Braille letters with a similar look, so that other
    terminals show it roughly, while this font holds the exact points."""
    rows = []
    for cy in range(height):
        row = ""
        for cx in range(width):
            area = [[bool(pixel(cx * W + x, cy * H + y)) for x in range(W)] for y in range(H)]
            total = sum(map(sum, area))
            if total in (0, W * H):
                row += "█" if total else " "
                continue
            dots = 0
            for bit, (dx, dy) in enumerate(((0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (0, 3), (1, 3))):
                dots |= (sum(area[dy * 8 + j][dx * 8 + i] for j in range(8) for i in range(8)) > 32) << bit
            code = min((c for c in range(1, 256) if c not in used), key=lambda c: bin(c ^ dots).count("1"))
            used.add(code)
            add(chr(0x2800 + code), lambda x, y: area[y][x])
            row += chr(0x2800 + code)
        rows.append(row)
    return rows


big = typeface(84, BIG)
tag = typeface(25, "/usr/share/fonts/opentype/inter/Inter-Medium.otf")
LOGO = 8                # rows of the logo; it is twice as many characters wide


def word(string, face, rows, base, track=0):
    """Text set like the start animation, proportional, as a picture as wide as it needs."""
    width = round(sum(face.getlength(c) + track for c in string)) + 4
    image = Image.new("1", ((width + 15) // 16 * 16, rows * H))
    draw = ImageDraw.Draw(image)
    draw.fontmode = "1"
    x = 0
    for letter in string:
        draw.text((x, base), letter, 1, font=face, anchor="ls")
        x += face.getlength(letter) + track
    return image


def part(x, y):
    scale = LOGO * H / 100
    return logo((x + 0.5) / scale, (y + 0.5) / scale)


def picture(image):
    return cells(image.width // 16, image.height // H, lambda a, b: image.getpixel((a, b)))


# the maker's name and the line under it, as in the start animation; "sail" marks the characters that
# get the second colour
art = {"logo": cells(LOGO * 2, LOGO, part),
       "sail": [[any(part(cx * W + x, cy * H + y) == SAIL for x in range(0, W, 2) for y in range(0, H, 2))
                 for cx in range(LOGO * 2)] for cy in range(LOGO)],
       "name": [picture(word("".join(MAKER), big, 3, 76, -3)), picture(word(".", big, 3, 76))],
       "tag": [picture(word("A pocket home for everything you ", tag, 1, 24)), picture(word("build.", tag, 1, 24))]}

with open(f"{OUT}/font.psf", "wb") as f:
    f.write(struct.pack("<8I", 0x864AB572, 0, 32, 1, COUNT, W // 8 * H, H, W) + b"".join(glyphs))
    f.write(b"".join(char.encode() + b"\xff" for char in chars))
with open(f"{OUT}/art.json", "w") as f:
    json.dump(art, f)
print(f"{len(used)} picture characters, {len(places)} places left")
