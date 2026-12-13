from django.contrib import admin

from .models import ChatMessage, ChatSession


class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "updated_at", "message_count")
    search_fields = ("title", "user__username")
    inlines = [ChatMessageInline]

    @admin.display(description="Pesan")
    def message_count(self, obj):
        return obj.messages.count()


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("session", "role", "short_content", "created_at")
    list_filter = ("role",)
    search_fields = ("content", "session__title")

    @admin.display(description="Isi")
    def short_content(self, obj):
        return obj.content[:60]
