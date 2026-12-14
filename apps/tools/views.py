import logging
import tempfile
import uuid
from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from services.ai import image_generation, llm, speech, translation, vision, youtube
from services.ai.exceptions import AIError, AIValidationError
from services.ai.files import audio_mime_for, image_mime_for
from services.ai.languages import LANGUAGES, TTS_VOICES, language_name
from services.ai.limits import ensure_daily_quota
from services.ai.prompts import CAPTION_STYLES, TOOL_PROMPTS, caption_prompt
from services.ai.validation import validate_audio, validate_image, validate_text

from .catalog import CATEGORIES, TOOLS, TOOLS_BY_SLUG, tool_count_by_category
from .models import AIUsage

logger = logging.getLogger("lumiva.ai")

TEXT_TOOLS = {
    "ai-summarizer",
    "ai-paraphraser",
    "grammar-checker",
    "ai-content-writer",
    "hashtag-generator",
    "code-assistant",
}


@login_required
def index(request):
    query = (request.GET.get("q") or "").strip()
    active_category = request.GET.get("category", "all")
    if active_category not in {category["slug"] for category in CATEGORIES}:
        active_category = "all"

    counts = tool_count_by_category()
    categories = [{**category, "count": counts[category["slug"]]} for category in CATEGORIES]

    tools = TOOLS
    if query:
        lowered = query.lower()
        tools = [
            tool
            for tool in tools
            if lowered in tool["name"].lower()
            or lowered in tool["description"].lower()
            or lowered in tool["category_label"].lower()
        ]

    context = {
        "page_title": "Alat AI",
        "active": "tools",
        "tools": tools,
        "categories": categories,
        "active_category": active_category,
        "query": query,
        "total_tools": len(TOOLS),
        "recent_usages": AIUsage.objects.filter(user=request.user)
        .exclude(status=AIUsage.STATUS_FAILED)
        .order_by("-created_at")[:4],
    }
    return render(request, "tools/index.html", context)


def _temp_upload(upload):
    suffix = Path(upload.name).suffix.lower()
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    for chunk in upload.chunks():
        handle.write(chunk)
    handle.close()
    return handle.name


def _store_generated_file(usage, filename, data, file_type):
    usage.file.save(filename, ContentFile(data), save=False)
    usage.file_type = file_type
    usage.save(update_fields=["file", "file_type"])


def _metadata_from_request(request, keys):
    metadata = {}
    for key in keys:
        value = request.POST.get(key)
        if value:
            metadata[key] = value
    return metadata


def _run_text_tool(tool, request):
    slug = tool["slug"]
    text = validate_text(
        request.POST.get("text"),
        label=tool.get("input_label", "Teks"),
        min_length=3,
    )
    options = []
    if slug == "ai-summarizer":
        length = request.POST.get("length", "seimbang")
        options.append(f"Panjang ringkasan: {length}.")
    if slug == "ai-paraphraser":
        style = request.POST.get("style", "natural")
        options.append(f"Gaya penulisan: {style}.")
    if slug == "ai-content-writer":
        content_type = request.POST.get("content_type", "artikel")
        options.append(f"Jenis konten: {content_type}.")

    prompt = TOOL_PROMPTS[slug]
    if options:
        prompt += " " + " ".join(options)
    prompt += f"\n\n--- INPUT ---\n{text}"

    temperature = 0.4 if slug in {"grammar-checker", "code-assistant"} else 0.7
    result = llm.complete_text(
        prompt, temperature=temperature, max_tokens=2400 if slug == "ai-content-writer" else 1800
    )
    return {
        "input_text": text,
        "output_text": result,
        "metadata": _metadata_from_request(
            request, ["length", "style", "content_type"]
        ),
    }


