from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.accounts import views as account_views

urlpatterns = [
    path("", include("apps.core.urls")),
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("chatbot/", include("apps.chatbot.urls")),
    path("tools/", include("apps.tools.urls")),
    path("history/", include("apps.tools.history_urls")),
    path("profile/", account_views.profile_view, name="profile"),
    path("settings/", account_views.settings_view, name="settings"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
