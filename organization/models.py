from django.db import models


class Department(models.Model):
    """Lab 4. is_routing_destination covers Lab 14 (routing destinations)."""
    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=20, unique=True, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_routing_destination = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Employee(models.Model):
    """Lab 5: Employee ID, Full Name, Position, Department, Email, Contact, Status."""
    employee_id = models.CharField(max_length=30, unique=True)
    full_name = models.CharField(max_length=150)
    position = models.CharField(max_length=100, blank=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="employees")
    email = models.EmailField(blank=True)
    contact_number = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.employee_id} - {self.full_name}"


class Sender(models.Model):
    """Lab 5: people who send documents."""
    employee = models.OneToOneField(Employee, on_delete=models.PROTECT, related_name="sender_profile")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.employee.full_name


class Receiver(models.Model):
    """Lab 6: Receiver ID, Name, Position, Department, Office, Email, Contact, Status."""
    receiver_id = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    position = models.CharField(max_length=100, blank=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="receivers")
    office = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    contact_number = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.receiver_id} - {self.name}"
