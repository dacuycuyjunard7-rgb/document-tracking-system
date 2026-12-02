"""Generic list / add / edit / activate-deactivate screens used by all master-data pages
(Labs 4-8, 14, 21). One implementation, many models."""
from django.contrib import messages
from django.db.models import Q
from django.forms import modelform_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path
from django.views.decorators.http import require_POST

from audit.models import AuditLog
from .permissions import roles_required


def _resolve(obj, dotted):
    cur = obj
    for part in dotted.split("__"):
        if cur is None:
            return ""
        cur = getattr(cur, part, "")
        if callable(cur):
            cur = cur()
    if cur is True:
        return "Yes"
    if cur is False:
        return "No"
    return "" if cur is None else cur


def crud_urls(prefix, model, title, columns, roles=(), fields=None, search_fields=(),
              form_class=None, extra_actions=(), allow_create=True):
    has_active = any(f.name == "is_active" for f in model._meta.fields)
    Form = form_class or modelform_factory(model, fields=fields)

    @roles_required(*roles)
    def list_view(request):
        q = request.GET.get("q", "").strip()
        qs = model.objects.all()
        if q and search_fields:
            cond = Q()
            for f in search_fields:
                cond |= Q(**{f"{f}__icontains": q})
            qs = qs.filter(cond)
        rows = [(o, [_resolve(o, c) for _, c in columns]) for o in qs[:500]]
        return render(request, "core/crud_list.html", {
            "title": title, "headers": [h for h, _ in columns], "rows": rows, "q": q,
            "create_url": f"{prefix}_create", "edit_url": f"{prefix}_edit", "toggle_url": f"{prefix}_toggle",
            "has_active": has_active, "extra_actions": extra_actions, "allow_create": allow_create})

    @roles_required(*roles)
    def create_view(request):
        form = Form(request.POST or None)
        if request.method == "POST" and form.is_valid():
            obj = form.save()
            AuditLog.objects.create(user=request.user, action=f"Created {title[:-1] if title.endswith('s') else title}: {obj}")
            messages.success(request, f"Saved: {obj}")
            return redirect(f"{prefix}_list")
        return render(request, "core/crud_form.html", {"title": f"Add — {title}", "form": form, "back": f"{prefix}_list"})

    @roles_required(*roles)
    def edit_view(request, pk):
        obj = get_object_or_404(model, pk=pk)
        form = Form(request.POST or None, instance=obj)
        if request.method == "POST" and form.is_valid():
            form.save()
            AuditLog.objects.create(user=request.user, action=f"Edited {title}: {obj}")
            messages.success(request, f"Updated: {obj}")
            return redirect(f"{prefix}_list")
        return render(request, "core/crud_form.html", {"title": f"Edit — {obj}", "form": form, "back": f"{prefix}_list"})

    @require_POST
    @roles_required(*roles)
    def toggle_view(request, pk):
        obj = get_object_or_404(model, pk=pk)
        if not has_active:
            messages.error(request, "This record cannot be deactivated.")
        else:
            obj.is_active = not obj.is_active
            obj.save(update_fields=["is_active"])
            AuditLog.objects.create(user=request.user,
                                    action=f"{'Activated' if obj.is_active else 'Deactivated'} {title}: {obj}")
            messages.success(request, f"{obj} is now {'active' if obj.is_active else 'inactive'}.")
        return redirect(f"{prefix}_list")

    urls = [path(f"{prefix}/", list_view, name=f"{prefix}_list")]
    if allow_create:
        urls.append(path(f"{prefix}/new/", create_view, name=f"{prefix}_create"))
    urls += [path(f"{prefix}/<int:pk>/edit/", edit_view, name=f"{prefix}_edit"),
             path(f"{prefix}/<int:pk>/toggle/", toggle_view, name=f"{prefix}_toggle")]
    return urls
