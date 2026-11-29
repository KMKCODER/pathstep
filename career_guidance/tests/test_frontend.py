"""Frontend smoke tests for the Django-served UI and static assets."""

import json

import pytest
from django.test import Client


@pytest.fixture
def client():
    return Client()


@pytest.mark.django_db
class TestFrontendPage:
    def test_index_returns_html(self, client):
        res = client.get("/")
        assert res.status_code == 200
        assert "text/html" in res["Content-Type"]
        assert b"PathStep" in res.content

    def test_index_contains_core_ui_sections(self, client):
        res = client.get("/")
        html = res.content.decode("utf-8")

        assert 'id="upload-form"' in html
        assert 'id="manual-form"' in html
        assert 'id="results-section"' in html
        assert 'class="section results-section d-none"' not in html
        assert "matches-empty" in html
        assert "matches-empty-title" in html
        assert "No career matches yet." in html
        assert 'id="ecz-summary-card"' in html
        assert 'id="match-summary"' in html
        assert 'id="download-report-btn"' in html
        assert "Download PDF report" in html
        assert 'id="clear-matches"' in html
        assert "Clear matches" in html
        assert "matches-stack" in html
        assert "Snapshot" in html
        assert "Career pathways" in html
        assert "How they ranked" in html
        assert 'id="grade-feedback"' in html
        assert "Add the subjects and grades from your ECZ results slip." in html
        assert "Max 5 MB" in html
        assert 'data-max-upload-mb="5"' in html
        assert 'id="chat-section"' in html
        assert 'id="chat-form"' in html
        assert 'id="chat-samples"' in html
        assert "FAQs" in html
        assert "Sample questions" not in html
        assert "How do HELSB student loans work?" in html
        assert "What does it take to study at UNZA?" in html
        assert "Tell me about UNZA" in html
        assert "Tell me about Eden University" in html
        assert "What is TEVET?" in html
        assert "What is TEVETA and can I go to college with GCE?" in html
        assert "Where can I study aviation or become a pilot in Zambia?" in html
        assert "Where can I study journalism in Zambia?" in html
        assert "What does a Medical Doctor do?" in html
        assert "What HELSB scholarships are there besides student loans?" in html
        assert "What is PathStep?" in html
        assert "University of Zambia (UNZA)" in html
        assert "chat-sample-section" in html
        assert "chat-sample-ask" in html
        assert "chat-sample-group" in html
        assert "About PathStep" in html
        assert "HELSB and funding" in html
        assert html.find('id="chat-samples"') < html.find('id="chat-panel"')
        assert 'id="rankings"' in html
        assert 'id="helsb"' not in html
        assert 'id="helsb-form"' not in html
        assert 'href="/helsb"' in html
        assert 'id="chat-panel"' in html
        assert 'id="chat-context"' in html
        assert "Add grades to personalize answers" in html
        assert "chat-composer-hint" in html
        assert 'id="clear-chat"' in html
        assert "Clear chat" in html
        assert 'id="print-chat"' in html
        assert "Print chat" in html
        assert 'id="chat-launcher"' not in html
        assert html.find('id="results-section"') < html.find('id="chat-section"')
        assert html.find('id="chat-section"') < html.find('id="rankings"')
        assert 'href="#chat-section"' not in html
        assert 'id="open-chat-nav"' in html
        assert "Ask PathStep" in html
        assert 'id="theme-toggle"' in html
        assert 'id="pp-navbar"' in html
        assert "navbar-inner" in html
        assert "nav-cta-item" in html
        assert 'href="#get-started"' in html
        assert 'href="#rankings"' in html
        assert 'href="/helsb"' in html
        assert 'href="#helsb"' not in html
        assert 'href="#results-section"' in html
        nav = html[html.find('id="pp-navbar"'):html.find('id="open-chat-nav"')]
        assert nav.find('href="#get-started"') < nav.find('href="#results-section"')
        assert nav.find('href="#results-section"') < nav.find('href="#rankings"')
        assert nav.find('href="#rankings"') < nav.find('href="/helsb"')
        assert "Upload Results Slip" in html
        assert "Manual Grade Entry" in html
        assert "Find your" in html
        assert "career path" in html
        assert "hero-highlights" not in html
        assert "Advisory guidance for Zambian Secondary School learners" in html
        assert 'id="how-it-works"' in html
        assert "How it works" in html
        assert "Share your grades" in html
        assert "step-note" in html
        assert "Photo of your slip" in html
        assert "Zambian university rankings" in html
        assert "HELSB loan eligibility checker" not in html
        assert "rank-num" in html
        assert "rank-pill" not in html
        assert "https://www.unirank.org/zm/ranking/" in html
        assert "https://edurank.org/geo/zm/" in html

    def test_helsb_page_contains_checker(self, client):
        res = client.get("/helsb")
        html = res.content.decode("utf-8")

        assert res.status_code == 200
        assert "HELSB loan eligibility checker" in html
        assert 'id="helsb"' in html
        assert 'id="helsb-form"' in html
        assert "helsb-criteria" in html
        assert "Five O-Level credits" in html
        assert "No comparable funding" in html
        assert 'href="https://helsb.gov.zm/"' in html
        assert "/static/images/ui/helsb-logo.png" in html
        assert "Visit helsb.gov.zm" in html
        assert 'href="/"' in html
        assert 'id="pp-navbar"' in html
        assert "Get started" in html
        assert "Ask PathStep" in html
        assert "Back to home" not in html
        assert "/static/js/app.js" in html

    def test_index_contains_grade_inputs(self, client):
        res = client.get("/")
        html = res.content.decode("utf-8")

        assert 'id="entry-subject"' in html
        assert 'id="entry-grade"' in html
        assert 'id="add-grade-entry"' not in html
        assert "Add subject" not in html
        assert 'id="entered-grades-list"' in html
        assert 'id="manual-subjects-data"' in html
        assert 'id="clear-grades"' in html
        assert "English" in html
        assert "Mathematics" in html
        assert "Geography" in html
        assert "ABS - Absent" in html
        assert 'id="interest-chips"' in html
        assert "What interests you?" in html
        assert "manual-panel" in html
        assert "manual-panel-kicker" in html
        assert "Each chip is one career type only" in html
        assert "Engineering shows engineering careers" in html
        assert "gently boosts" not in html
        assert 'data-interest="Helping people"' in html
        assert 'data-interest="Arts and Design"' in html
        assert 'data-interest="Media &amp; Communications"' in html or 'data-interest="Media & Communications"' in html
        assert 'data-interest="Hospitality"' in html
        assert 'data-interest="Economics"' in html
        assert 'data-interest="Trades"' in html
        assert 'data-interest="Aviation"' in html
        assert 'data-interest="Writing"' not in html
        assert 'id="interest-other-btn"' in html
        assert 'id="interest-other-input"' in html
        assert "Other" in html

    def test_index_loads_static_assets(self, client):
        res = client.get("/")
        html = res.content.decode("utf-8")

        assert "/static/css/style.css" in html
        assert "/static/js/app.js" in html
        assert "bootstrap" in html.lower()

    def test_stylesheet_available(self, client):
        from pathlib import Path

        from django.contrib.staticfiles import finders

        path = finders.find("css/style.css")
        assert path is not None
        content = Path(path).read_text(encoding="utf-8")
        assert ".match-card" in content or ".hero" in content
        assert ".chat-md-table-wrap" in content
        assert ".chat-sample-list" in content
        assert "grid-template-columns: repeat(3, minmax(0, 1fr))" in content
        assert "body.print-chat" in content
        assert "@media print" in content
        assert ".chat-panel-context" in content
        assert ".chat-pending-dots" in content
        assert ".chat-bubble-text.is-typing::after" in content
        assert "chat-caret" in content
        assert ".navbar-pathstep.is-scrolled" in content
        assert ".navbar-pathstep .nav-link.is-active" in content
        assert ".navbar-pathstep .nav-cta" in content
        assert ".step-note" in content
        assert "0 8px 24px rgba(15, 28, 46, 0.06)" in content
        assert ".match-strength" in content
        assert ".match-reqs" in content
        assert ".match-req-explain" in content
        assert ".match-req-legend" in content
        assert ".matches-empty-title" in content
        assert ".tools-tab-num" in content
        assert ".tools-header-copy" in content
        assert ".rank-num" in content
        assert ".helsb-criteria" in content
        assert ".helsb-logo" in content
        assert "@view-transition" in content
        assert "pp-page-in" in content
        assert ".helsb-result-title" in content
        assert ".chat-citations-kicker" in content
        assert ".chat-citation-source" in content
        assert "main > .section::before" in content
        assert "main > .section {" in content
        assert ".step-num {" in content
        assert "font-style: italic;" in content
        assert ".chat-emphasis" in content

    def test_javascript_available(self, client):
        from pathlib import Path

        from django.contrib.staticfiles import finders

        path = finders.find("js/app.js")
        assert path is not None
        content = Path(path).read_text(encoding="utf-8")
        assert "manual-form" in content
        assert "/api/manual-entry" in content
        assert "/api/upload" in content
        assert "/api/chat" in content
        assert "/api/helsb-check" in content
        assert "/api/report" in content
        assert "downloadMatchReport" in content
        assert "validateMatchingGrades" in content
        assert "addCustomInterest" in content
        assert "interest-other-btn" in content
        assert "classifyEczResults" in content
        assert "showGradeFeedback" in content
        assert "addGradeEntry" in content
        assert "renderEnteredGradesList" in content
        assert "renderMatches" in content
        assert "requestCareerMatches" in content
        assert "formatFitScore" in content
        assert "score_percent" in content
        assert "clearMatches" in content
        assert "clear-matches" in content
        assert "showMatchesEmpty" in content
        assert 'section?.classList.add("d-none")' not in content
        assert "setChatOpen" in content
        assert "clearChat" in content
        assert "restoreChatHistory" in content
        assert "fetch(\"/api/chat\")" in content
        assert "clear-chat" in content
        assert "printChat" in content
        assert "print-chat" in content
        assert "applyTheme" in content
        assert "pathstep-theme" in content
        assert "renderEczSummary" in content
        assert "ecz_summary" in content
        assert "renderMatchSummary" in content
        assert "match-summary-chip" not in content
        assert "helsb-pill" not in content
        assert "helsb-result-title" in content
        assert "helsb-result-kicker" in content
        assert "match-strength-badge" not in content
        assert "match-stat" in content
        assert "match-reqs" in content
        assert "interpretRequirement" in content
        assert "requirementBlock" in content
        assert "match-req-explain" in content
        assert "What the requirements mean" in content
        assert "Lower numbers are stronger" in content
        assert "match-helsb" in content
        assert "chat-citations" in content
        assert "data.citations" in content
        assert "chat-citations-kicker" in content
        assert "chat-citation-title" in content
        assert "chat-citation-source" in content
        assert 'textContent = "Sources"' in content
        assert "citationSourceHost" in content
        assert "formatVerifiedDate" in content
        assert "checked ${verified}" in content or "checked " in content
        assert "askChatQuestion" in content
        assert "data-chat-sample" in content
        assert "chat-samples" in content
        assert 'getAttribute("data-chat-sample")' in content
        assert "chat-sample.is-asked" in content
        assert "chat-bubble-label" in content
        assert 'role === "user" ? "You" : "PathStep"' in content
        assert "updateChatContext" in content
        assert "setChatPending" in content
        assert "chat-pending" in content
        assert "startChatTyping" in content
        assert "stopChatTyping" in content
        assert "prefersChatTyping" in content
        assert "is-typing" in content
        assert "animate: true" in content
        assert "renderChatMarkdown" in content
        assert "chat-md-table-wrap" in content
        assert "consumeMarkdownTable" in content
        assert "initNavScroll" in content
        assert "initPageTransitions" in content
        assert "closeMobileNav" in content
        assert "is-scrolled" in content
        assert "chat-emphasis" not in content
        assert "Finding your path" not in content


