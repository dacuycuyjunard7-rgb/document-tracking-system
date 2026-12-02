"""Single status engine. Views and services must call change_status(); never set document.status directly."""
from django.db import transaction

from audit.models import AuditLog
from documents.models import Document, DocumentStatus
from .models import TrackingHistory

# Allowed transitions (Labs 30/31/46/47). Edit here to change the workflow.
TRANSITIONS = {
    "REGISTERED":   {"ROUTED"},
    "ROUTED":       {"RECEIVED", "RETURNED", "REJECTED"},
    "RECEIVED":     {"UNDER_REVIEW", "ROUTED", "RETURNED"},
    "UNDER_REVIEW": {"FOR_APPROVAL", "ROUTED", "RETURNED"},
    "FOR_APPROVAL": {"APPROVED", "REJECTED", "RETURNED"},
    "APPROVED":     {"FOR_RELEASE", "ROUTED"},
    "RETURNED":     {"ROUTED", "UNDER_REVIEW"},
    "REJECTED":     {"ARCHIVED"},            # Rule 4: a rejected document can never be released
    "FOR_RELEASE":  {"RELEASED"},
    "RELEASED":     {"COMPLETED"},
    "COMPLETED":    {"ARCHIVED"},
    "ARCHIVED":     set(),
}
LOCKED_STATUSES = {"APPROVED", "FOR_RELEASE", "RELEASED", "COMPLETED", "ARCHIVED"}   # Lab 24


class WorkflowError(Exception):
    """A business rule was broken. The message is safe to show to the user."""


class InvalidTransition(WorkflowError):
    pass


@transaction.atomic
def change_status(document, new_code, user, action, remarks="", department=None):
    doc = Document.objects.select_for_update().select_related("status").get(pk=document.pk)
    old = doc.status
    if new_code not in TRANSITIONS.get(old.code, set()):
        raise InvalidTransition(
            f"{doc.document_number} is '{old.label}' and cannot move to '{new_code.replace('_', ' ').title()}'.")
    new = DocumentStatus.objects.get(code=new_code)
    doc.status = new
    doc.is_locked = new_code in LOCKED_STATUSES
    doc.save(update_fields=["status", "is_locked", "updated_at"])
    TrackingHistory.objects.create(document=doc, user=user, department=department or user.department,
                                   action=action, previous_status=old, new_status=new, remarks=remarks)
    AuditLog.objects.create(user=user, document=doc, action=action, details={"from": old.code, "to": new_code})
    document.status = new          # keep the caller's instance in sync
    document.is_locked = doc.is_locked
    return doc
