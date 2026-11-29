"""Session-scoped models for OCR uploads, matches, and chat history.

Views still succeed if these tables are missing; persistence is best-effort.
"""

import uuid

from django.db import models


class UserSession(models.Model):
    """Anonymous browser session (UUID stored in the Django session cookie)."""

    session_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return str(self.session_id)


class OCRUpload(models.Model):
    """Record of a results-slip upload and the grades parsed from it."""

    session = models.ForeignKey(
        UserSession, on_delete=models.CASCADE, related_name="uploads"
    )
    filename = models.CharField(max_length=255)
    parsed_text = models.TextField(blank=True)
    grades_json = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.filename


class CareerResult(models.Model):
    """One ranked career match stored against a session."""

    session = models.ForeignKey(
        UserSession, on_delete=models.CASCADE, related_name="career_results"
    )
    career = models.CharField(max_length=200)
    score = models.FloatField()
    institution = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-score"]

    def __str__(self):
        return f"{self.career} ({self.score})"


class ChatHistory(models.Model):
    """One chat turn, including RAG citations when the assistant replied."""

    ROLE_CHOICES = [("user", "User"), ("assistant", "Assistant")]

    session = models.ForeignKey(
        UserSession, on_delete=models.CASCADE, related_name="chat_messages"
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    message = models.TextField()
    citations_json = models.JSONField(default=list, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["timestamp"]

    def __str__(self):
        return f"{self.role}: {self.message[:50]}"
