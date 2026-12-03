from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import EmailLoginForm, ProfileForm, RegisterForm, ReviewForm
from .models import Application, Department, Notification, Service


SERVICE_FIELDS = {
    'income-certificate': [
        ('annual_income', 'Annual household income (INR)', 'number'),
        ('purpose', 'Purpose of certificate', 'text'),
    ],
    'welfare-scheme': [
        ('scheme_name', 'Scheme you are applying for', 'text'),
        ('household_size', 'Number of household members', 'number'),
        ('monthly_income', 'Monthly household income (INR)', 'number'),
    ],
    'birth-certificate': [
        ('date_of_birth', 'Date of birth', 'date'),
        ('place_of_birth', 'Place of birth', 'text'),
        ('parent_name', 'Parent / guardian name', 'text'),
    ],
}


def home(request):
    featured = Department.objects.prefetch_related('services')[:3]
    return render(request, 'portal/home.html', {'departments': featured})


def about(request):
    return render(request, 'portal/about.html')


def services(request):
    departments = Department.objects.prefetch_related('services')
    return render(request, 'portal/services.html', {'departments': departments})


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Your OneGov account is ready. Welcome aboard!')
        return redirect('dashboard')
    return render(request, 'portal/auth.html', {'form': form, 'registering': True})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('staff_dashboard' if request.user.is_staff else 'dashboard')
    form = EmailLoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        messages.success(request, 'You are now signed in.')
        next_url = request.POST.get('next') or request.GET.get('next', '')
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
            return redirect(next_url)
        return redirect('staff_dashboard' if request.user.is_staff else 'dashboard')
    return render(request, 'portal/auth.html', {
        'form': form,
        'next_url': request.POST.get('next') or request.GET.get('next', ''),
    })


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('home')


@login_required
def dashboard(request):
    apps = request.user.applications.select_related('service', 'service__department')
    counts = {
        'total': apps.count(),
        'pending': apps.filter(status=Application.Status.PENDING).count(),
        'approved': apps.filter(status=Application.Status.APPROVED).count(),
        'rejected': apps.filter(status=Application.Status.REJECTED).count(),
    }
    return render(request, 'portal/dashboard.html', {
        'counts': counts,
        'recent_apps': apps[:5],
        'departments': Department.objects.prefetch_related('services')[:3],
        'recent_notifications': request.user.notifications.select_related('application')[:4],
    })


@login_required
def apply(request, slug):
    service = get_object_or_404(Service.objects.select_related('department'), slug=slug)
    field_values = {}
    field_errors = {}
    if request.method == 'POST':
        data = {}
        for key, label, input_type in SERVICE_FIELDS.get(slug, []):
            value = request.POST.get(key, '').strip()
            field_values[key] = value
            if not value:
                field_errors[key] = f'{label} is required.'
            elif len(value) > 300:
                field_errors[key] = f'{label} is too long.'
            elif input_type == 'number':
                try:
                    number = Decimal(value)
                    if not number.is_finite():
                        field_errors[key] = f'{label} must be a finite number.'
                    elif number < 0:
                        field_errors[key] = f'{label} cannot be negative.'
                    elif key == 'household_size' and number != number.to_integral_value():
                        field_errors[key] = f'{label} must be a whole number.'
                except InvalidOperation:
                    field_errors[key] = f'{label} must be a valid number.'
            elif input_type == 'date':
                parsed_date = parse_date(value)
                if not parsed_date:
                    field_errors[key] = f'{label} must be a valid date.'
                elif parsed_date > timezone.localdate():
                    field_errors[key] = f'{label} cannot be in the future.'
            data[key] = value
        if not field_errors:
            application = Application.objects.create(
                citizen=request.user, service=service,
                application_data=data,
            )
            Notification.objects.create(
                citizen=request.user,
                application=application,
                message=f'Your {service.name} application has been submitted.',
            )
            messages.success(request, f'Application submitted. Your reference is {application.application_id}.')
            return redirect('application_detail', application_id=application.application_id)
    fields = [
        {'key': key, 'label': label, 'input_type': input_type,
         'value': field_values.get(key, ''), 'error': field_errors.get(key, '')}
        for key, label, input_type in SERVICE_FIELDS.get(slug, [])
    ]
    return render(request, 'portal/apply.html', {'service': service, 'fields': fields})


