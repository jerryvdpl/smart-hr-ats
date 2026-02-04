from django.contrib import admin
from .models import Resume


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ('candidate', 'original_filename', 'experience_years', 'uploaded_at')
    list_filter = ('uploaded_at',)
    search_fields = ('candidate__first_name', 'candidate__last_name', 'original_filename')
    readonly_fields = ('uploaded_at',)
    date_hierarchy = 'uploaded_at'
