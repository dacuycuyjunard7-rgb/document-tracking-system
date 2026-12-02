"""All role / ownership rules live here so every view enforces the same thing (Labs 24, 42, 52)."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q

ADMIN = "Administrator"
CLERK = "Document Clerk"
SENDER = "Sender"
RECEIVER = "Receiver"
APPROVER = "Approver"
DEPT_HEAD = "Department Head"
MANAGEMENT = "Management"
OFFICE_STAFF = "Office Staff"

REPORT_ROLES = (CLERK, DEPT_HEAD, MANAGEMENT)
HANDLER_ROLES = (DEPT_HEAD, RECEIVER, OFFICE_STAFF)          # may route/review inside their own office
RECEIVING_ROLES = (RECEIVER, OFFICE_STAFF, DEPT_HEAD, APPROVER)


def is_admin(user):
    return user.is_authenticated and (user.is_superuser or user.has_role(ADMIN))


def has_any_role(user, *names):
    return is_admin(user) or (user.is_authenticated and user.has_role(*names))


def deny(request, reason="Unauthorized access"):
    """Lab 52: log the attempt in the audit trail, then show the 403 page."""
    from audit.models import AuditLog
    AuditLog.objects.create(user=request.user if request.user.is_authenticated else None,
                            action="Unauthorized access attempt",
                            details={"path": request.path, "reason": reason})
    raise PermissionDenied(reason)


def roles_required(*names):
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not has_any_role(request.user, *names):
                deny(request, f"Requires one of: {', '.join(names) or 'Administrator'}")
            return view(request, *args, **kwargs)
        return login_required(wrapped)
    return decorator


# ---------------------------------------------------------------- document visibility (Lab 42 / 52)
def visible_documents(user):
    """Public: everyone. Clerk/Management: everything not Confidential. Everyone: documents they are
    involved in. Confidential documents are only visible to involved users and Administrators."""
    from documents.models import Document
    qs = Document.objects.all()
    if is_admin(user):
        return qs
    cond = Q(confidentiality="PUBLIC") | Q(created_by=user) | Q(sender__employee__user_account=user)
    if user.department_id:
        cond |= (Q(current_department=user.department) | Q(sender_department=user.department)
                 | Q(routings__to_department=user.department) | Q(routings__from_department=user.department))
    if user.role_id:
        cond |= Q(approvals__level__approver_role=user.role)
    if user.has_role(CLERK, MANAGEMENT):
        cond |= ~Q(confidentiality="CONFIDENTIAL")
    return qs.filter(cond).distinct()


def can_view(user, doc):
    return visible_documents(user).filter(pk=doc.pk).exists()


def can_register(user):
    return has_any_role(user, CLERK, SENDER)


def can_release(user):
    return has_any_role(user, CLERK)


def can_handle(user, doc):
    """May route / review / submit this document right now."""
    if has_any_role(user, CLERK):
        return True
    return (user.has_role(*HANDLER_ROLES) and bool(user.department_id)
            and user.department_id == doc.current_department_id)


def can_edit(user, doc):
    return (not doc.is_locked and doc.status.code in ("REGISTERED", "RETURNED")
            and (has_any_role(user, CLERK) or doc.created_by_id == user.id))


def can_receive(user, routing):
    if has_any_role(user, CLERK):
        return True
    return (user.has_role(*RECEIVING_ROLES) and bool(user.department_id)
            and user.department_id == routing.to_department_id)


def can_decide(user, approval):
    """Lab 24: only an authorized approver for THAT level; never the document's own creator."""
    role = approval.level.approver_role
    doc = approval.document
    if role is None or not user.is_authenticated or not user.has_role(role.name):
        return False
    if doc.created_by_id == user.id:
        return False
    if role.name == DEPT_HEAD:   # department heads only approve documents held by their own department
        return bool(user.department_id) and user.department_id == doc.current_department_id
    return True


def next_pending_approval(doc):
    return doc.approvals.exclude(status="APPROVED").select_related("level", "level__approver_role").order_by(
        "level__level_number").first()
