from django.contrib.auth.models import User
from django.db import models
from django.templatetags.static import static


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    full_name = models.CharField("nama lengkap", max_length=120, blank=True)
    bio = models.TextField("bio", max_length=400, blank=True)
    avatar = models.ImageField("foto profil", upload_to="avatars/%Y/%m/", blank=True)
    role = models.CharField("peran", max_length=80, default="Kreator Lumiva")
    location = models.CharField("lokasi", max_length=120, default="Jakarta, Indonesia")
    timezone = models.CharField("zona waktu", max_length=60, default="Asia/Jakarta")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "profil"
        verbose_name_plural = "profil"

    def __str__(self):
        return f"Profil {self.display_name}"

    @property
    def display_name(self):
        return self.full_name or self.user.get_full_name() or self.user.username

    @property
    def first_name(self):
        return (self.display_name or "Kamu").split()[0]

    @property
    def initials(self):
        parts = [part for part in (self.display_name or "").split() if part]
        if not parts:
            return "LU"
        if len(parts) == 1:
            return parts[0][:2].upper()
        return (parts[0][0] + parts[-1][0]).upper()

    @property
    def avatar_url(self):
        if self.avatar:
            return self.avatar.url
        return static("images/avatar-default.svg")


class UserPreference(models.Model):
    ACCENTS = [
        ("lavender", "Lavender"),
        ("sky", "Biru langit"),
        ("mint", "Mint"),
    ]
    DENSITIES = [
        ("comfortable", "Nyaman"),
        ("compact", "Ringkas"),
    ]
    INTERFACE_LANGUAGES = [
        ("id", "Bahasa Indonesia"),
        ("en", "Inggris"),
    ]
    AI_LANGUAGES = [
        ("id", "Bahasa Indonesia"),
        ("en", "Inggris"),
    ]
    VOICES = [
        ("id-ID-GadisNeural", "Gadis — Indonesia (perempuan)"),
        ("id-ID-ArdiNeural", "Ardi — Indonesia (laki-laki)"),
        ("en-US-JennyNeural", "Jenny — Inggris AS (perempuan)"),
        ("en-US-GuyNeural", "Guy — Inggris AS (laki-laki)"),
        ("en-GB-SoniaNeural", "Sonia — Inggris UK (perempuan)"),
        ("ja-JP-NanamiNeural", "Nanami — Jepang (perempuan)"),
        ("ko-KR-SunHiNeural", "SunHi — Korea (perempuan)"),
        ("ar-SA-ZariyahNeural", "Zariyah — Arab (perempuan)"),
    ]

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="preference"
    )
    interface_language = models.CharField(max_length=5, default="id", choices=INTERFACE_LANGUAGES)
    ai_language = models.CharField(max_length=5, default="id", choices=AI_LANGUAGES)
    accent = models.CharField(max_length=20, default="lavender", choices=ACCENTS)
    density = models.CharField(max_length=20, default="comfortable", choices=DENSITIES)
    default_voice = models.CharField(
        max_length=40, default="id-ID-GadisNeural", choices=VOICES
    )
    notify_tasks = models.BooleanField(default=True)
    notify_digest = models.BooleanField(default=True)
    notify_product = models.BooleanField(default=False)
    notify_security = models.BooleanField(default=True)
    notify_email = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "preferensi pengguna"
        verbose_name_plural = "preferensi pengguna"

    def __str__(self):
        return f"Preferensi {self.user.username}"
