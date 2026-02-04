from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import models
from django.db.models import Q, Avg, Count
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST, require_http_methods
from django.views.decorators.csrf import csrf_exempt
from .models import Candidate, CandidateTag, Application, Interview, InterviewFeedback, InterviewAutomationRule
from jobs.models import Job
from core.models import Notification, AuditLog
from accounts.models import User
from accounts.permissions import permission_required
from candidates.models import ATSAnalysis

# Bulk interview action view
@login_required
@require_POST
@csrf_exempt
def bulk_interview_action(request):
    action = request.POST.get('bulk_action')
    selected_ids = request.POST.getlist('selected_interviews')
    if not selected_ids:
        messages.error(request, 'No interviews selected.')
        return redirect('interview_list')
    interviews = Interview.objects.filter(pk__in=selected_ids)
    if action == 'move_status':
        # Move all selected interviews to CONFIRMED status
        interviews.update(status='CONFIRMED')
        messages.success(request, f'Status updated for {interviews.count()} interviews.')
    elif action == 'schedule_new':
        # Get unique application IDs from selected interviews
        application_ids = list(interviews.values_list('application_id', flat=True).distinct())
        
        if application_ids:
            # Store in session for bulk scheduling
            request.session['bulk_schedule_ids'] = [str(aid) for aid in application_ids]
            request.session['bulk_schedule_analysis_id'] = None
            request.session.modified = True
            return redirect('bulk_schedule_form')
        else:
            messages.error(request, 'No valid applications found to schedule.')
    else:
        messages.error(request, 'Invalid action.')
    return redirect('interview_list')


# ========== CANDIDATE PORTAL VIEWS ==========

def candidate_login(request):
    """Login view for candidates (separate from HR/Admin login)"""
    if request.session.get('candidate_id'):
        return redirect('candidate_dashboard')
    
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        try:
            candidate = Candidate.objects.get(email=email)
            if candidate.check_password(password):
                request.session['candidate_id'] = candidate.pk
                request.session['candidate_name'] = candidate.full_name
                messages.success(request, f'Welcome back, {candidate.first_name}!')
                return redirect('candidate_dashboard')
            else:
                messages.error(request, 'Invalid email or password')
        except Candidate.DoesNotExist:
            messages.error(request, 'Invalid email or password')
    
    return render(request, 'candidates/candidate_login.html')


def candidate_register(request):
    """Registration view for new candidates"""
    if request.session.get('candidate_id'):
        return redirect('candidate_dashboard')
    
    if request.method == 'POST':
        email = request.POST.get('email')
        
        # Check if email already exists
        if Candidate.objects.filter(email=email).exists():
            messages.error(request, 'An account with this email already exists')
            return render(request, 'candidates/candidate_register.html')
        
        # Create new candidate
        candidate = Candidate(
            first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name'),
            email=email,
            phone=request.POST.get('phone', ''),
        )
        candidate.set_password(request.POST.get('password'))
        candidate.save()
        
        # Auto login after registration
        request.session['candidate_id'] = candidate.pk
        request.session['candidate_name'] = candidate.full_name
        messages.success(request, 'Account created successfully! Welcome to Smart HR ATS.')
        return redirect('candidate_dashboard')
    
    return render(request, 'candidates/candidate_register.html')


def candidate_logout(request):
    """Logout view for candidates"""
    request.session.pop('candidate_id', None)
    request.session.pop('candidate_name', None)
    messages.success(request, 'You have been logged out successfully')
    return redirect('candidate_login')


def candidate_required(view_func):
    """Decorator to require candidate login"""
    def wrapper(request, *args, **kwargs):
        if not request.session.get('candidate_id'):
            messages.warning(request, 'Please login to access this page')
            return redirect('candidate_login')
        return view_func(request, *args, **kwargs)
    return wrapper


@candidate_required
def candidate_dashboard(request):
    """Dashboard for logged-in candidates"""
    candidate_id = request.session.get('candidate_id')
    candidate = get_object_or_404(Candidate, pk=candidate_id)
    
    # Check if candidate is hired
    is_hired = candidate.is_hired
    
    applications = candidate.applications.select_related('job').all()
    open_jobs = Job.objects.filter(status='OPEN')[:5]
    
    # Stats
    total_applications = applications.count()
    pending_applications = applications.filter(status__in=['NEW', 'SCREENING']).count()
    interview_applications = applications.filter(status='INTERVIEW').count()
    
    return render(request, 'candidates/candidate_dashboard.html', {
        'candidate': candidate,
        'applications': applications[:5],
        'open_jobs': open_jobs,
        'total_applications': total_applications,
        'pending_applications': pending_applications,
        'interview_applications': interview_applications,
        'is_hired': is_hired,
    })


@candidate_required
def candidate_profile(request):
    """Profile edit page for candidates"""
    candidate_id = request.session.get('candidate_id')
    candidate = get_object_or_404(Candidate, pk=candidate_id)
    
    if request.method == 'POST':
        candidate.first_name = request.POST.get('first_name')
        candidate.last_name = request.POST.get('last_name')
        candidate.phone = request.POST.get('phone', '')
        candidate.linkedin_url = request.POST.get('linkedin_url', '')
        candidate.skills = request.POST.get('skills', '')
        candidate.bio = request.POST.get('bio', '')
        
        # Update email if changed
        new_email = request.POST.get('email', '').strip().lower()
        if new_email and new_email != candidate.email:
            # Check if email is already taken by another candidate
            if Candidate.objects.filter(email=new_email).exclude(pk=candidate.pk).exists():
                messages.error(request, 'This email address is already registered to another account.')
                return render(request, 'candidates/candidate_profile.html', {'candidate': candidate})
            candidate.email = new_email
        
        # Update password if provided
        new_password = request.POST.get('new_password')
        if new_password:
            candidate.set_password(new_password)
        
        candidate.save()
        request.session['candidate_name'] = candidate.full_name
        messages.success(request, 'Profile updated successfully!')
        return redirect('candidate_profile')
    
    return render(request, 'candidates/candidate_profile.html', {'candidate': candidate})


@candidate_required
def candidate_my_applications(request):
    """View all applications for logged-in candidate"""
    candidate_id = request.session.get('candidate_id')
    candidate = get_object_or_404(Candidate, pk=candidate_id)
    
    applications = candidate.applications.select_related('job').all()
    
    status = request.GET.get('status')
    if status:
        applications = applications.filter(status=status)
    
    return render(request, 'candidates/candidate_my_applications.html', {
        'candidate': candidate,
        'applications': applications,
    })


@candidate_required
def candidate_resume_check(request):
    """Resume ATS checker for candidates"""
    candidate_id = request.session.get('candidate_id')
    candidate = get_object_or_404(Candidate, pk=candidate_id)
    
    # Check if candidate is hired
    is_hired = candidate.is_hired
    
    result = None
    job = None
    
    if request.method == 'POST':
        job_id = request.POST.get('job_id')
        
        if job_id:
            job = get_object_or_404(Job, pk=job_id, status='OPEN')
        
        # Check if resume file uploaded
        if 'resume' in request.FILES:
            from resumes.services import process_and_parse_resume, match_resume_to_job
            
            resume_file = request.FILES['resume']
            
            try:
                # Process and parse the resume
                process_result = process_and_parse_resume(resume_file, resume_file.name)
                
                if process_result['success']:
                    parsed_data = process_result.get('parsed_data', {})
                    
                    # If a job is selected, calculate match score
                    if job:
                        match_result = match_resume_to_job(parsed_data, job)
                        result = {
                            'success': True,
                            'overall_score': match_result.get('overall_score', 0),
                            'skills_score': match_result.get('skill_match', {}).get('match_percentage', 0),
                            'experience_score': match_result.get('experience_score', 0),
                            'education_score': match_result.get('education_score', 0),
                            'matched_skills': match_result.get('skill_match', {}).get('matched_skills', []),
                            'missing_skills': match_result.get('skill_match', {}).get('missing_skills', []),
                            'extra_skills': match_result.get('skill_match', {}).get('extra_skills', []),
                            'experience_required': match_result.get('experience_required', 0),
                            'experience_actual': match_result.get('experience_actual', 0),
                            'parsed_data': parsed_data,
                            'job': job,
                        }
                    else:
                        # No job selected - analyze resume and find matching jobs
                        skills = parsed_data.get('skills', [])
                        skills_list = [s.get('skill') for s in skills]
                        experience_years = parsed_data.get('experience_years', 0)
                        
                        # Find matching jobs
                        matching_jobs = []
                        open_jobs_list = Job.objects.filter(status='OPEN')
                        
                        for open_job in open_jobs_list:
                            job_match = match_resume_to_job(parsed_data, open_job)
                            if job_match.get('overall_score', 0) >= 40:  # Include jobs with at least 40% match
                                matching_jobs.append({
                                    'job': open_job,
                                    'overall_score': job_match.get('overall_score', 0),
                                    'skills_score': job_match.get('skill_match', {}).get('match_percentage', 0),
                                    'experience_score': job_match.get('experience_score', 0),
                                    'matched_skills': job_match.get('skill_match', {}).get('matched_skills', []),
                                    'missing_skills': job_match.get('skill_match', {}).get('missing_skills', []),
                                })
                        
                        # Sort by overall score descending
                        matching_jobs.sort(key=lambda x: x['overall_score'], reverse=True)
                        
                        result = {
                            'success': True,
                            'parsed_data': parsed_data,
                            'skills_count': len(skills),
                            'skills_list': skills_list,
                            'experience_years': experience_years,
                            'education': parsed_data.get('education', []),
                            'matching_jobs': matching_jobs[:10],  # Top 10 matches
                            'total_matches': len(matching_jobs),
                        }
                else:
                    result = {
                        'success': False,
                        'error': process_result.get('error_message', 'Failed to process resume')
                    }
            except Exception as e:
                result = {
                    'success': False,
                    'error': str(e)
                }
        else:
            result = {
                'success': False,
                'error': 'Please upload a resume file'
            }
    
    # Get open jobs for dropdown
    open_jobs = Job.objects.filter(status='OPEN').order_by('title')
    
    return render(request, 'candidates/candidate_resume_check.html', {
        'candidate': candidate,
        'result': result,
        'selected_job': job,
        'open_jobs': open_jobs,
        'is_hired': is_hired,
    })


