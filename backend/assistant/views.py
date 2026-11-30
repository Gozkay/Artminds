from django.shortcuts import get_object_or_404
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from activity.services import record_activity
from artworks.models import Artwork
from artworks.serializers import ArtworkListSerializer

from . import llm
from .chat import respond
from .models import ChatConversation, ChatMessage
from .search import run_search

MAX_MESSAGE = 1000


def _cards(ids, request):
    by_id = {a.id: a for a in Artwork.objects.filter(id__in=ids).select_related("artist", "category").prefetch_related("tags")}
    arts = [by_id[i] for i in ids if i in by_id]
    return ArtworkListSerializer(arts, many=True, context={"request": request}).data


def _clean_history(raw):
    out = []
    if isinstance(raw, list):
        for m in raw[-8:]:
            if isinstance(m, dict) and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
                out.append({"role": m["role"], "content": m["content"][:MAX_MESSAGE]})
    return out


def _related(pairs, request):
    data = ArtworkListSerializer([a for a, _ in pairs], many=True, context={"request": request}).data
    for item, (_, score) in zip(data, pairs):
        item["score"] = score
    return data


class StatusView(APIView):
    def get(self, request):
        on = llm.is_configured()
        return Response({"mode": "llm" if on else "rules", "provider": llm.provider(),
                         "label": "LLM-powered" if on else "Rule-based fallback (no LLM key configured)"})


class ChatView(APIView):
    throttle_scope = "chat"

    def post(self, request):
        message = (request.data.get("message") or "").strip()
        if not message:
            return Response({"detail": "Message cannot be empty."}, status=400)
        if len(message) > MAX_MESSAGE:
            return Response({"detail": f"Message must be under {MAX_MESSAGE} characters."}, status=400)
        user = request.user if request.user.is_authenticated else None
        conv, history = None, _clean_history(request.data.get("history"))
        if user:
            conv_id = request.data.get("conversation_id")
            if conv_id:
                conv = get_object_or_404(ChatConversation, pk=conv_id, user=user)
            else:
                conv = ChatConversation.objects.create(user=user, title=message[:60])
            history = [{"role": m.role, "content": m.content} for m in conv.messages.order_by("-id")[:8]][::-1]
        result = respond(message, history)
        ids = [a.id for a in result["artworks"]]
        if conv:
            ChatMessage.objects.create(conversation=conv, role="user", content=message)
            ChatMessage.objects.create(conversation=conv, role="assistant", content=result["reply"],
                                       artwork_ids=ids, source=result["source"])
            conv.save()
        record_activity(user, "chat", detail={"q": message[:120]})
        return Response({"conversation_id": conv.id if conv else None, "reply": result["reply"],
                         "artworks": _cards(ids, request), "source": result["source"]})


class ConversationListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        convs = ChatConversation.objects.filter(user=request.user)[:30]
        return Response([{"id": c.id, "title": c.title, "updated_at": c.updated_at} for c in convs])


class ConversationDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        conv = get_object_or_404(ChatConversation, pk=pk, user=request.user)
        return Response({"id": conv.id, "title": conv.title, "messages": [
            {"role": m.role, "content": m.content, "source": m.source, "artworks": _cards(m.artwork_ids, request)}
            for m in conv.messages.all()]})

    def delete(self, request, pk):
        get_object_or_404(ChatConversation, pk=pk, user=request.user).delete()
        return Response(status=204)


class SearchView(APIView):
    def get(self, request):
        q = (request.query_params.get("q") or "").strip()[:200]
        if not q:
            return Response({"detail": "Provide a search query in ?q=."}, status=400)
        found = run_search(q)
        user = request.user if request.user.is_authenticated else None
        record_activity(user, "search", detail={"q": q})
        crit = found["criteria"]
        return Response({
            "query": q,
            "interpreted": {k: crit[k] for k in ("category", "style", "color", "surface", "medium", "keywords")},
            "source": crit["source"],
            "relaxed": found["relaxed"],
            "count": len(found["results"]),
            "results": ArtworkListSerializer(found["results"], many=True, context={"request": request}).data,
            "semantic_backend": {"id": found["semantic"]["info"]["id"], "label": found["semantic"]["info"]["label"]},
            "related": _related(found["semantic"]["related"], request),
        })
