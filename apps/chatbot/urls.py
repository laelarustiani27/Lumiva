from django.urls import path

from . import views

app_name = "chatbot"

urlpatterns = [
    path("", views.index, name="index"),
    path("new/", views.new_session, name="new"),
    path("<int:pk>/", views.legacy_session, name="session"),
    path("<int:pk>/send/", views.send_message, name="send"),
    path("<int:pk>/rename/", views.rename_session, name="rename"),
    path("<int:pk>/delete/", views.delete_session, name="delete"),
]