@candidate_required
def candidate_browse_jobs(request):
    """Browse open jobs for candidates"""
    candidate_id = request.session.get('candidate_id')
    candidate = get_object_or_404(Candidate, pk=candidate_id)
    
    # Check if candidate is hired
    is_hired = candidate.is_hired
    
    jobs = Job.objects.filter(status='OPEN')
    
    # Search
    search = request.GET.get('search')
    if search:
        jobs = jobs.filter(
            models.Q(title__icontains=search) |
            models.Q(department__icontains=search) |
            models.Q(location__icontains=search)
        )
    
    # Get candidate's applied job IDs
    applied_jobs = candidate.applications.values_list('job_id', flat=True)
    
    return render(request, 'candidates/candidate_browse_jobs.html', {
        'candidate': candidate,
        'jobs': jobs,
        'applied_jobs': list(applied_jobs),
        'is_hired': is_hired,
    })


@candidate_required
def candidate_apply_job(request, job_id):
    """Apply to a job"""
    candidate_id = request.session.get('candidate_id')
    candidate = get_object_or_404(Candidate, pk=candidate_id)
    job = get_object_or_404(Job, pk=job_id, status='OPEN')
    
    # Check if candidate can apply (includes hired check)
    can_apply, reason = candidate.can_apply(job)
    if not can_apply:
        messages.error(request, reason)
        return redirect('candidate_browse_jobs')
    
    # Check if already applied (allow re-application if previous was rejected)
    existing_application = Application.objects.filter(candidate=candidate, job=job).first()
    if existing_application:
        if existing_application.status == 'REJECTED':
            # Delete the rejected application to allow re-application
            existing_application.delete()
            messages.info(request, 'Your previous application was rejected. You can now re-apply.')
        else:
            messages.warning(request, 'You have already applied to this job')
            return redirect('candidate_browse_jobs')
    
    if request.method == 'POST':
        # Create application
        application = Application(
            candidate=candidate,
            job=job,
            cover_letter=request.POST.get('cover_letter', ''),
            status='NEW'
        )
        
        # Handle resume upload with parsing
        if 'resume' in request.FILES:
            resume_file = request.FILES['resume']
            application.resume = resume_file
            application.resume_filename = resume_file.name
            
            # Extract and parse resume text (Module 5)
            try:
                from resumes.services import process_and_parse_resume, calculate_skill_match
                
                # Process the resume file
                processing_result = process_and_parse_resume(
                    resume_file,
                    resume_file.name
                )
                
                if processing_result['success']:
                    # Store extracted text and parsed data
                    application.resume_text = processing_result.get('cleaned_text', '')
                    application.resume_parsed_data = processing_result.get('parsed_data', {})
                    
                    # Auto-calculate skill match score with job requirements
                    parsed_data = processing_result.get('parsed_data', {})
                    resume_skills = [s.get('skill') for s in parsed_data.get('skills', [])]
                    job_skills = job.skills_list if hasattr(job, 'skills_list') else []
                    
                    if resume_skills and job_skills:
                        match_result = calculate_skill_match(resume_skills, job_skills)
                        application.skills_score = match_result.get('match_percentage', 0)
                    
                    # Update candidate profile with extracted data if fields are empty
                    if parsed_data:
                        contact = parsed_data.get('contact', {})
                        if not candidate.phone and contact.get('phone'):
                            candidate.phone = contact['phone']
                        if not candidate.linkedin_url and contact.get('linkedin'):
                            candidate.linkedin_url = contact['linkedin']
                        if not candidate.skills:
                            candidate.skills = ', '.join(resume_skills[:20])  # Top 20 skills
                        if not candidate.experience_years and parsed_data.get('experience_years'):
                            candidate.experience_years = int(parsed_data['experience_years'])
                        candidate.save()
                        
            except Exception as e:
                # Log error but don't fail the application
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Resume parsing failed for application: {e}")
        
        application.save()
        
        # Send notification to HR users and job creator
        hr_users = User.objects.filter(role__in=['HR', 'ADMIN'])
        resume_info = f" with resume: {application.resume_filename}" if application.resume else ""
        skill_info = f" (Skill match: {application.skills_score:.0f}%)" if application.skills_score else ""
        
        for hr_user in hr_users:
            Notification.objects.create(
                user=hr_user,
                title=f'New Application: {job.title}',
                message=f'{candidate.full_name} has applied for the position of {job.title}{resume_info}{skill_info}. Review the application in the candidates section.',
                notification_type='INFO'
            )
        
        messages.success(request, f'Successfully applied to {job.title}!')
        return redirect('candidate_my_applications')
    
    return render(request, 'candidates/candidate_apply_job.html', {
        'candidate': candidate,
        'job': job,
    })


# ========== HR/ADMIN VIEWS (Original) ==========


@login_required
def candidate_list(request):
    candidates = Candidate.objects.prefetch_related('tags', 'applications').all()
    
    # Search by name, email, or skills
    search = request.GET.get('search')
    if search:
        candidates = candidates.filter(
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(email__icontains=search) |
            Q(skills__icontains=search) |
            Q(headline__icontains=search)
        )
    
    # Filter by tag
    tag = request.GET.get('tag')
    if tag:
        candidates = candidates.filter(tags__slug=tag)
    
    # Filter by source
    source = request.GET.get('source')
    if source:
        candidates = candidates.filter(source=source)
    
    # Filter by location
    location = request.GET.get('location')
    if location:
        candidates = candidates.filter(location__icontains=location)
    
    # Filter by experience
    exp_min = request.GET.get('exp_min')
    exp_max = request.GET.get('exp_max')
    if exp_min:
        candidates = candidates.filter(experience_years__gte=int(exp_min))
    if exp_max:
        candidates = candidates.filter(experience_years__lte=int(exp_max))
    
    # Filter by status
    status = request.GET.get('status')
    if status == 'active':
        candidates = candidates.filter(is_active=True, is_blacklisted=False)
    elif status == 'blacklisted':
        candidates = candidates.filter(is_blacklisted=True)
    elif status == 'inactive':
        candidates = candidates.filter(is_active=False)
    
    # Get all tags for filter dropdown
    all_tags = CandidateTag.objects.filter(is_active=True)
    
    paginator = Paginator(candidates, 20)
    page = request.GET.get('page')
    candidates = paginator.get_page(page)
    
    return render(request, 'candidates/candidate_list.html', {
        'candidates': candidates,
        'all_tags': all_tags,
        'source_choices': Candidate.SOURCE_CHOICES,
    })


@login_required
def candidate_detail(request, pk):
    candidate = get_object_or_404(
        Candidate.objects.prefetch_related('tags', 'applications__job'),
        pk=pk
    )
    applications = candidate.applications.select_related('job').all()
    resumes = candidate.resumes.all()
    all_tags = CandidateTag.objects.filter(is_active=True)
    
    return render(request, 'candidates/candidate_detail.html', {
        'candidate': candidate,
        'applications': applications,
        'resumes': resumes,
        'all_tags': all_tags,
    })


