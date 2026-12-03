import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class CitizenProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='citizen_profile')
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    address = models.TextField()

    def __str__(self):
        return self.full_name


class Department(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    icon = models.CharField(max_length=40, default='fa-building-columns')
    admins = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='managed_departments')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Service(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='services')
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    icon = models.CharField(max_length=40, default='fa-file-lines')
    processing_days = models.PositiveSmallIntegerField(default=7)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Application(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Under review'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'

    application_id = models.CharField(max_length=18, unique=True, editable=False)
    citizen = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='applications')
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name='applications')
    application_data = models.JSONField(default=dict)
    submitted_at = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    admin_remarks = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-submitted_at']

    def save(self, *args, **kwargs):
        if not self.application_id:
            self.application_id = f'OG-{timezone.now():%y%m%d}-{uuid.uuid4().hex[:6].upper()}'
        super().save(*args, **kwargs)

    def __str__(self):
        return self.application_id


class Notification(models.Model):
    citizen = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=240)
    application = models.ForeignKey(Application, null=True, blank=True, on_delete=models.SET_NULL, related_name='notifications')
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.message
