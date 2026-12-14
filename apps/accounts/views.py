import re
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import (
    authenticate,
    login,
    logout,
    update_session_auth_hash,
)
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.files.images import get_image_dimensions
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from .models import Profile, UserPreference

USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.]{3,30}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _safe_next(request, fallback):
    candidate = request.POST.get("next") or request.GET.get("next")
    if candidate and url_has_allowed_host_and_scheme(
        candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return fallback


def _find_user(identifier):
    identifier = (identifier or "").strip()
    if not identifier:
        return None
    if "@" in identifier:
        return User.objects.filter(email__iexact=identifier).first()
    return User.objects.filter(username__iexact=identifier).first()


def _split_name(full_name):
    parts = [part for part in (full_name or "").split() if part]
    if not parts:
        return "", ""
    return parts[0], " ".join(parts[1:])


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:overview")

    next_url = request.GET.get("next", "")
    errors = []
    identifier = ""

    if request.method == "POST":
        identifier = (request.POST.get("identifier") or "").strip()
        password = request.POST.get("password") or ""
        remember = request.POST.get("remember") == "on"
        next_url = request.POST.get("next", "")

        if not identifier:
            errors.append("Masukkan nama pengguna atau alamat email kamu.")
        if not password:
            errors.append("Masukkan kata sandi kamu.")

        if not errors:
            account = _find_user(identifier)
            user = (
                authenticate(request, username=account.username, password=password)
                if account
                else None
            )
            if user is None:
                errors.append("Nama pengguna/email atau kata sandi tidak cocok.")
            elif not user.is_active:
                errors.append("Akun ini sedang dinonaktifkan.")
            else:
                login(request, user)
                request.session.set_expiry(60 * 60 * 24 * 30 if remember else 0)
                messages.success(
                    request,
                    f"Selamat datang kembali, {user.first_name or user.username}!",
                )
                return redirect(
                    _safe_next(request, reverse("dashboard:overview"))
                )

    return render(
        request,
        "accounts/login.html",
        {
            "page_title": "Masuk",
            "errors": errors,
            "identifier": identifier,
            "next_url": next_url,
        },
    )


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:overview")

    errors = {}
    form = {}

    if request.method == "POST":
        form = {
            "full_name": (request.POST.get("full_name") or "").strip(),
            "username": (request.POST.get("username") or "").strip(),
            "email": (request.POST.get("email") or "").strip().lower(),
        }
        password = request.POST.get("password") or ""
        confirm = request.POST.get("confirm_password") or ""
        terms = request.POST.get("terms") == "on"

        if len(form["full_name"]) < 3:
            errors["full_name"] = "Nama lengkap minimal 3 karakter."
        if not USERNAME_RE.match(form["username"]):
            errors["username"] = "Gunakan 3–30 huruf, angka, titik, atau garis bawah."
        elif User.objects.filter(username__iexact=form["username"]).exists():
            errors["username"] = "Nama pengguna ini sudah dipakai."
        if not EMAIL_RE.match(form["email"]):
            errors["email"] = "Masukkan alamat email yang valid."
        elif User.objects.filter(email__iexact=form["email"]).exists():
            errors["email"] = "Email ini sudah terdaftar. Coba masuk."
        if not password:
            errors["password"] = "Buat kata sandi terlebih dahulu."
        else:
            try:
                validate_password(password)
            except ValidationError as exc:
                errors["password"] = " ".join(exc.messages)
        if password and password != confirm:
            errors["confirm_password"] = "Konfirmasi kata sandi belum sama."
        if not terms:
            errors["terms"] = "Setujui ketentuan layanan untuk melanjutkan."

        if not errors:
            first_name, last_name = _split_name(form["full_name"])
            user = User.objects.create_user(
                username=form["username"],
                email=form["email"],
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            profile = user.profile
            profile.full_name = form["full_name"]
            profile.save()
            login(request, user)
            messages.success(
                request, "Akun Lumiva kamu sudah siap. Selamat berkarya!"
            )
            return redirect("dashboard:overview")

    return render(
        request,
        "accounts/register.html",
        {"page_title": "Buat akun", "errors": errors, "form": form},
    )


def logout_view(request):
    if request.user.is_authenticated:
        logout(request)
        messages.success(request, "Kamu sudah keluar. Sampai jumpa lagi!")
    return redirect("core:landing")


@login_required
def profile_view(request):
    profile, _ = Profile.objects.get_or_create(
        user=request.user,
        defaults={"full_name": request.user.get_full_name() or request.user.username},
    )
    errors = {}

    if request.method == "POST":
        form_type = request.POST.get("form", "profile")

        if form_type == "profile":
            name = (request.POST.get("name") or "").strip()
            username = (request.POST.get("username") or "").strip()
            email = (request.POST.get("email") or "").strip().lower()
            bio = (request.POST.get("bio") or "").strip()
            location = (request.POST.get("location") or "").strip()
            timezone_label = (request.POST.get("timezone") or "").strip()

            if len(name) < 3:
                errors["name"] = "Nama minimal 3 karakter."
            if not USERNAME_RE.match(username):
                errors["username"] = "Gunakan 3–30 huruf, angka, titik, atau garis bawah."
            elif (
                User.objects.filter(username__iexact=username)
                .exclude(pk=request.user.pk)
                .exists()
            ):
                errors["username"] = "Nama pengguna ini sudah dipakai."
            if not EMAIL_RE.match(email):
                errors["email"] = "Masukkan alamat email yang valid."
            elif (
                User.objects.filter(email__iexact=email)
                .exclude(pk=request.user.pk)
                .exists()
            ):
                errors["email"] = "Email ini sudah dipakai akun lain."
            if len(bio) > 400:
                errors["bio"] = "Bio maksimal 400 karakter."

            avatar = request.FILES.get("avatar")
            if avatar:
                if avatar.size > 5 * 1024 * 1024:
                    errors["avatar"] = "Ukuran foto maksimal 5 MB."
                else:
                    try:
                        width, height = get_image_dimensions(avatar)
                        if not width or not height:
                            raise ValueError
                    except Exception:  # noqa: BLE001
                        errors["avatar"] = "File tersebut bukan gambar yang valid."

            if not errors:
                request.user.username = username
                request.user.email = email
                request.user.first_name, request.user.last_name = _split_name(name)
                request.user.save()
                profile.full_name = name
                profile.bio = bio
                profile.location = location or profile.location
                profile.timezone = timezone_label or profile.timezone
                if avatar:
                    profile.avatar = avatar
                profile.save()
                messages.success(request, "Profil berhasil diperbarui.")
                return redirect("profile")

        elif form_type == "password":
            current = request.POST.get("current_password") or ""
            new = request.POST.get("new_password") or ""
            confirm = request.POST.get("confirm_password") or ""

            if not request.user.check_password(current):
                errors["current_password"] = "Kata sandi saat ini tidak cocok."
            if not new:
                errors["new_password"] = "Masukkan kata sandi baru."
            else:
                try:
                    validate_password(new, user=request.user)
                except ValidationError as exc:
                    errors["new_password"] = " ".join(exc.messages)
            if new and new != confirm:
                errors["confirm_password"] = "Konfirmasi kata sandi belum sama."

            if not errors:
                request.user.set_password(new)
                request.user.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, "Kata sandi berhasil diganti.")
                return redirect("profile")

    from apps.chatbot.models import ChatSession
    from apps.tools.models import AIUsage

    usages = AIUsage.objects.filter(user=request.user)
    context = {
        "page_title": "Profil saya",
        "active": "profile",
        "errors": errors,
        "profile": profile,
        "profile_stats": [
            {"label": "Tugas AI", "value": usages.count()},
            {
                "label": "Sesi chat",
                "value": ChatSession.objects.filter(user=request.user).count(),
            },
            {
                "label": "File dibuat",
                "value": usages.exclude(file="").count(),
            },
        ],
    }
    return render(request, "accounts/profile.html", context)


@login_required
def settings_view(request):
    preferences, _ = UserPreference.objects.get_or_create(user=request.user)
    active_tab = request.GET.get("tab", "account")
    errors = {}

    if request.method == "POST":
        form_type = request.POST.get("form")
        active_tab = request.POST.get("tab", active_tab)

        if form_type == "account":
            name = (request.POST.get("name") or "").strip()
            email = (request.POST.get("email") or "").strip().lower()

            if len(name) < 3:
                errors["name"] = "Nama minimal 3 karakter."
            if not EMAIL_RE.match(email):
                errors["email"] = "Masukkan alamat email yang valid."
            elif (
                User.objects.filter(email__iexact=email)
                .exclude(pk=request.user.pk)
                .exists()
            ):
                errors["email"] = "Email ini sudah dipakai akun lain."

            if not errors:
                request.user.email = email
                request.user.first_name, request.user.last_name = _split_name(name)
                request.user.save()
                profile = request.user.profile
                profile.full_name = name
                profile.save()
                messages.success(request, "Detail akun berhasil disimpan.")
                return redirect(f"{reverse('settings')}?tab=account")

        elif form_type == "appearance":
            accent = request.POST.get("accent", "lavender")
            density = request.POST.get("density", "comfortable")
            if accent in dict(UserPreference.ACCENTS):
                preferences.accent = accent
            if density in dict(UserPreference.DENSITIES):
                preferences.density = density
            preferences.save()
            messages.success(request, "Preferensi tampilan disimpan.")
            return redirect(f"{reverse('settings')}?tab=appearance")

        elif form_type == "language":
            interface_language = request.POST.get("interface_language", "id")
            ai_language = request.POST.get("ai_language", "id")
            voice = request.POST.get("default_voice", preferences.default_voice)
            if interface_language in dict(UserPreference.INTERFACE_LANGUAGES):
                preferences.interface_language = interface_language
            if ai_language in dict(UserPreference.AI_LANGUAGES):
                preferences.ai_language = ai_language
            if voice in dict(UserPreference.VOICES):
                preferences.default_voice = voice
            preferences.save()
            messages.success(request, "Preferensi bahasa disimpan.")
            return redirect(f"{reverse('settings')}?tab=language")

        elif form_type == "notifications":
            for key in (
                "notify_tasks",
                "notify_digest",
                "notify_product",
                "notify_security",
                "notify_email",
            ):
                setattr(preferences, key, request.POST.get(key) == "on")
            preferences.save()
            messages.success(request, "Preferensi notifikasi disimpan.")
            return redirect(f"{reverse('settings')}?tab=notifications")

        elif form_type == "security":
            current = request.POST.get("current_password") or ""
            new = request.POST.get("new_password") or ""
            confirm = request.POST.get("confirm_password") or ""
            if not request.user.check_password(current):
                errors["current_password"] = "Kata sandi saat ini tidak cocok."
            if not new:
                errors["new_password"] = "Masukkan kata sandi baru."
            else:
                try:
                    validate_password(new, user=request.user)
                except ValidationError as exc:
                    errors["new_password"] = " ".join(exc.messages)
            if new and new != confirm:
                errors["confirm_password"] = "Konfirmasi kata sandi belum sama."
            if not errors:
                request.user.set_password(new)
                request.user.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, "Kata sandi berhasil diganti.")
                return redirect(f"{reverse('settings')}?tab=security")

    context = {
        "page_title": "Pengaturan",
        "active": "settings",
        "active_tab": active_tab,
        "errors": errors,
        "preferences": preferences,
    }
    return render(request, "accounts/settings.html", context)
