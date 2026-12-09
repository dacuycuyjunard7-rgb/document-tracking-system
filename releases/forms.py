from django import forms

from organization.models import Department, Receiver


class ReleaseForm(forms.Form):
    released_to_department = forms.ModelChoiceField(queryset=Department.objects.none(), label="Release to office")
    released_to_receiver = forms.ModelChoiceField(queryset=Receiver.objects.none(), required=False,
                                                  label="Receiving person")
    purpose = forms.CharField(max_length=150, required=False)
    remarks = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["released_to_department"].queryset = Department.objects.filter(is_active=True)
        self.fields["released_to_receiver"].queryset = Receiver.objects.filter(is_active=True, employee__is_active=True).select_related("employee", "employee__department")
