from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.shortcuts import render
from django.utils import timezone
from django.utils.formats import date_format

from apps.chatbot.models import ChatMessage, ChatSession
from apps.tools.catalog import TOOLS_BY_SLUG
from apps.tools.models import AIUsage


def _daily_counts(user, days=14):
    start = timezone.localdate() - timedelta(days=days - 1)
    counts = {}
    for usage in (
        AIUsage.objects.filter(user=user, created_at__date__gte=start)
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(total=Count("id"))
    ):
        counts[usage["day"]] = counts.get(usage["day"], 0) + usage["total"]
    for chat in (
        ChatMessage.objects.filter(
            session__user=user,
            role=ChatMessage.ROLE_USER,
            created_at__date__gte=start,
        )
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(total=Count("id"))
    ):
        counts[chat["day"]] = counts.get(chat["day"], 0) + chat["total"]
    return counts


def _spark_points(values, width=88, height=32):
    if not values:
        return ""
    low, high = min(values), max(values)
    span = high - low or 1
    step = width / max(len(values) - 1, 1)
    points = []
    for index, value in enumerate(values):
        x = round(index * step, 1)
        y = round(height - 4 - ((value - low) / span) * (height - 8), 1)
        points.append(f"{x},{y}")
    return " ".join(points)


def _delta(current, previous):
    diff = current - previous
    return {"value": f"{diff:+d}", "positive": diff >= 0}


def _streak(counts):
    day = timezone.localdate()
    if not counts.get(day):
        day -= timedelta(days=1)
    streak = 0
    while counts.get(day):
        streak += 1
        day -= timedelta(days=1)
    return streak


@login_required
def overview(request):
    now = timezone.localtime()
    hour = now.hour
    if hour < 11:
        greeting = "Selamat pagi"
    elif hour < 15:
        greeting = "Selamat siang"
    elif hour < 19:
        greeting = "Selamat sore"
    else:
        greeting = "Selamat malam"

    counts = _daily_counts(request.user, days=14)
    today = timezone.localdate()
    last_seven = [counts.get(today - timedelta(days=offset), 0) for offset in range(6, -1, -1)]
    prev_seven = [
        counts.get(today - timedelta(days=offset), 0) for offset in range(13, 6, -1)
    ]

    total_tasks = AIUsage.objects.filter(user=request.user).count()
    sessions = ChatSession.objects.filter(user=request.user).count()
    files = AIUsage.objects.filter(user=request.user).exclude(file="").count()
    today_total = (
        AIUsage.objects.filter(user=request.user, created_at__date=today).count()
        + ChatMessage.objects.filter(
            session__user=request.user,
            role=ChatMessage.ROLE_USER,
            created_at__date=today,
        ).count()
    )

    stats = [
        {
            "label": "Total tugas AI",
            "value": total_tasks,
            "delta": _delta(sum(last_seven), sum(prev_seven)),
            "note": "7 hari terakhir",
            "icon": "sparkles",
            "tone": "lavender",
            "points": _spark_points(last_seven),
        },
        {
            "label": "Sesi chat",
            "value": sessions,
            "delta": {"value": f"{sessions}", "positive": True},
            "note": "tersimpan",
            "icon": "message-square-text",
            "tone": "sky",
            "points": _spark_points(last_seven),
        },
        {
            "label": "Konten dibuat",
            "value": files,
            "delta": {"value": f"{files}", "positive": True},
            "note": "gambar & audio",
            "icon": "folder-open",
            "tone": "mint",
            "points": _spark_points(last_seven),
        },
        {
            "label": "Aktivitas hari ini",
            "value": today_total,
            "delta": {"value": f"{today_total}", "positive": True},
            "note": "sejak tengah malam",
            "icon": "trending-up",
            "tone": "peach",
            "points": _spark_points(last_seven),
        },
    ]

    quick_actions = [
        TOOLS_BY_SLUG["ai-chatbot"],
        TOOLS_BY_SLUG["translator"],
        TOOLS_BY_SLUG["ai-summarizer"],
        TOOLS_BY_SLUG["text-to-image"],
    ]
    featured = [
        TOOLS_BY_SLUG["text-to-image"],
        TOOLS_BY_SLUG["translator"],
        TOOLS_BY_SLUG["auto-caption"],
        TOOLS_BY_SLUG["audio-to-text"],
    ]
    recommended = [
        TOOLS_BY_SLUG["image-to-text"],
        TOOLS_BY_SLUG["ai-paraphraser"],
        TOOLS_BY_SLUG["text-to-audio"],
    ]
    activities = AIUsage.objects.filter(user=request.user)[:5]

    labels = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
    max_value = max(last_seven) or 1
    week = []
    for offset, value in zip(range(6, -1, -1), last_seven):
        day = today - timedelta(days=offset)
        week.append(
            {
                "day": labels[day.weekday()],
                "value": value,
                "height": 18 + round((value / max_value) * 64),
                "today": offset == 0,
            }
        )

    context = {
        "page_title": "Ringkasan",
        "active": "overview",
        "greeting": greeting,
        "today_label": date_format(now, "l, j F"),
        "stats": stats,
        "quick_actions": quick_actions,
        "featured": featured,
        "recommended": recommended,
        "activities": activities,
        "week": week,
        "streak": _streak(counts),
    }
    return render(request, "dashboard/overview.html", context)
