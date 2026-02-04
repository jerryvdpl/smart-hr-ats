# accounts/views.py

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from jobs.models import Job
from candidates.models import Candidate, Application
from .models import User


def custom_login(request):
    if request.user.is_authenticated:
        if request.user.role == 'ADMIN':
            return redirect('admin_dashboard')
        return redirect('hr_dashboard')
    
    if request.method == 'POST':
        user = authenticate(
            request,
            username=request.POST.get('username'),
            password=request.POST.get('password')
        )

        if user is not None:
            login(request, user)

            # ROLE-BASED REDIRECT
            if user.role == 'ADMIN':
                return redirect('admin_dashboard')
            else:
                return redirect('hr_dashboard')

        return render(request, 'accounts/login.html', {
            'error': 'Invalid username or password'
        })

    return render(request, 'accounts/login.html')


def custom_logout(request):
    logout(request)
    return redirect('login')


@login_required
def admin_dashboard(request):
    if request.user.role != 'ADMIN':
        return redirect('hr_dashboard')
    
    context = {
        'total_jobs': Job.objects.count(),
        'open_jobs': Job.objects.filter(status='OPEN').count(),
        'total_candidates': Candidate.objects.count(),
        'total_applications': Application.objects.count(),
        'recent_applications': Application.objects.select_related('candidate', 'job')[:5],
        'recent_jobs': Job.objects.all()[:5],
    }
    return render(request, 'accounts/admin_dashboard.html', context)


@login_required
def hr_dashboard(request):
    context = {
        'open_jobs': Job.objects.filter(status='OPEN').count(),
        'my_jobs': Job.objects.filter(created_by=request.user) if hasattr(request.user, 'jobs_created') else [],
        'pending_applications': Application.objects.filter(status__in=['NEW', 'SCREENING']).count(),
        'recent_applications': Application.objects.select_related('candidate', 'job')[:10],
    }
    return render(request, 'accounts/hr_dashboard.html', context)


# ========== USER MANAGEMENT (Admin Only) ==========

@login_required
def user_list(request):
    if request.user.role != 'ADMIN':
        return redirect('hr_dashboard')
    
    users = User.objects.all().order_by('-date_joined')
    return render(request, 'accounts/user_list.html', {'users': users})


@login_required
def user_create(request):
    if request.user.role != 'ADMIN':
        return redirect('hr_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        role = request.POST.get('role', 'HR')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
            return render(request, 'accounts/user_form.html', {'roles': User.ROLE_CHOICES})
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists')
            return render(request, 'accounts/user_form.html', {'roles': User.ROLE_CHOICES})
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            first_name=first_name,
            last_name=last_name
        )
        messages.success(request, f'User "{username}" created successfully!')
        return redirect('user_list')
    
    return render(request, 'accounts/user_form.html', {'roles': User.ROLE_CHOICES})


@login_required
def user_edit(request, pk):
    if request.user.role != 'ADMIN':
        return redirect('hr_dashboard')
    
    user = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        user.username = request.POST.get('username')
        user.email = request.POST.get('email')
        user.role = request.POST.get('role', 'HR')
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.is_active = request.POST.get('is_active') == 'on'
        
        new_password = request.POST.get('password')
        if new_password:
            user.set_password(new_password)
        
        user.save()
        messages.success(request, f'User "{user.username}" updated successfully!')
        return redirect('user_list')
    
    return render(request, 'accounts/user_form.html', {
        'user_obj': user,
        'roles': User.ROLE_CHOICES,
        'edit_mode': True
    })


@login_required
def user_delete(request, pk):
    if request.user.role != 'ADMIN':
        return redirect('hr_dashboard')
    
    user = get_object_or_404(User, pk=pk)
    
    if user == request.user:
        messages.error(request, "You cannot delete your own account!")
        return redirect('user_list')
    
    if request.method == 'POST':
        username = user.username
        user.delete()
        messages.success(request, f'User "{username}" deleted successfully!')
        return redirect('user_list')
    
    return render(request, 'accounts/user_confirm_delete.html', {'user_obj': user})


# ========== USER PROFILE ==========

@login_required
def user_profile(request):
    """View and edit current user's profile"""
    user = request.user
    
    if request.method == 'POST':
        # Update basic info
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.phone = request.POST.get('phone', '')
        
        # Handle email update
        new_email = request.POST.get('email', '').strip()
        if new_email and new_email != user.email:
            # Check if email is already in use by another user
            if User.objects.filter(email=new_email).exclude(pk=user.pk).exists():
                messages.error(request, 'This email address is already in use.')
                return render(request, 'accounts/profile.html', {'user_obj': user})
            user.email = new_email
        
        # Handle password change
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if new_password:
            if not current_password:
                messages.error(request, 'Please enter your current password to change it.')
                return render(request, 'accounts/profile.html', {'user_obj': user})
            
            if not user.check_password(current_password):
                messages.error(request, 'Current password is incorrect.')
                return render(request, 'accounts/profile.html', {'user_obj': user})
            
            if new_password != confirm_password:
                messages.error(request, 'New passwords do not match.')
                return render(request, 'accounts/profile.html', {'user_obj': user})
            
            if len(new_password) < 8:
                messages.error(request, 'Password must be at least 8 characters long.')
                return render(request, 'accounts/profile.html', {'user_obj': user})
            
            user.set_password(new_password)
        
        # Handle avatar upload
        if 'avatar' in request.FILES:
            user.avatar = request.FILES['avatar']
        
        user.save()
        messages.success(request, 'Profile updated successfully!')
        
        # Re-authenticate if password was changed
        if new_password:
            from django.contrib.auth import update_session_auth_hash
            update_session_auth_hash(request, user)
        
        return redirect('user_profile')
    
    return render(request, 'accounts/profile.html', {'user_obj': user})
