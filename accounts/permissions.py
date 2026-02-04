"""
Role-Based Access Control (RBAC) for Smart HR ATS.

This module provides permission decorators and utilities for securing views
based on user roles and granular permissions.

Role Hierarchy (highest to lowest):
    ADMIN (5) → Full system access
    HR (4) → Manage jobs, candidates, employees
    RECRUITER (3) → Job posting, candidate sourcing
    HIRING_MANAGER (2) → Review candidates, interview feedback
    VIEWER (1) → Read-only access

Permission Types:
    - create_jobs: Create new job postings
    - edit_jobs: Modify existing jobs
    - delete_jobs: Remove job postings
    - manage_candidates: Full candidate/application access
    - view_analytics: Access reports and dashboards
    - manage_users: User administration
    - manage_settings: System configuration
    - view_employees: View employee list
    - manage_employees: Edit/terminate employees

Decorators:
    @login_required_with_role('ADMIN', 'HR') - Require specific roles
    @permission_required('manage_users') - Require specific permission
    @admin_required - Require ADMIN role
    @api_permission_required('manage_candidates') - For API views

Usage Example:
    from accounts.permissions import permission_required
    
    @login_required
    @permission_required('manage_candidates')
    def candidate_list(request):
        ...
"""
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.http import HttpResponseForbidden, JsonResponse
from django.core.exceptions import PermissionDenied
import secrets


# =============================================================================
# PERMISSION CONSTANTS
# =============================================================================

# Map of permission codes to human-readable descriptions
PERMISSIONS = {
    'create_jobs': 'Create job postings',
    'edit_jobs': 'Edit job postings',
    'delete_jobs': 'Delete job postings',
    'manage_candidates': 'Manage candidates and applications',
    'view_analytics': 'View analytics and reports',
    'manage_users': 'Manage users and roles',
    'manage_settings': 'Manage company settings',
    'view_employees': 'View employee list and details',
    'manage_employees': 'Manage employees (edit, terminate)',
}

# Role hierarchy for permission inheritance
# Higher number = more permissions
ROLE_HIERARCHY = {
    'ADMIN': 5,
    'HR': 4,
    'RECRUITER': 3,
    'HIRING_MANAGER': 2,
    'VIEWER': 1,
}


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_client_ip(request):
    """
    Extract client IP from request headers.
    
    Handles X-Forwarded-For header for proxied requests.
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def generate_api_token():
    """Generate a cryptographically secure API token (32 bytes, URL-safe)"""
    return secrets.token_urlsafe(32)


# =============================================================================
# VIEW DECORATORS
# =============================================================================

def login_required_with_role(*allowed_roles):
    """
    Decorator to require login and specific roles.
    
    Args:
        *allowed_roles: Role names that can access the view
        
    Usage:
        @login_required_with_role('ADMIN', 'HR')
        def admin_view(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.error(request, 'Please login to access this page.')
                return redirect('login')
            
            if allowed_roles and request.user.role not in allowed_roles:
                messages.error(request, 'You do not have permission to access this page.')
                return redirect('hr_dashboard')
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def permission_required(permission_name, redirect_url='hr_dashboard'):
    """
    Decorator to check specific permission before allowing access.
    
    Args:
        permission_name: Permission code to check (e.g., 'manage_users')
        redirect_url: URL to redirect if permission denied
        
    Usage:
        @permission_required('manage_users')
        def user_management(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.error(request, 'Please login to access this page.')
                return redirect('login')
            
            if not request.user.has_permission(permission_name):
                messages.error(request, f'You do not have permission: {PERMISSIONS.get(permission_name, permission_name)}')
                return redirect(redirect_url)
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def admin_required(view_func):
    """
    Decorator to require ADMIN role.
    
    Shorthand for @login_required_with_role('ADMIN')
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'Please login to access this page.')
            return redirect('login')
        
        if request.user.role != 'ADMIN':
            messages.error(request, 'Admin access required.')
            return redirect('hr_dashboard')
        
        return view_func(request, *args, **kwargs)
    return wrapper


