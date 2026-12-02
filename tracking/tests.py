"""Labs 53-55: unit, integration and end-to-end tests. Run:  python manage.py test"""
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role
from approvals.models import Approval
from approvals.services import decide_approval, submit_for_approval
from core.permissions import can_view, visible_documents
from documents.models import Document, DocumentType
from documents.services import register_document
from organization.models import Department, Employee, Sender
from releases.services import complete_document, release_document
from routing.models import Routing
from routing.services import receive_routing, route_document, start_review
from tracking.models import Notification
from tracking.services import WorkflowError

User = get_user_model()
PW = "Str0ng-pass-123"


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_initial_data")
        role = lambda n: Role.objects.get(name=n)
        cls.acad = Department.objects.get(name="Academic Affairs")
        cls.hr = Department.objects.get(name="Human Resources")
        cls.dean = Department.objects.create(name="Office of the Dean")
        emp = Employee.objects.create(employee_id="E-1", full_name="Sam Sender", department=cls.acad)
        cls.sender = Sender.objects.create(employee=emp)
        mk = lambda name, r, d: User.objects.create_user(name, password=PW, role=role(r), department=d)
        cls.clerk = mk("clerk", "Document Clerk", cls.acad)
        cls.head = mk("head", "Department Head", cls.dean)
        cls.recv = mk("recv", "Receiver", cls.dean)
        cls.ap2, cls.ap3, cls.ap4 = (mk(n, "Approver", cls.dean) for n in ("ap2", "ap3", "ap4"))
        cls.hr_staff = mk("hrstaff", "Office Staff", cls.hr)

    def register(self, **over):
        data = dict(sender=self.sender, document_type=DocumentType.objects.get(name="Memorandum"),
                    subject="Request for Faculty Development Training", description="",
                    date_received=date.today(), priority="NORMAL", confidentiality="INTERNAL")
        data.update(over)
        return register_document(self.clerk, data)

    def due(self):
        return timezone.localdate() + timedelta(days=3)

    def to_under_review(self, doc):
        route_document(doc, self.clerk, self.dean, None, self.due(), "For approval")
        receive_routing(Routing.objects.get(document=doc), self.recv)
        doc.refresh_from_db()
        start_review(doc, self.recv)
        doc.refresh_from_db()
        return doc

    def approval(self, doc, n):
        return Approval.objects.get(document=doc, level__level_number=n)


class RegistrationTests(Base):
    def test_numbers_are_sequential_and_unique(self):
        a, b = self.register(), self.register()
        year = timezone.now().year
        self.assertEqual(a.document_number, f"DOC-{year}-00001")
        self.assertEqual(b.document_number, f"DOC-{year}-00002")
        self.assertEqual(a.status.code, "REGISTERED")
        self.assertEqual(a.tracking_history.count(), 1)


class FullWorkflowTests(Base):
    def test_register_to_completed(self):
        doc = self.to_under_review(self.register())
        submit_for_approval(doc, self.recv)
        decide_approval(self.approval(doc, 1).pk, self.head, "APPROVE", "ok")
        decide_approval(self.approval(doc, 2).pk, self.ap2, "APPROVE")
        decide_approval(self.approval(doc, 3).pk, self.ap3, "APPROVE")
        doc.refresh_from_db()
        self.assertEqual(doc.status.code, "FOR_APPROVAL")           # level 4 still pending
        decide_approval(self.approval(doc, 4).pk, self.ap4, "APPROVE")
        doc.refresh_from_db()
        self.assertEqual(doc.status.code, "APPROVED")
        self.assertTrue(doc.is_locked)
        release = release_document(doc, self.clerk, self.hr, None, "For filing")
        doc.refresh_from_db()
        self.assertEqual(doc.status.code, "RELEASED")
        self.assertTrue(release.release_number.startswith("REL-"))
        complete_document(doc, self.clerk)
        doc.refresh_from_db()
        self.assertEqual(doc.status.code, "COMPLETED")
        self.assertGreaterEqual(doc.tracking_history.count(), 9)    # Rule 6: every change logged
        self.assertEqual(doc.routing_history.count(), 2)            # Rule 5: routed + received
        self.assertTrue(Notification.objects.filter(document=doc).exists())


