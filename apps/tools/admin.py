from django.contrib import admin

from .models import AIUsage


@admin.register(AIUsage)
class AIUsageAdmin(admin.ModelAdmin):
    list_display = ("tool_name", "user", "status", "created_at", "has_file")
    list_filter = ("status", "tool_slug")
    search_fields = ("tool_name", "input_text", "output_text", "user__username")
    readonly_fields = ("created_at", "completed_at")

    @admin.display(boolean=True, description="File")
    def has_file(self, obj):
        return bool(obj.file)
