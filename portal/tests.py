from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Application, CitizenProfile, Department, Notification, Service

User = get_user_model()


class OneGovWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.revenue = Department.objects.create(name='Revenue Department', slug='revenue', description='Revenue services')
        cls.civil = Department.objects.create(name='Civil Registration Department', slug='civil', description='Civil services')
        cls.income = Service.objects.create(department=cls.revenue, name='Income Certificate', slug='income-certificate', description='Income proof')
        cls.welfare = Service.objects.create(department=cls.revenue, name='Welfare Scheme Application', slug='welfare-scheme', description='Household support')
        cls.birth = Service.objects.create(department=cls.civil, name='Birth Certificate', slug='birth-certificate', description='Birth record')
        cls.citizen = User.objects.create_user(username='citizen@example.test', email='citizen@example.test', password='StrongPassword!123')
        CitizenProfile.objects.create(user=cls.citizen, full_name='Test Citizen', phone='1234567890', address='Test address')
        cls.other = User.objects.create_user(username='other@example.test', email='other@example.test', password='StrongPassword!123')
        CitizenProfile.objects.create(user=cls.other, full_name='Other Citizen', phone='1234567890', address='Other address')
        cls.reviewer = User.objects.create_user(username='reviewer@example.test', email='reviewer@example.test', password='StrongPassword!123', is_staff=True)
        cls.revenue.admins.add(cls.reviewer)
        cls.own_application = Application.objects.create(citizen=cls.citizen, service=cls.income, application_data={'purpose': 'Testing'})
        cls.other_application = Application.objects.create(citizen=cls.other, service=cls.income, application_data={'purpose': 'Testing'})
        cls.civil_application = Application.objects.create(citizen=cls.other, service=cls.birth, application_data={'place_of_birth': 'Test'})

    def test_registration_creates_hashed_user_and_citizen_profile(self):
        response = self.client.post(reverse('register'), {
            'full_name': 'New Citizen',
            'email': 'new@example.test',
            'phone': '9876543210',
            'address': 'New address',
            'password1': 'SafePassword!123',
            'password2': 'SafePassword!123',
        })
        self.assertRedirects(response, reverse('dashboard'))
        user = User.objects.get(username='new@example.test')
        self.assertTrue(user.check_password('SafePassword!123'))
        self.assertEqual(user.citizen_profile.full_name, 'New Citizen')

    def test_citizen_cannot_view_another_citizens_application(self):
        self.client.force_login(self.citizen)
        response = self.client.get(reverse('application_detail', args=[self.other_application.application_id]))
        self.assertEqual(response.status_code, 404)

    def test_application_submission_creates_reference_and_notification(self):
        self.client.force_login(self.citizen)
        response = self.client.post(reverse('apply', args=['income-certificate']), {
            'annual_income': '500000',
            'purpose': 'Education',
        })
        application = Application.objects.get(citizen=self.citizen, service=self.income, application_data__purpose='Education')
        self.assertRedirects(response, reverse('application_detail', args=[application.application_id]))
        self.assertRegex(application.application_id, r'^OG-\d{6}-[A-F0-9]{6}$')
        self.assertTrue(Notification.objects.filter(citizen=self.citizen, application=application).exists())

    def test_application_form_rejects_invalid_values_and_keeps_submitted_input(self):
        self.client.force_login(self.citizen)
        response = self.client.post(reverse('apply', args=['welfare-scheme']), {
            'scheme_name': 'Family Support',
            'household_size': '2.5',
            'monthly_income': '-50',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'must be a whole number')
        self.assertContains(response, 'cannot be negative')
        self.assertContains(response, 'value="2.5"')
        self.assertFalse(Application.objects.filter(citizen=self.citizen, service__slug='welfare-scheme').exists())

    def test_department_reviewer_cannot_open_another_departments_application(self):
        self.client.force_login(self.reviewer)
        response = self.client.get(reverse('staff_application', args=[self.civil_application.application_id]))
        self.assertRedirects(response, reverse('staff_dashboard'))

    def test_department_reviewer_can_approve_assigned_application_and_notify_citizen(self):
        self.client.force_login(self.reviewer)
        response = self.client.post(reverse('staff_application', args=[self.own_application.application_id]), {
            'status': Application.Status.APPROVED,
            'remarks': 'Verified for demonstration.',
        })
        self.assertRedirects(response, reverse('staff_application', args=[self.own_application.application_id]))
        self.own_application.refresh_from_db()
        self.assertEqual(self.own_application.status, Application.Status.APPROVED)
        self.assertEqual(self.own_application.admin_remarks, 'Verified for demonstration.')
        self.assertTrue(Notification.objects.filter(citizen=self.citizen, application=self.own_application).exists())

    def test_internal_api_is_scoped_to_citizen(self):
        self.client.force_login(self.citizen)
        response = self.client.get(reverse('applications_api'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['count'], 1)
        self.assertEqual(response.json()['applications'][0]['application_id'], self.own_application.application_id)

    def test_profile_update_and_notification_read_status(self):
        self.client.force_login(self.citizen)
        response = self.client.post(reverse('profile'), {
            'full_name': 'Updated Citizen',
            'phone': '0987654321',
            'address': 'Updated address',
        })
        self.assertRedirects(response, reverse('profile'))
        self.citizen.citizen_profile.refresh_from_db()
        self.assertEqual(self.citizen.citizen_profile.full_name, 'Updated Citizen')
        notification = Notification.objects.create(citizen=self.citizen, message='Test update')
        response = self.client.post(reverse('notifications'))
        self.assertRedirects(response, reverse('notifications'))
        notification.refresh_from_db()
        self.assertTrue(notification.is_read)

    def test_login_returns_user_to_requested_page(self):
        response = self.client.post(f"{reverse('login')}?next={reverse('services')}", {
            'username': self.citizen.email,
            'password': 'StrongPassword!123',
        })
        self.assertRedirects(response, reverse('services'))

    def test_main_pages_render_for_authenticated_citizen(self):
        self.client.force_login(self.citizen)
        routes = (
            reverse('home'),
            reverse('about'),
            reverse('services'),
            reverse('dashboard'),
            reverse('applications'),
            reverse('profile'),
            reverse('notifications'),
            reverse('apply', args=['income-certificate']),
            reverse('application_detail', args=[self.own_application.application_id]),
        )
        for route in routes:
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 200)

    def test_staff_pages_render_for_assigned_reviewer(self):
        self.client.force_login(self.reviewer)
        self.assertEqual(self.client.get(reverse('staff_dashboard')).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('staff_application', args=[self.own_application.application_id])).status_code,
            200,
        )
