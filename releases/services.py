"""Labs 26-29, 47-48. Release only when every required approval is done (Rule 3); rejected never (Rule 4)."""
from django.db import transaction
from django.utils import timezone

from audit.models import AuditLog
from core.permissions import can_release
from documents.models import Document
from tracking.notify import notify, users_in_department
from tracking.services import WorkflowError, change_status
from .models import Release, ReleaseCounter


def release_problems(doc):
    """Lab 27 eligibility chain. Returns a list of reasons the document cannot be released (empty = OK)."""
    problems = []
    code = doc.status.code
    if code in ("REJECTED",):
        problems.append("The document was rejected.")
    elif code not in ("APPROVED", "FOR_RELEASE"):
        problems.append(f"The document is '{doc.status.label}', not Approved.")
    approvals = list(doc.approvals.all())
    if not approvals:
        problems.append("The document has no approval record.")
    elif any(a.status != "APPROVED" for a in approvals):
        problems.append("Not every required approval level is complete.")
    return problems


@transaction.atomic
def release_document(document, user, to_department, to_receiver, purpose="", remarks=""):
    doc = Document.objects.select_for_update().select_related("status").get(pk=document.pk)
    if not can_release(user):
        raise WorkflowError("Only a Document Clerk or Administrator can release documents.")
    problems = release_problems(doc)
    if problems:
        raise WorkflowError("Cannot release: " + " ".join(problems))
    if not to_department.is_active:
        raise WorkflowError("The destination office is inactive.")
    if to_receiver is not None and (not to_receiver.is_active or to_receiver.employee is None or not to_receiver.employee.is_active
            or to_receiver.employee.department_id != to_department.id):
        raise WorkflowError("The selected receiver is not valid for that office.")
    if doc.status.code == "APPROVED":
        change_status(doc, "FOR_RELEASE", user, "Prepared for release")
    release = Release.objects.create(release_number=ReleaseCounter.next_number(), document=doc,
                                     released_to_department=to_department, released_to_receiver=to_receiver,
                                     released_by=user, purpose=purpose, remarks=remarks)
    doc.current_department, doc.current_receiver = to_department, to_receiver
    doc.save(update_fields=["current_department", "current_receiver", "updated_at"])
    change_status(doc, "RELEASED", user, f"Released to {to_department.name} ({release.release_number})", remarks)
    notify(list(users_in_department(to_department)) + [doc.created_by], doc, "RELEASED",
           f"{doc.document_number} was released to {to_department.name}.")
    return release


@transaction.atomic
def acknowledge_release(release, user):
    r = Release.objects.select_for_update().get(pk=release.pk)
    if r.acknowledged_at:
        raise WorkflowError("This release was already acknowledged.")
    in_office = user.department_id == r.released_to_department_id
    if not (in_office or can_release(user)):
        raise WorkflowError("Only the receiving office can acknowledge this release.")
    r.acknowledged_at = timezone.now()
    r.save(update_fields=["acknowledged_at"])
    AuditLog.objects.create(user=user, document=r.document, action="Release acknowledged",
                            details={"release": r.release_number})
    return r


@transaction.atomic
def complete_document(document, user):
    if not can_release(user):
        raise WorkflowError("Only a Document Clerk or Administrator can complete documents.")
    return change_status(document, "COMPLETED", user, "Marked completed")


@transaction.atomic
def archive_document(document, user):
    if not can_release(user):
        raise WorkflowError("Only a Document Clerk or Administrator can archive documents.")
    return change_status(document, "ARCHIVED", user, "Archived")