@login_required
@permission_required('create_candidates')
def candidate_create(request):
    if request.method == 'POST':
        # Check for duplicate email
        email = request.POST.get('email', '').lower()
        if Candidate.objects.filter(email__iexact=email).exists():
            messages.error(request, 'A candidate with this email already exists.')
            return render(request, 'candidates/candidate_form.html', {
                'all_tags': CandidateTag.objects.filter(is_active=True),
                'source_choices': Candidate.SOURCE_CHOICES,
            })
        
        # Check for duplicate phone if provided
        phone = request.POST.get('phone', '')
        if phone:
            normalized_phone = ''.join(filter(str.isdigit, phone))
            if Candidate.objects.filter(phone__icontains=normalized_phone).exists():
                messages.error(request, 'A candidate with this phone number already exists.')
                return render(request, 'candidates/candidate_form.html', {
                    'all_tags': CandidateTag.objects.filter(is_active=True),
                    'source_choices': Candidate.SOURCE_CHOICES,
                })
        
        candidate = Candidate.objects.create(
            first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name'),
            email=email,
            phone=phone,
            linkedin_url=request.POST.get('linkedin_url', ''),
            portfolio_url=request.POST.get('portfolio_url', ''),
            skills=request.POST.get('skills', ''),
            bio=request.POST.get('bio', ''),
            headline=request.POST.get('headline', ''),
            location=request.POST.get('location', ''),
            experience_years=int(request.POST.get('experience_years', 0)),
            current_company=request.POST.get('current_company', ''),
            current_position=request.POST.get('current_position', ''),
            source=request.POST.get('source', 'OTHER'),
            source_details=request.POST.get('source_details', ''),
            created_by=request.user,
        )
        
        # Handle tags
        tags_input = request.POST.get('tags', '')
        if tags_input:
            tag_names = [t.strip() for t in tags_input.split(',') if t.strip()]
            candidate.add_tags(tag_names)
        
        # Log action
        AuditLog.log_action(
            user=request.user,
            action='CREATE',
            model_name='Candidate',
            object_id=candidate.id,
            object_repr=candidate.full_name
        )
        
        messages.success(request, 'Candidate created successfully!')
        return redirect('candidate_detail', pk=candidate.pk)
    
    return render(request, 'candidates/candidate_form.html', {
        'all_tags': CandidateTag.objects.filter(is_active=True),
        'source_choices': Candidate.SOURCE_CHOICES,
    })


@login_required
@permission_required('edit_candidates')
def candidate_update(request, pk):
    candidate = get_object_or_404(Candidate, pk=pk)
    
    if request.method == 'POST':
        # Check for duplicate email
        email = request.POST.get('email', '').lower()
        if Candidate.objects.filter(email__iexact=email).exclude(pk=pk).exists():
            messages.error(request, 'A candidate with this email already exists.')
            return render(request, 'candidates/candidate_form.html', {
                'candidate': candidate,
                'all_tags': CandidateTag.objects.filter(is_active=True),
                'source_choices': Candidate.SOURCE_CHOICES,
            })
        
        candidate.first_name = request.POST.get('first_name')
        candidate.last_name = request.POST.get('last_name')
        candidate.email = email
        candidate.phone = request.POST.get('phone', '')
        candidate.linkedin_url = request.POST.get('linkedin_url', '')
        candidate.portfolio_url = request.POST.get('portfolio_url', '')
        candidate.skills = request.POST.get('skills', '')
        candidate.bio = request.POST.get('bio', '')
        candidate.headline = request.POST.get('headline', '')
        candidate.location = request.POST.get('location', '')
        candidate.experience_years = int(request.POST.get('experience_years', 0))
        candidate.current_company = request.POST.get('current_company', '')
        candidate.current_position = request.POST.get('current_position', '')
        candidate.source = request.POST.get('source', 'OTHER')
        candidate.source_details = request.POST.get('source_details', '')
        candidate.save()
        
        # Handle tags
        tags_input = request.POST.get('tags', '')
        candidate.tags.clear()
        if tags_input:
            tag_names = [t.strip() for t in tags_input.split(',') if t.strip()]
            candidate.add_tags(tag_names)
        
        # Log action
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Candidate',
            object_id=candidate.id,
            object_repr=candidate.full_name
        )
        
        messages.success(request, 'Candidate updated successfully!')
        return redirect('candidate_detail', pk=candidate.pk)
    
    return render(request, 'candidates/candidate_form.html', {
        'candidate': candidate,
        'all_tags': CandidateTag.objects.filter(is_active=True),
        'source_choices': Candidate.SOURCE_CHOICES,
    })


@login_required
@permission_required('delete_candidates')
def candidate_delete(request, pk):
    candidate = get_object_or_404(Candidate, pk=pk)
    if request.method == 'POST':
        name = candidate.full_name
        candidate_id = candidate.id
        candidate.delete()
        
        # Log action
        AuditLog.log_action(
            user=request.user,
            action='DELETE',
            model_name='Candidate',
            object_id=candidate_id,
            object_repr=name
        )
        
        messages.success(request, 'Candidate deleted successfully!')
        return redirect('candidate_list')
    return render(request, 'candidates/candidate_confirm_delete.html', {'candidate': candidate})


# ========== BULK ACTIONS ==========

@login_required
@require_POST
def bulk_add_tags(request):
    """Add tags to multiple candidates via AJAX"""
    candidate_ids = request.POST.getlist('candidate_ids[]')
    tags_input = request.POST.get('tags', '')
    
    if not candidate_ids or not tags_input:
        return JsonResponse({'success': False, 'error': 'Missing required fields'})
    
    tag_names = [t.strip() for t in tags_input.split(',') if t.strip()]
    candidates = Candidate.objects.filter(id__in=candidate_ids)
    
    for candidate in candidates:
        candidate.add_tags(tag_names)
    
    return JsonResponse({
        'success': True,
        'message': f'Tags added to {len(candidate_ids)} candidates',
        'updated_count': len(candidate_ids)
    })


@login_required
@require_POST
def bulk_move_stage(request):
    """Update status for multiple applications via AJAX"""
    application_ids = request.POST.getlist('application_ids[]')
    new_status = request.POST.get('status')
    
    if not application_ids or not new_status:
        return JsonResponse({'success': False, 'error': 'Missing required fields'})
    
    applications = Application.objects.filter(id__in=application_ids)
    
    for app in applications:
        app.update_status(new_status, user=request.user)
    
    # Log action
    AuditLog.log_action(
        user=request.user,
        action='UPDATE',
        model_name='Application',
        object_repr=f"Bulk status update {len(application_ids)} applications to {new_status}"
    )
    
    return JsonResponse({
        'success': True,
        'message': f'{len(application_ids)} applications updated to {new_status}',
        'updated_count': len(application_ids)
    })


@login_required
@require_POST
def bulk_reject(request):
    """Reject multiple applications via AJAX"""
    application_ids = request.POST.getlist('application_ids[]')
    reason = request.POST.get('reason', 'OTHER')
    notes = request.POST.get('notes', '')
    
    if not application_ids:
        return JsonResponse({'success': False, 'error': 'No applications selected'})
    
    applications = Application.objects.filter(
        id__in=application_ids
    ).exclude(
        status__in=['REJECTED', 'HIRED', 'WITHDRAWN']
    )
    
    rejected_count = 0
    for app in applications:
        app.reject(reason=reason, notes=notes, user=request.user)
        rejected_count += 1
    
    # Log action
    AuditLog.log_action(
        user=request.user,
        action='UPDATE',
        model_name='Application',
        object_repr=f"Bulk rejected {rejected_count} applications"
    )
    
    return JsonResponse({
        'success': True,
        'message': f'{rejected_count} applications rejected',
        'rejected_count': rejected_count
    })


