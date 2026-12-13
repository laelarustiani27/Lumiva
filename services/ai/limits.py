"""Simple per-user daily quota so a public demo cannot burn free tiers."""

from django.conf import settings
from django.utils import timezone

from .exceptions import AIError


def usage_count_today(user):
    from apps.chatbot.models import ChatMessage
    from apps.tools.models import AIUsage

    today = timezone.localdate()
    tool_runs = AIUsage.objects.filter(user=user, created_at__date=today).count()
    chats = ChatMessage.objects.filter(
        session__user=user,
        role=ChatMessage.ROLE_USER,
        created_at__date=today,
    ).count()
    return tool_runs + chats


def ensure_daily_quota(user):
    limit = settings.AI_USER_DAILY_LIMIT
    if usage_count_today(user) >= limit:
        raise AIError(
            f"Batas harian {limit} permintaan sudah tercapai. "
            "Coba lagi besok atau hubungi admin."
        )
