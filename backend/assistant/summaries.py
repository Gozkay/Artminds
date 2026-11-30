from . import llm


def template_summary(a):
    colors = ", ".join(c["hex"] for c in (a.dominant_colors or [])[:3])
    first = (a.description or "").split(". ")[0].strip().rstrip(".")
    tags = ", ".join(a.tags.values_list("name", flat=True)[:4])
    text = (f"{a.title} by {a.artist.name} is a {a.style} {a.category.name.lower()} painting made with "
            f"{a.medium.lower()} on {a.surface.lower()}.")
    if a.color_family:
        text += f" Its palette is dominated by {a.color_family} tones" + (f" ({colors})." if colors else ".")
    if first:
        text += f" {first}."
    if tags:
        text += f" Themes to look for: {tags}."
    return text


def llm_summary(a):
    system = ("You write short, factual gallery wall-text summaries (max 90 words, no headings). "
              "Use ONLY the metadata provided. Do not invent history, dates, prices or facts about the artist.")
    meta = (f"Title: {a.title}\nArtist: {a.artist.name}\nCategory: {a.category.name}\nStyle: {a.style}\n"
            f"Medium: {a.medium}\nSurface: {a.surface}\nDominant colour family: {a.color_family}\n"
            f"Tags: {', '.join(a.tags.values_list('name', flat=True))}\nDescription: {a.description}")
    return llm.complete(system, [{"role": "user", "content": meta}], max_tokens=250)


def ensure_summary(a, force=False):
    if a.ai_summary and not force:
        return a.ai_summary
    text, source = "", "template"
    if llm.is_configured():
        try:
            text, source = llm_summary(a), "llm"
        except llm.LLMError:
            text = ""
    if not text:
        text, source = template_summary(a), "template"
    a.ai_summary, a.ai_summary_source = text, source
    a.save(update_fields=["ai_summary", "ai_summary_source"])
    return text
