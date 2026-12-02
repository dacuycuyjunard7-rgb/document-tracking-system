from django.contrib import admin
from .models import Approval, ApprovalAction, ApprovalLevel
for m in (ApprovalLevel, Approval, ApprovalAction):
    admin.site.register(m)
