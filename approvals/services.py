"""Labs 22-25, 46. Rules: only authorized approvers (24), levels in order, rejected docs never released (4)."""
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.permissions import can_decide, can_handle, next_pending_approval
from documents.models import Document
from tracking.notify import notify, users_in_department, users_with_role
from tracking.services import WorkflowError, change_status
from .models import Approval, ApprovalAction, ApprovalLevel

NEEDS_COMMENT = {"REJECT", "RETURN", "REQUEST_INFO"}


def _notify_level(doc, approval):
    role = approval.level.approver_role
    if role is None:
        return
    dept = doc.current_department if role.name == "Department Head" else None
    notify(users_with_role(role, dept), doc, "APPROVAL_REQUIRED",
           f"{doc.document_number} needs your approval ({approval.level.title}).")


@transaction.atomic
def submit_for_approval(document, user):
    doc = Document.objects.select_for_update().select_related("status").get(pk=document.pk)
    if not can_handle(user, doc):
        raise WorkflowError("You are not allowed to submit this document for approval.")
    levels = list(ApprovalLevel.objects.filter(is_active=True).select_related("approver_role"))
    if not levels:
        raise WorkflowError("No approval levels are configured.")
    for level in levels:                      # re-submitting after a return resets every level to pending
        Approval.objects.update_or_create(document=doc, level=level,
                                          defaults={"status": "PENDING", "approver": None, "decided_at": None})
    change_status(doc, "FOR_APPROVAL", user, "Submitted for approval")
    first = next_pending_approval(doc)
    _notify_level(doc, first)
    return doc


@transaction.atomic
def decide_approval(approval_id, user, action, comments=""):
    approval = Approval.objects.select_for_update(
    of=("self",)
).select_related(
    "document",
    "level",
    "level__approver_role"
).get(pk=approval_id)
    doc = Document.objects.select_for_update().select_related("status").get(pk=approval.document_id)
    comments = (comments or "").strip()
    if doc.status.code != "FOR_APPROVAL":
        raise WorkflowError("This document is not waiting for approval.")
    if approval.status not in ("PENDING", "INFO_REQUESTED"):
        raise WorkflowError("This approval level was already decided.")
    if approval.pk != next_pending_approval(doc).pk:
        raise WorkflowError("An earlier approval level must be completed first.")
    if not can_decide(user, approval):
        raise WorkflowError("You are not authorized to decide this approval level.")   # Lab 24
    if (getattr(settings, "ENFORCE_DISTINCT_APPROVERS", True) and action == "APPROVE"
            and doc.approvals.filter(approver=user, status="APPROVED").exists()):
        raise WorkflowError("The same person cannot approve more than one level of the same document.")
    if action not in {"APPROVE", "REJECT", "RETURN", "REQUEST_INFO"}:
        raise WorkflowError("Unknown action.")
    if action in NEEDS_COMMENT and not comments:
        raise WorkflowError("Comments are required for this action.")

    ApprovalAction.objects.create(approval=approval, action=action, actor=user, comments=comments)
    approval.approver = user
    label = approval.level.title

    if action == "APPROVE":
        approval.status, approval.decided_at = "APPROVED", timezone.now()
        approval.save(update_fields=["status", "approver", "decided_at"])
        nxt = next_pending_approval(doc)
        if nxt is None:
            change_status(doc, "APPROVED", user, f"Approved ({label}) - all levels complete", comments)
            notify([doc.created_by] + list(users_in_department(doc.current_department)), doc, "APPROVED",
                   f"{doc.document_number} is fully approved and ready for release.")
        else:
            notify([doc.created_by], doc, "APPROVED", f"{doc.document_number} approved at {label}.")
            _notify_level(doc, nxt)
    elif action == "REJECT":
        approval.status, approval.decided_at = "REJECTED", timezone.now()
        approval.save(update_fields=["status", "approver", "decided_at"])
        change_status(doc, "REJECTED", user, f"Rejected ({label})", comments)
        notify([doc.created_by], doc, "RETURNED", f"{doc.document_number} was rejected at {label}: {comments}")
    elif action == "RETURN":
        approval.status, approval.decided_at = "RETURNED", timezone.now()
        approval.save(update_fields=["status", "approver", "decided_at"])
        change_status(doc, "RETURNED", user, f"Returned for revision ({label})", comments)
        notify([doc.created_by] + list(users_in_department(doc.current_department)), doc, "RETURNED",
               f"{doc.document_number} was returned for revision: {comments}")
    else:  # REQUEST_INFO: stays at this level, document stays FOR_APPROVAL
        approval.status = "INFO_REQUESTED"
        approval.save(update_fields=["status", "approver"])
        notify([doc.created_by] + list(users_in_department(doc.current_department)), doc, "RETURNED",
               f"{label} requests more information on {doc.document_number}: {comments}")
    return approval