@login_required
def bulk_schedule_form(request):
    """Form to schedule interviews for selected candidates"""
    from .models import ATSAnalysis
    from .email_service import send_interview_scheduled_email
    
    # Handle POST from selection page (ats_analysis_detail)
    if request.method == 'POST' and request.POST.get('action') == 'schedule':
        application_ids = request.POST.getlist('application_ids')
        if application_ids:
            request.session['bulk_schedule_ids'] = application_ids
            request.session['bulk_schedule_analysis_id'] = request.POST.get('analysis_id')
            request.session.modified = True
    
    application_ids = request.session.get('bulk_schedule_ids', [])
    analysis_id = request.session.get('bulk_schedule_analysis_id')
    
    if not application_ids:
        messages.error(request, 'No candidates selected for scheduling.')
        return redirect('ats_analysis_list')
    
    applications = Application.objects.filter(
        id__in=application_ids
    ).select_related('candidate', 'job').order_by('candidate__first_name')
    
    analysis = None
    if analysis_id:
        analysis = ATSAnalysis.objects.filter(pk=analysis_id).first()
    
    if request.method == 'POST' and request.POST.get('action') != 'schedule':
        # Get common interview details
        interview_type = request.POST.get('interview_type', 'VIDEO')
        duration = int(request.POST.get('duration', 60))
        primary_interviewer_id = request.POST.get('primary_interviewer')
        additional_interviewer_ids = request.POST.getlist('additional_interviewers')
        location = request.POST.get('location', '')
        description = request.POST.get('description', '')
        
        # Get individual scheduling for each candidate
        scheduled_count = 0
        emails_sent = 0
        for app in applications:
            scheduled_date = request.POST.get(f'scheduled_date_{app.pk}')
            scheduled_time = request.POST.get(f'scheduled_time_{app.pk}')
            
            if scheduled_date and scheduled_time:
                scheduled_at = timezone.datetime.strptime(
                    f"{scheduled_date} {scheduled_time}", 
                    "%Y-%m-%d %H:%M"
                )
                scheduled_at = timezone.make_aware(scheduled_at)
                
                # Determine round number
                existing_rounds = Interview.objects.filter(application=app).count()
                round_number = existing_rounds + 1
                
                interview = Interview.objects.create(
                    application=app,
                    interview_type=interview_type,
                    round_number=round_number,
                    title=f'{interview_type} Interview - Round {round_number}',
                    description=description,
                    scheduled_at=scheduled_at,
                    duration_minutes=duration,
                    location=location,
                    primary_interviewer_id=primary_interviewer_id,
                    status='SCHEDULED',
                    created_by=request.user,
                )
                
                if additional_interviewer_ids:
                    interview.additional_interviewers.set(additional_interviewer_ids)
                
                # Update application status
                if app.status not in ['INTERVIEW', 'OFFER', 'HIRED']:
                    app.status = 'INTERVIEW'
                    app.save(update_fields=['status'])
                
                # Send email notification to candidate
                if send_interview_scheduled_email(interview):
                    emails_sent += 1
                
                scheduled_count += 1
        
        # Clear session data
        request.session.pop('bulk_schedule_ids', None)
        request.session.pop('bulk_schedule_analysis_id', None)
        
        # Log action
        AuditLog.objects.create(
            user=request.user,
            action='CREATE',
            model_name='Interview',
            object_repr=f"Bulk scheduled {scheduled_count} interviews"
        )
        
        messages.success(request, f'Successfully scheduled {scheduled_count} interviews! {emails_sent} email notifications sent.')
        
        # Check if there are remaining candidates to schedule
        if analysis:
            remaining = analysis.results.filter(
                recommendation__in=['strong_match', 'good_match', 'potential']
            ).exclude(
                application__status__in=['INTERVIEW', 'OFFER', 'HIRED', 'REJECTED']
            ).count()
            
            if remaining > 0:
                messages.info(request, f'{remaining} qualified candidates remaining. You can schedule more.')
                return redirect('ats_analysis_detail', pk=analysis.pk)
        
        return redirect('interview_list')
    
    return render(request, 'candidates/bulk_schedule_form.html', {
        'applications': applications,
        'analysis': analysis,
        'type_choices': Interview.INTERVIEW_TYPES,
        'interviewers': User.objects.filter(is_active=True).order_by('first_name'),
    })


@login_required
@require_http_methods(["POST"])
def quick_schedule_interview(request):
    """AJAX endpoint for quickly scheduling an interview from ATS analysis page"""
    from django.http import JsonResponse
    from .email_service import send_interview_scheduled_email
    
    application_id = request.POST.get('application_id')
    interview_type = request.POST.get('interview_type', 'VIDEO')
    scheduled_date = request.POST.get('scheduled_date')
    scheduled_time = request.POST.get('scheduled_time')
    duration = int(request.POST.get('duration', 60))
    primary_interviewer_id = request.POST.get('primary_interviewer')
    location = request.POST.get('location', '')
    
    if not all([application_id, scheduled_date, scheduled_time, primary_interviewer_id]):
        return JsonResponse({
            'success': False,
            'error': 'Missing required fields'
        })
    
    try:
        application = Application.objects.select_related('candidate').get(pk=application_id)
    except Application.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Application not found'
        })
    
    # Parse datetime
    try:
        scheduled_at = timezone.datetime.strptime(
            f"{scheduled_date} {scheduled_time}", 
            "%Y-%m-%d %H:%M"
        )
        scheduled_at = timezone.make_aware(scheduled_at)
    except ValueError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid date/time format'
        })
    
    # Determine round number
    existing_rounds = Interview.objects.filter(application=application).count()
    round_number = existing_rounds + 1
    
    # Create interview
    interview = Interview.objects.create(
        application=application,
        interview_type=interview_type,
        round_number=round_number,
        title=f'{dict(Interview.INTERVIEW_TYPES).get(interview_type, interview_type)} Interview - Round {round_number}',
        scheduled_at=scheduled_at,
        duration_minutes=duration,
        location=location,
        primary_interviewer_id=primary_interviewer_id,
        status='SCHEDULED',
        created_by=request.user,
    )
    
    # Update application status
    if application.status not in ['INTERVIEW', 'OFFER', 'HIRED']:
        application.status = 'INTERVIEW'
        application.save(update_fields=['status'])
    
    # Send email notification to candidate
    email_sent = send_interview_scheduled_email(interview)
    
    # Log action
    AuditLog.objects.create(
        user=request.user,
        action='CREATE',
        model_name='Interview',
        object_repr=f"Quick scheduled interview for {application.candidate.full_name}"
    )
    
    return JsonResponse({
        'success': True,
        'interview_id': interview.pk,
        'candidate_name': application.candidate.full_name,
        'email_sent': email_sent,
        'message': f'Interview scheduled for {scheduled_at.strftime("%B %d, %Y at %I:%M %p")}' + 
                   (f'. Email sent to {application.candidate.email}' if email_sent else '')
    })


# Application views
@login_required
def application_list(request):
    applications = Application.objects.select_related(
        'candidate', 'job'
    ).all()
    
    # By default, exclude rejected applications unless explicitly requested
    status_filter = request.GET.get('status')
    show_rejected = request.GET.get('show_rejected', 'false') == 'true'
    
    if status_filter:
        applications = applications.filter(status=status_filter)
    elif not show_rejected:
        # Exclude rejected by default
        applications = applications.exclude(status='REJECTED')
    
    job_id = request.GET.get('job')
    if job_id:
        applications = applications.filter(job_id=job_id)
    
    # Search
    search = request.GET.get('search')
    if search:
        applications = applications.filter(
            Q(candidate__first_name__icontains=search) |
            Q(candidate__last_name__icontains=search) |
            Q(candidate__email__icontains=search) |
            Q(job__title__icontains=search)
        )
    
    paginator = Paginator(applications, 20)
    page = request.GET.get('page')
    applications = paginator.get_page(page)
    
    return render(request, 'candidates/application_list.html', {
        'applications': applications,
        'jobs': Job.objects.filter(status='OPEN'),
        'status_choices': Application.STATUS_CHOICES,
        'rejection_reasons': Application.REJECTION_REASONS,
        'show_rejected': show_rejected,
    })


@login_required
def application_detail(request, pk):
    application = get_object_or_404(
        Application.objects.select_related('candidate', 'job', 'reviewed_by'),
        pk=pk
    )
    
    return render(request, 'candidates/application_detail.html', {
        'application': application,
        'status_choices': Application.STATUS_CHOICES,
        'rejection_reasons': Application.REJECTION_REASONS,
    })


@login_required
def application_create(request):
    if request.method == 'POST':
        candidate_id = request.POST.get('candidate')
        job_id = request.POST.get('job')
        
        candidate = get_object_or_404(Candidate, pk=candidate_id)
        job = get_object_or_404(Job, pk=job_id)
        
        # Check if candidate can apply
        can_apply, reason = candidate.can_apply(job)
        if not can_apply:
            messages.error(request, reason)
            return redirect('application_create')
        
        application = Application.objects.create(
            candidate_id=candidate_id,
            job_id=job_id,
            cover_letter=request.POST.get('cover_letter', ''),
            source=request.POST.get('source', ''),
            notes=request.POST.get('notes', ''),
            status='NEW'
        )
        
        messages.success(request, 'Application submitted successfully!')
        return redirect('application_detail', pk=application.pk)
    
    return render(request, 'candidates/application_form.html', {
        'candidates': Candidate.objects.filter(is_active=True, is_blacklisted=False),
        'jobs': Job.objects.filter(status__in=['OPEN', 'DRAFT']),
    })


@login_required
def application_update_status(request, pk):
    application = get_object_or_404(Application, pk=pk)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'update_status':
            new_status = request.POST.get('status')
            notes = request.POST.get('notes', '')
            if new_status in dict(Application.STATUS_CHOICES):
                application.update_status(new_status, user=request.user, notes=notes)
                messages.success(request, f'Application status updated to {application.get_status_display()}!')
            else:
                messages.error(request, 'Invalid status')
        
        elif action == 'reject':
            reason = request.POST.get('reason', 'OTHER')
            notes = request.POST.get('notes', '')
            application.reject(reason=reason, notes=notes, user=request.user)
            messages.success(request, 'Application has been rejected')
        
        elif action == 'update_notes':
            application.notes = request.POST.get('notes', '')
            application.save()
            messages.success(request, 'Notes updated successfully!')
        
        elif action == 'update_score':
            application.skills_score = request.POST.get('skills_score') or None
            application.experience_score = request.POST.get('experience_score') or None
            application.education_score = request.POST.get('education_score') or None
            application.calculate_score()
            messages.success(request, 'Scores updated successfully!')
    
    return redirect('application_detail', pk=pk)


