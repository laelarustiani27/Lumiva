from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile, UserPreference


@receiver(post_save, sender=User)
def ensure_user_profile(sender, instance, created, **kwargs):
    """Every account gets a profile and preferences row exactly once."""
    defaults = {
        "full_name": instance.get_full_name() or instance.username,
    }
    Profile.objects.get_or_create(user=instance, defaults=defaults)
    UserPreference.objects.get_or_create(user=instance)
