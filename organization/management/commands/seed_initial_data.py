from django.core.management.base import BaseCommand

from accounts.models import Role
from approvals.models import ApprovalLevel
from documents.models import DocumentStatus, DocumentType
from organization.models import Department

ROLES = {
    "Administrator": "Full system",
    "Document Clerk": "Register, route, track, release",
    "Sender": "Submit documents",
    "Receiver": "Receive and view routed documents",
    "Approver": "Review and approve",
    "Department Head": "Department documents",
    "Management": "Reports and dashboard (read-only)",
    "Office Staff": "Basic view and receiving within own office",
}
STATUSES = [("REGISTERED", "Registered", "#6c757d"), ("ROUTED", "Routed", "#0d6efd"),
            ("RECEIVED", "Received", "#0dcaf0"), ("UNDER_REVIEW", "Under Review", "#ffc107"),
            ("FOR_APPROVAL", "For Approval", "#fd7e14"), ("APPROVED", "Approved", "#198754"),
            ("REJECTED", "Rejected", "#dc3545"), ("RETURNED", "Returned", "#d63384"),
            ("FOR_RELEASE", "For Release", "#20c997"), ("RELEASED", "Released", "#146c43"),
            ("COMPLETED", "Completed", "#0a3622"), ("ARCHIVED", "Archived", "#495057")]
DEPARTMENTS = ["Office of the President", "Human Resources", "Finance", "Registrar",
               "Academic Affairs", "Procurement", "Research Office", "Information Technology"]
DOC_TYPES = ["Memorandum", "Letter", "Request", "Purchase Request", "Travel Order", "Office Order",
             "Report", "Contract", "Proposal", "Certification", "Legal Document"]
LEVELS = [(1, "Department Head", "Department Head"), (2, "Dean/Director", "Approver"),
          (3, "Vice President", "Approver"), (4, "President", "Approver")]


class Command(BaseCommand):
    help = "Seed roles, statuses, departments, document types and approval levels (idempotent)."

    def handle(self, *args, **opts):
        for name, desc in ROLES.items():
            Role.objects.get_or_create(name=name, defaults={"description": desc})
        for i, (code, label, color) in enumerate(STATUSES, 1):
            DocumentStatus.objects.update_or_create(code=code, defaults={
                "label": label, "sort_order": i, "color": color})
        for n in DEPARTMENTS:
            Department.objects.get_or_create(name=n)
        for n in DOC_TYPES:
            DocumentType.objects.get_or_create(name=n)
        for num, title, role in LEVELS:
            ApprovalLevel.objects.get_or_create(level_number=num, defaults={
                "title": title, "approver_role": Role.objects.get(name=role)})
        self.stdout.write(self.style.SUCCESS("Seed data loaded."))
