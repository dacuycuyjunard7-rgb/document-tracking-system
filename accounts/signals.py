from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver
from django.utils import timezone


def _audit(user, action, request=None, **details):
    from audit.models import AuditLog
    ip = request.META.get("REMOTE_ADDR") if request is not None else None
    AuditLog.objects.create(user=user, action=action, ip_address=ip, details=details)


@receiver(user_login_failed)
def on_login_failed(sender, credentials, request=None, **kwargs):
    User = get_user_model()
    username = credentials.get(User.USERNAME_FIELD) or credentials.get("username")
    user = User.objects.filter(**{User.USERNAME_FIELD: username}).first() if username else None
    if user is None or user.is_locked():
        return
    user.failed_attempts += 1
    if user.failed_attempts >= settings.MAX_FAILED_LOGINS:
        user.locked_until = timezone.now() + timedelta(minutes=settings.LOCKOUT_MINUTES)
        user.failed_attempts = 0
        _audit(user, "Account locked after repeated failed logins", request)
    user.save(update_fields=["failed_attempts", "locked_until"])


@receiver(user_logged_in)
def on_login(sender, request, user, **kwargs):
    if user.failed_attempts or user.locked_until:
        user.failed_attempts = 0
        user.locked_until = None
        user.save(update_fields=["failed_attempts", "locked_until"])
    _audit(user, "Logged in", request)


@receiver(user_logged_out)
def on_logout(sender, request, user, **kwargs):
    if user:
        _audit(user, "Logged out", request)
