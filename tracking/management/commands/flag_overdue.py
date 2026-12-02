from django.core.management.base import BaseCommand
from django.utils import timezone

from routing.models import Routing
from tracking.notify import notify, users_in_department


class Command(BaseCommand):
    help = "Lab 33: flag routings past their due date and notify the holding office. Run daily (Render Cron Job)."

    def handle(self, *args, **opts):
        today = timezone.localdate()
        late = Routing.objects.filter(state__in=("ROUTED", "RECEIVED"), due_date__lt=today,
                                      is_overdue=False).select_related("document", "to_department")
        count = 0
        for r in late:
            r.is_overdue = True
            r.save(update_fields=["is_overdue"])
            notify(list(users_in_department(r.to_department)) + [r.routed_by], r.document, "OVERDUE",
                   f"{r.document.document_number} is overdue (due {r.due_date:%b %d, %Y}).")
            count += 1
        self.stdout.write(self.style.SUCCESS(f"{count} routing(s) flagged overdue."))
