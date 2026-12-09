from django import forms

from organization.models import Department, Receiver
from .models import Routing


class RouteForm(forms.ModelForm):
    class Meta:
        model = Routing
        fields = ["to_department", "assigned_person", "due_date", "purpose", "instructions", "remarks"]
        widgets = {"due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
                   "instructions": forms.Textarea(attrs={"rows": 3}), "remarks": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["to_department"].queryset = Department.objects.filter(
            is_active=True,
            is_routing_destination=True
        )

        self.fields["assigned_person"].queryset = Receiver.objects.filter(
            is_active=True,
            employee__is_active=True
        ).select_related("employee", "employee__department")

        self.fields["assigned_person"].required = False
        self.fields["purpose"].widget.attrs["placeholder"] = (
            "e.g. For review, For approval, For information"
        )
