"""Natural-language search interpretation.

interpret_query() uses an LLM when one is configured and falls back to a
vocabulary/rule-based parser otherwise. Both return the same structure and the
`source` field says which one produced it.
"""
import re

from artworks.models import Artwork, Category, MEDIUMS, SURFACES

from . import llm

COLOR_WORDS = {
    "blue": "blue", "navy": "blue", "azure": "blue", "cobalt": "blue", "indigo": "blue",
    "red": "red", "crimson": "red", "scarlet": "red", "poppy": "red",
    "green": "green", "emerald": "green", "olive": "green",
    "yellow": "yellow", "golden": "yellow", "gold": "yellow",
    "orange": "orange", "amber": "orange",
    "purple": "purple", "violet": "purple", "lavender": "purple",
    "pink": "pink", "rose": "pink", "blush": "pink",
    "brown": "brown", "earthy": "brown", "sepia": "brown",
    "teal": "teal", "turquoise": "teal", "aqua": "teal",
    "grey": "neutral", "gray": "neutral", "monochrome": "neutral", "black": "neutral", "white": "neutral",
}
CATEGORY_WORDS = {
    "abstract": "abstract", "abstracts": "abstract",
    "landscape": "landscape", "landscapes": "landscape", "mountain": "landscape", "mountains": "landscape",
    "scenery": "landscape", "seascape": "landscape",
    "flower": "flower", "flowers": "flower", "floral": "flower", "botanical": "flower", "blossom": "flower",
    "blossoms": "flower",
    "nature": "nature", "forest": "nature", "forests": "nature", "woodland": "nature", "trees": "nature",
    "wildlife": "nature",
    "figurative": "figurative", "portrait": "figurative", "portraits": "figurative", "figure": "figurative",
    "people": "figurative",
    "religious": "religious", "sacred": "religious", "spiritual": "religious", "holy": "religious",
    "saint": "religious", "icon": "religious",
}
SURFACE_WORDS = {"canvas": "Canvas", "paper": "Paper", "wood": "Wood panel", "wooden": "Wood panel",
                 "panel": "Wood panel", "linen": "Linen"}
MEDIUM_WORDS = {"oil": "Oil", "oils": "Oil", "watercolor": "Watercolor", "watercolour": "Watercolor",
                "watercolors": "Watercolor", "watercolours": "Watercolor", "acrylic": "Acrylic",
                "acrylics": "Acrylic", "gouache": "Gouache", "pastel": "Pastel", "pastels": "Pastel",
                "tempera": "Tempera"}
STOP = set("""a an the and or of in on with for to from show me find give display see look looking want need some any
paintings painting art artwork artworks pictures picture works work themed theme themes style styles
please can you i would like that are is be by about using made colour color colors colours tone tones
modern something anything thing things feeling feel kind sort type vibe vibes mood""".split())
GENERIC_STYLE_WORDS = {"abstract", "inspired", "post"}
DIMENSIONS = ("category", "style", "color", "surface", "medium", "keywords")


def _tokens(text):
    return re.findall(r"[a-z]+", text.lower())


def _stem(word):
    return word[:5] if len(word) > 5 else word


def _known_styles():
    return list(Artwork.objects.order_by().values_list("style", flat=True).distinct())


def parse_rules(query):
    tokens = _tokens(query)
    out = {d: [] for d in DIMENSIONS}
    consumed = set()
    for i, t in enumerate(tokens):
        if t in CATEGORY_WORDS and CATEGORY_WORDS[t] not in out["category"]:
            out["category"].append(CATEGORY_WORDS[t]); consumed.add(i)
        if t in COLOR_WORDS and COLOR_WORDS[t] not in out["color"]:
            out["color"].append(COLOR_WORDS[t]); consumed.add(i)
        if t in SURFACE_WORDS and SURFACE_WORDS[t] not in out["surface"]:
            out["surface"].append(SURFACE_WORDS[t]); consumed.add(i)
        if t in MEDIUM_WORDS and MEDIUM_WORDS[t] not in out["medium"]:
            out["medium"].append(MEDIUM_WORDS[t]); consumed.add(i)
    # styles: match remaining tokens against the style names that exist in the catalogue
    free = {_stem(t) for i, t in enumerate(tokens) if i not in consumed}
    for style in _known_styles():
        words = [w for w in re.findall(r"[a-z]+", style.lower()) if w not in GENERIC_STYLE_WORDS]
        if any(_stem(w) in free for w in words):
            out["style"].append(style)
    # "modern" is a style hint for "Modern Abstract"
    if "modern" in tokens and not out["style"]:
        out["style"] = [s for s in _known_styles() if s.lower().startswith("modern")]
    style_stems = {_stem(w) for s in out["style"] for w in re.findall(r"[a-z]+", s.lower())}
    for i, t in enumerate(tokens):
        if i in consumed or t in STOP or len(t) < 3 or _stem(t) in style_stems:
            continue
        if t not in out["keywords"]:
            out["keywords"].append(t.rstrip("s") if len(t) > 4 and t.endswith("s") else t)
    out["source"] = "rules"
    return out


def _allowed():
    return {
        "category": [c.slug for c in Category.objects.all()],
        "style": _known_styles(),
        "color": sorted(set(COLOR_WORDS.values())),
        "surface": SURFACES,
        "medium": MEDIUMS,
    }


def parse_llm(query):
    allowed = _allowed()
    system = (
        "You convert an art-gallery search query into JSON filters. Respond with ONLY a JSON object with keys "
        "category, style, color, surface, medium (each a string or null) and keywords (array of up to 4 short "
        "theme words, may be empty). Use ONLY these allowed values: "
        + "; ".join(f"{k}: {v}" for k, v in allowed.items())
        + ". Use null when the query does not specify that attribute. Do not invent values."
    )
    data = llm.complete_json(system, [{"role": "user", "content": query}])
    out = {d: [] for d in DIMENSIONS}
    for dim in ("category", "style", "color", "surface", "medium"):
        value = data.get(dim)
        if isinstance(value, str):
            match = next((a for a in allowed[dim] if a.lower() == value.strip().lower()), None)
            if match:
                out[dim].append(match)
    kws = data.get("keywords") or []
    if isinstance(kws, list):
        out["keywords"] = [str(k).lower()[:30] for k in kws if isinstance(k, str)][:4]
    out["source"] = "llm"
    return out


def interpret_query(query):
    if llm.is_configured():
        try:
            return parse_llm(query)
        except llm.LLMError:
            pass
    return parse_rules(query)
