"""Create (or refresh) the demo account used in the README.

Usage:
    python manage.py seed_demo
"""

from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from apps.accounts.data import DEMO_EMAIL, DEMO_PASSWORD, DEMO_USERNAME
from apps.accounts.models import Profile, UserPreference


class Command(BaseCommand):
    help = "Buat akun demo Lumiva (alya@lumiva.app / lumiva123)."

    def handle(self, *args, **options):
        user, created = User.objects.get_or_create(
            username=DEMO_USERNAME,
            defaults={
                "email": DEMO_EMAIL,
                "first_name": "Alya",
                "last_name": "Prameswari",
                "is_active": True,
            },
        )
        user.email = DEMO_EMAIL
        user.first_name = "Alya"
        user.last_name = "Prameswari"
        user.is_active = True
        user.set_password(DEMO_PASSWORD)
        user.save()

        profile, _ = Profile.objects.get_or_create(user=user)
        profile.full_name = "Alya Prameswari"
        profile.role = "Creative technologist"
        profile.bio = (
            "Design-minded developer yang mengubah ide kecil sehari-hari menjadi "
            "pengalaman digital yang tenang dan berguna. Sedang membangun Lumiva."
        )
        profile.location = "Jakarta, Indonesia"
        profile.timezone = "Asia/Jakarta"

        if not profile.avatar:
            source = Path(settings.BASE_DIR) / "static" / "images" / "creator-portrait.jpg"
            if source.exists():
                profile.avatar.save(
                    "demo-alya.jpg",
                    ContentFile(source.read_bytes()),
                    save=False,
                )
        profile.save()

        preferences, _ = UserPreference.objects.get_or_create(user=user)
        preferences.interface_language = "id"
        preferences.ai_language = "id"
        preferences.save()

        state = "dibuat" if created else "diperbarui"
        self.stdout.write(
            self.style.SUCCESS(
                f"Akun demo {state}: {DEMO_EMAIL} / {DEMO_PASSWORD}"
            )
        )
