from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class Role(models.Model):
    """Lab 7 + Lab 42. Roles are data, so they can be changed without code."""
    name = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class User(AbstractUser):
    """Custom user. Set AUTH_USER_MODEL = 'accounts.User' BEFORE the first migrate."""
    role = models.ForeignKey(Role, on_delete=models.PROTECT, null=True, related_name="users")
    department = models.ForeignKey("organization.Department", on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name="users")
    employee = models.OneToOneField("organization.Employee", on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name="user_account")
    failed_attempts = models.PositiveSmallIntegerField(default=0)   # Lab 41
    locked_until = models.DateTimeField(null=True, blank=True)      # 5 fails -> 15 min lock

    def is_locked(self):
        return bool(self.locked_until and self.locked_until > timezone.now())

    def has_role(self, *names):
        return bool(self.role and self.role.name in names)
