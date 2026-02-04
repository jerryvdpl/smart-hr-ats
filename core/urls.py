from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('home/', views.home, name='home'),
    path('notifications/', views.notifications_list, name='notifications_list'),
    path('notifications/<int:pk>/read/', views.notification_mark_read, name='notification_mark_read'),
    path('notifications/mark-all-read/', views.notifications_mark_all_read, name='notifications_mark_all_read'),
    
    # Settings Dashboard
    path('settings/', views.settings_dashboard, name='settings_dashboard'),
    
    # Department Management
    path('settings/departments/', views.department_list, name='department_list'),
    path('settings/departments/create/', views.department_create, name='department_create'),
    path('settings/departments/<int:pk>/edit/', views.department_edit, name='department_edit'),
    path('settings/departments/<int:pk>/delete/', views.department_delete, name='department_delete'),
    
    # Company Profile
    path('settings/company/', views.company_profile, name='company_profile'),
    
    # Audit Log
    path('settings/audit-log/', views.audit_log_list, name='audit_log_list'),
    
    # Employee Management
    path('employees/', views.employee_list, name='employee_list'),
    path('employees/<int:pk>/', views.employee_detail, name='employee_detail'),
    path('employees/<int:pk>/edit/', views.employee_edit, name='employee_edit'),
    path('employees/<int:pk>/terminate/', views.employee_terminate, name='employee_terminate'),
    path('employees/hire/<int:application_pk>/', views.hire_candidate, name='hire_candidate'),
]
