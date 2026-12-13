from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse


class ChatSession(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="chat_sessions"
    )
    title = models.CharField(max_length=120, default="Percakapan baru")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = "sesi percakapan"
        verbose_name_plural = "sesi percakapan"

    def __str__(self):
        return f"{self.title} — {self.user.username}"

    def get_absolute_url(self):
        return f"{reverse('chatbot:index')}?session={self.pk}"

    @property
    def preview(self):
        last = self.messages.filter(role=ChatMessage.ROLE_ASSISTANT).last()
        if last:
            text = " ".join(last.content.split())
            return text[:90] + ("…" if len(text) > 90 else "")
        return "Belum ada balasan."


class ChatMessage(models.Model):
    ROLE_USER = "user"
    ROLE_ASSISTANT = "assistant"
    ROLE_SYSTEM = "system"
    ROLES = [
        (ROLE_USER, "Pengguna"),
        (ROLE_ASSISTANT, "Lumiva"),
        (ROLE_SYSTEM, "Sistem"),
    ]

    session = models.ForeignKey(
        ChatSession, on_delete=models.CASCADE, related_name="messages"
    )
    role = models.CharField(max_length=12, choices=ROLES)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name = "pesan"
        verbose_name_plural = "pesan"

    def __str__(self):
        return f"{self.role}: {self.content[:40]}"
