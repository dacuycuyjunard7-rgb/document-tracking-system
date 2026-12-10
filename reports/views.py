"""Labs 35-39: inventory, routing, approval, release and performance reports (HTML, print-to-PDF, CSV)."""
import csv
from collections import Counter
from datetime import timedelta

from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from approvals.models import Approval
from core.permissions import REPORT_ROLES, roles_required, visible_documents
from documents.models import Document, DocumentStatus, DocumentType
from organization.models import Department
from releases.models import Release
from routing.models import Routing

KINDS = [("inventory", "Document Inventory"), ("routing", "Routing"), ("approval", "Approval"),
         ("release", "Release"), ("performance", "Performance")]


def _fmt(td):
    if td is None:
        return "n/a"
    hours = td.total_seconds() / 3600
    return f"{hours:.1f} hours" if hours < 48 else f"{hours / 24:.1f} days"


def _avg(deltas):
    deltas = [d for d in deltas if d is not None]
    return sum(deltas, timedelta()) / len(deltas) if deltas else None


def _counts(values):
    return [(k or "—", v) for k, v in Counter(values).most_common()]


def _date(g, key):
    return g.get(key) or None


def _inventory(request, visible, g):
    qs = Document.objects.filter(pk__in=visible.values("pk")).select_related("status", "document_type", "sender_department")
    if _date(g, "date_from"):
        qs = qs.filter(date_received__gte=g["date_from"])
    if _date(g, "date_to"):
        qs = qs.filter(date_received__lte=g["date_to"])
    if g.get("department"):
        qs = qs.filter(sender_department_id=g["department"])
    if g.get("status"):
        qs = qs.filter(status_id=g["status"])
    if g.get("type"):
        qs = qs.filter(document_type_id=g["type"])
    items = list(qs.order_by("-date_received"))
    headers = ["Doc No.", "Subject", "Type", "Department", "Status", "Priority", "Date received"]
    rows = [[d.document_number, d.subject, d.document_type.name, d.sender_department.name, d.status.label,
             d.get_priority_display(), d.date_received] for d in items]
    summary = [("Total documents", len(items))]
    summary += [(f"By status: {k}", v) for k, v in _counts(d.status.label for d in items)]
    summary += [(f"By type: {k}", v) for k, v in _counts(d.document_type.name for d in items)]
    summary += [(f"By department: {k}", v) for k, v in _counts(d.sender_department.name for d in items)]
    return headers, rows, summary


def _routing(request, visible, g):
    qs = Routing.objects.filter(document__in=visible.values("pk")).select_related(
        "document", "from_department", "to_department", "assigned_person", "routed_by")
    if _date(g, "date_from"):
        qs = qs.filter(routing_date__date__gte=g["date_from"])
    if _date(g, "date_to"):
        qs = qs.filter(routing_date__date__lte=g["date_to"])
    if g.get("department"):
        qs = qs.filter(to_department_id=g["department"]) | qs.filter(from_department_id=g["department"])
    items = list(qs.order_by("-routing_date"))
    headers = ["Doc No.", "From", "To", "Assigned", "Routed", "Due", "State", "Received"]
    rows = [[r.document.document_number, r.from_department.name, r.to_department.name,r.assigned_person.employee.full_name if r.assigned_person else ""
            , r.routing_date.strftime("%Y-%m-%d %H:%M"),
             r.due_date, r.get_state_display(), r.received_at.strftime("%Y-%m-%d %H:%M") if r.received_at else ""]
            for r in items]
    summary = [("Documents routed", len(items)),
               ("Average routing time (routed to received)", _fmt(_avg(
                   r.received_at - r.routing_date for r in items if r.received_at and r.state == "RECEIVED")))]
    summary += [(f"By receiving office: {k}", v) for k, v in _counts(r.to_department.name for r in items)]
    summary += [(f"By employee: {k}", v) for k, v in _counts(r.routed_by.get_full_name() or r.routed_by.username
                                                              for r in items)]
    return headers, rows, summary


