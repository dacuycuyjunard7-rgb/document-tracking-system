from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.permissions import can_decide, can_handle, can_view, deny, next_pending_approval, visible_documents
from core.viewutil import run_action
from documents.models import Document
from . import services
from .models import ApprovalAction


@login_required
def approvals_home(request):
    docs = visible_documents(request.user).filter(status__code="FOR_APPROVAL").select_related(
        "status", "sender_department", "current_department")
    waiting, mine = [], []
    for d in docs:
        nxt = next_pending_approval(d)
        if nxt is None:
            continue
        waiting.append((d, nxt))
        if can_decide(request.user, nxt):
            mine.append((d, nxt))
    history = ApprovalAction.objects.filter(approval__document__in=visible_documents(request.user).values("pk")
                                            ).select_related("approval__document", "approval__level", "actor"
                                                             ).order_by("-acted_at")[:30]
    return render(request, "approvals/approvals_home.html", {"mine": mine, "waiting": waiting, "history": history})


@require_POST
@login_required
def submit(request, doc_pk):
    doc = get_object_or_404(Document.objects.select_related("status"), pk=doc_pk)
    if not can_view(request.user, doc) or not can_handle(request.user, doc):
        deny(request, "Cannot submit for approval")
    run_action(request, services.submit_for_approval, "Submitted for approval.", doc, request.user)
    return redirect("document_detail", pk=doc.pk)


@require_POST
@login_required
def decide(request, pk):
    from .models import Approval
    approval = get_object_or_404(Approval.objects.select_related("document", "level__approver_role"), pk=pk)
    if not can_view(request.user, approval.document) or not can_decide(request.user, approval):
        deny(request, "Not an authorized approver for this level")
    action = request.POST.get("action", "")
    run_action(request, services.decide_approval, "Decision recorded.", approval.pk, request.user, action,
               request.POST.get("comments", ""))
    return redirect("document_detail", pk=approval.document_id)
