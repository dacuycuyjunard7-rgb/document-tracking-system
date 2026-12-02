from core.crud import crud_urls
from core.permissions import CLERK
from .models import Department, Employee, Receiver, Sender

urlpatterns = (
    crud_urls("departments", Department, "Departments",
              columns=[("Name", "name"), ("Code", "code"), ("Active", "is_active"),
                       ("Routing destination", "is_routing_destination")],
              roles=(), fields=["name", "code", "is_active", "is_routing_destination"],
              search_fields=("name", "code"))
    + crud_urls("employees", Employee, "Employees",
                columns=[("Employee ID", "employee_id"), ("Name", "full_name"), ("Position", "position"),
                         ("Department", "department"), ("Active", "is_active")],
                roles=(), fields=["employee_id", "full_name", "position", "department", "email",
                                  "contact_number", "is_active"],
                search_fields=("employee_id", "full_name", "position"))
    + crud_urls("senders", Sender, "Senders",
                columns=[("Employee", "employee"), ("Department", "employee__department"), ("Active", "is_active")],
                roles=(CLERK,), fields=["employee", "is_active"], search_fields=("employee__full_name",))
    + crud_urls("receivers", Receiver, "Receivers",
                columns=[("Receiver ID", "receiver_id"), ("Name", "name"), ("Department", "department"),
                         ("Office", "office"), ("Active", "is_active")],
                roles=(CLERK,), fields=["receiver_id", "name", "position", "department", "office", "email",
                                        "contact_number", "is_active"],
                search_fields=("receiver_id", "name", "office"))
)
