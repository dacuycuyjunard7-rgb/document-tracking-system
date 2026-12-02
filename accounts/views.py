from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from audit.models import AuditLog
from core.permissions import roles_required
from .forms import ResetPasswordForm, UserCreateForm
from .models import User


@roles_required()          # Administrator only
def user_create(request):
    form = UserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        AuditLog.objects.create(user=request.user, action=f"Created user account: {user.username}")
        messages.success(request, f"Account created for {user.username}.")
        return redirect("users_list")
    return render(request, "core/crud_form.html", {"title": "Add — Users", "form": form, "back": "users_list"})


@roles_required()
def user_reset_password(request, pk):
    target = get_object_or_404(User, pk=pk)
    form = ResetPasswordForm(request.POST or None, user=target)
    if request.method == "POST" and form.is_valid():
        target.set_password(form.cleaned_data["new_password"])
        target.failed_attempts = 0
        target.locked_until = None
        target.save()
        AuditLog.objects.create(user=request.user, action=f"Reset password for: {target.username}")
        messages.success(request, f"Password reset for {target.username}.")
        return redirect("users_list")
    return render(request, "core/crud_form.html",
                  {"title": f"Reset password — {target.username}", "form": form, "back": "users_list"})


@require_POST
@roles_required()
def user_unlock(request, pk):
    target = get_object_or_404(User, pk=pk)
    target.failed_attempts = 0
    target.locked_until = None
    target.save(update_fields=["failed_attempts", "locked_until"])
    AuditLog.objects.create(user=request.user, action=f"Unlocked account: {target.username}")
    messages.success(request, f"{target.username} unlocked.")
    return redirect("users_list")
