from django.contrib import admin
from .models import Department, Employee, Receiver, Sender


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "is_active")


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("employee_id", "full_name", "position", "department", "is_active")


@admin.register(Sender)
class SenderAdmin(admin.ModelAdmin):
    list_display = ("employee", "is_active")


@admin.register(Receiver)
class ReceiverAdmin(admin.ModelAdmin):
    list_display = ("receiver_id", "employee", "is_active")
    readonly_fields = ("receiver_id",)
    search_fields = ("receiver_id", "employee__full_name", "employee__employee_id")
    list_filter = ("is_active",)

    def get_fields(self, request, obj=None):
        if obj is None:
            return ("employee", "is_active")
        return ("receiver_id", "employee", "is_active")