def _approval(request, visible, g):
    qs = Approval.objects.filter(document__in=visible.values("pk")).select_related(
        "document", "level", "approver", "document__current_department")
    if _date(g, "date_from"):
        qs = qs.filter(created_at__date__gte=g["date_from"])
    if _date(g, "date_to"):
        qs = qs.filter(created_at__date__lte=g["date_to"])
    if g.get("department"):
        qs = qs.filter(document__current_department_id=g["department"])
    items = list(qs.order_by("-created_at"))
    headers = ["Doc No.", "Level", "Status", "Approver", "Submitted", "Decided"]
    rows = [[a.document.document_number, a.level.title, a.get_status_display(),
             a.approver.get_full_name() or a.approver.username if a.approver else "",
             a.created_at.strftime("%Y-%m-%d %H:%M"), a.decided_at.strftime("%Y-%m-%d %H:%M") if a.decided_at else ""]
            for a in items]
    summary = [(f"{label}", n) for label, n in _counts(a.get_status_display() for a in items)]
    summary.append(("Average approval time", _fmt(_avg(a.decided_at - a.created_at for a in items if a.decided_at))))
    summary += [(f"By office: {k}", v) for k, v in _counts(
        a.document.current_department.name if a.document.current_department else "" for a in items)]
    return headers, rows, summary


def _release(request, visible, g):
    qs = Release.objects.filter(document__in=visible.values("pk")).select_related(
        "document", "released_to_department", "released_by")
    if _date(g, "date_from"):
        qs = qs.filter(release_date__date__gte=g["date_from"])
    if _date(g, "date_to"):
        qs = qs.filter(release_date__date__lte=g["date_to"])
    if g.get("department"):
        qs = qs.filter(released_to_department_id=g["department"])
    items = list(qs.order_by("-release_date"))
    headers = ["Release No.", "Doc No.", "Released to", "Released by", "Date", "Acknowledged"]
    rows = [[r.release_number, r.document.document_number, r.released_to_department.name,
             r.released_by.get_full_name() or r.released_by.username, r.release_date.strftime("%Y-%m-%d %H:%M"),
             "Yes" if r.acknowledged_at else "No"] for r in items]
    summary = [("Documents released", len(items))]
    summary += [(f"By department: {k}", v) for k, v in _counts(r.released_to_department.name for r in items)]
    summary += [(f"By employee: {k}", v) for k, v in _counts(r.released_by.get_full_name() or r.released_by.username
                                                              for r in items)]
    return headers, rows, summary


def _performance(request, visible, g):
    docs = Document.objects.filter(pk__in=visible.values("pk"))
    today = timezone.localdate()
    ids = docs.values("pk")
    first_release = {}
    for r in Release.objects.filter(document__in=ids).order_by("release_date"):
        first_release.setdefault(r.document_id, r.release_date)
    created = dict(docs.values_list("pk", "created_at"))
    processing = _avg(first_release[k] - created[k] for k in first_release if k in created)
    routings = Routing.objects.filter(document__in=ids, state="RECEIVED", received_at__isnull=False)
    approvals = Approval.objects.filter(document__in=ids, decided_at__isnull=False)
    summary = [
        ("Average processing time (registered to released)", _fmt(processing)),
        ("Average routing time", _fmt(_avg(r.received_at - r.routing_date for r in routings))),
        ("Average approval time", _fmt(_avg(a.decided_at - a.created_at for a in approvals))),
        ("Overdue documents", Routing.objects.filter(document__in=ids, state__in=("ROUTED", "RECEIVED"),
                                                     due_date__lt=today).values("document").distinct().count()),
        ("Completed documents", docs.filter(status__code__in=("COMPLETED", "ARCHIVED")).count()),
        ("Pending documents", docs.exclude(status__code__in=("RELEASED", "COMPLETED", "ARCHIVED", "REJECTED")).count()),
        ("Total documents", docs.count()),
    ]
    return ["Measure", "Value"], [[k, v] for k, v in summary], summary


BUILDERS = {"inventory": _inventory, "routing": _routing, "approval": _approval,
            "release": _release, "performance": _performance}


def _safe(cell):
    s = "" if cell is None else str(cell)
    return "'" + s if s[:1] in ("=", "+", "-", "@") else s       # CSV-injection guard


@roles_required(*REPORT_ROLES)
def reports_home(request):
    kind = request.GET.get("kind", "inventory")
    if kind not in BUILDERS:
        kind = "inventory"
    headers, rows, summary = BUILDERS[kind](request, visible_documents(request.user), request.GET)
    title = dict(KINDS)[kind]
    if request.GET.get("export") == "csv":
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = f'attachment; filename="{kind}_report.csv"'
        w = csv.writer(resp)
        w.writerow(headers)
        for row in rows:
            w.writerow([_safe(c) for c in row])
        return resp
    params = request.GET.copy()
    params.pop("export", None)
    return render(request, "reports/reports_home.html", {
        "kinds": KINDS, "kind": kind, "title": title, "headers": headers, "rows": rows, "summary": summary,
        "f": request.GET, "querystring": params.urlencode(), "departments": Department.objects.all(),
        "statuses": DocumentStatus.objects.all(), "types": DocumentType.objects.all()})
