from django.contrib.auth.models import User
from django.db import models


def usage_upload_to(instance, filename):
    return f"usage/{instance.user_id}/{instance.tool_slug}/{filename}"


class AIUsage(models.Model):
    STATUS_COMPLETED = "completed"
    STATUS_FAILED = "failed"
    STATUS_PROCESSING = "processing"
    STATUSES = [
        (STATUS_COMPLETED, "Selesai"),
        (STATUS_PROCESSING, "Diproses"),
        (STATUS_FAILED, "Gagal"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="ai_usages")
    tool_slug = models.CharField(max_length=60)
    tool_name = models.CharField(max_length=80)
    status = models.CharField(
        max_length=20, choices=STATUSES, default=STATUS_PROCESSING
    )
    input_text = models.TextField(blank=True)
    output_text = models.TextField(blank=True)
    file = models.FileField(upload_to=usage_upload_to, blank=True)
    file_type = models.CharField(max_length=40, blank=True)
    error_message = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "riwayat penggunaan AI"
        verbose_name_plural = "riwayat penggunaan AI"
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["user", "tool_slug"]),
        ]

    def __str__(self):
        return f"{self.tool_name} — {self.user.username} — {self.status}"

    @property
    def has_file(self):
        return bool(self.file)

    @property
    def file_url(self):
        return self.file.url if self.file else ""

    @property
    def is_image(self):
        return self.file_type == "image"

    @property
    def is_audio(self):
        return self.file_type == "audio"
