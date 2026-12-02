from django.urls import path

from core.crud import crud_urls
from core.permissions import CLERK
from . import views
from .models import DocumentType

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("documents/", views.documents_list, name="documents_list"),
    path("documents/register/", views.document_register, name="document_register"),
    path("documents/<int:pk>/", views.document_detail, name="document_detail"),
    path("documents/<int:pk>/edit/", views.document_edit, name="document_edit"),
    path("documents/<int:pk>/upload/", views.document_upload, name="document_upload"),
    path("files/<int:pk>/download/", views.file_download, name="file_download"),
    path("files/<int:pk>/delete/", views.file_delete, name="file_delete"),
] + crud_urls("document-types", DocumentType, "Document Types",
              columns=[("Name", "name"), ("Description", "description"), ("Active", "is_active")],
              roles=(CLERK,), fields=["name", "description", "is_active"], search_fields=("name",))
