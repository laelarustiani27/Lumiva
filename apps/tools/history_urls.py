from django.urls import path

from . import views

app_name = "history"

urlpatterns = [
    path("", views.history, name="index"),
    path("<int:pk>/detail/", views.history_detail, name="detail"),
    path("<int:pk>/delete/", views.history_delete, name="delete"),
]
