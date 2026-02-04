from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import (
    Notification, Department, 
    CompanyProfile, SystemSettings, AuditLog, Employee
)
from accounts.permissions import permission_required, admin_required


def landing(request):
    """Landing page view - shows landing page for anonymous users, redirects authenticated users"""
    if request.user.is_authenticated:
        if request.user.role == 'ADMIN':
            return redirect('admin_dashboard')
        return redirect('hr_dashboard')
    return render(request, 'core/landing.html')


def home(request):
    """Home redirect - for authenticated users goes to dashboard, otherwise to landing"""
    if request.user.is_authenticated:
        if request.user.role == 'ADMIN':
            return redirect('admin_dashboard')
        return redirect('hr_dashboard')
    return redirect('landing')


@login_required
def notifications_list(request):
    notifications = request.user.notifications.all()
    unread_count = notifications.filter(is_read=False).count()
    return render(request, 'core/notifications.html', {
        'notifications': notifications,
        'unread_count': unread_count
    })


@login_required
def notification_mark_read(request, pk):
    notification = Notification.objects.filter(pk=pk, user=request.user).first()
    if notification:
        notification.is_read = True
        notification.save()
    return redirect('notifications_list')


@login_required
def notifications_mark_all_read(request):
    request.user.notifications.update(is_read=True)
    return redirect('notifications_list')


# ============================================
# Company Settings Views
# ============================================

@login_required
@permission_required('manage_settings')
def settings_dashboard(request):
    """Main settings dashboard"""
    departments = Department.objects.filter(is_active=True)
    company_profile = CompanyProfile.get_profile()
    
    return render(request, 'core/settings/dashboard.html', {
        'departments': departments,
        'company_profile': company_profile,
    })


# ============================================
# Department Management
# ============================================

@login_required
@permission_required('manage_settings')
def department_list(request):
    """List all departments"""
    departments = Department.objects.all()
    return render(request, 'core/settings/department_list.html', {
        'departments': departments
    })


@login_required
@permission_required('manage_settings')
def department_create(request):
    """Create a new department"""
    from accounts.models import User
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        description = request.POST.get('description', '')
        head_id = request.POST.get('head')
        parent_id = request.POST.get('parent')
        
        if not name or not code:
            messages.error(request, 'Name and code are required.')
            return redirect('department_create')
        
        if Department.objects.filter(code=code).exists():
            messages.error(request, 'A department with this code already exists.')
            return redirect('department_create')
        
        department = Department.objects.create(
            name=name,
            code=code.upper(),
            description=description,
            head_id=head_id if head_id else None,
            parent_id=parent_id if parent_id else None
        )
        
        AuditLog.log_action(
            user=request.user,
            action='CREATE',
            model_name='Department',
            object_id=department.id,
            object_repr=str(department)
        )
        
        messages.success(request, f'Department "{name}" created successfully.')
        return redirect('department_list')
    
    users = User.objects.filter(is_active=True)
    departments = Department.objects.filter(is_active=True)
    
    return render(request, 'core/settings/department_form.html', {
        'users': users,
        'departments': departments,
        'action': 'Create'
    })


@login_required
@permission_required('manage_settings')
def department_edit(request, pk):
    """Edit a department"""
    from accounts.models import User
    
    department = get_object_or_404(Department, pk=pk)
    
    if request.method == 'POST':
        department.name = request.POST.get('name')
        department.code = request.POST.get('code', '').upper()
        department.description = request.POST.get('description', '')
        department.is_active = request.POST.get('is_active') == 'on'
        
        head_id = request.POST.get('head')
        parent_id = request.POST.get('parent')
        
        department.head_id = head_id if head_id else None
        department.parent_id = parent_id if parent_id and int(parent_id) != pk else None
        
        department.save()
        
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Department',
            object_id=department.id,
            object_repr=str(department)
        )
        
        messages.success(request, f'Department "{department.name}" updated successfully.')
        return redirect('department_list')
    
    users = User.objects.filter(is_active=True)
    departments = Department.objects.filter(is_active=True).exclude(pk=pk)
    
    return render(request, 'core/settings/department_form.html', {
        'department': department,
        'users': users,
        'departments': departments,
        'action': 'Edit'
    })


