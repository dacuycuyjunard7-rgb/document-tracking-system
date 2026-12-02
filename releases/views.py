from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.permissions import can_release, can_view, deny, has_any_role, visible_documents, CLERK
from core.viewutil import run_action
from documents.models import Document
from . import services
from .forms import ReleaseForm
from .models import Release


@login_required
def releases_home(request):
    visible = visible_documents(request.user)
    ready = visible.filter(status__code__in=("APPROVED", "FOR_RELEASE")).select_related("status", "sender_department")
    releases = Release.objects.filter(document__in=visible.values("pk")).select_related(
        "document", "released_to_department", "released_by")
    return render(request, "releases/releases_home.html", {"ready": ready, "releases": releases,
                                                           "can_release": can_release(request.user)})


@login_required
def release_form(request, doc_pk):
    doc = get_object_or_404(Document.objects.select_related("status"), pk=doc_pk)
    if not can_view(request.user, doc) or not can_release(request.user):
        deny(request, "Cannot release")
    problems = services.release_problems(doc)
    form = ReleaseForm(request.POST or None)
    if request.method == "POST" and form.is_valid() and not problems:
        d = form.cleaned_data
        ok = run_action(request, services.release_document, f"{doc.document_number} released.", doc, request.user,
                        d["released_to_department"], d.get("released_to_receiver"), d.get("purpose", ""),
                        d.get("remarks", ""))
        if ok:
            return redirect("release_confirmation", doc_pk=doc.pk)
    return render(request, "releases/release_form.html", {"doc": doc, "form": form, "problems": problems})


@login_required
def release_confirmation(request, doc_pk):
    doc = get_object_or_404(Document.objects.select_related("status"), pk=doc_pk)
    if not can_view(request.user, doc):
        deny(request, "Cannot view release")
    release = doc.releases.select_related("released_to_department", "released_by", "released_to_receiver").first()
    return render(request, "releases/release_confirmation.html", {"doc": doc, "release": release})


def _doc_action(request, doc_pk, fn, success):
    doc = get_object_or_404(Document.objects.select_related("status"), pk=doc_pk)
    if not can_view(request.user, doc):
        deny(request, "Cannot act on document")
    run_action(request, fn, success, doc, request.user)
    return redirect("document_detail", pk=doc.pk)


@require_POST
@login_required
def acknowledge(request, pk):
    release = get_object_or_404(Release.objects.select_related("document"), pk=pk)
    if not can_view(request.user, release.document):
        deny(request, "Cannot acknowledge")
    run_action(request, services.acknowledge_release, "Release acknowledged.", release, request.user)
    return redirect("document_detail", pk=release.document_id)


@require_POST
@login_required
def complete(request, doc_pk):
    return _doc_action(request, doc_pk, services.complete_document, "Document marked completed.")


@require_POST
@login_required
def archive(request, doc_pk):
    return _doc_action(request, doc_pk, services.archive_document, "Document archived.")