@pytest.mark.django_db
class TestFrontendFlows:
    """Simulate the UI calling the same APIs the browser JavaScript uses."""

    def test_manual_entry_flow_medicine_track(self, client):
        # Same payload the frontend builds from grade inputs
        res = client.post(
            "/api/manual-entry",
            data=json.dumps(
                {
                    "grades": {
                        "English": 1,
                        "Mathematics": 2,
                        "Biology": 1,
                        "Chemistry": 1,
                        "Physics": 2,
                        "Geography": 3,
                    }
                }
            ),
            content_type="application/json",
        )
        assert res.status_code == 200
        payload = res.json()
        assert "matches" in payload
        assert len(payload["matches"]) > 0

        careers = [m["career"] for m in payload["matches"]]
        assert any(
            name in careers
            for name in ("Medical Doctor", "Clinical Officer", "Pharmacist")
        )

        top = payload["matches"][0]
        for key in (
            "career",
            "score",
            "score_percent",
            "institutions",
            "minimum_grade",
            "description",
            "strength",
            "salary_range_zmw",
            "helsb_eligible",
            "helsb_label",
        ):
            assert key in top

        assert "label" in top["strength"]
        assert isinstance(top["institutions"], list)
        assert top["institutions"]
        assert "name" in top["institutions"][0]
        assert "website" in top["institutions"][0]
        assert top["institutions"][0]["website"].startswith("http")
        assert top.get("image_url")
        assert "http" in top["image_url"]

        summary = payload["ecz_summary"]
        assert summary["points"] == 10  # 1+2+1+1+2+3 across six subjects
        assert summary["subjects_counted"] == 6
        assert summary["strength"]["label"] == "Outstanding"
        assert any(s["subject"] == "English" for s in summary["subjects"])

    def test_chat_flow_after_matching(self, client):
        match_res = client.post(
            "/api/manual-entry",
            data=json.dumps(
                {
                    "grades": {
                        "English": 3,
                        "Mathematics": 2,
                        "Physics": 2,
                        "Chemistry": 3,
                        "Biology": 4,
                        "Geography": 3,
                    }
                }
            ),
            content_type="application/json",
        )
        assert match_res.status_code == 200
        matches = match_res.json()["matches"]

        chat_res = client.post(
            "/api/chat",
            data=json.dumps(
                {
                    "question": "What scholarships are available at UNZA?",
                    "grades": {
                        "English": 3,
                        "Mathematics": 2,
                        "Physics": 2,
                        "Chemistry": 3,
                        "Biology": 4,
                        "Geography": 3,
                    },
                    "matches": matches,
                }
            ),
            content_type="application/json",
        )
        assert chat_res.status_code == 200
        chat = chat_res.json()
        assert "answer" in chat
        assert isinstance(chat.get("citations", []), list)
        assert len(chat["answer"]) > 0
        assert chat["citations"], "UNZA scholarship question should cite the corpus"
        titles = " ".join(item.get("title", "") for item in chat["citations"]).lower()
        sources = " ".join(item.get("source", "") for item in chat["citations"]).lower()
        assert "unza" in titles or "helsb" in titles or "unza" in sources or "helsb" in sources

    def test_upload_rejects_unsupported_extension(self, client):
        from django.core.files.uploadedfile import SimpleUploadedFile

        bad_file = SimpleUploadedFile(
            "grades.exe",
            b"not-an-image",
            content_type="application/octet-stream",
        )
        res = client.post("/api/upload", {"file": bad_file})
        assert res.status_code == 400
        assert "error" in res.json()