@login_required
@permission_required('manage_settings')
def department_delete(request, pk):
    """Delete a department"""
    department = get_object_or_404(Department, pk=pk)
    
    if request.method == 'POST':
        name = department.name
        department.delete()
        
        AuditLog.log_action(
            user=request.user,
            action='DELETE',
            model_name='Department',
            object_repr=name
        )
        
        messages.success(request, f'Department "{name}" deleted successfully.')
        return redirect('department_list')
    
    return render(request, 'core/settings/department_confirm_delete.html', {
        'department': department
    })


# ============================================
# Company Profile Management
# ============================================

@login_required
@permission_required('manage_settings')
def company_profile(request):
    """Edit company profile"""
    profile = CompanyProfile.get_profile()
    
    if request.method == 'POST':
        profile.name = request.POST.get('name', profile.name)
        profile.tagline = request.POST.get('tagline', '')
        profile.description = request.POST.get('description', '')
        profile.email = request.POST.get('email', '')
        profile.phone = request.POST.get('phone', '')
        profile.website = request.POST.get('website', '')
        profile.address = request.POST.get('address', '')
        profile.linkedin = request.POST.get('linkedin', '')
        profile.twitter = request.POST.get('twitter', '')
        profile.facebook = request.POST.get('facebook', '')
        profile.primary_color = request.POST.get('primary_color', '#667eea')
        profile.secondary_color = request.POST.get('secondary_color', '#764ba2')
        profile.timezone = request.POST.get('timezone', 'UTC')
        
        if 'logo' in request.FILES:
            profile.logo = request.FILES['logo']
        
        if 'favicon' in request.FILES:
            profile.favicon = request.FILES['favicon']
        
        profile.save()
        
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='CompanyProfile',
            object_repr=profile.name
        )
        
        messages.success(request, 'Company profile updated successfully.')
        return redirect('company_profile')
    
    return render(request, 'core/settings/company_profile.html', {
        'profile': profile
    })


# ============================================
# Audit Log View
# ============================================

@login_required
@admin_required
def audit_log_list(request):
    """View audit logs"""
    logs = AuditLog.objects.select_related('user').all()[:200]
    return render(request, 'core/settings/audit_log.html', {
        'logs': logs
    })


# ============================================
# Employee Management Views
# ============================================

@login_required
@permission_required('view_employees')
def employee_list(request):
    """List all employees"""
    from django.core.paginator import Paginator
    from django.db.models import Q
    from .models import Employee
    
    employees = Employee.objects.select_related('department', 'manager').all()
    
    # Search
    search = request.GET.get('search', '')
    if search:
        employees = employees.filter(
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(email__icontains=search) |
            Q(employee_id__icontains=search) |
            Q(job_title__icontains=search)
        )
    
    # Filter by status
    status = request.GET.get('status', '')
    if status:
        employees = employees.filter(employment_status=status)
    
    # Filter by department
    department = request.GET.get('department', '')
    if department:
        employees = employees.filter(department_id=department)
    
    # Pagination
    paginator = Paginator(employees, 20)
    page = request.GET.get('page', 1)
    employees = paginator.get_page(page)
    
    # Stats
    total_employees = Employee.objects.count()
    active_employees = Employee.objects.filter(employment_status='ACTIVE').count()
    on_probation = Employee.objects.filter(employment_status='PROBATION').count()
    
    return render(request, 'core/employees/employee_list.html', {
        'employees': employees,
        'total_employees': total_employees,
        'active_employees': active_employees,
        'on_probation': on_probation,
        'departments': Department.objects.filter(is_active=True),
        'status_choices': Employee.EMPLOYMENT_STATUS_CHOICES,
        'search': search,
        'selected_status': status,
        'selected_department': department,
    })


@login_required
@permission_required('view_employees')
def employee_detail(request, pk):
    """View employee details"""
    from .models import Employee
    
    employee = get_object_or_404(
        Employee.objects.select_related('department', 'manager', 'candidate', 'application__job'),
        pk=pk
    )
    
    return render(request, 'core/employees/employee_detail.html', {
        'employee': employee,
    })


