from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Role, User


@admin.register(User)
class DTSUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Document Tracking", {"fields": ("role", "department", "employee", "failed_attempts", "locked_until")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Document Tracking", {"fields": ("role", "department", "email")}),
    )
    list_display = ("username", "get_full_name", "role", "department", "is_active")
    list_filter = ("role", "department", "is_active")


admin.site.register(Role)