# ========== ATS CHECKER VIEWS ==========

@login_required
@require_POST
def ats_check(request):
    """
    Run ATS analysis on selected applications for a specific job.
    Compares resume data against job description and requirements.
    """
    from .models import ATSAnalysis, ATSResult
    from resumes.services import process_and_parse_resume, match_resume_to_job
    
    application_ids = request.POST.getlist('application_ids[]')
    job_id = request.POST.get('job_id')
    
    if not application_ids:
        return JsonResponse({'success': False, 'error': 'No applications selected'})
    
    if not job_id:
        return JsonResponse({'success': False, 'error': 'No job specified'})
    
    try:
        job = Job.objects.get(pk=job_id)
    except Job.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Job not found'})
    
    # Get applications
    applications = Application.objects.filter(pk__in=application_ids, job=job).select_related('candidate')
    
    if not applications:
        return JsonResponse({'success': False, 'error': 'No valid applications found for this job'})
    
    # Create ATS Analysis record
    analysis = ATSAnalysis.objects.create(
        job=job,
        created_by=request.user,
        total_applications=applications.count(),
        status='processing'
    )
    
    processed = 0
    errors = []
    
    for application in applications:
        try:
            # Get parsed resume data
            parsed_data = {}
            
            # Check if resume has parsed data
            if application.resume_parsed_data:
                parsed_data = application.resume_parsed_data
            elif application.resume:
                # Try to parse the resume
                try:
                    result = process_and_parse_resume(
                        application.resume.file,
                        application.resume_filename or application.resume.name
                    )
                    if result['success']:
                        parsed_data = result.get('parsed_data', {})
                        # Save parsed data for future use
                        application.resume_parsed_data = parsed_data
                        application.resume_text = result.get('cleaned_text', '')
                        application.save(update_fields=['resume_parsed_data', 'resume_text'])
                except Exception as e:
                    errors.append(f"{application.candidate.full_name}: Resume parsing failed - {str(e)}")
                    continue
            else:
                # Try to build parsed data from candidate info
                candidate = application.candidate
                parsed_data = {
                    'skills': [{'skill': s.strip(), 'category': 'other'} for s in (candidate.skills or '').split(',') if s.strip()],
                    'experience_years': candidate.experience_years or 0,
                    'education': [],
                    'contact': {
                        'email': candidate.email,
                        'phone': candidate.phone,
                    }
                }
            
            # Calculate match with job
            match_result = match_resume_to_job(parsed_data, job)
            
            # Create ATS Result
            skill_match = match_result.get('skill_match', {})
            
            ATSResult.objects.create(
                analysis=analysis,
                application=application,
                overall_score=match_result.get('overall_score', 0),
                skills_score=skill_match.get('match_percentage', 0),
                experience_score=match_result.get('experience_score', 0),
                education_score=match_result.get('education_score', 0),
                matched_skills=skill_match.get('matched_skills', []),
                missing_skills=skill_match.get('missing_skills', []),
                extra_skills=skill_match.get('extra_skills', []),
                experience_details={
                    'required': match_result.get('experience_required', 0),
                    'actual': match_result.get('experience_actual', 0),
                },
                education_details={}
            )
            
            # Also update the application scores and status
            overall_score = match_result.get('overall_score', 0)
            application.skills_score = skill_match.get('match_percentage', 0)
            application.experience_score = match_result.get('experience_score', 0)
            application.education_score = match_result.get('education_score', 0)
            application.overall_score = overall_score
            
            # Auto-reject if score is below 50%, otherwise move to screening
            if overall_score < 50:
                application.status = 'REJECTED'
                application.rejection_reason = 'SKILLS'
                application.rejection_notes = f'Auto-rejected by ATS: Score {overall_score:.1f}% is below the 50% threshold.'
                application.rejected_at = timezone.now()
                application.rejected_by = request.user
            elif application.status == 'NEW':
                application.status = 'SCREENING'
                application.screened_at = timezone.now()
            
            application.save(update_fields=['skills_score', 'experience_score', 'education_score', 'overall_score', 'status', 'screened_at', 'rejection_reason', 'rejection_notes', 'rejected_at', 'rejected_by'])
            
            processed += 1
            
        except Exception as e:
            errors.append(f"{application.candidate.full_name}: {str(e)}")
            continue
    
    # Update analysis status
    analysis.processed_applications = processed
    analysis.status = 'completed' if processed > 0 else 'failed'
    if errors:
        analysis.error_message = '\n'.join(errors)
    analysis.save()
    
    # Log action
    AuditLog.objects.create(
        user=request.user,
        action='CREATE',
        model_name='ATSAnalysis',
        object_repr=f"ATS Analysis for {job.title} - {processed} applications analyzed"
    )
    
    return JsonResponse({
        'success': True,
        'message': f'ATS analysis completed. {processed} applications analyzed.',
        'analysis_id': analysis.pk,
        'processed': processed,
        'errors': errors[:5] if errors else [],  # Return first 5 errors
    })


@login_required
def ats_analysis_list(request):
    """List all ATS analyses"""
    from .models import ATSAnalysis
    
    analyses = ATSAnalysis.objects.select_related('job', 'created_by').all()
    
    job_id = request.GET.get('job')
    if job_id:
        analyses = analyses.filter(job_id=job_id)
    
    paginator = Paginator(analyses, 20)
    page = request.GET.get('page')
    analyses = paginator.get_page(page)
    
    return render(request, 'candidates/ats_analysis_list.html', {
        'analyses': analyses,
        'jobs': Job.objects.filter(status__in=['OPEN', 'CLOSED']).order_by('-created_at'),
    })


@login_required
def ats_analysis_detail(request, pk):
    """View detailed ATS analysis results"""
    from .models import ATSAnalysis
    
    analysis = get_object_or_404(
        ATSAnalysis.objects.select_related('job', 'created_by'),
        pk=pk
    )
    
    # Get all results with related data - exclude rejected and not_recommended by default
    results = analysis.results.select_related('application__candidate').all()
    
    # Filter by recommendation - by default exclude not_recommended and rejected
    recommendation = request.GET.get('recommendation', '')
    show_all = request.GET.get('show_all', '') == '1'
    
    if recommendation:
        results = results.filter(recommendation=recommendation)
    elif not show_all:
        # By default, exclude not_recommended (unqualified) and rejected applications
        results = results.exclude(recommendation='not_recommended')
        results = results.exclude(application__status='REJECTED')
    
    # Sort options
    sort = request.GET.get('sort', '-overall_score')
    if sort in ['overall_score', '-overall_score', 'skills_score', '-skills_score', 
                'experience_score', '-experience_score', 'application__candidate__first_name']:
        results = results.order_by(sort)
    
    # Statistics - from all results
    from django.db.models import Avg, Count
    stats = analysis.results.aggregate(
        avg_score=Avg('overall_score'),
        strong_matches=Count('pk', filter=models.Q(recommendation='strong_match')),
        good_matches=Count('pk', filter=models.Q(recommendation='good_match')),
        potential=Count('pk', filter=models.Q(recommendation='potential')),
        not_recommended=Count('pk', filter=models.Q(recommendation='not_recommended')),
    )
    
    # Count rejected applications for display
    rejected_count = analysis.results.filter(application__status='REJECTED').count()
    
    # Get qualified results for bulk scheduling (exclude rejected)
    qualified_results = analysis.results.filter(
        recommendation__in=['strong_match', 'good_match', 'potential']
    ).exclude(application__status='REJECTED').select_related('application__candidate')
    
    # Get interviewers for quick schedule modal
    from accounts.models import User
    interviewers = User.objects.filter(
        models.Q(role='ADMIN') | models.Q(role='HR') | models.Q(is_superuser=True)
    ).order_by('first_name', 'last_name')
    
    return render(request, 'candidates/ats_analysis_detail.html', {
        'analysis': analysis,
        'results': results,
        'stats': stats,
        'rejected_count': rejected_count,
        'qualified_results': qualified_results,
        'interviewers': interviewers,
        'show_all': show_all,
        'recommendation_choices': [
            ('strong_match', 'Strong Match'),
            ('good_match', 'Good Match'),
            ('potential', 'Potential'),
        ],
    })


@login_required
def ats_result_detail(request, pk):
    """View detailed ATS result for a single application"""
    from .models import ATSResult
    
    result = get_object_or_404(
        ATSResult.objects.select_related('analysis__job', 'application__candidate'),
        pk=pk
    )
    
    return render(request, 'candidates/ats_result_detail.html', {
        'result': result,
        'application': result.application,
        'job': result.analysis.job,
    })


# ========== MODULE 6: ADVANCED SCORING AND SHORTLISTING ==========