@login_required
@permission_required('manage_employees')
def employee_edit(request, pk):
    """Edit employee details"""
    from .models import Employee
    from datetime import datetime
    
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        employee.first_name = request.POST.get('first_name', employee.first_name)
        employee.last_name = request.POST.get('last_name', employee.last_name)
        employee.email = request.POST.get('email', employee.email)
        employee.phone = request.POST.get('phone', '')
        employee.job_title = request.POST.get('job_title', employee.job_title)
        employee.employment_type = request.POST.get('employment_type', employee.employment_type)
        employee.employment_status = request.POST.get('employment_status', employee.employment_status)
        employee.work_location = request.POST.get('work_location', '')
        employee.is_remote = request.POST.get('is_remote') == 'on'
        employee.notes = request.POST.get('notes', '')
        
        # Salary
        salary = request.POST.get('salary')
        if salary:
            try:
                employee.salary = float(salary)
            except ValueError:
                pass
        
        # Department
        dept_id = request.POST.get('department')
        if dept_id:
            employee.department_id = dept_id
        
        # Manager
        manager_id = request.POST.get('manager')
        if manager_id:
            employee.manager_id = manager_id
        else:
            employee.manager = None
        
        # Dates
        start_date = request.POST.get('start_date')
        if start_date:
            try:
                employee.start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            except ValueError:
                pass
        
        probation_end = request.POST.get('probation_end_date')
        if probation_end:
            try:
                employee.probation_end_date = datetime.strptime(probation_end, '%Y-%m-%d').date()
            except ValueError:
                pass
        
        employee.save()
        
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Employee',
            object_id=employee.pk,
            object_repr=str(employee)
        )
        
        messages.success(request, f'Employee {employee.full_name} updated successfully.')
        return redirect('employee_detail', pk=pk)
    
    return render(request, 'core/employees/employee_edit.html', {
        'employee': employee,
        'departments': Department.objects.filter(is_active=True),
        'employees': Employee.objects.exclude(pk=pk).filter(employment_status__in=['ACTIVE', 'PROBATION']),
        'status_choices': Employee.EMPLOYMENT_STATUS_CHOICES,
    })


@login_required
@permission_required('manage_employees')
def employee_terminate(request, pk):
    """Terminate an employee"""
    from .models import Employee
    from datetime import datetime
    
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        termination_reason = request.POST.get('reason', '')
        termination_date = request.POST.get('termination_date')
        
        if termination_date:
            try:
                employee.termination_date = datetime.strptime(termination_date, '%Y-%m-%d').date()
            except ValueError:
                employee.termination_date = timezone.now().date()
        else:
            employee.termination_date = timezone.now().date()
        
        status = request.POST.get('status', 'TERMINATED')
        employee.employment_status = status
        employee.notes = f"{employee.notes}\n\nTermination reason: {termination_reason}".strip()
        employee.save()
        
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Employee',
            object_id=employee.pk,
            object_repr=f"Terminated: {employee}"
        )
        
        messages.success(request, f'Employee {employee.full_name} has been marked as {employee.get_employment_status_display()}.')
        return redirect('employee_list')
    
    return render(request, 'core/employees/employee_terminate.html', {
        'employee': employee,
    })


@login_required
@permission_required('manage_employees')
def hire_candidate(request, application_pk):
    """Convert a hired application to an employee"""
    from candidates.models import Application
    from .models import Employee
    from datetime import datetime
    
    application = get_object_or_404(Application, pk=application_pk)
    
    # Check if already an employee
    if hasattr(application, 'employee_record') and application.employee_record:
        messages.warning(request, 'This candidate has already been converted to an employee.')
        return redirect('employee_detail', pk=application.employee_record.pk)
    
    if request.method == 'POST':
        hire_date = request.POST.get('hire_date')
        if hire_date:
            try:
                hire_date = datetime.strptime(hire_date, '%Y-%m-%d').date()
            except ValueError:
                hire_date = timezone.now().date()
        else:
            hire_date = timezone.now().date()
        
        start_date = request.POST.get('start_date')
        salary = request.POST.get('salary')
        
        extra_fields = {}
        if start_date:
            try:
                extra_fields['start_date'] = datetime.strptime(start_date, '%Y-%m-%d').date()
            except ValueError:
                pass
        
        if salary:
            try:
                extra_fields['salary'] = float(salary)
            except ValueError:
                pass
        
        notes = request.POST.get('notes', '')
        if notes:
            extra_fields['notes'] = notes
        
        # Create the employee
        employee = Employee.create_from_application(
            application=application,
            hire_date=hire_date,
            created_by=request.user,
            **extra_fields
        )
        
        AuditLog.log_action(
            user=request.user,
            action='CREATE',
            model_name='Employee',
            object_id=employee.pk,
            object_repr=f"Hired: {employee}"
        )
        
        messages.success(request, f'🎉 {employee.full_name} has been successfully added to the employee list!')
        return redirect('employee_detail', pk=employee.pk)
    
    return render(request, 'core/employees/hire_candidate.html', {
        'application': application,
        'candidate': application.candidate,
        'job': application.job,
    })