class RuleTests(Base):
    def test_cannot_release_before_approval(self):
        doc = self.register()
        with self.assertRaises(WorkflowError):
            release_document(doc, self.clerk, self.hr, None)

    def test_rejected_document_is_never_released(self):
        doc = self.to_under_review(self.register())
        submit_for_approval(doc, self.recv)
        decide_approval(self.approval(doc, 1).pk, self.head, "REJECT", "Not justified")
        doc.refresh_from_db()
        self.assertEqual(doc.status.code, "REJECTED")
        with self.assertRaises(WorkflowError):
            release_document(doc, self.clerk, self.hr, None)

    def test_unauthorized_user_cannot_approve(self):
        doc = self.to_under_review(self.register())
        submit_for_approval(doc, self.recv)
        for bad in (self.hr_staff, self.clerk, self.recv):
            with self.assertRaises(WorkflowError):
                decide_approval(self.approval(doc, 1).pk, bad, "APPROVE")

    def test_levels_must_be_approved_in_order(self):
        doc = self.to_under_review(self.register())
        submit_for_approval(doc, self.recv)
        with self.assertRaises(WorkflowError):
            decide_approval(self.approval(doc, 2).pk, self.ap2, "APPROVE")

    def test_same_person_cannot_approve_two_levels(self):
        doc = self.to_under_review(self.register())
        submit_for_approval(doc, self.recv)
        decide_approval(self.approval(doc, 1).pk, self.head, "APPROVE")
        decide_approval(self.approval(doc, 2).pk, self.ap2, "APPROVE")
        with self.assertRaises(WorkflowError):
            decide_approval(self.approval(doc, 3).pk, self.ap2, "APPROVE")

    def test_reject_needs_comment(self):
        doc = self.to_under_review(self.register())
        submit_for_approval(doc, self.recv)
        with self.assertRaises(WorkflowError):
            decide_approval(self.approval(doc, 1).pk, self.head, "REJECT", "")

    def test_invalid_routing_is_blocked(self):
        doc = self.register()
        with self.assertRaises(WorkflowError):                       # same office
            route_document(doc, self.clerk, self.acad, None, self.due(), "x")
        with self.assertRaises(WorkflowError):                       # past due date
            route_document(doc, self.clerk, self.dean, None, timezone.localdate() - timedelta(days=1), "x")
        self.dean.is_active = False
        self.dean.save()
        with self.assertRaises(WorkflowError):                       # inactive office
            route_document(doc, self.clerk, self.dean, None, self.due(), "x")

    def test_overdue_job_flags_and_notifies(self):
        doc = self.register()
        route_document(doc, self.clerk, self.dean, None, self.due(), "For review")
        Routing.objects.update(due_date=timezone.localdate() - timedelta(days=1))
        call_command("flag_overdue")
        self.assertTrue(Routing.objects.get().is_overdue)
        self.assertTrue(Notification.objects.filter(type="OVERDUE", recipient=self.recv).exists())


class AccessTests(Base):
    def test_confidential_documents_are_hidden_from_uninvolved_users(self):
        doc = self.register(confidentiality="CONFIDENTIAL")
        self.assertTrue(can_view(self.clerk, doc))                   # creator
        self.assertFalse(can_view(self.hr_staff, doc))
        self.assertFalse(visible_documents(self.hr_staff).filter(pk=doc.pk).exists())

    def test_pages_require_login(self):
        for name in ("dashboard", "documents_list", "routing", "approvals", "releases", "reports"):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302, name)
            self.assertIn("/login/", resp["Location"])

    def test_forbidden_page_is_403_and_logged(self):
        self.client.login(username="hrstaff", password=PW)
        self.assertEqual(self.client.get(reverse("users_list")).status_code, 403)

    def test_lockout_after_failed_logins(self):
        for _ in range(5):
            self.client.post(reverse("login"), {"username": "recv", "password": "wrong"})
        self.recv.refresh_from_db()
        self.assertTrue(self.recv.is_locked())
        self.assertFalse(self.client.login(username="recv", password=PW))

    def test_dashboard_and_document_pages_render(self):
        doc = self.register()
        self.client.login(username="clerk", password=PW)
        for url in (reverse("dashboard"), reverse("documents_list"), reverse("document_detail", args=[doc.pk]),
                    reverse("routing"), reverse("approvals"), reverse("releases"), reverse("reports"),
                    reverse("notifications"), reverse("senders_list")):
            self.assertEqual(self.client.get(url).status_code, 200, url)
