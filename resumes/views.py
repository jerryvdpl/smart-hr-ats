"""
Resume Views - Module 4 & 5
Handles resume upload, download, management, and parsing with robust validation and error handling.
"""
import os
import logging
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import FileResponse, JsonResponse, Http404
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.core.exceptions import ValidationError

from .models import Resume
from .validators import (
    validate_resume_file, 
    ResumeValidationError,
    get_file_info,
    MAX_FILE_SIZE_MB,
    ALLOWED_EXTENSIONS
)
from .services import (
    process_resume_file, 
    clean_extracted_text,
    calculate_file_hash,
    TextExtractionError,
    parse_resume_text,
    extract_skills_from_text,
    normalize_skills,
    calculate_skill_match,
    process_and_parse_resume,
    update_resume_with_parsed_data,
    get_resume_summary,
    match_resume_to_job,
)
from candidates.models import Candidate

# Configure logging
logger = logging.getLogger(__name__)


@login_required
def resume_list(request):
    """
    Display list of all resumes with search and filter capabilities.
    """
    resumes = Resume.objects.select_related('candidate').all()
    
    # Search functionality
    search = request.GET.get('search', '').strip()
    if search:
        resumes = resumes.filter(
            candidate__first_name__icontains=search
        ) | resumes.filter(
            candidate__last_name__icontains=search
        ) | resumes.filter(
            original_filename__icontains=search
        )
    
    # Filter by processing status
    status_filter = request.GET.get('status')
    if status_filter:
        resumes = resumes.filter(text_extraction_status=status_filter)
    
    # Filter by file type
    file_type = request.GET.get('file_type')
    if file_type:
        resumes = resumes.filter(file_extension=file_type)
    
    context = {
        'resumes': resumes,
        'search': search,
        'status_filter': status_filter,
        'file_type': file_type,
        'allowed_extensions': ALLOWED_EXTENSIONS,
        'max_file_size_mb': MAX_FILE_SIZE_MB,
    }
    
    return render(request, 'resumes/resume_list.html', context)


