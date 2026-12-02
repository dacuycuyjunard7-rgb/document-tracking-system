from django.contrib import admin
from .models import Document, DocumentCounter, DocumentFile, DocumentStatus, DocumentType


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("document_number", "subject", "status", "priority", "date_received")
    search_fields = ("document_number", "subject")
    list_filter = ("status", "priority", "confidentiality")
    readonly_fields = ("document_number", "created_by")

    def save_model(self, request, obj, form, change):
        if not change:   # numbering must be atomic; use the model helper's counter
            from .models import DocumentCounter
            obj.document_number = DocumentCounter.next_number()
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


for m in (DocumentType, DocumentStatus, DocumentFile, DocumentCounter):
    admin.site.register(m)
