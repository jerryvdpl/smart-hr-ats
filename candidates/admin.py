from django.contrib import admin
from .models import Candidate, Application, Interview, InterviewFeedback, InterviewAutomationRule


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'phone', 'created_at')
    search_fields = ('first_name', 'last_name', 'email')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('candidate', 'job', 'get_status_display_admin', 'applied_at')
    list_filter = ('status', 'applied_at', 'job')
    search_fields = ('candidate__first_name', 'candidate__last_name', 'job__title')
    readonly_fields = ('applied_at', 'updated_at')
    date_hierarchy = 'applied_at'
    
    @admin.display(description='Status')
    def get_status_display_admin(self, obj):
        return obj.get_status_display() if obj.status else 'No Status'


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = ('application', 'interview_type', 'scheduled_at', 'get_status_display_admin', 'round_number')
    list_filter = ('status', 'interview_type', 'scheduled_at')
    search_fields = (
        'application__candidate__first_name',
        'application__candidate__last_name',
        'application__job__title'
    )
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'scheduled_at'
    filter_horizontal = ('additional_interviewers',)
    
    @admin.display(description='Status')
    def get_status_display_admin(self, obj):
        return obj.get_status_display() if obj.status else 'No Status'


@admin.register(InterviewFeedback)
class InterviewFeedbackAdmin(admin.ModelAdmin):
    list_display = ('interview', 'interviewer', 'overall_rating', 'recommendation', 'submitted_at')
    list_filter = ('overall_rating', 'recommendation', 'submitted_at')
    search_fields = (
        'interview__application__candidate__first_name',
        'interview__application__candidate__last_name',
        'interviewer__username'
    )
    readonly_fields = ('submitted_at',)
    date_hierarchy = 'submitted_at'


@admin.register(InterviewAutomationRule)
class InterviewAutomationRuleAdmin(admin.ModelAdmin):
    list_display = ('name', 'trigger_type', 'action_type', 'is_active', 'priority')
    list_filter = ('is_active', 'trigger_type', 'action_type')
    search_fields = ('name', 'description')
    list_editable = ('is_active', 'priority')
