import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from audit.models import AuditLog
from core.permissions import (can_decide, can_edit, can_handle, can_receive, can_register, can_release, can_view,
                              deny, next_pending_approval, roles_required, visible_documents, CLERK, SENDER)
from core.viewutil import run_action
from organization.models import Department
from routing.models import Routing
from tracking.services import WorkflowError
from . import storage
from .forms import DocumentForm, UploadForm
from .models import Document, DocumentFile, DocumentStatus, DocumentType
from .services import attach_file, register_document

BADGE = {
    "REGISTERED": "pending", "RECEIVED": "pending", "UNDER_REVIEW": "pending", "FOR_APPROVAL": "pending",
    "RETURNED": "pending", "REJECTED": "pending", "ROUTED": "transit",
    "APPROVED": "approved", "FOR_RELEASE": "approved", "COMPLETED": "approved",
    "RELEASED": "released", "ARCHIVED": "released",
}
ROUTABLE = {"REGISTERED", "RECEIVED", "UNDER_REVIEW", "APPROVED", "RETURNED"}


def _rows(queryset):
    rows = list(queryset.select_related("status", "sender_department"))
    for d in rows:
        d.badge = BADGE.get(d.status.code, "pending")
    return rows


def _month_label(d):
    return d.strftime("%b %Y")


@login_required
def dashboard(request):
    base = Document.objects.filter(pk__in=visible_documents(request.user).values("pk"))
    today = timezone.localdate()
    overdue = Routing.objects.filter(document__in=base, state__in=("ROUTED", "RECEIVED"), due_date__lt=today).count()
    by_status = list(base.values("status__label", "status__color", "status__sort_order")
                     .annotate(n=Count("id")).order_by("status__sort_order"))
    by_dept = list(base.values("sender_department__name").annotate(n=Count("id")).order_by("-n")[:8])
    by_type = list(base.values("document_type__name").annotate(n=Count("id")).order_by("-n")[:8])
    since = (today.replace(day=1) - timedelta(days=330)).replace(day=1)
    monthly = list(base.filter(created_at__date__gte=since).annotate(m=TruncMonth("created_at"))
                   .values("m").annotate(n=Count("id")).order_by("m"))
    charts = {
        "status": {"labels": [r["status__label"] for r in by_status], "data": [r["n"] for r in by_status],
                   "colors": [r["status__color"] for r in by_status]},
        "department": {"labels": [r["sender_department__name"] for r in by_dept], "data": [r["n"] for r in by_dept]},
        "type": {"labels": [r["document_type__name"] for r in by_type], "data": [r["n"] for r in by_type]},
        "monthly": {"labels": [_month_label(r["m"]) for r in monthly], "data": [r["n"] for r in monthly]},
    }
    context = {
        "total": base.count(),
        "pending_approval": base.filter(status__code="FOR_APPROVAL").count(),
        "in_transit": base.filter(status__code="ROUTED").count(),
        "released": base.filter(status__code="RELEASED").count(),
        "overdue": overdue,
        "recent": _rows(base.order_by("-created_at")[:5]),
        "charts": charts,
    }
    return render(request, "documents/dashboard.html", context)


@login_required
def documents_list(request):
    g = request.GET
    qs = visible_documents(request.user).select_related("status", "sender_department", "document_type",
                                                        "sender__employee", "current_receiver")
    if g.get("q"):
        q = g["q"].strip()
        qs = qs.filter(Q(document_number__icontains=q) | Q(subject__icontains=q) | Q(description__icontains=q))
    for param, field in (("type", "document_type_id"), ("department", "sender_department_id"),
                         ("status", "status_id"), ("priority", "priority")):
        if g.get(param):
            qs = qs.filter(**{field: g[param]})
    if g.get("sender"):
        qs = qs.filter(sender__employee__full_name__icontains=g["sender"].strip())
    if g.get("receiver"):
        qs = qs.filter(current_receiver__employee__full_name__icontains=g["receiver"].strip())
    if g.get("date_from"):
        qs = qs.filter(date_received__gte=g["date_from"])
    if g.get("date_to"):
        qs = qs.filter(date_received__lte=g["date_to"])
    page = Paginator(qs.order_by("-created_at"), 25).get_page(g.get("page"))
    for d in page:
        d.badge = BADGE.get(d.status.code, "pending")
    params = g.copy()
    params.pop("page", None)
    return render(request, "documents/documents_list.html", {
        "page": page, "documents": page, "querystring": params.urlencode(), "f": g,
        "types": DocumentType.objects.all(), "departments": Department.objects.all(),
        "statuses": DocumentStatus.objects.all(), "priorities": Document.PRIORITY})


