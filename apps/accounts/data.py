"""Demo account data used by the phase-one, session-backed workspace."""

from copy import deepcopy

DEMO_EMAIL = "alya@lumiva.app"
DEMO_USERNAME = "alya"
DEMO_PASSWORD = "lumiva123"

DEFAULT_USER = {
    "name": "Alya Prameswari",
    "username": "alya",
    "email": DEMO_EMAIL,
    "role": "Teknolog kreatif",
    "bio": (
        "Developer berjiwa desain yang mengubah ide kecil sehari-hari menjadi "
        "pengalaman digital yang tenang dan berguna. Sedang membangun Lumiva."
    ),
    "location": "Jakarta, Indonesia",
    "timezone": "Asia/Jakarta (GMT+7)",
    "language": "Bahasa Indonesia",
    "joined": "Maret 2025",
    "plan": "Paket gratis",
    "avatar": "",
}

DEFAULT_PREFERENCES = {
    "interface_language": "Bahasa Indonesia",
    "ai_language": "Bahasa Indonesia",
    "date_format": "DD MMM YYYY",
    "density": "comfortable",
    "accent": "lavender",
    "notify_tasks": True,
    "notify_digest": True,
    "notify_product": False,
    "notify_security": True,
    "notify_email": True,
    "two_factor": False,
}


def demo_user():
    """Return a fresh copy so views never mutate the constant."""
    return deepcopy(DEFAULT_USER)


def initials_for(name):
    parts = [part for part in (name or "").split() if part]
    if not parts:
        return "LU"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def name_from_identifier(identifier):
    local = (identifier or "").split("@")[0]
    words = [word for word in local.replace(".", " ").replace("_", " ").replace("-", " ").split() if word]
    if not words:
        return "Lumiva Creator"
    return " ".join(word.capitalize() for word in words)
