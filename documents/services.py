from django.db import transaction

from audit.models import AuditLog
from tracking.models import TrackingHistory
from tracking.services import WorkflowError
from . import storage
from .models import Document, DocumentFile


@transaction.atomic
def attach_file(doc, user, upload):
    path = DocumentFile.new_storage_path(upload.name)
    mime = upload.content_type or "application/octet-stream"
    try:
        storage.save(path, upload.read(), mime)
    except storage.StorageError as exc:
        raise WorkflowError(str(exc)) from exc
    f = DocumentFile.objects.create(document=doc, original_name=upload.name[:255], storage_path=path,
                                    mime_type=mime[:100], size_bytes=upload.size, uploaded_by=user)
    AuditLog.objects.create(user=user, document=doc, action="Uploaded file", details={"file": upload.name})
    return f


@transaction.atomic
def register_document(user, data, upload=None):
    """Lab 9/10/44: numbering is atomic; the sender's department is taken from the sender automatically."""
    sender = data["sender"]
    dept = sender.employee.department
    doc = Document.create_new(
        document_type=data["document_type"], subject=data["subject"], description=data.get("description", ""),
        sender=sender, sender_department=dept, current_department=dept, date_received=data["date_received"],
        priority=data["priority"], confidentiality=data["confidentiality"], created_by=user)
    TrackingHistory.objects.create(document=doc, user=user, department=dept, action="Document registered",
                                   previous_status=None, new_status=doc.status)
    AuditLog.objects.create(user=user, document=doc, action="Document registered",
                            details={"number": doc.document_number})
    if upload:
        attach_file(doc, user, upload)
    return doc