@roles_required(CLERK, SENDER)
def document_register(request):
    form = DocumentForm(request.POST or None, request.FILES or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        try:
            doc = register_document(request.user, form.cleaned_data, form.cleaned_data.get("attachment"))
        except WorkflowError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, f"Registered {doc.document_number}.")
            return redirect("document_detail", pk=doc.pk)
    return render(request, "core/crud_form.html", {"title": "Register Document", "form": form,
                                                   "back": "documents_list", "multipart": True})


@login_required
def document_edit(request, pk):
    doc = get_object_or_404(Document.objects.select_related("status"), pk=pk)
    if not can_view(request.user, doc) or not can_edit(request.user, doc):
        deny(request, f"Cannot edit {doc.document_number}")
    form = DocumentForm(request.POST or None, instance=doc, user=request.user, editing=True)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.sender_department = obj.sender.employee.department
        obj.save()
        AuditLog.objects.create(user=request.user, document=doc, action="Document edited")
        messages.success(request, "Document updated.")
        return redirect("document_detail", pk=doc.pk)
    return render(request, "core/crud_form.html", {"title": f"Edit {doc.document_number}", "form": form,
                                                   "back": "documents_list"})


@login_required
def document_detail(request, pk):
    doc = get_object_or_404(Document.objects.select_related(
        "status", "document_type", "sender__employee", "sender_department", "current_department",
        "current_receiver", "created_by"), pk=pk)
    user = request.user
    if not can_view(user, doc):
        deny(request, f"Cannot view {doc.document_number}")
    code = doc.status.code
    latest = doc.routings.select_related("to_department", "from_department").first()
    approval = next_pending_approval(doc) if code == "FOR_APPROVAL" else None
    releaser = can_release(user)
    ctx = {
        "doc": doc, "badge": BADGE.get(code, "pending"),
        "files": doc.files.filter(is_deleted=False),
        "routing_history": doc.routing_history.select_related("from_department", "to_department", "performed_by"),
        "approvals": doc.approvals.select_related("level", "approver").prefetch_related("actions__actor"),
        "releases": doc.releases.select_related("released_to_department", "released_by"),
        "timeline": doc.tracking_history.select_related("user", "department", "previous_status", "new_status"),
        "incoming": latest if (latest and latest.state == "ROUTED" and can_receive(user, latest)) else None,
        "can_route": code in ROUTABLE and can_handle(user, doc),
        "can_review": code == "RECEIVED" and can_handle(user, doc),
        "can_submit": code == "UNDER_REVIEW" and can_handle(user, doc),
        "decide": approval if (approval and can_decide(user, approval)) else None,
        "can_release": code in ("APPROVED", "FOR_RELEASE") and releaser,
        "can_complete": code == "RELEASED" and releaser,
        "can_archive": code in ("COMPLETED", "REJECTED") and releaser,
        "can_edit": can_edit(user, doc),
        "upload_form": UploadForm(),
        "pending_approval": approval,
    }
    return render(request, "documents/document_detail.html", ctx)


@require_POST
@login_required
def document_upload(request, pk):
    doc = get_object_or_404(Document.objects.select_related("status"), pk=pk)
    if not can_view(request.user, doc) or not can_edit(request.user, doc):
        deny(request, f"Cannot upload to {doc.document_number}")
    form = UploadForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, " ".join(e for errs in form.errors.values() for e in errs))
    else:
        run_action(request, attach_file, "File uploaded.", doc, request.user, form.cleaned_data["attachment"])
    return redirect("document_detail", pk=pk)


@login_required
def file_download(request, pk):
    f = get_object_or_404(DocumentFile.objects.select_related("document"), pk=pk, is_deleted=False)
    if not can_view(request.user, f.document):                      # files are never reachable by URL alone
        deny(request, f"Cannot download file of {f.document.document_number}")
    AuditLog.objects.create(user=request.user, document=f.document, action="Downloaded file",
                            details={"file": f.original_name})
    try:
        url = storage.signed_url(f.storage_path)
    except storage.StorageError as exc:
        messages.error(request, str(exc))
        return redirect("document_detail", pk=f.document_id)
    if url:
        return redirect(url)
    path = storage.local_path(f.storage_path)
    if not path.exists():
        raise Http404("File not found")
    return FileResponse(open(path, "rb"), as_attachment=True, filename=f.original_name)


@require_POST
@login_required
def file_delete(request, pk):
    f = get_object_or_404(DocumentFile.objects.select_related("document__status"), pk=pk, is_deleted=False)
    if not can_view(request.user, f.document) or not can_edit(request.user, f.document):
        deny(request, "Cannot delete file")
    f.is_deleted = True                                              # soft delete keeps the audit trail
    f.save(update_fields=["is_deleted"])
    AuditLog.objects.create(user=request.user, document=f.document, action="Deleted file",
                            details={"file": f.original_name})
    messages.success(request, "File removed.")
    return redirect("document_detail", pk=f.document_id)