@login_required
def advanced_scoring(request, job_id):
    """
    Advanced scoring view using the new Module 6 scoring engine.
    Provides explainable scoring with full breakdown.
    """
    from resumes.scoring import ScoringEngine, ShortlistManager
    from resumes.services import process_and_parse_resume
    from .models import ATSAnalysis, ATSResult
    import json
    
    job = get_object_or_404(Job, pk=job_id)
    applications = Application.objects.filter(
        job=job, 
        status__in=['NEW', 'SCREENING', 'REVIEW']
    ).select_related('candidate')
    
    # Initialize scoring engine with custom weights if provided
    weights = None
    if request.method == 'POST':
        try:
            weights = {
                'skills': float(request.POST.get('weight_skills', 0.40)),
                'experience': float(request.POST.get('weight_experience', 0.30)),
                'education': float(request.POST.get('weight_education', 0.15)),
                'keywords': float(request.POST.get('weight_keywords', 0.15)),
            }
            # Normalize weights to sum to 1
            total = sum(weights.values())
            weights = {k: v/total for k, v in weights.items()}
        except (ValueError, TypeError):
            weights = None
    
    engine = ScoringEngine(weights=weights)
    
    # Build job requirements dict
    job_skills = []
    if job.required_skills:
        job_skills = [s.strip() for s in job.required_skills.split(',') if s.strip()]
    
    nice_to_have = []
    if hasattr(job, 'nice_to_have_skills') and job.nice_to_have_skills:
        nice_to_have = [s.strip() for s in job.nice_to_have_skills.split(',') if s.strip()]
    
    # Extract keywords from job description
    job_keywords = extract_keywords_from_text(job.description) if job.description else []
    
    job_requirements = {
        'skills': job_skills,
        'nice_to_have_skills': nice_to_have,
        'experience_years': getattr(job, 'experience_years', 0) or 0,
        'education_level': getattr(job, 'education_level', '') or '',
        'keywords': job_keywords[:20],  # Top 20 keywords
    }
    
    scored_candidates = []
    
    for application in applications:
        candidate = application.candidate
        
        # Parse resume if available
        parsed_resume = {'skills': [], 'experience_years': 0, 'education': []}
        resume_text = ""
        
        if application.resume:
            try:
                result = process_and_parse_resume(application.resume.path)
                if result.get('parsed_data'):
                    parsed_resume = result['parsed_data']
                    resume_text = result.get('text', '')
            except Exception:
                pass
        
        # Use candidate skills if no resume parsed
        if not parsed_resume.get('skills') and candidate.skills:
            parsed_resume['skills'] = [s.strip() for s in candidate.skills.split(',') if s.strip()]
        
        # Score the candidate
        scoring_result = engine.score_candidate(
            parsed_resume=parsed_resume,
            job_requirements=job_requirements,
            resume_text=resume_text
        )
        
        scored_candidates.append({
            'application': application,
            'candidate': candidate,
            'result': scoring_result,
        })
    
    # Rank candidates using ShortlistManager
    candidate_tuples = [(c['candidate'], c['result']) for c in scored_candidates]
    ranked = ShortlistManager.rank_candidates(
        candidate_tuples,
        min_score=0,
        sort_by='overall_score'
    )
    
    # Create mapping from candidate to rank
    rank_map = {id(candidate): rank for candidate, result, rank in ranked}
    
    # Add ranks to scored_candidates
    for item in scored_candidates:
        item['rank'] = rank_map.get(id(item['candidate']), 0)
    
    # Sort by rank
    scored_candidates.sort(key=lambda x: x['rank'])
    
    # Categorize candidates
    categories = ShortlistManager.categorize_candidates(candidate_tuples)
    
    # Calculate statistics
    total_scored = len(scored_candidates)
    if total_scored > 0:
        avg_score = sum(c['result'].overall_score for c in scored_candidates) / total_scored
    else:
        avg_score = 0
    
    stats = {
        'total': total_scored,
        'average_score': round(avg_score, 1),
        'strong_matches': len(categories.get('strong_match', [])),
        'good_matches': len(categories.get('good_match', [])),
        'potential': len(categories.get('potential', [])),
        'not_recommended': len(categories.get('not_recommended', [])),
    }
    
    return render(request, 'candidates/advanced_scoring.html', {
        'job': job,
        'scored_candidates': scored_candidates,
        'stats': stats,
        'weights': weights or ScoringEngine.DEFAULT_WEIGHTS,
    })


@login_required  
def shortlist_candidates(request, job_id):
    """
    View for shortlisting candidates based on advanced scoring.
    Supports bulk actions and export.
    """
    from resumes.scoring import ScoringEngine, ShortlistManager, stream_csv_export, stream_json_export
    from resumes.services import process_and_parse_resume
    from django.http import StreamingHttpResponse
    
    job = get_object_or_404(Job, pk=job_id)
    
    # Get filter parameters
    min_score = float(request.GET.get('min_score', 0))
    max_results = int(request.GET.get('max_results', 100)) if request.GET.get('max_results') else None
    require_experience = request.GET.get('require_experience') == 'true'
    sort_by = request.GET.get('sort_by', 'overall_score')
    
    applications = Application.objects.filter(
        job=job,
        status__in=['NEW', 'SCREENING', 'REVIEW']
    ).select_related('candidate')
    
    engine = ScoringEngine()
    
    # Build job requirements
    job_skills = []
    if job.required_skills:
        job_skills = [s.strip() for s in job.required_skills.split(',') if s.strip()]
    
    job_requirements = {
        'skills': job_skills,
        'experience_years': getattr(job, 'experience_years', 0) or 0,
        'education_level': getattr(job, 'education_level', '') or '',
    }
    
    scored_candidates = []
    
    for application in applications:
        candidate = application.candidate
        
        parsed_resume = {'skills': [], 'experience_years': 0, 'education': []}
        
        if application.resume:
            try:
                result = process_and_parse_resume(application.resume.path)
                if result.get('parsed_data'):
                    parsed_resume = result['parsed_data']
            except Exception:
                pass
        
        if not parsed_resume.get('skills') and candidate.skills:
            parsed_resume['skills'] = [s.strip() for s in candidate.skills.split(',') if s.strip()]
        
        scoring_result = engine.score_candidate(
            parsed_resume=parsed_resume,
            job_requirements=job_requirements
        )
        
        scored_candidates.append((
            {'id': application.pk, 'name': candidate.full_name, 'email': candidate.email},
            scoring_result
        ))
    
    # Apply shortlisting
    ranked = ShortlistManager.rank_candidates(
        scored_candidates,
        min_score=min_score,
        max_results=max_results,
        sort_by=sort_by,
        require_experience=require_experience
    )
    
    # Handle export requests
    export_format = request.GET.get('export')
    if export_format == 'csv':
        candidates_for_export = [(c, r) for c, r, rank in ranked]
        response = StreamingHttpResponse(
            stream_csv_export(candidates_for_export, include_details=True),
            content_type='text/csv'
        )
        response['Content-Disposition'] = f'attachment; filename="shortlist_{job.pk}.csv"'
        return response
    elif export_format == 'json':
        candidates_for_export = [(c, r) for c, r, rank in ranked]
        response = StreamingHttpResponse(
            stream_json_export(candidates_for_export),
            content_type='application/json'
        )
        response['Content-Disposition'] = f'attachment; filename="shortlist_{job.pk}.jsonl"'
        return response
    
    # Handle bulk shortlist action
    if request.method == 'POST':
        selected_ids = request.POST.getlist('selected_applications')
        action = request.POST.get('action')
        
        if action == 'shortlist' and selected_ids:
            # Move selected applications to interview status
            count = 0
            for app_id in selected_ids:
                try:
                    application = Application.objects.get(pk=app_id, job=job)
                    application.update_status('INTERVIEW', user=request.user, notes='Shortlisted via advanced scoring')
                    count += 1
                except Application.DoesNotExist:
                    continue
            
            messages.success(request, f'{count} candidates shortlisted for interview.')
            
            # Log the action
            AuditLog.objects.create(
                user=request.user,
                action='UPDATE',
                model_name='Application',
                object_repr=f"Bulk shortlisted {count} candidates for {job.title}"
            )
    
    return render(request, 'candidates/shortlist_candidates.html', {
        'job': job,
        'ranked_candidates': ranked,
        'min_score': min_score,
        'max_results': max_results,
        'require_experience': require_experience,
        'sort_by': sort_by,
        'total_applications': len(scored_candidates),
        'shortlisted_count': len(ranked),
    })


def extract_keywords_from_text(text):
    """Extract important keywords from job description text"""
    import re
    from collections import Counter
    
    # Common stop words to filter out
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
        'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
        'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need',
        'we', 'you', 'they', 'our', 'your', 'their', 'this', 'that', 'these',
        'those', 'it', 'its', 'all', 'any', 'both', 'each', 'more', 'most',
        'other', 'some', 'such', 'than', 'too', 'very', 'just', 'also',
        'work', 'working', 'job', 'position', 'role', 'team', 'company',
    }
    
    # Tokenize and filter
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    words = [w for w in words if w not in stop_words and len(w) > 3]
    
    # Count frequencies and return top keywords
    word_counts = Counter(words)
    return [word for word, count in word_counts.most_common(30)]


