from django.templatetags.static import static
from django.utils import timezone
from django.utils.formats import date_format

from .models import Profile, UserPreference

DEFAULT_PREFERENCES = {
    "accent": "lavender",
    "density": "comfortable",
    "interface_language": "id",
    "ai_language": "id",
    "default_voice": "id-ID-GadisNeural",
    "notify_tasks": True,
    "notify_digest": True,
    "notify_product": False,
    "notify_security": True,
    "notify_email": True,
}


def lumiva_user(request):
    """Expose the authenticated account (or a safe guest object) to templates."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {
            "lumiva_user": {
                "name": "Tamu",
                "username": "",
                "email": "",
                "role": "",
                "bio": "",
                "location": "",
                "timezone": "Asia/Jakarta",
                "joined": "",
                "plan": "Paket gratis",
                "avatar": "",
                "avatar_url": static("images/avatar-default.svg"),
                "initials": "LU",
                "first_name": "Tamu",
            },
            "lumiva_authenticated": False,
        }

    profile, _ = Profile.objects.get_or_create(
        user=user,
        defaults={"full_name": user.get_full_name() or user.username},
    )
    joined = timezone.localtime(user.date_joined)
    return {
        "lumiva_user": {
            "name": profile.display_name,
            "username": user.username,
            "email": user.email,
            "role": profile.role,
            "bio": profile.bio,
            "location": profile.location,
            "timezone": profile.timezone,
            "joined": date_format(joined, "F Y"),
            "plan": "Paket gratis",
            "avatar": profile.avatar.name if profile.avatar else "",
            "avatar_url": profile.avatar_url,
            "initials": profile.initials,
            "first_name": profile.first_name,
        },
        "lumiva_authenticated": True,
    }


def lumiva_preferences(request):
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        preferences, _ = UserPreference.objects.get_or_create(user=user)
        return {"lumiva_preferences": preferences}
    return {"lumiva_preferences": DEFAULT_PREFERENCES}