@login_required
@require_http_methods(["GET", "POST"])
def resume_upload(request):
    """
    Handle resume file upload with comprehensive validation.
    
    Validates:
    - File type (PDF, DOC, DOCX only)
    - File size (max 10MB)
    - File content (magic number detection)
    - Duplicate detection (via file hash)
    
    On successful upload:
    - Stores file with metadata
    - Extracts raw text content
    - Returns appropriate success/error feedback
    """
    candidates = Candidate.objects.filter(is_active=True).order_by('first_name', 'last_name')
    
    # Pre-select candidate if provided in URL
    preselected_candidate = request.GET.get('candidate')
    
    context = {
        'candidates': candidates,
        'preselected_candidate': preselected_candidate,
        'allowed_extensions': ', '.join(ALLOWED_EXTENSIONS),
        'max_file_size_mb': MAX_FILE_SIZE_MB,
    }
    
    if request.method == 'POST':
        candidate_id = request.POST.get('candidate')
        uploaded_file = request.FILES.get('file')
        set_as_primary = request.POST.get('set_as_primary') == 'on'
        
        # Basic validation
        errors = []
        
        if not candidate_id:
            errors.append("Please select a candidate.")
        
        if not uploaded_file:
            errors.append("Please select a file to upload.")
        
        if errors:
            for error in errors:
                messages.error(request, error)
            return render(request, 'resumes/resume_upload.html', context)
        
        # Validate candidate exists
        try:
            candidate = Candidate.objects.get(pk=candidate_id, is_active=True)
        except Candidate.DoesNotExist:
            messages.error(request, "Selected candidate not found or is inactive.")
            return render(request, 'resumes/resume_upload.html', context)
        
        # Validate the uploaded file
        try:
            file_info = validate_resume_file(uploaded_file)
            logger.info(f"File validation passed for: {uploaded_file.name}")
        except ResumeValidationError as e:
            messages.error(request, f"File validation failed: {e.message}")
            logger.warning(f"File validation failed for {uploaded_file.name}: {e.message}")
            return render(request, 'resumes/resume_upload.html', context)
        except ValidationError as e:
            messages.error(request, f"File validation failed: {e.message}")
            return render(request, 'resumes/resume_upload.html', context)
        
        # Check for duplicate files (by hash)
        try:
            file_hash = calculate_file_hash(uploaded_file)
            existing_resume = Resume.objects.filter(
                candidate=candidate,
                file_hash=file_hash
            ).first()
            
            if existing_resume:
                messages.warning(
                    request, 
                    f"This file appears to be a duplicate of an existing resume "
                    f"uploaded on {existing_resume.uploaded_at.strftime('%Y-%m-%d')}."
                )
                # Allow upload but warn - user might want to keep both versions
        except Exception as e:
            logger.warning(f"Could not check for duplicates: {e}")
            file_hash = ''
        
        # Process the file and extract text
        try:
            with transaction.atomic():
                # Get file metadata
                file_extension = os.path.splitext(uploaded_file.name)[1].lower()
                
                # Create the resume record
                resume = Resume(
                    candidate=candidate,
                    file=uploaded_file,
                    original_filename=uploaded_file.name,
                    file_size=uploaded_file.size,
                    file_extension=file_extension,
                    file_hash=file_hash,
                    text_extraction_status='processing',
                )
                resume.save()
                
                # Extract text content
                try:
                    processing_result = process_resume_file(
                        resume.file.open('rb'),
                        uploaded_file.name
                    )
                    
                    if processing_result['success']:
                        cleaned_text = clean_extracted_text(processing_result['extracted_text'])
                        resume.mark_processing_completed(cleaned_text)
                        
                        if set_as_primary:
                            resume.set_as_primary()
                        
                        messages.success(
                            request, 
                            f"Resume '{uploaded_file.name}' uploaded and processed successfully! "
                            f"Extracted {len(cleaned_text):,} characters of text."
                        )
                    else:
                        resume.mark_processing_failed(processing_result['error_message'])
                        messages.warning(
                            request,
                            f"Resume uploaded but text extraction failed: {processing_result['error_message']}. "
                            "You can try re-processing later."
                        )
                        
                except TextExtractionError as e:
                    resume.mark_processing_failed(e.message)
                    messages.warning(
                        request,
                        f"Resume uploaded but text extraction failed: {e.message}. "
                        "The file is saved and you can try re-processing later."
                    )
                
                logger.info(f"Resume {resume.pk} created for candidate {candidate_id}")
                
                # Redirect based on context
                if preselected_candidate:
                    return redirect('candidate_detail', pk=candidate_id)
                return redirect('resume_detail', pk=resume.pk)
                
        except Exception as e:
            logger.exception(f"Error saving resume: {e}")
            messages.error(
                request, 
                "An unexpected error occurred while saving the resume. Please try again."
            )
            return render(request, 'resumes/resume_upload.html', context)
    
    return render(request, 'resumes/resume_upload.html', context)


@login_required
def resume_detail(request, pk):
    """
    Display detailed view of a resume including extracted text preview.
    """
    resume = get_object_or_404(Resume.objects.select_related('candidate'), pk=pk)
    
    context = {
        'resume': resume,
        'text_preview': resume.parsed_text[:2000] if resume.parsed_text else '',
        'text_length': len(resume.parsed_text) if resume.parsed_text else 0,
    }
    
    return render(request, 'resumes/resume_detail.html', context)


@login_required
def resume_download(request, pk):
    """
    Download a resume file with proper error handling.
    """
    resume = get_object_or_404(Resume, pk=pk)
    
    try:
        # Check if file exists
        if not resume.file:
            raise Http404("Resume file not found.")
        
        # Open and return the file
        file_handle = resume.file.open('rb')
        response = FileResponse(
            file_handle, 
            as_attachment=True, 
            filename=resume.original_filename
        )
        
        # Set content type based on file extension
        content_types = {
            '.pdf': 'application/pdf',
            '.doc': 'application/msword',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        }
        content_type = content_types.get(resume.file_extension, 'application/octet-stream')
        response['Content-Type'] = content_type
        
        logger.info(f"Resume {pk} downloaded by user {request.user.pk}")
        return response
        
    except FileNotFoundError:
        logger.error(f"Resume file not found on disk: {resume.pk}")
        messages.error(request, "The resume file could not be found. It may have been deleted.")
        return redirect('resume_list')
    except Exception as e:
        logger.exception(f"Error downloading resume {pk}: {e}")
        messages.error(request, "An error occurred while downloading the resume.")
        return redirect('resume_list')