# =============================================================================
# MODULE 7: INTERVIEWS + FEEDBACK VIEWS
# =============================================================================

@login_required
def interview_list(request):
    """List all interviews with filtering - only shows latest round for each application"""
    from django.db.models import Max, OuterRef, Subquery
    
    # Subquery to get the maximum round number for each application
    max_round_subquery = (
        Interview.objects
        .filter(application=OuterRef('application'))
        .values('application')
        .annotate(max_round=Max('round_number'))
        .values('max_round')
    )
    
    # Only show interviews that are the latest round for their application
    interviews = (
        Interview.objects
        .select_related("application__candidate", "application__job", "primary_interviewer")
        .prefetch_related("additional_interviewers", "feedback")
        .annotate(max_round_for_app=Subquery(max_round_subquery))
        .filter(round_number=models.F('max_round_for_app'))
        .order_by("-scheduled_at")
    )

    annotated = interviews.annotate(fb_count=Count("feedback"))

    stats = {
        "total": interviews.count(),
        "today": interviews.filter(scheduled_at__date=timezone.now().date()).count(),
        "upcoming": interviews.filter(scheduled_at__gt=timezone.now()).count(),
        "pending_feedback": annotated.filter(
            status="COMPLETED", fb_count=0
        ).count(),
    }

    return render(request, "candidates/interview_list.html", {
        "interviews": interviews,
        "stats": stats,
    })


@login_required
def interview_calendar(request):
    """Calendar view of interviews"""
    # Get month/year from query params or use current
    import calendar
    from datetime import datetime, timedelta
    
    year = int(request.GET.get('year', timezone.now().year))
    month = int(request.GET.get('month', timezone.now().month))
    
    # Get first and last day of month
    first_day = datetime(year, month, 1)
    last_day = datetime(year, month, calendar.monthrange(year, month)[1], 23, 59, 59)
    
    # Subquery to get max round for each application
    from django.db.models import Max, OuterRef, Subquery
    max_round_subquery = (
        Interview.objects
        .filter(application=OuterRef('application'))
        .values('application')
        .annotate(max_round=Max('round_number'))
        .values('max_round')
    )
    
    # Only show interviews that are the latest round for their application
    interviews = Interview.objects.filter(
        scheduled_at__range=[first_day, last_day]
    ).select_related('application__candidate', 'application__job', 'primary_interviewer').annotate(
        max_round_for_app=Subquery(max_round_subquery)
    ).filter(round_number=models.F('max_round_for_app'))
    
    # Group by date
    interviews_by_date = {}
    for interview in interviews:
        date_key = interview.scheduled_at.date()
        if date_key not in interviews_by_date:
            interviews_by_date[date_key] = []
        interviews_by_date[date_key].append(interview)
    
    # Generate calendar data
    cal = calendar.Calendar(firstweekday=6)  # Sunday start
    month_days = cal.monthdayscalendar(year, month)
    
    # Previous/next month
    if month == 1:
        prev_month, prev_year = 12, year - 1
    else:
        prev_month, prev_year = month - 1, year
    
    if month == 12:
        next_month, next_year = 1, year + 1
    else:
        next_month, next_year = month + 1, year
    
    return render(request, 'candidates/interview_calendar.html', {
        'year': year,
        'month': month,
        'month_name': calendar.month_name[month],
        'month_days': month_days,
        'interviews_by_date': interviews_by_date,
        'prev_month': prev_month,
        'prev_year': prev_year,
        'next_month': next_month,
        'next_year': next_year,
        'today': timezone.now().date(),
    })


@login_required
def interview_detail(request, pk):
    """View interview details and feedback"""
    interview = get_object_or_404(
        Interview.objects.select_related(
            'application__candidate',
            'application__job',
            'primary_interviewer',
            'created_by'
        ).prefetch_related('additional_interviewers', 'feedback__interviewer'),
        pk=pk
    )
    
    # Check if this is the final round (feedback only allowed for final round)
    is_final_round = interview.interview_type == 'FINAL'
    
    # Check if current user can submit feedback (only for final round)
    can_submit_feedback = (
        is_final_round and
        (request.user == interview.primary_interviewer or
        request.user in interview.additional_interviewers.all())
    )
    
    # Check if user already submitted feedback
    existing_feedback = interview.feedback.filter(interviewer=request.user).first()
    
    return render(request, 'candidates/interview_detail.html', {
        'interview': interview,
        'can_submit_feedback': can_submit_feedback,
        'existing_feedback': existing_feedback,
        'all_feedback': interview.feedback.select_related('interviewer').all(),
        'is_final_round': is_final_round,
    })


@login_required
def interview_schedule(request, application_id=None):
    """Schedule a new interview"""
    from .email_service import send_interview_scheduled_email
    
    application = None
    if application_id:
        application = get_object_or_404(Application, pk=application_id)
    
    if request.method == 'POST':
        app_id = request.POST.get('application') or application_id
        application = get_object_or_404(Application, pk=app_id)
        
        # Parse datetime
        scheduled_date = request.POST.get('scheduled_date')
        scheduled_time = request.POST.get('scheduled_time')
        scheduled_at = timezone.datetime.strptime(
            f"{scheduled_date} {scheduled_time}", 
            "%Y-%m-%d %H:%M"
        )
        # Make timezone aware
        scheduled_at = timezone.make_aware(scheduled_at)
        
        # Determine round number
        existing_rounds = Interview.objects.filter(application=application).count()
        round_number = existing_rounds + 1
        
        interview = Interview.objects.create(
            application=application,
            interview_type=request.POST.get('interview_type', 'VIDEO'),
            round_number=round_number,
            title=request.POST.get('title', ''),
            description=request.POST.get('description', ''),
            scheduled_at=scheduled_at,
            duration_minutes=int(request.POST.get('duration', 60)),
            location=request.POST.get('location', ''),
            primary_interviewer_id=request.POST.get('primary_interviewer'),
            status='SCHEDULED',
            created_by=request.user,
            internal_notes=request.POST.get('internal_notes', ''),
        )
        
        # Add additional interviewers
        additional_ids = request.POST.getlist('additional_interviewers')
        if additional_ids:
            interview.additional_interviewers.set(additional_ids)
        
        # Update application status if not already in interview
        if application.status not in ['INTERVIEW', 'OFFER', 'HIRED']:
            application.status = 'INTERVIEW'
            application.save(update_fields=['status'])
        
        # Send email notification to candidate
        email_sent = send_interview_scheduled_email(interview)
        
        # Log action
        AuditLog.objects.create(
            user=request.user,
            action='CREATE',
            model_name='Interview',
            object_repr=str(interview)
        )
        
        if email_sent:
            messages.success(request, f'Interview scheduled for {application.candidate.full_name}! Email notification sent to {application.candidate.email}.')
        else:
            messages.success(request, f'Interview scheduled for {application.candidate.full_name}!')
            messages.warning(request, 'Could not send email notification to candidate.')
        
        return redirect('interview_detail', pk=interview.pk)
    
    # GET request - show form
    applications = Application.objects.filter(
        status__in=['SCREENING', 'REVIEW', 'INTERVIEW']
    ).select_related('candidate', 'job')
    
    return render(request, 'candidates/interview_schedule.html', {
        'application': application,
        'applications': applications,
        'type_choices': Interview.INTERVIEW_TYPES,
        'interviewers': User.objects.filter(is_active=True).order_by('first_name'),
    })


@login_required
def interview_update(request, pk):
    """Update interview details"""
    interview = get_object_or_404(Interview, pk=pk)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'update':
            interview.interview_type = request.POST.get('interview_type', interview.interview_type)
            interview.title = request.POST.get('title', interview.title)
            interview.description = request.POST.get('description', interview.description)
            interview.location = request.POST.get('location', interview.location)
            interview.duration_minutes = int(request.POST.get('duration', interview.duration_minutes))
            
            # Update scheduling
            scheduled_date = request.POST.get('scheduled_date')
            scheduled_time = request.POST.get('scheduled_time')
            if scheduled_date and scheduled_time:
                scheduled_at = timezone.datetime.strptime(
                    f"{scheduled_date} {scheduled_time}", 
                    "%Y-%m-%d %H:%M"
                )
                interview.scheduled_at = timezone.make_aware(scheduled_at)
            
            interview.primary_interviewer_id = request.POST.get('primary_interviewer')
            interview.internal_notes = request.POST.get('internal_notes', '')
            interview.save()
            
            # Update additional interviewers
            additional_ids = request.POST.getlist('additional_interviewers')
            interview.additional_interviewers.set(additional_ids)
            
            messages.success(request, 'Interview updated successfully!')
            
        elif action == 'cancel':
            interview.cancel(reason=request.POST.get('cancel_reason', ''), user=request.user)
            messages.warning(request, 'Interview cancelled.')
            
        elif action == 'complete':
            interview.complete(user=request.user)
            messages.success(request, 'Interview marked as completed.')
            
        elif action == 'reschedule':
            interview.status = 'RESCHEDULED'
            interview.save(update_fields=['status'])
            # Redirect to schedule new interview
            return redirect('interview_schedule', application_id=interview.application_id)
        
        return redirect('interview_detail', pk=interview.pk)
    
    return render(request, 'candidates/interview_update.html', {
        'interview': interview,
        'type_choices': Interview.INTERVIEW_TYPES,
        'status_choices': Interview.STATUS_CHOICES,
        'interviewers': User.objects.filter(is_active=True).order_by('first_name'),
    })