def hr_or_above_required(view_func):
    """Decorator to require HR role or higher"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'Please login to access this page.')
            return redirect('login')
        
        user_level = ROLE_HIERARCHY.get(request.user.role, 0)
        required_level = ROLE_HIERARCHY.get('HR', 4)
        
        if user_level < required_level:
            messages.error(request, 'HR access or higher required.')
            return redirect('hr_dashboard')
        
        return view_func(request, *args, **kwargs)
    return wrapper


def role_hierarchy_required(min_role):
    """
    Decorator to require minimum role level.
    Usage: @role_hierarchy_required('RECRUITER')
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.error(request, 'Please login to access this page.')
                return redirect('login')
            
            user_level = ROLE_HIERARCHY.get(request.user.role, 0)
            required_level = ROLE_HIERARCHY.get(min_role, 0)
            
            if user_level < required_level:
                messages.error(request, f'{min_role} access or higher required.')
                return redirect('hr_dashboard')
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


# ============================================
# API Permission Classes (for DRF)
# ============================================

class BasePermission:
    """Base permission class for API views"""
    
    def has_permission(self, request, view):
        return True
    
    def has_object_permission(self, request, view, obj):
        return True


class IsAuthenticated(BasePermission):
    """Require authenticated user"""
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated


class IsAdmin(BasePermission):
    """Require admin role"""
    
    def has_permission(self, request, view):
        return (request.user and 
                request.user.is_authenticated and 
                request.user.role == 'ADMIN')


class IsHROrAbove(BasePermission):
    """Require HR role or higher"""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        user_level = ROLE_HIERARCHY.get(request.user.role, 0)
        return user_level >= ROLE_HIERARCHY.get('HR', 4)


class HasPermission(BasePermission):
    """Check for specific permission"""
    permission_name = None
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if not self.permission_name:
            return True
        return request.user.has_permission(self.permission_name)


class CanManageUsers(HasPermission):
    permission_name = 'manage_users'


class CanManageSettings(HasPermission):
    permission_name = 'manage_settings'


class CanManageCandidates(HasPermission):
    permission_name = 'manage_candidates'


class CanViewAnalytics(HasPermission):
    permission_name = 'view_analytics'


class CanCreateJobs(HasPermission):
    permission_name = 'create_jobs'


class CanEditJobs(HasPermission):
    permission_name = 'edit_jobs'


class CanDeleteJobs(HasPermission):
    permission_name = 'delete_jobs'


# ============================================
# Template Context Processors
# ============================================

def permissions_context(request):
    """Add user permissions to template context"""
    if not request.user.is_authenticated:
        return {'user_permissions': {}}
    
    return {
        'user_permissions': {
            'can_create_jobs': request.user.has_permission('create_jobs'),
            'can_edit_jobs': request.user.has_permission('edit_jobs'),
            'can_delete_jobs': request.user.has_permission('delete_jobs'),
            'can_manage_candidates': request.user.has_permission('manage_candidates'),
            'can_view_analytics': request.user.has_permission('view_analytics'),
            'can_manage_users': request.user.has_permission('manage_users'),
            'can_manage_settings': request.user.has_permission('manage_settings'),
        },
        'is_admin': request.user.role == 'ADMIN',
        'is_hr': request.user.role == 'HR',
        'user_role': request.user.role,
    }


# ============================================
# Utility Functions
# ============================================

def check_permission(user, permission_name):
    """Check if user has a specific permission"""
    if not user.is_authenticated:
        return False
    return user.has_permission(permission_name)


def get_user_permissions(user):
    """Get all permissions for a user"""
    if not user.is_authenticated:
        return {}
    
    return {
        perm: user.has_permission(perm)
        for perm in PERMISSIONS.keys()
    }


def filter_queryset_by_permission(queryset, user, owner_field='created_by'):
    """
    Filter queryset based on user's role.
    Admin sees all, others see only their own items.
    """
    if user.role == 'ADMIN':
        return queryset
    
    if hasattr(queryset.model, owner_field):
        return queryset.filter(**{owner_field: user})
    
    return queryset
