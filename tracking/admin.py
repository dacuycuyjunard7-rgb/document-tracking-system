from django.contrib import admin
from .models import Notification, TrackingHistory
admin.site.register(TrackingHistory)
admin.site.register(Notification)