@login_required
@require_http_methods(["GET", "POST"])
def resume_delete(request, pk):
    """
    Delete a resume with confirmation.
    """
    resume = get_object_or_404(Resume.objects.select_related('candidate'), pk=pk)
    candidate_id = resume.candidate_id
    
    if request.method == 'POST':
        try:
            filename = resume.original_filename
            
            # Delete the physical file
            if resume.file:
                try:
                    resume.file.delete(save=False)
                except Exception as e:
                    logger.warning(f"Could not delete file from storage: {e}")
            
            # Delete the database record
            resume.delete()
            
            messages.success(request, f'Resume "{filename}" deleted successfully!')
            logger.info(f"Resume {pk} deleted by user {request.user.pk}")
            
            # Redirect to candidate detail if we came from there
            if request.POST.get('return_to') == 'candidate':
                return redirect('candidate_detail', pk=candidate_id)
            return redirect('resume_list')
            
        except Exception as e:
            logger.exception(f"Error deleting resume {pk}: {e}")
            messages.error(request, "An error occurred while deleting the resume.")
            return redirect('resume_list')
    
    return render(request, 'resumes/resume_confirm_delete.html', {'resume': resume})


@login_required
@require_http_methods(["POST"])
def resume_reprocess(request, pk):
    """
    Re-process a resume to extract text again.
    Useful if initial extraction failed or was incomplete.
    """
    resume = get_object_or_404(Resume, pk=pk)
    
    try:
        resume.mark_processing_started()
        
        # Re-extract text
        processing_result = process_resume_file(
            resume.file.open('rb'),
            resume.original_filename
        )
        
        if processing_result['success']:
            cleaned_text = clean_extracted_text(processing_result['extracted_text'])
            resume.mark_processing_completed(cleaned_text)
            messages.success(
                request,
                f"Resume re-processed successfully! Extracted {len(cleaned_text):,} characters."
            )
        else:
            resume.mark_processing_failed(processing_result['error_message'])
            messages.error(
                request,
                f"Text extraction failed: {processing_result['error_message']}"
            )
            
    except Exception as e:
        logger.exception(f"Error re-processing resume {pk}: {e}")
        resume.mark_processing_failed(str(e))
        messages.error(request, f"An error occurred during re-processing: {str(e)}")
    
    return redirect('resume_detail', pk=pk)


@login_required
@require_http_methods(["POST"])
def resume_set_primary(request, pk):
    """
    Set a resume as the candidate's primary resume.
    """
    resume = get_object_or_404(Resume, pk=pk)
    
    try:
        resume.set_as_primary()
        messages.success(request, f'"{resume.original_filename}" is now the primary resume.')
    except Exception as e:
        logger.exception(f"Error setting primary resume {pk}: {e}")
        messages.error(request, "An error occurred while updating the resume.")
    
    return redirect('resume_detail', pk=pk)


