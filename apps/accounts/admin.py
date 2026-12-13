from django.contrib import admin

from .models import Profile, UserPreference


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("display_name", "user", "location", "role", "updated_at")
    search_fields = ("full_name", "user__username", "user__email")


@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "interface_language", "ai_language", "accent", "density")
    list_filter = ("interface_language", "ai_language", "accent", "density")
