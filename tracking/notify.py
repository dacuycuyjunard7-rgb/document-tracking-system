"""Lab 34 notifications."""
from django.contrib.auth import get_user_model

from .models import Notification


def notify(users, document, type_, message):
    seen, objs = set(), []
    for u in users:
        if u is not None and u.pk not in seen and u.is_active:
            seen.add(u.pk)
            objs.append(Notification(recipient=u, document=document, type=type_, message=message[:255]))
    if objs:
        Notification.objects.bulk_create(objs)


def users_in_department(department):
    return get_user_model().objects.filter(department=department, is_active=True)


def users_with_role(role, department=None):
    qs = get_user_model().objects.filter(role=role, is_active=True)
    return qs.filter(department=department) if department else qs
