import json
import logging

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import UserPreference
from services.ai import llm
from services.ai.exceptions import AIError, AIValidationError
from services.ai.limits import ensure_daily_quota
from services.ai.prompts import LUMIVA_SYSTEM

from .models import ChatMessage, ChatSession

logger = logging.getLogger("lumiva.ai")

SUGGESTIONS = [
    {
        "icon": "calendar-days",
        "title": "Rencanakan minggu ini",
        "prompt": "Bantu saya menyusun rencana belajar yang tenang dan realistis untuk tiga tenggat waktu.",
        "tone": "lavender",
    },
    {
        "icon": "pen-line",
        "title": "Tulis sesuatu",
        "prompt": "Beri saya lima ide caption hangat untuk peluncuran lembut di Instagram.",
        "tone": "sky",
    },
    {
        "icon": "book-open",
        "title": "Jelaskan dengan sederhana",
        "prompt": "Jelaskan cara kerja large language model dengan bahasa sehari-hari.",
        "tone": "mint",
    },
    {
        "icon": "lightbulb",
        "title": "Cari ide",
        "prompt": "Beri sepuluh cara kecil mahasiswa memakai AI tanpa kehilangan suara sendiri.",
        "tone": "peach",
    },
]


def _require_json(request):
    try:
        return json.loads(request.body or "{}")
    except ValueError as exc:
        raise AIValidationError("Format permintaan tidak valid.") from exc


def _get_session(request, session_id):
    return get_object_or_404(
        ChatSession, pk=session_id, user=request.user
    )


@login_required
def index(request):
    sessions = ChatSession.objects.filter(user=request.user).prefetch_related(
        "messages"
    )
    session_id = request.GET.get("session")
    active = None
    if session_id:
        active = sessions.filter(pk=session_id).first()
        if active is None:
            return redirect("chatbot:index")

    if active is None:
        active = sessions.first()
    if active is None:
        active = ChatSession.objects.create(
            user=request.user, title="Percakapan baru"
        )

    preference, _ = UserPreference.objects.get_or_create(user=request.user)
    context = {
        "page_title": "Chatbot AI",
        "active": "chatbot",
        "sessions": sessions,
        "chat_session": active,
        "chat_messages": active.messages.all(),
        "suggestions": SUGGESTIONS,
        "ai_language": preference.ai_language,
    }
    return render(request, "chatbot/index.html", context)


@login_required
@require_POST
def new_session(request):
    latest = ChatSession.objects.filter(user=request.user).first()
    if latest and not latest.messages.exists():
        session = latest
    else:
        session = ChatSession.objects.create(
            user=request.user, title="Percakapan baru"
        )
    return JsonResponse(
        {
            "ok": True,
            "id": session.pk,
            "url": f"/chatbot/?session={session.pk}",
        }
    )


@login_required
@require_POST
def send_message(request, pk):
    session = _get_session(request, pk)
    try:
        payload = _require_json(request)
        message = (payload.get("message") or "").strip()
        if not message:
            raise AIValidationError("Tulis pesan terlebih dahulu.")
        if len(message) > 4000:
            raise AIValidationError("Pesan maksimal 4.000 karakter.")
        ensure_daily_quota(request.user)
    except AIError as exc:
        return JsonResponse({"ok": False, "error": exc.message}, status=400)

    user_message = ChatMessage.objects.create(
        session=session, role=ChatMessage.ROLE_USER, content=message
    )
    if session.title in {"", "Percakapan baru"}:
        session.title = message[:70] + ("…" if len(message) > 70 else "")
        session.save(update_fields=["title", "updated_at"])

    history = list(
        session.messages.order_by("-created_at")[: settings.AI_CHAT_HISTORY_LIMIT]
    )
    history.reverse()
    messages = [
        {"role": item.role, "content": item.content}
        for item in history
        if item.role in {ChatMessage.ROLE_USER, ChatMessage.ROLE_ASSISTANT}
    ]

    preference, _ = UserPreference.objects.get_or_create(user=request.user)
    language = "Bahasa Indonesia" if preference.ai_language == "id" else "English"
    system_prompt = (
        f"{LUMIVA_SYSTEM} Untuk sesi ini, utamakan {language}, "
        "tetapi ikuti bahasa yang dipakai pengguna."
    )

    try:
        answer = llm.chat_completion(
            messages, system_prompt=system_prompt, temperature=0.7, max_tokens=1800
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Chat failed: %s", exc)
        error = (
            exc.message
            if isinstance(exc, AIError)
            else "Lumiva sedang tidak bisa menjawab. Coba lagi sebentar lagi."
        )
        return JsonResponse({"ok": False, "error": error}, status=502)

    assistant_message = ChatMessage.objects.create(
        session=session, role=ChatMessage.ROLE_ASSISTANT, content=answer
    )
    session.save(update_fields=["updated_at"])

    return JsonResponse(
        {
            "ok": True,
            "title": session.title,
            "user_message_id": user_message.pk,
            "message": {
                "id": assistant_message.pk,
                "role": "assistant",
                "content": assistant_message.content,
                "created_at": timezone.localtime(
                    assistant_message.created_at
                ).strftime("%H:%M"),
            },
        }
    )


@login_required
@require_POST
def rename_session(request, pk):
    session = _get_session(request, pk)
    try:
        payload = _require_json(request)
        title = (payload.get("title") or "").strip()
        if not title:
            raise AIValidationError("Judul tidak boleh kosong.")
        if len(title) > 120:
            raise AIValidationError("Judul maksimal 120 karakter.")
    except AIError as exc:
        return JsonResponse({"ok": False, "error": exc.message}, status=400)

    session.title = title
    session.save(update_fields=["title", "updated_at"])
    return JsonResponse({"ok": True, "title": session.title})


@login_required
@require_POST
def delete_session(request, pk):
    session = _get_session(request, pk)
    session.delete()
    return JsonResponse({"ok": True})


@login_required
def legacy_session(request, pk):
    return redirect(f"/chatbot/?session={pk}")
