from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.permissions import can_handle, can_receive, can_view, deny, has_any_role, visible_documents, CLERK
from core.viewutil import run_action
from documents.models import Document
from . import services
from .forms import RouteForm
from .models import Routing, RoutingHistory


@login_required
def routing_home(request):
    user = request.user
    visible = visible_documents(user).values("pk")
    base = Routing.objects.filter(document__in=visible).select_related(
        "document", "document__status", "from_department", "to_department", "assigned_person")
    everything = has_any_role(user, CLERK)
    mine = base if everything else base.filter(to_department=user.department)
    today = timezone.localdate()
    incoming = mine.filter(state="ROUTED")
    in_office = mine.filter(state="RECEIVED", document__current_department=user.department) if not everything \
        else base.filter(state="RECEIVED")
    outgoing = base.filter(state="ROUTED") if everything else base.filter(state="ROUTED", from_department=user.department)
    overdue = (base if everything else mine).filter(state__in=("ROUTED", "RECEIVED"), due_date__lt=today)
    history = RoutingHistory.objects.filter(document__in=visible).select_related(
        "document", "from_department", "to_department", "performed_by")[:30]
    return render(request, "routing/routing_home.html", {
        "incoming": incoming, "in_office": in_office, "outgoing": outgoing, "overdue": overdue,
        "history": history, "today": today})


@login_required
def route_form(request, doc_pk):
    doc = get_object_or_404(Document.objects.select_related("status", "current_department"), pk=doc_pk)
    if not can_view(request.user, doc) or not can_handle(request.user, doc):
        deny(request, f"Cannot route {doc.document_number}")
    form = RouteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        if run_action(request, services.route_document, f"{doc.document_number} routed to {d['to_department']}.",
                      doc, request.user, d["to_department"], d.get("assigned_person"), d["due_date"],
                      d["purpose"], d.get("instructions", ""), d.get("remarks", "")):
            return redirect("document_detail", pk=doc.pk)
    return render(request, "core/crud_form.html", {"title": f"Route {doc.document_number}", "form": form,
                                                   "back": "routing"})


def _routing_action(request, pk, fn, success, needs_remarks=False):
    routing = get_object_or_404(Routing.objects.select_related("document", "to_department"), pk=pk)
    if not can_view(request.user, routing.document) or not can_receive(request.user, routing):
        deny(request, "Cannot act on this routing")
    remarks = request.POST.get("remarks", "").strip()
    run_action(request, fn, success, routing, request.user, remarks)
    return redirect("document_detail", pk=routing.document_id)


@require_POST
@login_required
def receive(request, pk):
    return _routing_action(request, pk, services.receive_routing, "Document received and acknowledged.")


@require_POST
@login_required
def return_(request, pk):
    return _routing_action(request, pk, services.return_routing, "Document returned.")


@require_POST
@login_required
def reject(request, pk):
    return _routing_action(request, pk, services.reject_routing, "Document rejected.")


@require_POST
@login_required
def review(request, doc_pk):
    doc = get_object_or_404(Document.objects.select_related("status"), pk=doc_pk)
    if not can_view(request.user, doc):
        deny(request, "Cannot review")
    run_action(request, services.start_review, "Review started.", doc, request.user)
    return redirect("document_detail", pk=doc.pk)
