import json

import pytest
from django.test import Client


@pytest.fixture
def client():
    return Client()


VALID_SIX = {
    "English": 2,
    "Mathematics": 2,
    "Biology": 1,
    "Chemistry": 1,
    "Physics": 2,
    "Geography": 3,
}


@pytest.mark.django_db
class TestAPIEndpoints:
    def test_health(self, client):
        for url in ("/health", "/api/health"):
            res = client.get(url)
            assert res.status_code == 200
            body = res.json()
            assert body["status"] == "ok"
            assert body["service"] == "pathstep"
            assert body["rag"]["corpus"] is True
            assert body["rag"]["documents"] >= 1
            assert "chroma" in body["rag"]
            assert "llm_configured" in body["rag"]

    def test_careers_list(self, client):
        res = client.get("/api/careers")
        assert res.status_code == 200
        assert len(res.json()["careers"]) >= 30

    def test_manual_entry_rejects_missing_english(self, client):
        res = client.post(
            "/api/manual-entry",
            data=json.dumps(
                {
                    "grades": {
                        "Mathematics": 2,
                        "Biology": 1,
                        "Chemistry": 1,
                        "Physics": 2,
                        "Geography": 3,
                        "History": 4,
                    }
                }
            ),
            content_type="application/json",
        )
        assert res.status_code == 400
        body = res.json()
        assert body["certificate"]["status"] == "gce"
        assert body["certificate"]["university_eligible"] is False

    def test_manual_entry_rejects_gce_too_few_subjects(self, client):
        res = client.post(
            "/api/manual-entry",
            data=json.dumps(
                {
                    "grades": {
                        "English": 2,
                        "Mathematics": 2,
                        "Biology": 1,
                    }
                }
            ),
            content_type="application/json",
        )
        assert res.status_code == 400
        assert res.json()["certificate"]["status"] == "gce"

    def test_manual_entry_accepts_satisfactory_grades_when_sc_met(self, client):
        grades = dict(VALID_SIX)
        grades["Geography"] = 7
        res = client.post(
            "/api/manual-entry",
            data=json.dumps({"grades": grades}),
            content_type="application/json",
        )
        assert res.status_code == 200
        assert res.json()["ecz_summary"]["certificate"]["status"] == "school_certificate"

    def test_manual_entry_returns_matches(self, client):
        res = client.post(
            "/api/manual-entry",
            data=json.dumps({"grades": VALID_SIX}),
            content_type="application/json",
        )
        assert res.status_code == 200
        assert len(res.json()["matches"]) > 0
        top = res.json()["matches"][0]
        assert isinstance(top["score_percent"], int)
        assert 0 <= top["score_percent"] <= 100
        assert "ecz_summary" in res.json()
        assert res.json()["ecz_summary"]["points"] is not None
        assert res.json()["ecz_summary"]["subjects_counted"] > 0
        assert "strength" in res.json()["ecz_summary"]
        cert = res.json()["ecz_summary"]["certificate"]
        assert cert["status"] == "school_certificate"
        assert cert["university_eligible"] is True

    def test_manual_entry_interest_boost(self, client):
        grades = {
            "English": 3,
            "Mathematics": 2,
            "Physics": 2,
            "Chemistry": 3,
            "Biology": 4,
            "Geography": 3,
        }
        base = client.post(
            "/api/manual-entry",
            data=json.dumps({"grades": grades}),
            content_type="application/json",
        ).json()["matches"]
        boosted = client.post(
            "/api/manual-entry",
            data=json.dumps({"grades": grades, "interests": ["Technology"]}),
            content_type="application/json",
        ).json()["matches"]

        base_scores = {m["career"]: m["score"] for m in base}
        tech_boosted = [
            m for m in boosted
            if m["career"] in base_scores and m["score"] > base_scores[m["career"]]
        ]
        assert tech_boosted, "matching interests should raise scores for related careers"
        assert {m["career"] for m in boosted} == {
            "Software Engineer",
            "Cyber Security Specialist",
            "Information Technology Specialist",
            "Network Engineer",
            "IT Support Specialist",
            "Data Analyst",
        }

    def test_chat_requires_question(self, client):
        for url in ("/chat", "/api/chat"):
            res = client.post(
                url,
                data=json.dumps({}),
                content_type="application/json",
            )
            assert res.status_code == 400

    def test_chat_root_returns_json(self, client):
        res = client.post(
            "/chat",
            data=json.dumps({"question": "How do HELSB student loans work?"}),
            content_type="application/json",
        )
        assert res.status_code == 200
        body = res.json()
        assert "answer" in body
        assert isinstance(body.get("citations"), list)
        assert body["citations"]

    def test_chat_returns_about_unza_from_corpus(self, client):
        res = client.post(
            "/api/chat",
            data=json.dumps({"question": "Tell me about UNZA"}),
            content_type="application/json",
        )
        assert res.status_code == 200
        body = res.json()
        assert body["citations"]
        haystack = " ".join(
            [body.get("answer") or ""]
            + [item.get("title") or "" for item in body["citations"]]
            + [item.get("source") or "" for item in body["citations"]]
        ).lower()
        assert "unza" in haystack or "university of zambia" in haystack
        assert "lusaka" in haystack
        assert any(
            "about" in (item.get("title") or "").lower()
            or "unza" in (item.get("source") or "").lower()
            for item in body["citations"]
        )

    def test_chat_returns_citations_for_corpus_question(self, client):
        res = client.post(
            "/api/chat",
            data=json.dumps({"question": "How do HELSB student loans work?"}),
            content_type="application/json",
        )
        assert res.status_code == 200
        body = res.json()
        assert body["citations"]
        assert "helsb" in body["answer"].lower() or any(
            "helsb" in (item.get("title", "") + item.get("source", "")).lower()
            for item in body["citations"]
        )

    def test_chat_unknown_outside_corpus(self, client):
        res = client.post(
            "/api/chat",
            data=json.dumps({"question": "Who won the 1998 FIFA World Cup?"}),
            content_type="application/json",
        )
        assert res.status_code == 200
        body = res.json()
        assert body["citations"] == []
        assert body["answer"].lower().startswith("i have no information on that")
        assert "only answer" in body["answer"].lower()

    def test_chat_explains_what_pathstep_is(self, client):
        res = client.post(
            "/api/chat",
            data=json.dumps({"question": "What is PathStep?"}),
            content_type="application/json",
        )
        assert res.status_code == 200
        body = res.json()
        assert body["citations"] == []
        assert "grade 12" in body["answer"].lower()
        assert "advisory" in body["answer"].lower()
        assert "don't know" not in body["answer"].lower()

    def test_chat_greeting_explains_scope(self, client):
        res = client.post(
            "/api/chat",
            data=json.dumps({"question": "hi"}),
            content_type="application/json",
        )
        assert res.status_code == 200
        body = res.json()
        assert body["citations"] == []
        assert "only answer" in body["answer"].lower()
        assert "helsb" in body["answer"].lower()
        assert "don't know" not in body["answer"].lower()

    def test_chat_rejects_oversized_question(self, client):
        from career_guidance.services.rag_guardrails import MAX_QUESTION_CHARS

        res = client.post(
            "/api/chat",
            data=json.dumps({"question": "x" * (MAX_QUESTION_CHARS + 1)}),
            content_type="application/json",
        )
        assert res.status_code == 400
        assert "too long" in res.json()["error"].lower()

    def test_chat_history_persists_and_restores_for_session(self, client):
        empty = client.get("/api/chat")
        assert empty.status_code == 200
        assert empty.json()["messages"] == []

        first = client.post(
            "/api/chat",
            data=json.dumps({"question": "What is PathStep?"}),
            content_type="application/json",
        )
        assert first.status_code == 200

        restored = client.get("/api/chat")
        assert restored.status_code == 200
        messages = restored.json()["messages"]
        assert len(messages) == 2
        assert messages[0]["role"] == "user"
        assert messages[0]["message"] == "What is PathStep?"
        assert messages[1]["role"] == "assistant"
        assert "grade 12" in messages[1]["message"].lower()
        assert messages[1]["citations"] == []

        follow = client.post(
            "/api/chat",
            data=json.dumps({"question": "How do HELSB student loans work?"}),
            content_type="application/json",
        )
        assert follow.status_code == 200
        later = client.get("/api/chat").json()["messages"]
        assert len(later) == 4
        assert later[2]["role"] == "user"
        assert "HELSB" in later[2]["message"]

    def test_universities_list(self, client):
        res = client.get("/api/universities")
        assert res.status_code == 200
        payload = res.json()
        assert len(payload["universities"]) >= 5
        assert payload["universities"][0]["unirank_rank"] == 1
        assert "disclaimer" in payload
        urls = {s["url"] for s in payload["sources"]}
        assert "https://www.unirank.org/zm/ranking/" in urls
        assert "https://edurank.org/geo/zm/" in urls

    def test_helsb_check_likely(self, client):
        res = client.post(
            "/api/helsb-check",
            data=json.dumps(
                {
                    "is_zambian_citizen": True,
                    "has_admission_offer": True,
                    "institution": "UNZA",
                    "credits_count": 6,
                    "english_grade": 3,
                    "household_income_band": "low",
                    "already_funded": False,
                }
            ),
            content_type="application/json",
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "likely"
        assert "disclaimer" in data

    def test_helsb_check_not_likely_non_citizen(self, client):
        res = client.post(
            "/api/helsb-check",
            data=json.dumps(
                {
                    "is_zambian_citizen": False,
                    "has_admission_offer": True,
                    "institution": "UNZA",
                    "credits_count": 6,
                    "english_grade": 3,
                    "household_income_band": "low",
                    "already_funded": False,
                }
            ),
            content_type="application/json",
        )
        assert res.status_code == 200
        assert res.json()["status"] == "not_likely"

    def test_index_page_loads(self, client):
        res = client.get("/")
        assert res.status_code == 200
        assert b"PathStep" in res.content
        assert b"rankings" in res.content
        assert b"helsb" in res.content

    def test_policy_pages_load(self, client):
        for url, title in (
            ("/privacy", b"Privacy Policy"),
            ("/terms", b"Terms of Use"),
            ("/disclaimer", b"Disclaimer"),
            ("/helsb", b"HELSB loan eligibility checker"),
        ):
            res = client.get(url)
            assert res.status_code == 200
            assert title in res.content
            html = res.content.decode("utf-8")
            assert 'id="pp-navbar"' in html
            assert "Get started" in html
            assert 'href="/helsb"' in html
            assert "Ask PathStep" in html
            assert "Back to home" not in html

    def test_footer_links_policies(self, client):
        html = client.get("/").content.decode("utf-8")
        assert 'href="/helsb"' in html
        assert 'href="/privacy"' in html
        assert 'href="/terms"' in html
        assert 'href="/disclaimer"' in html

    def test_match_report_requires_matches(self, client):
        res = client.post(
            "/api/report",
            data=json.dumps({"matches": []}),
            content_type="application/json",
        )
        assert res.status_code == 400

    def test_match_report_returns_pdf(self, client):
        match_res = client.post(
            "/api/manual-entry",
            data=json.dumps({"grades": VALID_SIX}),
            content_type="application/json",
        )
        assert match_res.status_code == 200
        payload = match_res.json()

        res = client.post(
            "/api/report",
            data=json.dumps(
                {
                    "matches": payload["matches"],
                    "ecz_summary": payload["ecz_summary"],
                    "grades": payload["grades"],
                    "interests": ["Medicine"],
                }
            ),
            content_type="application/json",
        )
        assert res.status_code == 200
        assert res["Content-Type"] == "application/pdf"
        assert "pathstep-career-match-report.pdf" in res["Content-Disposition"]
        assert res.content[:4] == b"%PDF"
