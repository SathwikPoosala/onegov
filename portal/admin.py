from django.contrib import admin
from .models import Application, CitizenProfile, Department, Notification, Service

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    filter_horizontal = ('admins',)


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'department', 'processing_days')
    list_filter = ('department',)


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('application_id', 'citizen', 'service', 'status', 'submitted_at')
    list_filter = ('status', 'service__department')
    search_fields = ('application_id', 'citizen__username', 'citizen__citizen_profile__full_name')
    readonly_fields = ('application_id', 'submitted_at', 'updated_at')


admin.site.register(CitizenProfile)
admin.site.register(Notification)
