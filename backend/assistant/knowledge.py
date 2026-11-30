"""Small built-in art knowledge base used by the rule-based assistant and as grounding for the LLM."""

KNOWLEDGE = {
    "impressionism": "Impressionism (France, 1860s-80s) captures fleeting light and atmosphere with visible, quick brushstrokes and bright colour, often painted outdoors. Monet and Renoir are central figures.",
    "post-impressionism": "Post-Impressionism builds on Impressionism but prioritises emotion, structure and symbolic content over a literal record of light. Van Gogh, Cezanne and Gauguin are key names.",
    "expressionism": "Expressionism distorts form and colour to convey inner feeling rather than outward appearance, using bold colour and energetic brushwork.",
    "abstract expressionism": "Abstract Expressionism (New York, 1940s-50s) uses large canvases, gestural marks and non-representational forms to express emotion. Pollock and Rothko are famous examples.",
    "abstract": "Abstract art does not depict recognisable subjects; it uses colour, shape, line and texture to create its effect. Modern abstract work often favours bold colour fields and simplified forms.",
    "geometric abstraction": "Geometric abstraction composes works from precise shapes such as circles, squares and triangles, usually with flat colour and strong structure.",
    "realism": "Realism depicts subjects as they appear in everyday life, with careful observation of form, light and detail, and without idealisation.",
    "romanticism": "Romanticism emphasises emotion, awe and the sublime in nature, often through dramatic skies, light and landscapes.",
    "naturalism": "Naturalism represents nature and ordinary scenes faithfully, with attention to light, atmosphere and detail.",
    "symbolism": "Symbolism uses imagery, mood and colour to suggest ideas and dreams rather than describe the visible world directly.",
    "byzantine": "Byzantine-inspired art draws on Eastern Christian iconography: flat, frontal figures, gold backgrounds and halos that signal sacred presence.",
    "renaissance": "Renaissance-inspired painting favours balanced composition, linear perspective, naturalistic figures and warm, controlled lighting.",
    "oil": "Oil paint dries slowly, which allows blending, layering and rich glazes. It is usually applied to canvas, linen or wood panel.",
    "watercolor": "Watercolour uses translucent, water-based pigment on paper. Colours are built in transparent washes, and the white of the paper provides the highlights.",
    "acrylic": "Acrylic is a fast-drying, water-based paint that can be used thinly like watercolour or thickly like oil, and dries to a durable finish.",
    "gouache": "Gouache is an opaque water-based paint that dries matte, popular for flat, vivid colour and illustration.",
    "pastel": "Pastel is pigment in stick form, giving soft, velvety colour that can be blended on textured paper.",
    "tempera": "Tempera binds pigment with egg yolk. It dries quickly to a matte, luminous surface and was widely used on wood panels before oil paint.",
    "impasto": "Impasto is a technique where paint is applied so thickly that brushstrokes or palette-knife marks remain visible and add texture.",
    "glazing": "Glazing layers thin, transparent paint over a dry layer to build depth and luminous colour.",
    "chiaroscuro": "Chiaroscuro uses strong contrasts of light and dark to create volume and drama.",
    "wet-on-wet": "Wet-on-wet applies new paint into still-wet paint (or wet paper in watercolour) so colours bleed and blend softly.",
    "composition": "Composition is the arrangement of elements in a picture. Common tools include the rule of thirds, leading lines, balance and focal points.",
}

# alias -> KNOWLEDGE key
ALIASES = {
    "impressionist": "impressionism", "post impressionism": "post-impressionism", "post impressionist": "post-impressionism",
    "expressionist": "expressionism", "abstract expressionist": "abstract expressionism",
    "modern abstract": "abstract", "abstract art": "abstract", "geometric": "geometric abstraction",
    "realist": "realism", "romantic": "romanticism", "naturalist": "naturalism", "symbolist": "symbolism",
    "iconography": "byzantine", "icon": "byzantine", "oils": "oil", "oil paint": "oil", "oil painting": "oil",
    "watercolour": "watercolor", "watercolours": "watercolor", "watercolors": "watercolor",
    "acrylics": "acrylic", "pastels": "pastel",
}


import re


def find_topics(text):
    """Return knowledge keys mentioned in text (longest keys first)."""
    low = " " + re.sub(r"[^a-z0-9 ]", " ", text.lower().replace("-", " ")) + " "
    low = re.sub(r"\s+", " ", low)
    found = []
    candidates = {**{k.replace("-", " "): k for k in KNOWLEDGE}, **ALIASES}
    for phrase in sorted(candidates, key=len, reverse=True):
        if f" {phrase} " in low or f" {phrase}s " in low:
            key = candidates[phrase]
            if key not in found:
                found.append(key)
    return found
