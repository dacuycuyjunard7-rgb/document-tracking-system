from django.conf import settings
from django.db import models


class TrackingHistory(models.Model):
    """Lab 32 / Rule 6: every status change. Append-only. Written ONLY by services.change_status()."""
    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE,
                                 related_name="tracking_history")
    occurred_at = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    department = models.ForeignKey("organization.Department", on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=100)
    previous_status = models.ForeignKey("documents.DocumentStatus", on_delete=models.PROTECT,
                                        null=True, blank=True, related_name="+")
    new_status = models.ForeignKey("documents.DocumentStatus", on_delete=models.PROTECT, related_name="+")
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ["occurred_at"]


class Notification(models.Model):
    """Lab 34."""
    TYPES = [("RECEIVED", "New document received"), ("ROUTED", "Document routed"),
             ("APPROVAL_REQUIRED", "Approval required"), ("RETURNED", "Document returned"),
             ("APPROVED", "Document approved"), ("RELEASED", "Document released"),
             ("OVERDUE", "Document overdue")]

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                  related_name="notifications")
    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE, related_name="notifications")
    type = models.CharField(max_length=20, choices=TYPES)
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "is_read"])]