# API endpoints for AJAX functionality
@login_required
@require_http_methods(["POST"])
def resume_upload_ajax(request):
    """
    Handle AJAX resume uploads with JSON response.
    Returns detailed status for JavaScript handling.
    """
    response_data = {
        'success': False,
        'message': '',
        'resume_id': None,
        'errors': []
    }
    
    candidate_id = request.POST.get('candidate')
    uploaded_file = request.FILES.get('file')
    
    # Validation
    if not candidate_id:
        response_data['errors'].append({'field': 'candidate', 'message': 'Please select a candidate.'})
    
    if not uploaded_file:
        response_data['errors'].append({'field': 'file', 'message': 'Please select a file.'})
    
    if response_data['errors']:
        response_data['message'] = 'Validation failed.'
        return JsonResponse(response_data, status=400)
    
    # Validate candidate
    try:
        candidate = Candidate.objects.get(pk=candidate_id, is_active=True)
    except Candidate.DoesNotExist:
        response_data['errors'].append({'field': 'candidate', 'message': 'Candidate not found.'})
        return JsonResponse(response_data, status=400)
    
    # Validate file
    try:
        validate_resume_file(uploaded_file)
    except ResumeValidationError as e:
        response_data['errors'].append({'field': 'file', 'message': e.message})
        return JsonResponse(response_data, status=400)
    
    # Create resume
    try:
        with transaction.atomic():
            file_extension = os.path.splitext(uploaded_file.name)[1].lower()
            file_hash = calculate_file_hash(uploaded_file)
            
            resume = Resume.objects.create(
                candidate=candidate,
                file=uploaded_file,
                original_filename=uploaded_file.name,
                file_size=uploaded_file.size,
                file_extension=file_extension,
                file_hash=file_hash,
                text_extraction_status='pending',
            )
            
            response_data['success'] = True
            response_data['message'] = 'Resume uploaded successfully!'
            response_data['resume_id'] = resume.pk
            response_data['resume_url'] = f'/resumes/{resume.pk}/'
            
            return JsonResponse(response_data)
            
    except Exception as e:
        logger.exception(f"AJAX upload error: {e}")
        response_data['message'] = 'An unexpected error occurred.'
        return JsonResponse(response_data, status=500)


@login_required
def resume_preview_text(request, pk):
    """
    Return extracted text for a resume (AJAX endpoint).
    """
    resume = get_object_or_404(Resume, pk=pk)
    
    return JsonResponse({
        'success': True,
        'text': resume.parsed_text,
        'status': resume.text_extraction_status,
        'error': resume.text_extraction_error,
    })


# =============================================================================
# MODULE 5: Resume Parsing Views
# =============================================================================

@login_required
@require_http_methods(["POST"])
def resume_parse(request, pk):
    """
    Parse a resume to extract structured data (skills, education, experience).
    """
    resume = get_object_or_404(Resume, pk=pk)
    
    # Check if text has been extracted
    if not resume.parsed_text:
        messages.error(request, "Resume text has not been extracted yet. Please reprocess the resume first.")
        return redirect('resume_detail', pk=pk)
    
    try:
        # Update status
        resume.skills_extraction_status = 'processing'
        resume.save(update_fields=['skills_extraction_status'])
        
        # Parse the resume
        parsed_data = parse_resume_text(resume.parsed_text)
        
        # Update resume with parsed data
        update_resume_with_parsed_data(resume, parsed_data)
        
        # Get counts for message
        skill_count = len(parsed_data.get('skills', []))
        edu_count = len(parsed_data.get('education', []))
        exp_count = len(parsed_data.get('experience', []))
        
        messages.success(
            request,
            f"Resume parsed successfully! Found {skill_count} skills, "
            f"{edu_count} education entries, and {exp_count} work experiences."
        )
        
    except Exception as e:
        logger.exception(f"Error parsing resume {pk}: {e}")
        resume.skills_extraction_status = 'failed'
        resume.save(update_fields=['skills_extraction_status'])
        messages.error(request, f"An error occurred during parsing: {str(e)}")
    
    return redirect('resume_detail', pk=pk)


@login_required
def resume_parsed_data(request, pk):
    """
    Return parsed resume data as JSON (AJAX endpoint).
    """
    resume = get_object_or_404(Resume, pk=pk)
    
    # Get parsed data from stored field or parse on-the-fly
    if resume.parsed_data:
        parsed_data = resume.parsed_data
    elif resume.parsed_text:
        parsed_data = parse_resume_text(resume.parsed_text)
    else:
        parsed_data = {}
    
    # Add summary
    summary = get_resume_summary(parsed_data) if parsed_data else {}
    
    return JsonResponse({
        'success': True,
        'parsed_data': parsed_data,
        'summary': summary,
        'skills_extraction_status': resume.skills_extraction_status,
    })


