from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class Employee(models.Model):
    """Employee model for hired candidates"""
    
    EMPLOYMENT_STATUS_CHOICES = (
        ('ACTIVE', 'Active'),
        ('ON_LEAVE', 'On Leave'),
        ('PROBATION', 'Probation'),
        ('TERMINATED', 'Terminated'),
        ('RESIGNED', 'Resigned'),
    )
    
    # Link to original candidate data
    candidate = models.OneToOneField(
        'candidates.Candidate',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employee_record'
    )
    
    # Link to original application
    application = models.OneToOneField(
        'candidates.Application',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employee_record'
    )
    
    # Employee information (copied from candidate for independent record)
    employee_id = models.CharField(max_length=50, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    
    # Job details
    job_title = models.CharField(max_length=200)
    department = models.ForeignKey(
        'Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees'
    )
    department_name = models.CharField(max_length=100, blank=True)  # Backup if no FK
    
    # Manager
    manager = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='direct_reports'
    )
    
    # Employment details
    employment_type = models.CharField(max_length=20, default='FULL_TIME', choices=(
        ('FULL_TIME', 'Full Time'),
        ('PART_TIME', 'Part Time'),
        ('CONTRACT', 'Contract'),
        ('INTERNSHIP', 'Internship'),
    ))
    employment_status = models.CharField(max_length=20, choices=EMPLOYMENT_STATUS_CHOICES, default='PROBATION')
    
    # Dates
    hire_date = models.DateField()
    start_date = models.DateField(null=True, blank=True)
    probation_end_date = models.DateField(null=True, blank=True)
    termination_date = models.DateField(null=True, blank=True)
    
    # Compensation
    salary = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    salary_currency = models.CharField(max_length=10, default='USD')
    
    # Location
    work_location = models.CharField(max_length=200, blank=True)
    is_remote = models.BooleanField(default=False)
    
    # Additional info
    notes = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees_created'
    )
    
    class Meta:
        ordering = ['-hire_date', 'last_name', 'first_name']
        verbose_name = 'Employee'
        verbose_name_plural = 'Employees'
    
    def __str__(self):
        return f"{self.employee_id} - {self.full_name}"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @classmethod
    def generate_employee_id(cls):
        """Generate a unique employee ID"""
        import random
        import string
        prefix = "EMP"
        year = timezone.now().strftime("%y")
        
        # Get the last employee number this year
        last_employee = cls.objects.filter(
            employee_id__startswith=f"{prefix}{year}"
        ).order_by('-employee_id').first()
        
        if last_employee:
            try:
                last_num = int(last_employee.employee_id[-4:])
                new_num = last_num + 1
            except ValueError:
                new_num = 1
        else:
            new_num = 1
        
        return f"{prefix}{year}{new_num:04d}"
    
    @classmethod
    def create_from_application(cls, application, hire_date=None, created_by=None, **extra_fields):
        """
        Create an Employee from a hired Application.
        Also cleans up the application and related interviews.
        """
        from candidates.models import Interview
        
        candidate = application.candidate
        job = application.job
        
        # Generate employee ID
        employee_id = cls.generate_employee_id()
        
        # Get or match department
        department = None
        department_name = job.department
        if job.department_ref:
            department = job.department_ref
        else:
            # Try to find matching department
            from core.models import Department
            dept = Department.objects.filter(name__iexact=job.department).first()
            if dept:
                department = dept
        
        # Create employee
        employee = cls.objects.create(
            candidate=candidate,
            application=application,
            employee_id=employee_id,
            first_name=candidate.first_name,
            last_name=candidate.last_name,
            email=candidate.email,
            phone=candidate.phone or '',
            job_title=job.title,
            department=department,
            department_name=department_name,
            employment_type=job.job_type,
            hire_date=hire_date or timezone.now().date(),
            work_location=job.location,
            salary=job.salary_min,  # Default to minimum, can be updated
            created_by=created_by,
            **extra_fields
        )
        
        # Set probation end date (default 90 days)
        from datetime import timedelta
        employee.probation_end_date = employee.hire_date + timedelta(days=90)
        employee.save()
        
        # Delete related interviews
        Interview.objects.filter(application=application).delete()
        
        # Mark application as archived (keep for records but flag it)
        application.status = 'HIRED'
        application.hired_at = timezone.now()
        application.save()
        
        return employee