def _run_translate_tool(tool, request):
    text = validate_text(request.POST.get("text"), label="Teks", min_length=2)
    source = request.POST.get("source", "auto")
    target = request.POST.get("target", "en")
    tone = request.POST.get("tone", "")
    valid_codes = {code for code, _name in LANGUAGES}
    if source != "auto" and source not in valid_codes:
        raise AIValidationError("Bahasa sumber tidak dikenali.")
    if target not in valid_codes:
        raise AIValidationError("Bahasa tujuan tidak dikenali.")
    if source != "auto" and source == target:
        raise AIValidationError("Bahasa sumber dan tujuan tidak boleh sama.")
    result = translation.translate_text(text, source, target, tone=tone)
    return {
        "input_text": text,
        "output_text": result,
        "metadata": {"source": source, "target": target, "tone": tone},
    }


def _run_tts_tool(tool, request):
    text = validate_text(
        request.POST.get("text"), label="Teks", min_length=2
    )
    voice = request.POST.get("voice", "id-ID-GadisNeural")
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    handle.close()
    try:
        speech.synthesize_speech(text, voice, handle.name)
        data = Path(handle.name).read_bytes()
    finally:
        Path(handle.name).unlink(missing_ok=True)

    usage = AIUsage(
        user=request.user,
        tool_slug=tool["slug"],
        tool_name=tool["name"],
        status=AIUsage.STATUS_PROCESSING,
    )
    usage.save()
    _store_generated_file(
        usage, f"lumiva-{uuid.uuid4().hex[:10]}.mp3", data, "audio"
    )
    return {
        "input_text": text,
        "output_text": "",
        "metadata": {"voice": voice},
        "usage": usage,
    }


def _run_stt_tool(tool, request):
    upload = request.FILES.get("audio")
    extension = validate_audio(upload)
    source_language = request.POST.get("language") or "auto"
    target_language = request.POST.get("target_language") or "id"
    valid_codes = {code for code, _name in LANGUAGES}
    if source_language != "auto" and source_language not in valid_codes:
        raise AIValidationError("Bahasa audio tidak dikenali.")
    if target_language not in valid_codes:
        raise AIValidationError("Bahasa hasil tidak dikenali.")

    path = _temp_upload(upload)
    try:
        transcript = speech.transcribe_audio(
            path,
            mime_type=audio_mime_for(path),
            language_hint=source_language,
        )
        translation_source = (
            "auto" if source_language == target_language else source_language
        )
        text = translation.translate_text(
            transcript,
            source=translation_source,
            target=target_language,
        )
    finally:
        Path(path).unlink(missing_ok=True)
    return {
        "input_text": f"Audio: {upload.name}",
        "output_text": text,
        "metadata": {
            "filename": upload.name,
            "extension": extension,
            "source_language": source_language,
            "target_language": target_language,
            "target_language_name": language_name(target_language),
        },
    }


def _run_image_generation(tool, request):
    prompt = validate_text(
        request.POST.get("text"), label="Deskripsi gambar", min_length=5
    )
    style = request.POST.get("style", "realistis")
    data, extension, mime_type = image_generation.generate_image(prompt, style=style)
    usage = AIUsage(
        user=request.user,
        tool_slug=tool["slug"],
        tool_name=tool["name"],
        status=AIUsage.STATUS_PROCESSING,
    )
    usage.save()
    _store_generated_file(
        usage,
        f"lumiva-{uuid.uuid4().hex[:10]}.{extension}",
        data,
        "image",
    )
    return {
        "input_text": prompt,
        "output_text": "",
        "metadata": {"style": style, "mime": mime_type},
        "usage": usage,
    }


def _run_image_analysis(tool, request):
    upload = request.FILES.get("image")
    extension = validate_image(upload)
    path = _temp_upload(upload)
    mime_type = image_mime_for(path)
    sections = []
    description_error = ""
    try:
        try:
            text = vision.extract_text(path, mime_type=mime_type)
            sections.append("### Teks terdeteksi\n\n" + text)
        except Exception as exc:  # noqa: BLE001
            logger.warning("OCR failed: %s", exc)
            sections.append("### Teks terdeteksi\n\nTeks belum berhasil dibaca.")
            description_error = str(exc)

        if vision.can_describe():
            try:
                description = vision.describe_image(path, mime_type=mime_type)
                sections.append("### Deskripsi gambar\n\n" + description)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Image description failed: %s", exc)
        else:
            sections.append(
                "### Deskripsi gambar\n\nTambahkan `GEMINI_API_KEY` di `.env` "
                "untuk mengaktifkan deskripsi objek dan suasana gambar."
            )
    finally:
        Path(path).unlink(missing_ok=True)

    return {
        "input_text": f"Gambar: {upload.name}",
        "output_text": "\n\n".join(sections),
        "metadata": {
            "filename": upload.name,
            "extension": extension,
            "description": vision.can_describe(),
        },
    }


