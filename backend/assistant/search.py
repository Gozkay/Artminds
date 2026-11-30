from gallery.filters import base_queryset, filter_queryset

from .query_parser import interpret_query
from .semantic import rank_scores, semantic_scores

DROP_ORDER = ["keywords", "surface", "medium", "style", "color", "category"]


def _run(active):
    qs = filter_queryset(
        base_queryset(), categories=active.get("category"), styles=active.get("style"),
        surfaces=active.get("surface"), mediums=active.get("medium"), colors=active.get("color"),
        keywords=active.get("keywords"))
    return list(qs.order_by("-view_count", "id")[:24])


def run_search(query):
    criteria = interpret_query(query)
    active = {d: list(criteria[d]) for d in DROP_ORDER if criteria.get(d)}
    relaxed, results = [], _run(active) if active else []
    while not results and active:
        dropped = next(d for d in DROP_ORDER if d in active)
        active.pop(dropped)
        relaxed.append(dropped)
        results = _run(active) if active else []
    info, scores = semantic_scores(query)
    if "keywords" in relaxed and scores:  # the theme words were dropped, so rank what is left by meaning
        results.sort(key=lambda a: -scores.get(a.id, 0))
    related = rank_scores(info, scores, limit=8, exclude_ids={a.id for a in results})
    return {"query": query, "criteria": criteria, "relaxed": relaxed, "results": results,
            "semantic": {"info": info, "related": related}}


def describe(criteria):
    parts = []
    for key, label in (("style", "style"), ("category", "category"), ("color", "colour"),
                       ("surface", "surface"), ("medium", "medium"), ("keywords", "theme")):
        if criteria.get(key):
            parts.append(f"{label}: {', '.join(criteria[key])}")
    return "; ".join(parts)
