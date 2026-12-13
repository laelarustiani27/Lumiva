"""Backwards-compatible guard.

The project now uses Django's authentication system. Existing imports of
``demo_login_required`` keep working, but the decorator is simply
``django.contrib.auth.decorators.login_required``.
"""

from django.contrib.auth.decorators import login_required

demo_login_required = login_required