def _run_caption_tool(tool, request):
    text = (request.POST.get("text") or "").strip()
    style = request.POST.get("style", "santai")
    language = request.POST.get("language", "id")
    upload = request.FILES.get("image")

    if not text and not upload:
        raise AIValidationError("Tulis konteks foto atau unggah gambar terlebih dahulu.")

    image_context = ""
    if upload:
        validate_image(upload)
        path = _temp_upload(upload)
        try:
            if not vision.can_describe():
                raise AIValidationError(
                    "Caption dari gambar membutuhkan GEMINI_API_KEY. "
                    "Tulis deskripsi teks sebagai gantinya."
                )
            image_context = vision.describe_image(
                path, mime_type=image_mime_for(path)
            )
        finally:
            Path(path).unlink(missing_ok=True)

    if text and len(text) > 2000:
        raise AIValidationError("Konteks caption maksimal 2.000 karakter.")

    combined_context = text or image_context
    if image_context and text:
        combined_context = f"{text}\n\nDeskripsi gambar: {image_context}"
    elif image_context:
        combined_context = f"Deskripsi gambar: {image_context}"

    prompt = caption_prompt(style, language, combined_context)
    result = llm.complete_text(prompt, temperature=0.8, max_tokens=1200)
    return {
        "input_text": combined_context,
        "output_text": result,
        "metadata": {"style": style, "language": language},
    }


def _run_youtube_tool(tool, request):
    url = (request.POST.get("url") or "").strip()
    language = request.POST.get("language", "auto")
    mode = request.POST.get("mode", "transcript")
    data = youtube.transcribe_youtube(url, language=language, mode=mode)
    return {
        "input_text": data["url"],
        "output_text": data["output_text"],
        "metadata": {
            "video_id": data["video_id"],
            "source": data["source"],
            "language": data["language"],
            "mode": mode,
        },
    }


def _process_tool(tool, request):
    kind = tool["kind"]
    if kind == "upload_audio":
        return _run_stt_tool(tool, request)
    if kind == "youtube":
        return _run_youtube_tool(tool, request)
    if kind == "tts":
        return _run_tts_tool(tool, request)
    if kind == "translate":
        return _run_translate_tool(tool, request)
    if kind == "image":
        return _run_image_generation(tool, request)
    if kind == "image_analysis":
        return _run_image_analysis(tool, request)
    if kind == "caption":
        return _run_caption_tool(tool, request)
    if tool["slug"] in TEXT_TOOLS:
        return _run_text_tool(tool, request)
    raise AIError("Tool ini belum memiliki pemroses.")


