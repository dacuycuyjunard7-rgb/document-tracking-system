from django.conf import settings
from django.db import models


class ApprovalLevel(models.Model):
    """Lab 21: fully configurable. Seed: 1 Dept Head, 2 Dean/Director, 3 VP, 4 President."""
    level_number = models.PositiveSmallIntegerField(unique=True)
    title = models.CharField(max_length=100)
    approver_role = models.ForeignKey("accounts.Role", on_delete=models.PROTECT, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["level_number"]

    def __str__(self):
        return f"Level {self.level_number} - {self.title}"


class Approval(models.Model):
    """One row per (document, level) that must be completed (Labs 22-25)."""
    STATUS = [("PENDING", "Pending"), ("APPROVED", "Approved"), ("REJECTED", "Rejected"),
              ("RETURNED", "Returned for revision"), ("INFO_REQUESTED", "Additional info requested")]

    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE, related_name="approvals")
    level = models.ForeignKey(ApprovalLevel, on_delete=models.PROTECT)
    approver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                 null=True, blank=True, related_name="approvals")
    status = models.CharField(max_length=20, choices=STATUS, default="PENDING")
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["document", "level"], name="one_approval_per_level")]
        ordering = ["level__level_number"]


class ApprovalAction(models.Model):
    """Lab 25: immutable log of every decision/comment."""
    ACTIONS = [("APPROVE", "Approve"), ("REJECT", "Reject"), ("RETURN", "Return for revision"),
               ("REQUEST_INFO", "Request additional information"), ("REVIEW", "Reviewed")]

    approval = models.ForeignKey(Approval, on_delete=models.CASCADE, related_name="actions")
    action = models.CharField(max_length=15, choices=ACTIONS)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    comments = models.TextField(blank=True)
    acted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["acted_at"]
