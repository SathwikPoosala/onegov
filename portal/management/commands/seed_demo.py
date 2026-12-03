from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from portal.models import Application, CitizenProfile, Department, Notification, Service

User = get_user_model()


class Command(BaseCommand):
    help = 'Create fictional OneGov departments, services, and demo accounts.'

    def handle(self, *args, **options):
        departments = [
            ('Revenue Department', 'revenue', 'Certificates and services for household income records.', 'fa-coins'),
            ('Social Welfare Department', 'social-welfare', 'Inclusive support programmes for citizens and families.', 'fa-hand-holding-heart'),
            ('Civil Registration Department', 'civil-registration', 'Essential records for important life events.', 'fa-id-card'),
        ]
        department_objects = {}
        for name, slug, description, icon in departments:
            department_objects[slug], _ = Department.objects.update_or_create(
                slug=slug, defaults={'name': name, 'description': description, 'icon': icon},
            )
        services = [
            ('Income Certificate', 'income-certificate', 'Apply for a proof-of-income certificate for education, housing, and other purposes.', 'fa-file-invoice-dollar', 'revenue'),
            ('Welfare Scheme Application', 'welfare-scheme', 'Explore support through a fictional household assistance programme.', 'fa-heart', 'social-welfare'),
            ('Birth Certificate', 'birth-certificate', 'Request a certified copy of a birth record for official use.', 'fa-certificate', 'civil-registration'),
        ]
        service_objects = {}
        for name, slug, description, icon, department_slug in services:
            service_objects[slug], _ = Service.objects.update_or_create(
                slug=slug,
                defaults={
                    'name': name,
                    'description': description,
                    'icon': icon,
                    'department': department_objects[department_slug],
                },
            )

        citizen, created = User.objects.get_or_create(
            username='citizen@onegov.demo',
            defaults={'email': 'citizen@onegov.demo', 'first_name': 'Aarav Mehta'},
        )
        if created:
            citizen.set_password('CitizenDemo2026!')
            citizen.save()
        CitizenProfile.objects.update_or_create(
            user=citizen,
            defaults={
                'full_name': 'Aarav Mehta',
                'phone': '+91 98765 43210',
                'address': '24 Lake View Road, Bengaluru',
            },
        )

        reviewer, created = User.objects.get_or_create(
            username='reviewer@onegov.demo',
            defaults={'email': 'reviewer@onegov.demo', 'first_name': 'Revenue Reviewer', 'is_staff': True},
        )
        if created:
            reviewer.set_password('ReviewDemo2026!')
            reviewer.save()
        else:
            User.objects.filter(pk=reviewer.pk).update(is_staff=True)
        department_objects['revenue'].admins.add(reviewer)

        if not Application.objects.filter(citizen=citizen).exists():
            application = Application.objects.create(
                citizen=citizen,
                service=service_objects['income-certificate'],
                application_data={'annual_income': '480000', 'purpose': 'Education scholarship'},
            )
            Notification.objects.create(
                citizen=citizen,
                application=application,
                message='Your Income Certificate application has been submitted.',
            )

        self.stdout.write(self.style.SUCCESS('OneGov demonstration data is ready.'))
        self.stdout.write('Citizen: citizen@onegov.demo / CitizenDemo2026!')
        self.stdout.write('Revenue reviewer: reviewer@onegov.demo / ReviewDemo2026!')
