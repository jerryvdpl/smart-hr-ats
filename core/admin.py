from django.contrib import admin
from .models import SystemSettings, Notification, Employee, Department, AuditLog


@admin.register(SystemSettings)
class SystemSettingsAdmin(admin.ModelAdmin):
    list_display = ('key', 'value', 'updated_at')
    search_fields = ('key', 'description')
    readonly_fields = ('updated_at',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'notification_type', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('user__username', 'title', 'message')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('employee_id', 'full_name', 'job_title', 'department', 'employment_status', 'hire_date')
    list_filter = ('employment_status', 'employment_type', 'department', 'hire_date')
    search_fields = ('employee_id', 'first_name', 'last_name', 'email', 'job_title')
    readonly_fields = ('employee_id', 'created_at', 'updated_at')
    date_hierarchy = 'hire_date'
    
    fieldsets = (
        ('Employee Info', {
            'fields': ('employee_id', 'first_name', 'last_name', 'email', 'phone')
        }),
        ('Job Details', {
            'fields': ('job_title', 'department', 'employment_type', 'employment_status', 'manager')
        }),
        ('Dates', {
            'fields': ('hire_date', 'start_date', 'probation_end_date', 'termination_date')
        }),
        ('Compensation', {
            'fields': ('salary', 'salary_currency', 'work_location', 'is_remote')
        }),
        ('Links', {
            'fields': ('candidate', 'application'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('notes', 'created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'head', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name', 'code')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'model_name', 'object_repr', 'timestamp')
    list_filter = ('action', 'model_name', 'timestamp')
    search_fields = ('user__username', 'object_repr')
    readonly_fields = ('user', 'action', 'model_name', 'object_id', 'object_repr', 'changes', 'ip_address', 'user_agent', 'timestamp')
    date_hierarchy = 'timestamp'