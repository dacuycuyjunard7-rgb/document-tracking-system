from django.conf import settings
from django.db import models, transaction
from django.utils import timezone


class ReleaseCounter(models.Model):
    """Row-locked yearly counter for REL-YYYY-00001 (same approach as document numbers)."""
    year = models.PositiveSmallIntegerField(unique=True)
    last_number = models.PositiveIntegerField(default=0)

    @classmethod
    def next_number(cls):
        year = timezone.now().year
        with transaction.atomic():
            counter, _ = cls.objects.select_for_update().get_or_create(year=year)
            counter.last_number += 1
            counter.save(update_fields=["last_number"])
            return f"REL-{year}-{counter.last_number:05d}"


class Release(models.Model):
    """Labs 26-29. Several rows per document are allowed, giving a full release history."""
    release_number = models.CharField(max_length=25, unique=True)
    document = models.ForeignKey("documents.Document", on_delete=models.PROTECT, related_name="releases")
    released_to_department = models.ForeignKey("organization.Department", on_delete=models.PROTECT)
    released_to_receiver = models.ForeignKey("organization.Receiver", on_delete=models.PROTECT,
                                             null=True, blank=True)
    released_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    release_date = models.DateTimeField(auto_now_add=True)
    purpose = models.CharField(max_length=150, blank=True)
    remarks = models.TextField(blank=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-release_date"]
