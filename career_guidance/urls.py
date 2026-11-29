"""URL routes for PathStep pages and JSON APIs.

Bare `/health` and `/chat` aliases exist so the deployed host and older clients
can call the same views without the `/api/` prefix.
"""

from django.urls import path

from . import views

urlpatterns = [
    # Public pages
    path("", views.index, name="index"),
    path("privacy", views.privacy_policy, name="privacy"),
    path("terms", views.terms_of_use, name="terms"),
    path("disclaimer", views.disclaimer, name="disclaimer"),
    path("helsb", views.helsb_page, name="helsb"),
    # API aliases (no /api prefix)
    path("health", views.health, name="health_root"),
    path("chat", views.chat, name="chat_root"),
    # JSON API
    path("api/health", views.health, name="health"),
    path("api/careers", views.careers_list, name="careers"),
    path("api/subjects", views.subjects_list, name="subjects"),
    path("api/universities", views.universities_list, name="universities"),
    path("api/upload", views.upload, name="upload"),
    path("api/manual-entry", views.manual_entry, name="manual_entry"),
    path("api/helsb-check", views.helsb_check, name="helsb_check"),
    path("api/chat", views.chat, name="chat"),
    path("api/report", views.match_report, name="match_report"),
]
