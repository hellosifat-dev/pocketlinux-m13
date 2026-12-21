"""The name and logo of Pocket Linux.

The logo is a cog with a star in its middle, the mark of its maker CogNova. Shapes in a field of
100 x 100, the same as in docs/design/logo.svg.
"""
import math

NAME = ("Pocket", "Linux")
# the start animation shows the maker's brand
MAKER = ("Cog", "Nova")
BYLINE = "by Sifat"
HULL, SAIL = 1, 2       # the cog, the star
TEETH, TOP, ROOT, HOLE = 10, 46, 38, 26


def segment(x, y, a, b):
    """Distance of a point from a line."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


def tooth(share):
    """How far out the cog reaches at a share, 0 to 1, of one tooth: flat root, flank, flat top, flank."""
    if share < 0.16 or share > 0.76:
        return ROOT
    if share < 0.30:
        return ROOT + (TOP - ROOT) * (share - 0.16) / 0.14
    if share <= 0.62:
        return TOP
    return TOP - (TOP - ROOT) * (share - 0.62) / 0.14


def logo(x, y):
    """0 for the ground, HULL or SAIL."""
    r = math.hypot(x - 50, y - 50)
    if r <= 17 and min(segment(x, y, (50 + 17 * math.cos(a), 50 + 17 * math.sin(a)),
                               (50 - 17 * math.cos(a), 50 - 17 * math.sin(a)))
                       for a in (math.radians(-90), math.radians(-30), math.radians(30))) <= 3.4:
        return SAIL
    if HOLE <= r <= TOP:
        turn = (math.degrees(math.atan2(y - 50, x - 50)) % (360 / TEETH)) / (360 / TEETH)
        if r <= tooth(turn):
            return HULL
    return 0
