"""Art assistant: grounded in the ArtMind catalogue.

With an LLM configured, the model answers using ONLY catalogue records retrieved for the
question. Without one, a rule-based responder (intent detection + search + knowledge base)
answers. Replies report which one produced them in `source`.
"""
import re

from . import llm
from .knowledge import KNOWLEDGE, find_topics
from .search import describe, run_search

EXPLAIN_RE = re.compile(r"\b(what is|what's|what are|explain|tell me about|difference between|meaning of|how does|how do)\b", re.I)
GREETING_RE = re.compile(r"^\s*(hi|hello|hey|good (morning|afternoon|evening))\b", re.I)
HOWTO_RE = re.compile(r"\b(how (do|can|to|would)|where (do|can|is)|can i)\b", re.I)
DISCOVER_RE = re.compile(r"\b(show|find|suggest|recommend|looking|search|collection|paintings?|artworks?|give me|any)\b", re.I)

NAV_HELP = [
    (re.compile(r"recogni|upload|identify|analy[sz]e", re.I),
     "Open the Recognition page, upload a photo of a painting (JPG, PNG or WEBP up to 10 MB) and ArtMind will report its dominant colours, likely style and category, and similar paintings from the gallery."),
    (re.compile(r"dashboard|favou?rite|saved|history|recent", re.I),
     "After you sign in, your Dashboard shows recently viewed paintings, favourite categories, personalised recommendations and curated collections. Use the heart on any painting to save it."),
    (re.compile(r"search|filter|browse|gallery", re.I),
     "Use the search bar at the top to describe what you want in plain language, for example 'watercolor landscape paintings'. In the Gallery you can also filter by category, style, colour, medium and surface."),
    (re.compile(r"\b(help|how do i|what can you)\b", re.I),
     "I can suggest paintings from the gallery, explain art styles, media and techniques, and point you to features such as search, recognition and your dashboard."),
]


def _artwork_line(a):
    return f"{a.title} by {a.artist.name} ({a.style}, {a.medium} on {a.surface.lower()}, {a.color_family} tones)"


def _knowledge_reply(topics):
    return "\n\n".join(KNOWLEDGE[t] for t in topics[:2])


def _rules_reply(message, found, topics):
    explicit_explain = bool(EXPLAIN_RE.search(message)) and topics
    if explicit_explain:
        return _knowledge_reply(topics), []
    if HOWTO_RE.search(message):  # "how do I upload a painting?" is a question about the site, not a search
        for pattern, text in NAV_HELP[:3]:
            if pattern.search(message):
                return text, []
    for pattern, text in NAV_HELP:
        if pattern.search(message) and not found["results"] and not DISCOVER_RE.search(message):
            return text, []
    if GREETING_RE.match(message) and not found["results"]:
        return ("Hello! I'm the ArtMind assistant. Ask me for paintings (for example 'modern abstract paintings "
                "with blue tones'), or ask about styles, media and techniques."), []
    if found["results"] and (found.get("by_meaning") or DISCOVER_RE.search(message) or any(found["criteria"].get(d) for d in ("category", "color", "style", "medium", "surface"))):
        top = found["results"][:4]
        if found.get("by_meaning"):
            lead = "I could not match those words exactly, but these paintings fit the feeling you described."
        elif not found["relaxed"]:
            n = len(found["results"])
            lead = f"Here {'is' if n == 1 else 'are'} {n} painting{'' if n == 1 else 's'} that {'fits' if n == 1 else 'fit'} ({describe(found['criteria'])})."
        else:
            lead = None
        lead = lead or f"I couldn't match everything, so I relaxed {', '.join(found['relaxed'])}. These are the closest paintings."
        body = "\n".join(f"- {_artwork_line(a)}" for a in top)
        extra = ("\n\n" + _knowledge_reply(topics[:1])) if topics else ""
        return f"{lead}\n{body}{extra}", top
    if topics:
        return _knowledge_reply(topics), []
    return ("I couldn't find paintings matching that in the ArtMind gallery. Try mentioning a category "
            "(abstract, landscape, flower, nature, figurative, religious), a colour, a medium or a surface."), []


def _llm_reply(message, history, found, topics):
    catalog = "\n".join(f"- id {a.id}: {_artwork_line(a)}" for a in found["results"][:8]) or "(no matching paintings)"
    facts = "\n".join(f"- {KNOWLEDGE[t]}" for t in topics[:3]) or "(none)"
    system = (
        "You are the ArtMind art assistant for a digital painting gallery. Only discuss art, paintings, artists, "
        "styles, techniques and how to use the ArtMind site (search, gallery, recognition, favourites, dashboard). "
        "When recommending paintings, use ONLY the CATALOG below and never invent artworks, artists or "
        "availability; if the catalog has no match say so. Keep replies under 120 words.\n\n"
        f"CATALOG (retrieved for this question):\n{catalog}\n\nREFERENCE NOTES:\n{facts}")
    msgs = [{"role": m["role"], "content": m["content"]} for m in history[-8:]] + [{"role": "user", "content": message}]
    return llm.complete(system, msgs, max_tokens=450)


def respond(message, history=None):
    history = history or []
    found = run_search(message)
    if not found["results"] and found["semantic"]["related"]:
        found["results"] = [a for a, _ in found["semantic"]["related"][:6]]
        found["by_meaning"] = True
    topics = find_topics(message)
    source = "rules"
    reply, cards = "", []
    if llm.is_configured():
        try:
            reply = _llm_reply(message, history, found, topics)
            source = "llm"
            cards = [a for a in found["results"][:8] if a.title.lower() in reply.lower()][:4]
            if not cards and found["results"] and DISCOVER_RE.search(message) and not found["relaxed"]:
                cards = found["results"][:3]
        except llm.LLMError:
            reply = ""
    if not reply:
        reply, cards = _rules_reply(message, found, topics)
        source = "rules"
    return {"reply": reply, "artworks": cards, "source": source, "criteria": found["criteria"]}
