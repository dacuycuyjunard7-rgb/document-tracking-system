"""Labs 15-20, 44-45. Every function runs in one transaction and writes routing history (Rule 5)
and tracking history (Rule 6, via change_status)."""
from django.db import transaction
from django.utils import timezone

from audit.models import AuditLog
from core.permissions import can_handle, can_receive
from documents.models import Document
from tracking.notify import notify, users_in_department
from tracking.services import WorkflowError, change_status
from .models import Routing, RoutingHistory


@transaction.atomic
def route_document(document, user, to_department, assigned_person, due_date, purpose,
                   instructions="", remarks=""):
    doc = Document.objects.select_for_update(of=("self",)).select_related("status", "current_department").get(pk=document.pk)
    if not can_handle(user, doc):
        raise WorkflowError("You are not allowed to route this document from its current office.")
    from_dept = doc.current_department or doc.sender_department
    if not to_department.is_active or not to_department.is_routing_destination:
        raise WorkflowError("That office cannot receive documents.")          # Lab 16
    if to_department_id_same(from_dept, to_department):
        raise WorkflowError("A document cannot be routed to the office that already holds it.")
    if assigned_person is not None:
        if not assigned_person.is_active or not assigned_person.employee.is_active:
            raise WorkflowError("The selected receiver is inactive.")
        if assigned_person.employee.department_id != to_department.id:
            raise WorkflowError("The selected receiver does not belong to the destination office.")
    if due_date < timezone.localdate():
        raise WorkflowError("The due date cannot be in the past.")
    if not purpose.strip():
        raise WorkflowError("Purpose is required.")

    routing = Routing.objects.create(
        document=doc, from_department=from_dept, to_department=to_department, assigned_person=assigned_person,
        due_date=due_date, purpose=purpose.strip(), instructions=instructions, remarks=remarks, routed_by=user)
    RoutingHistory.objects.create(document=doc, routing=routing, from_department=from_dept,
                                  to_department=to_department, action="Routed", performed_by=user, remarks=remarks)
    doc.current_department = to_department
    doc.current_receiver = assigned_person
    doc.save(update_fields=["current_department", "current_receiver", "updated_at"])
    change_status(doc, "ROUTED", user, f"Routed to {to_department.name}", remarks, department=from_dept)
    notify(users_in_department(to_department), doc, "RECEIVED",
           f"{doc.document_number} was routed to {to_department.name}: {purpose.strip()}")
    return routing


def to_department_id_same(a, b):
    return a is not None and a.id == b.id


def _close_routing(routing, user, state, history_action, new_status, remarks):
    doc = Document.objects.select_for_update().get(pk=routing.document_id)
    r = Routing.objects.select_for_update().get(pk=routing.pk)
    if r.state != "ROUTED":
        raise WorkflowError("This routing was already handled.")
    if not can_receive(user, r):
        raise WorkflowError("Only the receiving office can do this.")
    r.state = state
    r.received_by, r.received_at, r.receipt_remarks = user, timezone.now(), remarks
    r.save(update_fields=["state", "received_by", "received_at", "receipt_remarks"])
    RoutingHistory.objects.create(document=doc, routing=r, from_department=r.from_department,
                                  to_department=r.to_department, action=history_action, performed_by=user,
                                  remarks=remarks)
    return doc, r


@transaction.atomic
def receive_routing(routing, user, remarks=""):
    doc, r = _close_routing(routing, user, "RECEIVED", "Received", "RECEIVED", remarks)
    change_status(doc, "RECEIVED", user, f"Received by {r.to_department.name}", remarks, department=r.to_department)
    notify([r.routed_by], doc, "RECEIVED", f"{doc.document_number} was received by {r.to_department.name}.")
    return r


def _send_back(routing, user, state, label, status_code, remarks):
    if not remarks.strip():
        raise WorkflowError("Remarks are required.")
    doc, r = _close_routing(routing, user, state, label, status_code, remarks)
    doc.current_department, doc.current_receiver = r.from_department, None
    doc.save(update_fields=["current_department", "current_receiver", "updated_at"])
    change_status(doc, status_code, user, f"{label} by {r.to_department.name}", remarks, department=r.to_department)
    notify([r.routed_by, doc.created_by], doc, "RETURNED", f"{doc.document_number} was {label.lower()}: {remarks}")
    return r


@transaction.atomic
def return_routing(routing, user, remarks):
    return _send_back(routing, user, "RETURNED", "Returned", "RETURNED", remarks)


@transaction.atomic
def reject_routing(routing, user, remarks):
    return _send_back(routing, user, "REJECTED", "Rejected", "REJECTED", remarks)


@transaction.atomic
def start_review(document, user):
    doc = Document.objects.select_related("status").get(pk=document.pk)
    if not can_handle(user, doc):
        raise WorkflowError("You are not allowed to review this document.")
    change_status(doc, "UNDER_REVIEW", user, "Review started")
    return doc