@login_required
def workspace(request, slug):
    tool = TOOLS_BY_SLUG.get(slug)
    if not tool:
        raise Http404("Tool tidak ditemukan")

    if tool["kind"] == "chat":
        return redirect("chatbot:index")

    result = None
    errors = {}
    if request.method == "POST":
        try:
            ensure_daily_quota(request.user)
        except AIError as exc:
            errors["form"] = exc.message

        if not errors:
            try:
                payload = _process_tool(tool, request)
                usage = payload.pop("usage", None)
                if usage is None:
                    usage = AIUsage.objects.create(
                        user=request.user,
                        tool_slug=tool["slug"],
                        tool_name=tool["name"],
                        status=AIUsage.STATUS_PROCESSING,
                    )
                for field in ("input_text", "output_text"):
                    setattr(usage, field, payload.get(field, ""))
                usage.metadata = payload.get("metadata", {})
                usage.status = AIUsage.STATUS_COMPLETED
                usage.completed_at = timezone.now()
                usage.save()
                result = {"usage": usage, **payload}
            except AIError as exc:
                errors["form"] = exc.message
                AIUsage.objects.create(
                    user=request.user,
                    tool_slug=tool["slug"],
                    tool_name=tool["name"],
                    status=AIUsage.STATUS_FAILED,
                    input_text=(request.POST.get("text") or "")[:4000],
                    error_message=exc.message,
                )
            except Exception as exc:  # noqa: BLE001
                logger.exception("Unexpected tool failure: %s", exc)
                errors["form"] = "Terjadi kesalahan tak terduga. Coba lagi."
                AIUsage.objects.create(
                    user=request.user,
                    tool_slug=tool["slug"],
                    tool_name=tool["name"],
                    status=AIUsage.STATUS_FAILED,
                    error_message="internal error",
                )

    related = [
        item
        for item in TOOLS
        if item["category"] == tool["category"] and item["slug"] != tool["slug"]
    ]
    if len(related) < 3:
        chosen = {item["slug"] for item in related}
        related += [
            item
            for item in TOOLS
            if item["slug"] != tool["slug"] and item["slug"] not in chosen
        ]
    related = related[:3]

    context = {
        "page_title": tool["name"],
        "active": "tools",
        "tool": tool,
        "related": related,
        "result": result,
        "errors": errors,
        "languages": LANGUAGES,
        "voices": TTS_VOICES,
        "caption_styles": CAPTION_STYLES,
        "can_describe": vision.can_describe(),
        "can_ocr_fallback": True,
    }
    return render(request, "tools/workspace.html", context)


@login_required
def history(request):
    query = (request.GET.get("q") or "").strip()
    status = request.GET.get("status", "all")
    tool_slug = request.GET.get("tool", "all")

    usages = AIUsage.objects.filter(user=request.user)
    if query:
        usages = usages.filter(
            Q(input_text__icontains=query)
            | Q(output_text__icontains=query)
            | Q(tool_name__icontains=query)
        )
    if status in {AIUsage.STATUS_COMPLETED, AIUsage.STATUS_PROCESSING, AIUsage.STATUS_FAILED}:
        usages = usages.filter(status=status)
    if tool_slug != "all" and tool_slug in TOOLS_BY_SLUG:
        usages = usages.filter(tool_slug=tool_slug)

    all_usages = AIUsage.objects.filter(user=request.user)
    stats = {
        "total": all_usages.count(),
        "completed": all_usages.filter(status=AIUsage.STATUS_COMPLETED).count(),
        "processing": all_usages.filter(status=AIUsage.STATUS_PROCESSING).count(),
        "failed": all_usages.filter(status=AIUsage.STATUS_FAILED).count(),
    }

    paginator = Paginator(usages, 12)
    page = paginator.get_page(request.GET.get("page"))

    context = {
        "page_title": "Riwayat",
        "active": "history",
        "page_obj": page,
        "activities": page.object_list,
        "stats": stats,
        "query": query,
        "status": status,
        "tool_slug": tool_slug,
        "tools": TOOLS,
        "statuses": [
            ("all", "Semua status"),
            (AIUsage.STATUS_COMPLETED, "Selesai"),
            (AIUsage.STATUS_PROCESSING, "Diproses"),
            (AIUsage.STATUS_FAILED, "Gagal"),
        ],
        "has_filters": bool(query or status != "all" or tool_slug != "all"),
    }
    return render(request, "tools/history.html", context)


@login_required
@require_POST
def history_delete(request, pk):
    usage = get_object_or_404(AIUsage, pk=pk, user=request.user)
    usage.delete()
    messages.success(request, "Riwayat berhasil dihapus.")
    return redirect("history:index")


@login_required
def history_detail(request, pk):
    usage = get_object_or_404(AIUsage, pk=pk, user=request.user)
    return JsonResponse(
        {
            "id": usage.pk,
            "tool": usage.tool_name,
            "status": usage.get_status_display(),
            "status_code": usage.status,
            "created_at": timezone.localtime(usage.created_at).strftime(
                "%d %b %Y · %H:%M"
            ),
            "input": usage.input_text,
            "output": usage.output_text,
            "file_url": usage.file_url,
            "file_type": usage.file_type,
            "error": usage.error_message,
            "metadata": usage.metadata,
        }
    )
