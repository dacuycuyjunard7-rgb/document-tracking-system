from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Routing(models.Model):
    """Labs 15, 18, 20. One row per hop; receiving/acknowledgment fields live on the same row."""
    STATE = [("ROUTED", "Routed"), ("RECEIVED", "Received"),
             ("REJECTED", "Rejected"), ("RETURNED", "Returned")]

    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE, related_name="routings")
    from_department = models.ForeignKey("organization.Department", on_delete=models.PROTECT,
                                        related_name="routings_out")
    to_department = models.ForeignKey("organization.Department", on_delete=models.PROTECT,
                                      related_name="routings_in")
    assigned_person = models.ForeignKey("organization.Receiver", on_delete=models.PROTECT,
                                        null=True, blank=True, related_name="assigned_routings")
    routing_date = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField()
    purpose = models.CharField(max_length=150)
    instructions = models.TextField(blank=True)
    remarks = models.TextField(blank=True)
    state = models.CharField(max_length=10, choices=STATE, default="ROUTED")
    routed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                  related_name="routings_made")
    # Lab 20 acknowledgment
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True,
                                    blank=True, related_name="routings_received")
    received_at = models.DateTimeField(null=True, blank=True)
    receipt_remarks = models.TextField(blank=True)
    is_overdue = models.BooleanField(default=False)   # set by daily job (Lab 33)

    class Meta:
        ordering = ["-routing_date"]
        constraints = [models.CheckConstraint(condition=~Q(from_department=F("to_department")),
                                              name="routing_from_ne_to")]
        indexes = [models.Index(fields=["state", "due_date"])]


class RoutingHistory(models.Model):
    """Lab 17 / Rule 5: every routing action writes a row. Append-only."""
    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE,
                                 related_name="routing_history")
    routing = models.ForeignKey(Routing, on_delete=models.SET_NULL, null=True, related_name="history")
    action_date = models.DateTimeField(auto_now_add=True)
    from_department = models.ForeignKey("organization.Department", on_delete=models.PROTECT, related_name="+")
    to_department = models.ForeignKey("organization.Department", on_delete=models.PROTECT, related_name="+")
    action = models.CharField(max_length=30)   # Routed / Received / Returned / Rejected
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ["action_date"]
