from django.contrib import admin
from .models import JobAnalytics, ActivityLog


@admin.register(JobAnalytics)
class JobAnalyticsAdmin(admin.ModelAdmin):
    list_display = ('job', 'views_count', 'applications_count', 'last_updated')
    readonly_fields = ('last_updated',)


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'model_name', 'object_id', 'timestamp')
    list_filter = ('action', 'model_name', 'timestamp')
    search_fields = ('user__username', 'model_name')
    readonly_fields = ('timestamp',)
    date_hierarchy = 'timestamp'
