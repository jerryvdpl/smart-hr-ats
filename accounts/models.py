from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Admin'),
        ('HR', 'HR'),
        ('RECRUITER', 'Recruiter'),
        ('HIRING_MANAGER', 'Hiring Manager'),
        ('VIEWER', 'Viewer'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='HR')
    department = models.ForeignKey(
        'core.Department', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='users'
    )
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    last_activity = models.DateTimeField(null=True, blank=True)
    
    # Permission flags
    can_create_jobs = models.BooleanField(default=True)
    can_edit_jobs = models.BooleanField(default=True)
    can_delete_jobs = models.BooleanField(default=False)
    can_manage_candidates = models.BooleanField(default=True)
    can_view_analytics = models.BooleanField(default=True)
    can_manage_users = models.BooleanField(default=False)
    can_manage_settings = models.BooleanField(default=False)
    can_view_employees = models.BooleanField(default=True)
    can_manage_employees = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role})"
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.username
    
    def update_activity(self):
        self.last_activity = timezone.now()
        self.save(update_fields=['last_activity'])
    
    def has_permission(self, permission):
        """Check if user has a specific permission"""
        if self.role == 'ADMIN':
            return True
        return getattr(self, f'can_{permission}', False)
    
    def save(self, *args, **kwargs):
        # Auto-set permissions based on role
        if self._state.adding or 'role' in (kwargs.get('update_fields') or []):
            self._set_role_permissions()
        super().save(*args, **kwargs)
    
    def _set_role_permissions(self):
        """Set default permissions based on role"""
        role_permissions = {
            'ADMIN': {
                'can_create_jobs': True,
                'can_edit_jobs': True,
                'can_delete_jobs': True,
                'can_manage_candidates': True,
                'can_view_analytics': True,
                'can_manage_users': True,
                'can_manage_settings': True,
                'can_view_employees': True,
                'can_manage_employees': True,
            },
            'HR': {
                'can_create_jobs': True,
                'can_edit_jobs': True,
                'can_delete_jobs': False,
                'can_manage_candidates': True,
                'can_view_analytics': True,
                'can_manage_users': False,
                'can_manage_settings': False,
                'can_view_employees': True,
                'can_manage_employees': True,
            },
            'RECRUITER': {
                'can_create_jobs': True,
                'can_edit_jobs': True,
                'can_delete_jobs': False,
                'can_manage_candidates': True,
                'can_view_analytics': False,
                'can_manage_users': False,
                'can_manage_settings': False,
                'can_view_employees': True,
                'can_manage_employees': False,
            },
            'HIRING_MANAGER': {
                'can_create_jobs': False,
                'can_edit_jobs': False,
                'can_delete_jobs': False,
                'can_manage_candidates': True,
                'can_view_analytics': True,
                'can_manage_users': False,
                'can_manage_settings': False,
                'can_view_employees': True,
                'can_manage_employees': False,
            },
            'VIEWER': {
                'can_create_jobs': False,
                'can_edit_jobs': False,
                'can_delete_jobs': False,
                'can_manage_candidates': False,
                'can_view_analytics': True,
                'can_manage_users': False,
                'can_manage_settings': False,
                'can_view_employees': False,
                'can_manage_employees': False,
            },
        }
        permissions = role_permissions.get(self.role, {})
        for perm, value in permissions.items():
            setattr(self, perm, value)


class APIToken(models.Model):
    """JWT-like API tokens for API authentication"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='api_tokens')
    token = models.CharField(max_length=255, unique=True)
    name = models.CharField(max_length=100, help_text="Token name for identification")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    last_used = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    # Token permissions (can be more restrictive than user permissions)
    permissions = models.JSONField(default=list, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.user.username}"
    
    def is_valid(self):
        """Check if token is still valid"""
        if not self.is_active:
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        return True
    
    def update_last_used(self):
        self.last_used = timezone.now()
        self.save(update_fields=['last_used'])


class LoginAttempt(models.Model):
    """Track login attempts for security"""
    username = models.CharField(max_length=150)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    success = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
    
    @classmethod
    def get_recent_failures(cls, username, minutes=30):
        """Get count of recent failed login attempts"""
        cutoff = timezone.now() - timezone.timedelta(minutes=minutes)
        return cls.objects.filter(
            username=username,
            success=False,
            timestamp__gte=cutoff
        ).count()

