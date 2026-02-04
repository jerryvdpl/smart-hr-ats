from django.contrib import admin
from .models import Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'department', 'location', 'status', 'created_by', 'created_at')
    list_filter = ('status', 'department', 'created_at')
    search_fields = ('title', 'description', 'requirements')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'
