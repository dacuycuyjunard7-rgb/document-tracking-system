from django.contrib import admin
from .models import Department, Employee, Receiver, Sender

for m in (Department, Employee, Sender, Receiver):
    admin.site.register(m)
