from django import forms
from django.contrib.auth.password_validation import validate_password

from .models import User

BASE_FIELDS = ["username", "first_name", "last_name", "email", "role", "department", "employee", "is_active"]


class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = BASE_FIELDS


class UserCreateForm(UserEditForm):
    password1 = forms.CharField(label="Temporary password", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput)

    def clean(self):
        data = super().clean()
        if data.get("password1") != data.get("password2"):
            self.add_error("password2", "Passwords do not match.")
        elif data.get("password1"):
            probe = User(username=data.get("username", ""), email=data.get("email", ""))
            validate_password(data["password1"], probe)
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class ResetPasswordForm(forms.Form):
    new_password = forms.CharField(widget=forms.PasswordInput)

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_new_password(self):
        validate_password(self.cleaned_data["new_password"], self.user)
        return self.cleaned_data["new_password"]
