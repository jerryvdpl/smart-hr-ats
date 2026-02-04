from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Job, Skill
from core.models import Department, AuditLog
from accounts.permissions import permission_required


@login_required
def job_list(request):
    jobs = Job.objects.select_related('created_by', 'department_ref').prefetch_related('skills')
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        jobs = jobs.filter(status=status)
    
    # Filter by job type
    job_type = request.GET.get('job_type')
    if job_type:
        jobs = jobs.filter(job_type=job_type)
    
    # Filter by experience level
    experience_level = request.GET.get('experience_level')
    if experience_level:
        jobs = jobs.filter(experience_level=experience_level)
    
    # Filter by location
    location = request.GET.get('location')
    if location:
        jobs = jobs.filter(location__icontains=location)
    
    # Filter by department
    department = request.GET.get('department')
    if department:
        jobs = jobs.filter(
            Q(department__icontains=department) |
            Q(department_ref__name__icontains=department)
        )
    
    # Filter by skills
    skills = request.GET.get('skills')
    if skills:
        skill_list = [s.strip().lower() for s in skills.split(',')]
        jobs = jobs.filter(
            Q(skills__name__iregex=r'(' + '|'.join(skill_list) + ')') |
            Q(skills_required__iregex=r'(' + '|'.join(skill_list) + ')')
        ).distinct()
    
    # Search by title/description
    search = request.GET.get('search')
    if search:
        jobs = jobs.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(requirements__icontains=search)
        )
    
    # Get unique values for filters
    all_locations = Job.objects.values_list('location', flat=True).distinct()
    all_departments = Job.objects.values_list('department', flat=True).distinct()
    all_skills = Skill.objects.filter(is_active=True).values_list('name', flat=True)
    
    paginator = Paginator(jobs, 10)
    page = request.GET.get('page')
    jobs = paginator.get_page(page)
    
    return render(request, 'jobs/job_list.html', {
        'jobs': jobs,
        'status_choices': Job.STATUS_CHOICES,
        'job_type_choices': Job.JOB_TYPE_CHOICES,
        'experience_level_choices': Job.EXPERIENCE_LEVEL_CHOICES,
        'all_locations': all_locations,
        'all_departments': all_departments,
        'all_skills': all_skills,
        'current_filters': {
            'status': status,
            'job_type': job_type,
            'experience_level': experience_level,
            'location': location,
            'department': department,
            'skills': skills,
            'search': search,
        }
    })


@login_required
def job_detail(request, pk):
    job = get_object_or_404(
        Job.objects.select_related('created_by', 'department_ref').prefetch_related('skills'),
        pk=pk
    )
    applications = job.applications.select_related('candidate')[:10]
    
    # Increment view count
    job.increment_views()
    
    return render(request, 'jobs/job_detail.html', {
        'job': job,
        'applications': applications
    })


@login_required
@permission_required('create_jobs')
def job_create(request):
    if request.method == 'POST':
        # Get form data
        skills_input = request.POST.get('skills_input', '')
        
        job = Job.objects.create(
            title=request.POST.get('title'),
            description=request.POST.get('description'),
            requirements=request.POST.get('requirements'),
            responsibilities=request.POST.get('responsibilities', ''),
            department=request.POST.get('department'),
            location=request.POST.get('location'),
            job_type=request.POST.get('job_type', 'FULL_TIME'),
            experience_level=request.POST.get('experience_level', 'MID'),
            experience_min=int(request.POST.get('experience_min', 0)),
            experience_max=int(request.POST.get('experience_max')) if request.POST.get('experience_max') else None,
            salary_min=request.POST.get('salary_min') or None,
            salary_max=request.POST.get('salary_max') or None,
            benefits=request.POST.get('benefits', ''),
            nice_to_have=request.POST.get('nice_to_have', ''),
            application_deadline=request.POST.get('application_deadline') or None,
            max_applications=request.POST.get('max_applications') or None,
            status=request.POST.get('status', 'DRAFT'),
            skills_required=skills_input,
            created_by=request.user
        )
        
        # Handle department reference
        dept_ref_id = request.POST.get('department_ref')
        if dept_ref_id:
            job.department_ref_id = dept_ref_id
            job.save()
        
        # Sync skills from text input
        if skills_input:
            job.sync_skills_from_text()
        
        # Log action
        AuditLog.log_action(
            user=request.user,
            action='CREATE',
            model_name='Job',
            object_id=job.id,
            object_repr=job.title
        )
        
        messages.success(request, 'Job created successfully!')
        return redirect('job_detail', pk=job.pk)
    
    departments = Department.objects.filter(is_active=True)
    skills = Skill.objects.filter(is_active=True)
    
    return render(request, 'jobs/job_form.html', {
        'departments': departments,
        'skills': skills,
        'status_choices': Job.STATUS_CHOICES,
        'job_type_choices': Job.JOB_TYPE_CHOICES,
        'experience_level_choices': Job.EXPERIENCE_LEVEL_CHOICES,
    })


@login_required
@permission_required('edit_jobs')
def job_update(request, pk):
    job = get_object_or_404(Job, pk=pk)
    
    if request.method == 'POST':
        job.title = request.POST.get('title')
        job.description = request.POST.get('description')
        job.requirements = request.POST.get('requirements')
        job.responsibilities = request.POST.get('responsibilities', '')
        job.department = request.POST.get('department')
        job.location = request.POST.get('location')
        job.job_type = request.POST.get('job_type', 'FULL_TIME')
        job.experience_level = request.POST.get('experience_level', 'MID')
        job.experience_min = int(request.POST.get('experience_min', 0))
        job.experience_max = int(request.POST.get('experience_max')) if request.POST.get('experience_max') else None
        job.salary_min = request.POST.get('salary_min') or None
        job.salary_max = request.POST.get('salary_max') or None
        job.benefits = request.POST.get('benefits', '')
        job.nice_to_have = request.POST.get('nice_to_have', '')
        job.application_deadline = request.POST.get('application_deadline') or None
        job.max_applications = request.POST.get('max_applications') or None
        job.status = request.POST.get('status')
        
        # Handle skills
        skills_input = request.POST.get('skills_input', '')
        job.skills_required = skills_input
        
        # Handle department reference
        dept_ref_id = request.POST.get('department_ref')
        job.department_ref_id = dept_ref_id if dept_ref_id else None
        
        job.save()
        
        # Sync skills
        if skills_input:
            job.sync_skills_from_text()
        
        # Log action
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Job',
            object_id=job.id,
            object_repr=job.title
        )
        
        messages.success(request, 'Job updated successfully!')
        return redirect('job_detail', pk=job.pk)
    
    departments = Department.objects.filter(is_active=True)
    skills = Skill.objects.filter(is_active=True)
    
    return render(request, 'jobs/job_form.html', {
        'job': job,
        'departments': departments,
        'skills': skills,
        'status_choices': Job.STATUS_CHOICES,
        'job_type_choices': Job.JOB_TYPE_CHOICES,
        'experience_level_choices': Job.EXPERIENCE_LEVEL_CHOICES,
    })


@login_required
@permission_required('delete_jobs')
def job_delete(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if request.method == 'POST':
        title = job.title
        job_id = job.id
        job.delete()
        
        # Log action
        AuditLog.log_action(
            user=request.user,
            action='DELETE',
            model_name='Job',
            object_id=job_id,
            object_repr=title
        )
        
        messages.success(request, 'Job deleted successfully!')
        return redirect('job_list')
    return render(request, 'jobs/job_confirm_delete.html', {'job': job})
