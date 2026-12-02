from django import forms

from core.permissions import SENDER
from organization.models import Sender
from .models import ALLOWED_EXT, MAX_FILE_BYTES, Document, DocumentType


def validate_upload(upload):
    """Lab 11: type + size validation."""
    ext = upload.name.rsplit(".", 1)[-1].lower() if "." in upload.name else ""
    if ext not in ALLOWED_EXT:
        raise forms.ValidationError(f"File type .{ext or '?'} is not allowed. Use: {', '.join(sorted(ALLOWED_EXT))}.")
    if upload.size == 0:
        raise forms.ValidationError("The file is empty.")
    if upload.size > MAX_FILE_BYTES:
        raise forms.ValidationError(f"File is too large (max {MAX_FILE_BYTES // (1024 * 1024)} MB).")
    return upload


def own_sender(user):
    employee = getattr(user, "employee", None)
    return getattr(employee, "sender_profile", None)


class DocumentForm(forms.ModelForm):
    attachment = forms.FileField(required=False, help_text="PDF, DOCX, XLSX, JPG or PNG, up to 10 MB")

    class Meta:
        model = Document
        fields = ["document_type", "sender", "subject", "description", "date_received", "priority", "confidentiality"]
        widgets = {"date_received": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
                   "description": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, user=None, editing=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["document_type"].queryset = DocumentType.objects.filter(is_active=True)
        senders = Sender.objects.filter(is_active=True, employee__is_active=True).select_related("employee")
        mine = own_sender(user) if user else None
        if user and user.has_role(SENDER) and not user.is_superuser and mine:
            senders = senders.filter(pk=mine.pk)
            self.fields["sender"].initial = mine
        self.fields["sender"].queryset = senders
        if editing:
            del self.fields["attachment"]

    def clean_attachment(self):
        upload = self.cleaned_data.get("attachment")
        return validate_upload(upload) if upload else upload


class UploadForm(forms.Form):
    attachment = forms.FileField()

    def clean_attachment(self):
        return validate_upload(self.cleaned_data["attachment"])
