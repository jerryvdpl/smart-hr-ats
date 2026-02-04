from django.db import models
from django.conf import settings
from jobs.models import Job


class JobAnalytics(models.Model):
    job = models.OneToOneField(Job, on_delete=models.CASCADE, related_name='analytics')
    views_count = models.PositiveIntegerField(default=0)
    applications_count = models.PositiveIntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Job Analytics'
    
    def __str__(self):
        return f"Analytics for {self.job}"


class ActivityLog(models.Model):
    ACTION_CHOICES = (
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('VIEW', 'View'),
        ('STATUS_CHANGE', 'Status Change'),
    )
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    model_name = models.CharField(max_length=100)
    object_id = models.PositiveIntegerField()
    details = models.JSONField(default=dict, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.user} - {self.action} - {self.model_name}"


class ScheduledReport(models.Model):
    """Scheduled report configuration for automated report generation"""
    FREQUENCY_CHOICES = (
        ('DAILY', 'Daily'),
        ('WEEKLY', 'Weekly'),
        ('MONTHLY', 'Monthly'),
    )
    
    FORMAT_CHOICES = (
        ('CSV', 'CSV'),
        ('JSON', 'JSON'),
        ('PDF', 'PDF'),
    )
    
    REPORT_TYPE_CHOICES = (
        ('HIRING_SUMMARY', 'Hiring Summary'),
        ('APPLICATION_FUNNEL', 'Application Funnel'),
        ('SKILL_TRENDS', 'Skill Trends'),
        ('HIRING_VELOCITY', 'Hiring Velocity'),
        ('JOB_PERFORMANCE', 'Job Performance'),
        ('COMPREHENSIVE', 'Comprehensive Report'),
    )
    
    name = models.CharField(max_length=200)
    report_type = models.CharField(max_length=30, choices=REPORT_TYPE_CHOICES)
    frequency = models.CharField(max_length=10, choices=FREQUENCY_CHOICES, default='WEEKLY')
    format = models.CharField(max_length=10, choices=FORMAT_CHOICES, default='CSV')
    
    # Recipients
    recipients = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='scheduled_reports')
    email_recipients = models.TextField(blank=True, help_text="Comma-separated email addresses")
    
    # Filters
    include_all_jobs = models.BooleanField(default=True)
    jobs = models.ManyToManyField(Job, blank=True, related_name='scheduled_reports')
    date_range_days = models.PositiveIntegerField(default=30, help_text="Include data from last N days")
    
    # Scheduling
    is_active = models.BooleanField(default=True)
    last_run = models.DateTimeField(null=True, blank=True)
    next_run = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_scheduled_reports'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.get_frequency_display()})"
    
    def get_recipient_emails(self):
        """Get all recipient emails"""
        emails = list(self.recipients.values_list('email', flat=True))
        if self.email_recipients:
            emails.extend([e.strip() for e in self.email_recipients.split(',') if e.strip()])
        return list(set(emails))


class ReportExport(models.Model):
    """Track generated report exports"""
    FORMAT_CHOICES = (
        ('CSV', 'CSV'),
        ('JSON', 'JSON'),
        ('PDF', 'PDF'),
    )
    
    REPORT_TYPE_CHOICES = (
        ('HIRING_SUMMARY', 'Hiring Summary'),
        ('APPLICATION_FUNNEL', 'Application Funnel'),
        ('SKILL_TRENDS', 'Skill Trends'),
        ('HIRING_VELOCITY', 'Hiring Velocity'),
        ('JOB_PERFORMANCE', 'Job Performance'),
        ('APPLICATIONS', 'Applications Export'),
        ('CANDIDATES', 'Candidates Export'),
        ('COMPREHENSIVE', 'Comprehensive Report'),
    )
    
    report_type = models.CharField(max_length=30, choices=REPORT_TYPE_CHOICES)
    format = models.CharField(max_length=10, choices=FORMAT_CHOICES)
    file_path = models.CharField(max_length=500)
    file_size = models.PositiveIntegerField(default=0)
    
    # Filters used
    date_from = models.DateField(null=True, blank=True)
    date_to = models.DateField(null=True, blank=True)
    job = models.ForeignKey(Job, on_delete=models.SET_NULL, null=True, blank=True)
    parameters = models.JSONField(default=dict, blank=True)
    
    # Scheduled report reference
    scheduled_report = models.ForeignKey(
        ScheduledReport,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='exports'
    )
    
    # Metadata
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_report_type_display()} - {self.format} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