@login_required
def interview_feedback_submit(request, interview_id):
    """Submit feedback for an interview - only allowed for final round"""
    interview = get_object_or_404(Interview, pk=interview_id)
    
    # Check if this is the final round (interview type is FINAL)
    if interview.interview_type != 'FINAL':
        messages.error(request, 'Feedback can only be submitted for final round interviews.')
        return redirect('interview_detail', pk=interview_id)
    
    # Check if user is an interviewer
    is_interviewer = (
        request.user == interview.primary_interviewer or
        request.user in interview.additional_interviewers.all()
    )
    
    # Allow HR/Admin to submit on behalf of others
    if not is_interviewer and request.user.role not in ['ADMIN', 'HR']:
        messages.error(request, 'You are not authorized to submit feedback for this interview.')
        return redirect('interview_detail', pk=interview_id)
    
    # Check for existing feedback
    existing = InterviewFeedback.objects.filter(
        interview=interview, 
        interviewer=request.user
    ).first()
    
    if request.method == 'POST':
        feedback_data = {
            'interview': interview,
            'interviewer': request.user,
            'technical_skills': request.POST.get('technical_skills') or None,
            'communication': request.POST.get('communication') or None,
            'problem_solving': request.POST.get('problem_solving') or None,
            'cultural_fit': request.POST.get('cultural_fit') or None,
            'experience_relevance': request.POST.get('experience_relevance') or None,
            'overall_rating': request.POST.get('overall_rating'),
            'strengths': request.POST.get('strengths', ''),
            'weaknesses': request.POST.get('weaknesses', ''),
            'notes': request.POST.get('notes', ''),
            'recommendation': request.POST.get('recommendation'),
            'is_private': request.POST.get('is_private') == 'on',
        }
        
        # Track if we need to check for offer letter status after save
        recommendation = request.POST.get('recommendation')
        application_status_before = interview.application.status
        
        if existing:
            for key, value in feedback_data.items():
                if key != 'interview' and key != 'interviewer':
                    setattr(existing, key, value)
            existing.save()
            messages.success(request, 'Feedback updated successfully!')
        else:
            InterviewFeedback.objects.create(**feedback_data)
            messages.success(request, 'Feedback submitted successfully!')
        
        # Mark interview as completed if not already
        if interview.status != 'COMPLETED':
            interview.status = 'COMPLETED'
            interview.save(update_fields=['status'])
        
        # Refresh application to check if status was updated to OFFER
        interview.application.refresh_from_db()
        if application_status_before != 'OFFER' and interview.application.status == 'OFFER':
            messages.info(
                request, 
                f'🎉 Based on the positive feedback ({recommendation}), an offer letter has been '
                f'automatically sent to {interview.application.candidate.full_name}!'
            )
        
        return redirect('interview_detail', pk=interview_id)
    
    return render(request, 'candidates/interview_feedback_form.html', {
        'interview': interview,
        'existing_feedback': existing,
        'rating_choices': InterviewFeedback.RATING_CHOICES,
        'recommendation_choices': InterviewFeedback.RECOMMENDATION_CHOICES,
    })


@login_required
def interview_feedback_detail(request, pk):
    """View detailed feedback"""
    feedback = get_object_or_404(
        InterviewFeedback.objects.select_related(
            'interview__application__candidate',
            'interview__application__job',
            'interviewer'
        ),
        pk=pk
    )
    
    # Check visibility for private feedback
    if feedback.is_private and request.user.role not in ['ADMIN', 'HR']:
        if request.user != feedback.interviewer:
            messages.error(request, 'This feedback is private.')
            return redirect('interview_detail', pk=feedback.interview_id)
    
    return render(request, 'candidates/interview_feedback_detail.html', {
        'feedback': feedback,
    })


@login_required
def automation_rules_list(request):
    """List and manage automation rules"""
    if request.user.role not in ['ADMIN', 'HR']:
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    rules = InterviewAutomationRule.objects.all()
    
    return render(request, 'candidates/automation_rules_list.html', {
        'rules': rules,
        'trigger_choices': InterviewAutomationRule.TRIGGER_CHOICES,
        'action_choices': InterviewAutomationRule.ACTION_CHOICES,
    })


@login_required
def automation_rule_create(request):
    """Create a new automation rule"""
    if request.user.role not in ['ADMIN', 'HR']:
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    if request.method == 'POST':
        rule = InterviewAutomationRule.objects.create(
            name=request.POST.get('name'),
            description=request.POST.get('description', ''),
            trigger_type=request.POST.get('trigger_type'),
            threshold_value=request.POST.get('threshold_value') or None,
            interview_type=request.POST.get('interview_type', ''),
            min_round=int(request.POST.get('min_round', 1)),
            action_type=request.POST.get('action_type'),
            target_status=request.POST.get('target_status', ''),
            is_active=request.POST.get('is_active') == 'on',
            priority=int(request.POST.get('priority', 10)),
        )
        
        messages.success(request, f'Automation rule "{rule.name}" created!')
        return redirect('automation_rules_list')
    
    return render(request, 'candidates/automation_rule_form.html', {
        'trigger_choices': InterviewAutomationRule.TRIGGER_CHOICES,
        'action_choices': InterviewAutomationRule.ACTION_CHOICES,
        'interview_types': Interview.INTERVIEW_TYPES,
        'status_choices': Application.STATUS_CHOICES,
    })


@login_required
def automation_rule_update(request, pk):
    """Update an automation rule"""
    if request.user.role not in ['ADMIN', 'HR']:
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    rule = get_object_or_404(InterviewAutomationRule, pk=pk)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'delete':
            rule.delete()
            messages.success(request, 'Rule deleted.')
            return redirect('automation_rules_list')
        
        rule.name = request.POST.get('name', rule.name)
        rule.description = request.POST.get('description', rule.description)
        rule.trigger_type = request.POST.get('trigger_type', rule.trigger_type)
        rule.threshold_value = request.POST.get('threshold_value') or None
        rule.interview_type = request.POST.get('interview_type', '')
        rule.min_round = int(request.POST.get('min_round', rule.min_round))
        rule.action_type = request.POST.get('action_type', rule.action_type)
        rule.target_status = request.POST.get('target_status', '')
        rule.is_active = request.POST.get('is_active') == 'on'
        rule.priority = int(request.POST.get('priority', rule.priority))
        rule.save()
        
        messages.success(request, f'Rule "{rule.name}" updated!')
        return redirect('automation_rules_list')
    
    return render(request, 'candidates/automation_rule_form.html', {
        'rule': rule,
        'trigger_choices': InterviewAutomationRule.TRIGGER_CHOICES,
        'action_choices': InterviewAutomationRule.ACTION_CHOICES,
        'interview_types': Interview.INTERVIEW_TYPES,
        'status_choices': Application.STATUS_CHOICES,
    })


@login_required
def my_interviews(request):
    """View interviews where current user is an interviewer - only shows latest round"""
    from django.db.models import Max, OuterRef, Subquery
    
    # Subquery to get max round for each application
    max_round_subquery = (
        Interview.objects
        .filter(application=OuterRef('application'))
        .values('application')
        .annotate(max_round=Max('round_number'))
        .values('max_round')
    )
    
    interviews = Interview.objects.filter(
        Q(primary_interviewer=request.user) |
        Q(additional_interviewers=request.user)
    ).select_related(
        'application__candidate',
        'application__job'
    ).prefetch_related('feedback').annotate(
        max_round_for_app=Subquery(max_round_subquery)
    ).filter(round_number=models.F('max_round_for_app')).distinct()
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        interviews = interviews.filter(status=status)
    
    # Show pending feedback
    pending_feedback = request.GET.get('pending_feedback')
    if pending_feedback:
        interviews = interviews.filter(status='COMPLETED').exclude(
            feedback__interviewer=request.user
        )
    
    # Stats
    total = interviews.count()
    upcoming = interviews.filter(scheduled_at__gte=timezone.now(), status='SCHEDULED').count()
    needs_feedback = interviews.filter(status='COMPLETED').exclude(
        feedback__interviewer=request.user
    ).count()
    
    return render(request, 'candidates/my_interviews.html', {
        'interviews': interviews,
        'stats': {
            'total': total,
            'upcoming': upcoming,
            'needs_feedback': needs_feedback,
        },
        'status_choices': Interview.STATUS_CHOICES,
    })

