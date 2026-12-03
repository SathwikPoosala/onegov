from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('services/', views.services, name='services'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('services/<slug:slug>/apply/', views.apply, name='apply'),
    path('applications/', views.applications, name='applications'),
    path('applications/<str:application_id>/', views.application_detail, name='application_detail'),
    path('profile/', views.profile, name='profile'),
    path('notifications/', views.notifications, name='notifications'),
    path('staff/', views.staff_dashboard, name='staff_dashboard'),
    path('staff/applications/<str:application_id>/', views.staff_application, name='staff_application'),
    path('api/applications/', views.applications_api, name='applications_api'),
]