class SystemSettings(models.Model):
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField()
    description = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'System Settings'
    
    def __str__(self):
        return self.key
    
    @classmethod
    def get_setting(cls, key, default=None):
        """Get a setting value by key"""
        try:
            return cls.objects.get(key=key).value
        except cls.DoesNotExist:
            return default
    
    @classmethod
    def set_setting(cls, key, value, description=''):
        """Set or create a setting"""
        obj, created = cls.objects.update_or_create(
            key=key,
            defaults={'value': value, 'description': description}
        )
        return obj


class Department(models.Model):
    """Company departments for organizing jobs and users"""
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True, help_text="Short code for department")
    description = models.TextField(blank=True)
    head = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='headed_departments'
    )
    parent = models.ForeignKey(
        'self', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='sub_departments'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'Department'
        verbose_name_plural = 'Departments'
    
    def __str__(self):
        return f"{self.name} ({self.code})"
    
    @property
    def user_count(self):
        return self.users.count()
    
    @property
    def job_count(self):
        """Count jobs linked via ForeignKey OR matching department name"""
        from jobs.models import Job
        # Count jobs linked by ForeignKey
        fk_count = self.jobs.filter(is_active=True).count()
        # Also count jobs that match by department name (text field) but aren't linked
        name_count = Job.objects.filter(
            is_active=True,
            department__iexact=self.name,
            department_ref__isnull=True
        ).count()
        return fk_count + name_count


class CompanyProfile(models.Model):
    """Company profile and branding settings"""
    name = models.CharField(max_length=200)
    logo = models.ImageField(upload_to='company/', blank=True, null=True)
    favicon = models.ImageField(upload_to='company/', blank=True, null=True)
    tagline = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    
    # Contact info
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    website = models.URLField(blank=True)
    address = models.TextField(blank=True)
    
    # Social links
    linkedin = models.URLField(blank=True)
    twitter = models.URLField(blank=True)
    facebook = models.URLField(blank=True)
    
    # Branding
    primary_color = models.CharField(max_length=20, default='#667eea')
    secondary_color = models.CharField(max_length=20, default='#764ba2')
    
    # Settings
    timezone = models.CharField(max_length=50, default='UTC')
    date_format = models.CharField(max_length=50, default='%Y-%m-%d')
    time_format = models.CharField(max_length=50, default='%H:%M')
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Company Profile'
        verbose_name_plural = 'Company Profile'
    
    def __str__(self):
        return self.name
    
    @classmethod
    def get_profile(cls):
        """Get or create the company profile"""
        obj, created = cls.objects.get_or_create(pk=1, defaults={'name': 'Smart HR ATS'})
        return obj


class Notification(models.Model):
    TYPE_CHOICES = (
        ('INFO', 'Information'),
        ('SUCCESS', 'Success'),
        ('WARNING', 'Warning'),
        ('ERROR', 'Error'),
        ('APPLICATION', 'New Application'),
        ('STAGE_CHANGE', 'Stage Change'),
        ('INTERVIEW', 'Interview'),
        ('MESSAGE', 'Message'),
    )
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='INFO')
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=500, blank=True, help_text="URL to navigate to")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.user}"
    
    @classmethod
    def create_notification(cls, user, title, message, notification_type='INFO', link=''):
        """Helper to create a notification"""
        return cls.objects.create(
            user=user,
            title=title,
            message=message,
            notification_type=notification_type,
            link=link
        )


class AuditLog(models.Model):
    """Audit log for tracking important actions"""
    ACTION_CHOICES = (
        ('CREATE', 'Created'),
        ('UPDATE', 'Updated'),
        ('DELETE', 'Deleted'),
        ('LOGIN', 'Logged In'),
        ('LOGOUT', 'Logged Out'),
        ('VIEW', 'Viewed'),
        ('EXPORT', 'Exported'),
        ('IMPORT', 'Imported'),
        ('STAGE_CHANGE', 'Stage Changed'),
        ('OTHER', 'Other'),
    )
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True,
        related_name='audit_logs'
    )
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    model_name = models.CharField(max_length=100, blank=True)
    object_id = models.CharField(max_length=100, blank=True)
    object_repr = models.CharField(max_length=200, blank=True)
    changes = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'
    
    def __str__(self):
        return f"{self.user} - {self.action} - {self.model_name}"
    
    @classmethod
    def log_action(cls, user, action, model_name='', object_id='', object_repr='', 
                   changes=None, ip_address=None, user_agent=''):
        """Create an audit log entry"""
        return cls.objects.create(
            user=user,
            action=action,
            model_name=model_name,
            object_id=str(object_id),
            object_repr=object_repr[:200] if object_repr else '',
            changes=changes or {},
            ip_address=ip_address,
            user_agent=user_agent
        )

