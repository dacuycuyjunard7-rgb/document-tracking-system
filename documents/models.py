import uuid
from django.conf import settings
from django.db import models, transaction
from django.utils import timezone


class DocumentType(models.Model):
    """Lab 8."""
    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class DocumentStatus(models.Model):
    """Lab 30 lookup. `code` is used by tracking/services.py; `sort_order` drives the timeline."""
    code = models.CharField(max_length=30, unique=True)
    label = models.CharField(max_length=50)
    sort_order = models.PositiveSmallIntegerField(default=0)
    color = models.CharField(max_length=20, default="#6c757d")

    class Meta:
        ordering = ["sort_order"]

    def __str__(self):
        return self.label


class DocumentCounter(models.Model):
    """Lab 10: one row per year, row-locked so concurrent users never get the same number."""
    year = models.PositiveSmallIntegerField(unique=True)
    last_number = models.PositiveIntegerField(default=0)

    @classmethod
    def next_number(cls):
        year = timezone.now().year
        with transaction.atomic():
            counter, _ = cls.objects.select_for_update().get_or_create(year=year)
            counter.last_number += 1
            counter.save(update_fields=["last_number"])
            return f"DOC-{year}-{counter.last_number:05d}"


class Document(models.Model):
    """Lab 9. Always create via Document.create_new(...) so numbering is atomic."""
    PRIORITY = [("LOW", "Low"), ("NORMAL", "Normal"), ("HIGH", "High"), ("URGENT", "Urgent")]
    CONFIDENTIALITY = [("PUBLIC", "Public"), ("INTERNAL", "Internal"), ("CONFIDENTIAL", "Confidential")]

    document_number = models.CharField(max_length=20, unique=True, editable=False)
    document_type = models.ForeignKey(DocumentType, on_delete=models.PROTECT, related_name="documents")
    subject = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    sender = models.ForeignKey("organization.Sender", on_delete=models.PROTECT, related_name="documents")
    sender_department = models.ForeignKey("organization.Department", on_delete=models.PROTECT,
                                          related_name="documents_sent")
    date_received = models.DateField(default=timezone.localdate)
    priority = models.CharField(max_length=10, choices=PRIORITY, default="NORMAL")
    confidentiality = models.CharField(max_length=15, choices=CONFIDENTIALITY, default="INTERNAL")
    status = models.ForeignKey(DocumentStatus, on_delete=models.PROTECT, related_name="documents")
    current_department = models.ForeignKey("organization.Department", on_delete=models.SET_NULL,
                                           null=True, blank=True, related_name="documents_held")
    current_receiver = models.ForeignKey("organization.Receiver", on_delete=models.SET_NULL,
                                         null=True, blank=True, related_name="documents_held")
    is_locked = models.BooleanField(default=False)   # Lab 24: approved docs cannot be edited
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   related_name="documents_created")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status"]), models.Index(fields=["priority"]),
                   models.Index(fields=["date_received"])]

    def __str__(self):
        return f"{self.document_number}: {self.subject}"

    @classmethod
    @transaction.atomic
    def create_new(cls, **fields):
        fields.setdefault("status", DocumentStatus.objects.get(code="REGISTERED"))
        return cls.objects.create(document_number=DocumentCounter.next_number(), **fields)


ALLOWED_EXT = {"pdf", "docx", "xlsx", "jpg", "jpeg", "png"}
MAX_FILE_BYTES = 10 * 1024 * 1024   # 10 MB


class DocumentFile(models.Model):
    """Lab 11. Files live in Supabase Storage (Render's disk is ephemeral)."""
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="files")
    original_name = models.CharField(max_length=255)
    storage_path = models.CharField(max_length=500, unique=True)
    mime_type = models.CharField(max_length=100)
    size_bytes = models.PositiveIntegerField()
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)   # soft delete keeps the audit trail

    @staticmethod
    def new_storage_path(original_name):
        ext = original_name.rsplit(".", 1)[-1].lower()
        return f"docs/{uuid.uuid4().hex}.{ext}"