@login_required
def applications(request):
    qs = request.user.applications.select_related('service', 'service__department')
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    if query:
        qs = qs.filter(Q(application_id__iexact=query) | Q(service__name__icontains=query))
    if status in dict(Application.Status.choices):
        qs = qs.filter(status=status)
    return render(request, 'portal/applications.html', {'applications': qs, 'query': query, 'status': status})


@login_required
def application_detail(request, application_id):
    application = get_object_or_404(
        Application.objects.select_related('service', 'service__department', 'citizen'),
        application_id=application_id, citizen=request.user,
    )
    return render(request, 'portal/application_detail.html', {'application': application})


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user.citizen_profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        request.user.first_name = form.cleaned_data['full_name']
        request.user.save(update_fields=['first_name'])
        messages.success(request, 'Your profile has been updated.')
        return redirect('profile')
    return render(request, 'portal/profile.html', {'form': form})


@login_required
def notifications(request):
    items = request.user.notifications.select_related('application', 'application__service__department')
    if request.method == 'POST':
        unread_ids = items.filter(is_read=False).values_list('id', flat=True)
        request.user.notifications.filter(id__in=unread_ids).update(is_read=True)
        messages.success(request, 'Notifications marked as read.')
        return redirect('notifications')
    return render(request, 'portal/notifications.html', {'notifications': items})


def can_manage_department(user, department):
    return user.is_superuser or (user.is_staff and user.managed_departments.filter(pk=department.pk).exists())


@login_required
@user_passes_test(lambda user: user.is_staff)
def staff_dashboard(request):
    departments = Department.objects.all() if request.user.is_superuser else request.user.managed_departments.all()
    qs = Application.objects.filter(service__department__in=departments).select_related(
        'citizen', 'citizen__citizen_profile', 'service', 'service__department',
    )
    status = request.GET.get('status', '')
    if status in dict(Application.Status.choices):
        qs = qs.filter(status=status)
    return render(request, 'portal/staff_dashboard.html', {
        'applications': qs,
        'total': qs.count(),
        'pending': qs.filter(status=Application.Status.PENDING).count(),
        'approved': qs.filter(status=Application.Status.APPROVED).count(),
        'rejected': qs.filter(status=Application.Status.REJECTED).count(),
        'status': status,
    })


@login_required
@user_passes_test(lambda user: user.is_staff)
def staff_application(request, application_id):
    application = get_object_or_404(
        Application.objects.select_related('citizen', 'citizen__citizen_profile', 'service', 'service__department'),
        application_id=application_id,
    )
    if not can_manage_department(request.user, application.service.department):
        messages.error(request, 'You do not have permission to review this department application.')
        return redirect('staff_dashboard')
    form = ReviewForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        application.status = form.cleaned_data['status']
        application.admin_remarks = form.cleaned_data['remarks'].strip()
        application.save(update_fields=['status', 'admin_remarks', 'updated_at'])
        Notification.objects.create(
            citizen=application.citizen,
            application=application,
            message=f'Your {application.service.name} application is {application.get_status_display().lower()}.',
        )
        messages.success(request, f'Application {application.application_id} has been updated.')
        return redirect('staff_application', application_id=application.application_id)
    return render(request, 'portal/staff_application.html', {'application': application, 'form': form})


@login_required
def applications_api(request):
    qs = Application.objects.select_related('citizen', 'service', 'service__department')
    if request.user.is_staff:
        departments = Department.objects.all() if request.user.is_superuser else request.user.managed_departments.all()
        qs = qs.filter(service__department__in=departments)
    else:
        qs = qs.filter(citizen=request.user)
    data = [{
        'application_id': app.application_id,
        'citizen': app.citizen.citizen_profile.full_name,
        'service': app.service.name,
        'department': app.service.department.name,
        'status': app.status,
        'submitted_at': app.submitted_at.isoformat(),
    } for app in qs]
    return JsonResponse({'count': len(data), 'applications': data})