@login_required
def resume_skills(request, pk):
    """
    Return extracted skills for a resume (AJAX endpoint).
    """
    resume = get_object_or_404(Resume, pk=pk)
    
    # Get skills from parsed data or extract from text
    if resume.skills:
        skills = resume.skills
        categorized = None
    elif resume.parsed_text:
        skill_data = extract_skills_from_text(resume.parsed_text)
        skills = [s['skill'] for s in skill_data]
        
        # Categorize skills
        categorized = {}
        for s in skill_data:
            cat = s.get('category') or 'other'
            if cat not in categorized:
                categorized[cat] = []
            categorized[cat].append(s['skill'])
    else:
        skills = []
        categorized = {}
    
    return JsonResponse({
        'success': True,
        'skills': skills,
        'categorized': categorized,
        'total_count': len(skills),
    })


@login_required
def resume_match_job(request, pk, job_id):
    """
    Calculate match score between a resume and a specific job.
    """
    from jobs.models import Job
    
    resume = get_object_or_404(Resume, pk=pk)
    job = get_object_or_404(Job, pk=job_id)
    
    # Get or parse resume data
    if resume.parsed_data:
        parsed_data = resume.parsed_data
    elif resume.parsed_text:
        parsed_data = parse_resume_text(resume.parsed_text)
    else:
        return JsonResponse({
            'success': False,
            'error': 'Resume has not been processed yet.'
        }, status=400)
    
    # Calculate match
    match_result = match_resume_to_job(parsed_data, job)
    
    return JsonResponse({
        'success': True,
        'match_result': match_result,
        'job_title': job.title,
        'resume_id': pk,
    })


@login_required
def skill_taxonomy_view(request):
    """
    Display the skill taxonomy for reference.
    """
    from .skill_taxonomy import SKILL_TAXONOMY, get_all_categories, get_skills_by_category
    
    categories = get_all_categories()
    taxonomy_data = {}
    
    for category in categories:
        skills = get_skills_by_category(category)
        taxonomy_data[category] = skills
    
    context = {
        'taxonomy': taxonomy_data,
        'total_skills': sum(len(skills) for skills in taxonomy_data.values()),
        'categories': categories,
    }
    
    return render(request, 'resumes/skill_taxonomy.html', context)


@login_required
def normalize_skill_api(request):
    """
    API endpoint to normalize skill strings.
    POST: {"skills": ["python", "js", "ml"]}
    Returns: {"normalized": ["Python", "JavaScript", "Machine Learning"]}
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required'}, status=405)
    
    try:
        data = json.loads(request.body)
        skills = data.get('skills', [])
        
        if not isinstance(skills, list):
            return JsonResponse({'error': 'skills must be a list'}, status=400)
        
        normalized = normalize_skills(skills)
        
        return JsonResponse({
            'success': True,
            'original': skills,
            'normalized': normalized,
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def batch_parse_resumes(request):
    """
    Parse multiple resumes that haven't been parsed yet.
    """
    if request.method != 'POST':
        # Show resumes that need parsing
        pending_resumes = Resume.objects.filter(
            text_extraction_status='completed',
            skills_extraction_status='pending'
        ).select_related('candidate')[:50]
        
        context = {
            'pending_resumes': pending_resumes,
            'pending_count': pending_resumes.count(),
        }
        return render(request, 'resumes/batch_parse.html', context)
    
    # Process batch
    resume_ids = request.POST.getlist('resume_ids')
    
    if not resume_ids:
        messages.warning(request, "No resumes selected for parsing.")
        return redirect('batch_parse_resumes')
    
    success_count = 0
    error_count = 0
    
    for resume_id in resume_ids:
        try:
            resume = Resume.objects.get(pk=resume_id)
            
            if resume.parsed_text:
                parsed_data = parse_resume_text(resume.parsed_text)
                update_resume_with_parsed_data(resume, parsed_data)
                success_count += 1
            else:
                error_count += 1
                
        except Exception as e:
            logger.error(f"Error parsing resume {resume_id}: {e}")
            error_count += 1
    
    if success_count > 0:
        messages.success(request, f"Successfully parsed {success_count} resumes.")
    if error_count > 0:
        messages.warning(request, f"Failed to parse {error_count} resumes.")
    
    return redirect('batch_parse_resumes')

