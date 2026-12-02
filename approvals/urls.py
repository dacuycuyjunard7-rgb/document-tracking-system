from django.urls import path

from core.crud import crud_urls
from . import views
from .models import ApprovalLevel

urlpatterns = [
    path("approvals/", views.approvals_home, name="approvals"),
    path("approvals/submit/<int:doc_pk>/", views.submit, name="approval_submit"),
    path("approvals/<int:pk>/decide/", views.decide, name="approval_decide"),
] + crud_urls("approval-levels", ApprovalLevel, "Approval Levels",
              columns=[("Level", "level_number"), ("Title", "title"), ("Approver role", "approver_role"),
                       ("Active", "is_active")],
              roles=(), fields=["level_number", "title", "approver_role", "is_active"])
