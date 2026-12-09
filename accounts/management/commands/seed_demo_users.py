from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from accounts.models import Role
from organization.models import Employee

User = get_user_model()
DEMO_PASSWORD = "Demo-Pass-2026!"

# (username, role, employee_id or None, department name when there is no employee)
USERS = [
    ("admin",     "Administrator",   None,             "Information Technology"),
    ("clerk",     "Document Clerk",  "EMP-2026-00003", None),   # Maria Santos, Registrar
    ("sender",    "Sender",          "EMP-2026-00005", None),   # Ana Reyes, Human Resources (is a sender)
    ("receiver",  "Receiver",        "EMP-2026-00008", None),   # Mark Villanueva, Academic Affairs (is a receiver)
    ("staff",     "Office Staff",    "EMP-2026-00006", None),   # Jose Ramirez, Human Resources
    ("head",      "Department Head", "EMP-2026-00007", None),   # Liza Mendoza, Academic Affairs  (approval level 1)
    ("dean",      "Approver",        "EMP-2026-00009", None),   # Elena Cruz                       (level 2)
    ("vp",        "Approver",        "EMP-2026-00010", None),   # Paolo Garcia                     (level 3)
    ("president", "Approver",        "EMP-2026-00011", None),   # Carmen Aquino                    (level 4)
    ("manager",   "Management",      "EMP-2026-00012", None),   # Ramon Bautista, Finance (read-only reports)
]


class Command(BaseCommand):
    help = "Create demo login accounts, one per role, linked to demo employees (safe to run again)."

    def add_arguments(self, parser):
        parser.add_argument("--reset-passwords", action="store_true",
                            help="Set every demo account's password back to the demo password.")

    def handle(self, *args, **opts):
        from organization.models import Department
        rows = []
        for username, role_name, emp_id, dept_name in USERS:
            role = Role.objects.filter(name=role_name).first()
            if role is None:
                self.stdout.write(self.style.WARNING(f"Skipped {username}: role '{role_name}' missing. Run seed_initial_data."))
                continue
            emp = None
            if emp_id:
                emp = Employee.objects.filter(employee_id=emp_id).first()
                if emp is None:
                    self.stdout.write(self.style.WARNING(f"Skipped {username}: employee {emp_id} not found. Run seed_demo_employees."))
                    continue
                other = User.objects.filter(employee=emp).exclude(username=username).first()
                if other:
                    self.stdout.write(self.style.WARNING(f"Skipped {username}: {emp_id} is already linked to user '{other.username}'."))
                    continue
            dept = emp.department if emp else Department.objects.filter(name=dept_name).first()
            user, created = User.objects.get_or_create(username=username)
            user.role, user.employee, user.department = role, emp, dept
            if emp:
                user.first_name, _, user.last_name = emp.full_name.partition(" ")
                user.email = emp.email
            if username == "admin":
                user.is_staff = user.is_superuser = True
            if created or opts["reset_passwords"]:
                user.set_password(DEMO_PASSWORD)
                user.failed_attempts, user.locked_until = 0, None
            user.save()
            rows.append((username, role_name, dept.name if dept else "-", "new" if created else "updated"))
        self.stdout.write("")
        for r in rows:
            self.stdout.write(f"  {r[0]:<10} {r[1]:<16} {r[2]:<26} {r[3]}")
        self.stdout.write(self.style.SUCCESS(f"\n{len(rows)} accounts ready. Password for new accounts: {DEMO_PASSWORD}"))
