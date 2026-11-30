from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from artworks.models import Artwork
from assistant.query_parser import parse_rules

from .helpers import ArtTestCase, png_bytes

User = get_user_model()
PW = "Str0ng-Pass!42"


def register(client, name="alice", email="alice@example.com", pw=PW):
    return client.post("/api/auth/register/", {"username": name, "email": email, "password": pw}, format="json")


def authed(name="alice"):
    c = APIClient()
    token = register(c, name, f"{name}@example.com").data["token"]
    c.credentials(HTTP_AUTHORIZATION=f"Token {token}")
    return c


class HealthAndAuthTests(ArtTestCase):
    def test_health(self):
        self.assertEqual(APIClient().get("/api/health/").json(), {"backend": "ok", "database": "connected"})

    def test_register_login_logout(self):
        c = APIClient()
        r = register(c)
        self.assertEqual(r.status_code, 201)
        self.assertIn("token", r.data)
        self.assertNotIn("password", r.data["user"])
        self.assertTrue(User.objects.get(username="alice").check_password(PW))  # hashed, verifiable
        self.assertNotEqual(User.objects.get(username="alice").password, PW)
        ok = c.post("/api/auth/login/", {"identifier": "alice@example.com", "password": PW}, format="json")
        self.assertEqual(ok.status_code, 200)
        c.credentials(HTTP_AUTHORIZATION=f"Token {ok.data['token']}")
        self.assertEqual(c.get("/api/auth/me/").data["username"], "alice")
        self.assertEqual(c.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(c.get("/api/auth/me/").status_code, 401)

    def test_bad_credentials_and_validation(self):
        c = APIClient()
        register(c)
        self.assertEqual(c.post("/api/auth/login/", {"identifier": "alice", "password": "nope"}, format="json").status_code, 400)
        self.assertEqual(c.post("/api/auth/login/", {}, format="json").status_code, 400)
        self.assertEqual(register(c, "alice", "other@example.com").status_code, 400)  # duplicate username
        self.assertEqual(register(c, "bob", "alice@example.com").status_code, 400)  # duplicate email
        self.assertEqual(register(c, "bob", "bob@example.com", "12345678").status_code, 400)  # weak password
        self.assertEqual(register(c, "bo", "bo@example.com").status_code, 400)  # short username

    def test_protected_endpoints_require_token(self):
        c = APIClient()
        for url in ("/api/auth/me/", "/api/favourites/", "/api/history/", "/api/analytics/insights/", "/api/recognition/history/"):
            self.assertEqual(c.get(url).status_code, 401, url)

    def test_profile_preferences_update(self):
        c = authed()
        r = c.patch("/api/auth/me/", {"bio": "Hi", "preferred_categories": ["landscape"], "preferred_styles": ["Realist"]}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["preferred_categories"], ["landscape"])
        self.assertEqual(r.data["preferred_styles"], ["Realist"])


class GalleryTests(ArtTestCase):
    def test_list_and_pagination_shape(self):
        data = APIClient().get("/api/artworks/").json()
        self.assertEqual(data["count"], 5)
        self.assertEqual(data["results"][0]["id"], self.a3.id)  # most viewed first
        self.assertIn("image", data["results"][0])

    def test_filters(self):
        c = APIClient()
        self.assertEqual(c.get("/api/artworks/?category=abstract").json()["count"], 2)
        self.assertEqual(c.get("/api/artworks/?category=abstract&surface=Canvas").json()["count"], 1)
        self.assertEqual(c.get("/api/artworks/?medium=watercolor").json()["count"], 2)
        self.assertEqual(c.get("/api/artworks/?color=blue").json()["count"], 2)
        self.assertEqual(c.get("/api/artworks/?q=sunset").json()["count"], 1)
        self.assertEqual(c.get("/api/artworks/?q=zzzz").json()["count"], 0)
        self.assertEqual(c.get("/api/artworks/?sort=title").json()["results"][0]["title"], "Amber Ridge Test")
        self.assertEqual(c.get("/api/artworks/?page_size=2").json()["results"].__len__(), 2)

    def test_categories_and_filter_options(self):
        c = APIClient()
        cats = c.get("/api/categories/").json()
        self.assertEqual({x["slug"] for x in cats}, {"abstract", "landscape", "flower"})
        self.assertEqual(next(x for x in cats if x["slug"] == "abstract")["artwork_count"], 2)
        opts = c.get("/api/filters/").json()
        self.assertIn("Canvas", [s["value"] for s in opts["surfaces"]])

    def test_detail_increments_views_and_has_summary(self):
        c = APIClient()
        before = Artwork.objects.get(pk=self.a1.pk).view_count
        r = c.get(f"/api/artworks/{self.a1.pk}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Artwork.objects.get(pk=self.a1.pk).view_count, before + 1)
        for key in ("title", "artist", "surface", "medium", "description", "ai_summary", "ai_summary_source"):
            self.assertIn(key, r.json())
        self.assertEqual(r.json()["ai_summary_source"], "template")
        self.assertEqual(c.get("/api/artworks/99999/").status_code, 404)

    def test_export_pdf_docx(self):
        c = APIClient()
        pdf = c.get(f"/api/artworks/{self.a1.pk}/export/?type=pdf")
        self.assertEqual(pdf.status_code, 200)
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        docx = c.get(f"/api/artworks/{self.a1.pk}/export/?type=docx")
        self.assertEqual(docx.status_code, 200)
        self.assertTrue(docx.content.startswith(b"PK"))
        self.assertEqual(c.get(f"/api/artworks/{self.a1.pk}/export/?type=exe").status_code, 400)


class ActivityTests(ArtTestCase):
    def test_favourites_flow(self):
        c = authed()
        self.assertEqual(c.post(f"/api/favourites/{self.a1.pk}/").status_code, 201)
        self.assertEqual(c.post(f"/api/favourites/{self.a1.pk}/").status_code, 200)  # idempotent
        favs = c.get("/api/favourites/").json()
        self.assertEqual([f["id"] for f in favs], [self.a1.pk])
        self.assertTrue(c.get(f"/api/artworks/{self.a1.pk}/").json()["is_favourite"])
        self.assertFalse(c.delete(f"/api/favourites/{self.a1.pk}/").json()["is_favourite"])
        self.assertEqual(c.get("/api/favourites/").json(), [])
        self.assertEqual(APIClient().post(f"/api/favourites/{self.a1.pk}/").status_code, 401)
        self.assertEqual(c.post("/api/favourites/99999/").status_code, 404)

    def test_viewing_history_recent_first_and_deduplicated(self):
        c = authed()
        for pk in (self.a1.pk, self.a3.pk, self.a1.pk):
            c.get(f"/api/artworks/{pk}/")
        ids = [a["id"] for a in c.get("/api/history/").json()]
        self.assertEqual(ids, [self.a1.pk, self.a3.pk])


class RecommendationTests(ArtTestCase):
    def test_similar_excludes_self_and_ranks_same_category_first(self):
        data = APIClient().get(f"/api/recommendations/similar/{self.a1.pk}/").json()
        ids = [a["id"] for a in data]
        self.assertNotIn(self.a1.pk, ids)
        self.assertEqual(ids[0], self.a2.pk)
        self.assertIn("reason", data[0])

    def test_anonymous_gets_popular_and_user_preferences_change_results(self):
        anon = APIClient().get("/api/recommendations/").json()
        self.assertFalse(anon["personalized"])
        c = authed()
        c.patch("/api/auth/me/", {"preferred_categories": ["flower"]}, format="json")
        mine = c.get("/api/recommendations/").json()
        self.assertTrue(mine["personalized"])
        self.assertEqual(mine["results"][0]["id"], self.a5.pk)
        self.assertIn("Flower", mine["results"][0]["reason"])

    def test_favourite_shifts_recommendations(self):
        c = authed()
        c.post(f"/api/favourites/{self.a3.pk}/")
        res = c.get("/api/recommendations/").json()["results"]
        self.assertNotIn(self.a3.pk, [a["id"] for a in res])  # already saved
        self.assertEqual(res[0]["id"], self.a4.pk)  # same category as the favourite

    def test_popular_trending_collections(self):
        c = APIClient()
        self.assertEqual(c.get("/api/recommendations/popular/").json()[0]["id"], self.a3.pk)
        self.assertTrue(len(c.get("/api/recommendations/trending/").json()) >= 1)
        cols = c.get("/api/recommendations/collections/").json()["collections"]
        self.assertTrue(len(cols) >= 1 and cols[0]["artworks"])


class SearchAndAssistantTests(ArtTestCase):
    def test_rule_parser(self):
        p = parse_rules("Find watercolor landscape paintings")
        self.assertEqual((p["medium"], p["category"]), (["Watercolor"], ["landscape"]))
        p = parse_rules("Modern abstract paintings on canvas")
        self.assertEqual((p["category"], p["surface"], p["style"]), (["abstract"], ["Canvas"], ["Modern Abstract"]))
        p = parse_rules("Show me abstract paintings with blue tones")
        self.assertEqual((p["category"], p["color"]), (["abstract"], ["blue"]))

    def test_search_endpoint(self):
        c = APIClient()
        r = c.get("/api/search/", {"q": "blue abstract paintings on canvas"}).json()
        self.assertEqual([a["id"] for a in r["results"]], [self.a1.pk])
        self.assertEqual(r["source"], "rules")
        self.assertEqual(r["interpreted"]["surface"], ["Canvas"])
        self.assertEqual(c.get("/api/search/?q=").status_code, 400)

    def test_search_relaxes_when_nothing_matches(self):
        r = APIClient().get("/api/search/", {"q": "oil abstract paintings"}).json()
        self.assertIn("medium", r["relaxed"])
        self.assertTrue(r["count"] >= 1)

    def test_chat_rule_based(self):
        c = APIClient()
        r = c.post("/api/assistant/chat/", {"message": "Show me abstract paintings with blue tones"}, format="json").json()
        self.assertEqual(r["source"], "rules")
        self.assertTrue(r["artworks"])
        self.assertTrue(all(a["category_slug"] == "abstract" for a in r["artworks"]))
        r = c.post("/api/assistant/chat/", {"message": "What is impressionism?"}, format="json").json()
        self.assertIn("light", r["reply"].lower())
        self.assertEqual(c.post("/api/assistant/chat/", {"message": "  "}, format="json").status_code, 400)
        self.assertEqual(c.post("/api/assistant/chat/", {"message": "x" * 1001}, format="json").status_code, 400)
        self.assertEqual(c.get("/api/assistant/status/").json()["mode"], "rules")
        self.assertIn("Here is 1 painting", c.post("/api/assistant/chat/", {"message": "Show me blue abstract paintings on canvas"}, format="json").json()["reply"])
        how = c.post("/api/assistant/chat/", {"message": "How do I upload a painting?"}, format="json").json()
        self.assertIn("Recognition page", how["reply"])
        self.assertEqual(how["artworks"], [])

    def test_chat_conversations_are_saved_per_user(self):
        c = authed()
        r = c.post("/api/assistant/chat/", {"message": "hello"}, format="json").json()
        cid = r["conversation_id"]
        self.assertIsNotNone(cid)
        detail = c.get(f"/api/assistant/conversations/{cid}/").json()
        self.assertEqual([m["role"] for m in detail["messages"]], ["user", "assistant"])
        other = authed("mallory")
        self.assertEqual(other.get(f"/api/assistant/conversations/{cid}/").status_code, 404)

    def test_chat_uses_llm_when_configured_and_falls_back_on_error(self):
        from assistant import llm
        c = APIClient()
        with mock.patch("assistant.llm.is_configured", return_value=True), \
             mock.patch("assistant.llm.complete", return_value="Try Cobalt Test, a lovely blue piece."):
            r = c.post("/api/assistant/chat/", {"message": "suggest blue abstract paintings"}, format="json").json()
        self.assertEqual(r["source"], "llm")
        self.assertEqual([a["title"] for a in r["artworks"]], ["Cobalt Test"])
        with mock.patch("assistant.llm.is_configured", return_value=True), \
             mock.patch("assistant.llm.complete", side_effect=llm.LLMError("down")):
            r = c.post("/api/assistant/chat/", {"message": "suggest blue abstract paintings"}, format="json").json()
        self.assertEqual(r["source"], "rules")

    def test_llm_query_values_are_validated(self):
        with mock.patch("assistant.llm.is_configured", return_value=True), \
             mock.patch("assistant.llm.complete_json", return_value={"category": "abstract", "color": "chartreuse", "surface": "Canvas", "keywords": ["x"]}):
            r = APIClient().get("/api/search/", {"q": "anything"}).json()
        self.assertEqual(r["source"], "llm")
        self.assertEqual(r["interpreted"]["color"], [])  # invented value rejected
        self.assertEqual(r["interpreted"]["category"], ["abstract"])


class RecognitionTests(ArtTestCase):
    def upload(self, client, data, name="p.png", ctype="image/png"):
        return client.post("/api/recognition/analyze/", {"image": SimpleUploadedFile(name, data, ctype)}, format="multipart")

    def test_valid_upload_returns_colours_style_and_similar(self):
        r = self.upload(APIClient(), png_bytes((30, 80, 205), (200, 220)))
        self.assertEqual(r.status_code, 201, r.content)
        d = r.json()
        self.assertEqual(d["color_family"], "blue")
        self.assertTrue(d["dominant_colors"][0]["hex"].startswith("#"))
        self.assertIn("not a deep-learning model", d["method"])
        self.assertEqual(d["category"]["slug"], "abstract")  # nearest catalogue neighbours are the blue abstract works
        self.assertTrue(d["similar"])

    def test_rejects_bad_uploads(self):
        c = APIClient()
        self.assertEqual(c.post("/api/recognition/analyze/", {}, format="multipart").status_code, 400)
        self.assertEqual(self.upload(c, b"not an image", "x.png").status_code, 400)
        self.assertEqual(self.upload(c, b"", "x.png").status_code, 400)
        self.assertEqual(self.upload(c, png_bytes(size=(20, 20))).status_code, 400)  # too small
        self.assertEqual(self.upload(c, png_bytes(fmt="GIF"), "x.gif", "image/gif").status_code, 400)  # unsupported type
        too_big = png_bytes() + b"0" * (10 * 1024 * 1024 + 1)
        self.assertEqual(self.upload(c, too_big).status_code, 400)

    def test_history_requires_auth_and_lists_uploads(self):
        c = authed()
        self.upload(c, png_bytes((200, 30, 30), (160, 160)))
        hist = c.get("/api/recognition/history/").json()
        self.assertEqual(len(hist), 1)

    def test_vision_llm_used_when_configured(self):
        fake = {"category": "landscape", "style": "Romantic", "confidence": 0.8}
        with mock.patch("assistant.llm.is_configured", return_value=True), \
             mock.patch("assistant.llm.complete_json", return_value=fake), \
             mock.patch("assistant.llm.provider", return_value="anthropic"):
            d = self.upload(APIClient(), png_bytes((30, 80, 205), (200, 220))).json()
        self.assertEqual((d["category"]["slug"], d["style"]), ("landscape", "Romantic"))
        self.assertIn("vision-llm", d["method"])


class AnalyticsTests(ArtTestCase):
    def test_overview_and_insights(self):
        c = authed()
        for pk in (self.a1.pk, self.a2.pk, self.a3.pk):
            c.get(f"/api/artworks/{pk}/")
        ov = APIClient().get("/api/analytics/overview/").json()
        self.assertEqual(ov["totals"]["artworks"], 5)
        self.assertEqual(len(ov["daily_views"]), 14)
        self.assertEqual(sum(d["views"] for d in ov["daily_views"]), 3)
        self.assertTrue(ov["category_views"])
        ins = c.get("/api/analytics/insights/").json()
        self.assertEqual(ins["stats"]["viewed_this_week"], 3)
        self.assertEqual(ins["affinity"][0]["name"], "Abstract")
        self.assertTrue(ins["insights"])


class LLMProviderTests(ArtTestCase):
    def test_openrouter_selected_and_called(self):
        from django.test import override_settings
        from assistant import llm
        fake = mock.Mock()
        fake.raise_for_status.return_value = None
        fake.json.return_value = {"choices": [{"message": {"content": " hello "}}]}
        with override_settings(LLM_PROVIDER="openrouter", OPENROUTER_API_KEY="k", LLM_MODEL=""), \
             mock.patch("assistant.llm.requests.post", return_value=fake) as post:
            self.assertEqual(llm.provider(), "openrouter")
            self.assertEqual(llm.complete("sys", [{"role": "user", "content": "hi"}]), "hello")
        url = post.call_args.args[0]
        self.assertIn("openrouter.ai", url)
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer k")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "openai/gpt-4o-mini")

    def test_no_key_means_rules_mode(self):
        from django.test import override_settings
        from assistant import llm
        with override_settings(LLM_PROVIDER="", ANTHROPIC_API_KEY="", OPENAI_API_KEY="", OPENROUTER_API_KEY=""):
            self.assertFalse(llm.is_configured())


class SemanticSearchTests(ArtTestCase):
    def test_local_semantic_matches_meaning_not_just_words(self):
        from assistant.semantic import semantic_search
        for query, expected in [("peaceful morning", self.a3), ("warm evening", self.a4), ("something tender", self.a5)]:
            info, results = semantic_search(query)
            self.assertEqual(info["id"], "local-tfidf-lsa")
            self.assertEqual(results[0][0].id, expected.id, query)
        self.assertEqual(semantic_search("zzzzqq xxyy")[1], [])

    def test_search_endpoint_returns_related_by_meaning(self):
        r = APIClient().get("/api/search/", {"q": "peaceful morning landscape"}).json()
        main = [a["id"] for a in r["results"]]
        self.assertEqual(main[0], self.a3.pk)  # reranked by meaning after theme words were relaxed
        self.assertIn("keywords", r["relaxed"])
        self.assertTrue(all(a["id"] not in main for a in r["related"]))
        self.assertIn("local", r["semantic_backend"]["id"])
        r = APIClient().get("/api/search/", {"q": "something tender"}).json()
        self.assertEqual(r["count"], 0)
        self.assertEqual(r["related"][0]["id"], self.a5.pk)
        self.assertIn("score", r["related"][0])

    def test_chat_falls_back_to_meaning(self):
        r = APIClient().post("/api/assistant/chat/", {"message": "something tender"}, format="json").json()
        self.assertEqual(r["artworks"][0]["id"], self.a5.pk)
        self.assertIn("feeling", r["reply"])

    def test_embeddings_api_backend_stores_vectors_and_falls_back(self):
        import requests as rq
        from django.test import override_settings
        from assistant import semantic
        from assistant.models import ArtworkEmbedding

        def fake_post(url, headers=None, json=None, timeout=None):
            data = [{"index": i, "embedding": [1.0, 0.0] if ("blossom" in t.lower() or "tender" in t.lower()) else [0.0, 1.0]}
                    for i, t in enumerate(json["input"])]
            return mock.Mock(raise_for_status=lambda: None, json=lambda: {"data": data})

        with override_settings(EMBEDDING_MODEL="emb-test", OPENAI_API_KEY="k", LLM_PROVIDER="openai", EMBEDDING_BACKEND=""):
            self.assertTrue(semantic.api_available())
            with mock.patch("assistant.semantic.requests.post", side_effect=fake_post) as post:
                info, res = semantic.semantic_search("tender")
                self.assertEqual(info["id"], "emb-test")
                self.assertEqual(res[0][0].id, self.a5.pk)
                self.assertEqual(ArtworkEmbedding.objects.count(), 5)
                calls = post.call_count
                semantic.semantic_search("tender")
                self.assertEqual(post.call_count, calls + 1)  # only the query is embedded again
            with mock.patch("assistant.semantic.requests.post", side_effect=rq.RequestException("down")):
                info, res = semantic.semantic_search("peaceful morning")
                self.assertEqual(info["id"], "local-tfidf-lsa")
                self.assertEqual(res[0][0].id, self.a3.pk)
        with override_settings(EMBEDDING_MODEL="", OPENAI_API_KEY=""):
            self.assertFalse(semantic.api_available())
