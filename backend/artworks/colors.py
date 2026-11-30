"""Colour utilities shared by the catalogue, seeding and the recognition module."""
import colorsys

FAMILIES = ["red", "orange", "yellow", "green", "teal", "blue", "purple", "pink", "brown", "neutral"]


def rgb_to_hex(rgb):
    return "#{:02x}{:02x}{:02x}".format(*[int(max(0, min(255, c))) for c in rgb])


def hex_to_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_family(r, g, b):
    """Map an RGB colour to one of FAMILIES using HSV thresholds."""
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    hue = h * 360
    if s < 0.14 or v < 0.14:
        return "neutral"
    if 12 <= hue < 48 and v < 0.62 and s < 0.85:
        return "brown"
    if hue < 14 or hue >= 345:
        return "pink" if (s < 0.5 and v > 0.78) else "red"
    if hue < 40:
        return "orange"
    if hue < 70:
        return "yellow"
    if hue < 165:
        return "green"
    if hue < 200:
        return "teal"
    if hue < 255:
        return "blue"
    if hue < 300:
        return "purple"
    return "pink"


def family_from_clusters(clusters):
    """clusters: list of {"hex": "#rrggbb", "pct": float}. Returns the dominant colour family.

    Neutral clusters (greys, near-black, near-white) are down-weighted so that a
    blue painting with a dark border is still described as blue.
    """
    votes = {}
    for c in clusters:
        fam = rgb_to_family(*hex_to_rgb(c["hex"]))
        weight = c["pct"] * (0.4 if fam == "neutral" else 1.0)
        votes[fam] = votes.get(fam, 0) + weight
    return max(votes, key=votes.get) if votes else "neutral"
