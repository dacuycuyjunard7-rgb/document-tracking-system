from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """Lab 43: USER / ACTION / DOCUMENT / DATE / TIME. Append-only; never edit or delete."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=150)
    document = models.ForeignKey("documents.Document", on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)   # date + time

    class Meta:
        ordering = ["-created_at"]
