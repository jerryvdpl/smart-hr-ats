"""
Candidates App Models - Core data models for candidate and application management.

This module contains the following key models:
- ATSAnalysis: Batch analysis results for candidate ranking
- ATSResult: Individual candidate scores and recommendations
- CandidateTag: Tagging system for candidate organization
- Candidate: Core candidate profile with authentication support
- Application: Job applications with status tracking pipeline
- Interview: Interview scheduling and management
- InterviewFeedback: Interviewer feedback with recommendation triggers
- InterviewAutomationRule: Automated interview scheduling rules

The hiring workflow follows this pipeline:
    NEW -> SCREENING -> INTERVIEW -> OFFER -> HIRED
                   \-> REJECTED (can happen at any stage)
"""

from django.db import models
from django.contrib.auth.hashers import make_password, check_password
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from jobs.models import Job


# =============================================================================
# ATS ANALYSIS MODELS - Batch candidate scoring and ranking
# =============================================================================

class ATSAnalysis(models.Model):
    """
    Store ATS analysis results for a batch of applications against a job.
    
    This model represents a single analysis run where multiple applications
    are scored against job requirements. Used for candidate ranking and
    shortlisting.
    
    Attributes:
        job: The job posting being analyzed
        created_by: HR user who initiated the analysis
        status: Processing status (pending, processing, completed, failed)
        total_applications: Number of applications in the batch
        processed_applications: Number successfully processed
    """
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='ats_analyses')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='ats_analyses'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    total_applications = models.PositiveIntegerField(default=0)
    processed_applications = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, default='pending', choices=[
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ])
    error_message = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'ATS Analysis'
        verbose_name_plural = 'ATS Analyses'
    
    def __str__(self):
        return f"ATS Analysis for {self.job.title} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def top_candidates(self):
        """Return top 10 candidates sorted by overall score"""
        return self.results.order_by('-overall_score')[:10]
    
    @property
    def qualified_count(self):
        """Count candidates scoring 60% or above"""
        return self.results.filter(overall_score__gte=60).count()
    
    @property
    def average_score(self):
        """Calculate average overall score"""
        from django.db.models import Avg
        avg = self.results.aggregate(avg=Avg('overall_score'))['avg']
        return round(avg, 1) if avg else 0


class ATSResult(models.Model):
    """Individual ATS result for a single application"""
    analysis = models.ForeignKey(ATSAnalysis, on_delete=models.CASCADE, related_name='results')
    application = models.ForeignKey('Application', on_delete=models.CASCADE, related_name='ats_results')
    
    # Scores
    overall_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    skills_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    experience_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    education_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Detailed match data (JSON)
    matched_skills = models.JSONField(default=list, blank=True)
    missing_skills = models.JSONField(default=list, blank=True)
    extra_skills = models.JSONField(default=list, blank=True)
    experience_details = models.JSONField(default=dict, blank=True)
    education_details = models.JSONField(default=dict, blank=True)
    
    # Recommendation
    recommendation = models.CharField(max_length=20, default='review', choices=[
        ('strong_match', 'Strong Match'),
        ('good_match', 'Good Match'),
        ('potential', 'Potential'),
        ('not_recommended', 'Not Recommended'),
    ])
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-overall_score']
        unique_together = ['analysis', 'application']
    
    def __str__(self):
        return f"{self.application.candidate.full_name} - {self.overall_score}%"
    
    def save(self, *args, **kwargs):
        # Auto-set recommendation based on score
        if self.overall_score >= 80:
            self.recommendation = 'strong_match'
        elif self.overall_score >= 65:
            self.recommendation = 'good_match'
        elif self.overall_score >= 50:
            self.recommendation = 'potential'
        else:
            self.recommendation = 'not_recommended'
        super().save(*args, **kwargs)


# =============================================================================
# CANDIDATE TAG MODEL - Organization and categorization
# =============================================================================

class CandidateTag(models.Model):
    """
    Tags for organizing and categorizing candidates.
    
    Tags can be used to:
    - Mark candidates as "High Potential", "Senior Level", etc.
    - Track candidate sources or pools
    - Create filtered views in the UI
    
    Example tags: "Python Expert", "Remote Only", "Immediate Joiner"
    """
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True)
    color = models.CharField(max_length=20, default='#6c757d', help_text="Color for UI display")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'Candidate Tag'
        verbose_name_plural = 'Candidate Tags'
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        # Auto-generate slug from name if not provided
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    @classmethod
    def get_or_create_tags(cls, tag_names):
        """
        Get or create tags from a list of names.
        
        Args:
            tag_names: List of tag name strings
            
        Returns:
            List of CandidateTag instances
        """
        from django.utils.text import slugify
        tags = []
        for name in tag_names:
            name = name.strip()
            if not name:
                continue
            tag, _ = cls.objects.get_or_create(
                slug=slugify(name),
                defaults={'name': name}
            )
            tags.append(tag)
        return tags


# =============================================================================
# CANDIDATE MODEL - Core candidate profile
# =============================================================================

class Candidate(models.Model):
    """
    Core candidate profile model.
    
    Candidates can:
    - Register and login through the candidate portal
    - Apply for jobs with resume uploads
    - Track their application status
    - Receive email notifications
    
    Once hired, a candidate's profile is linked to an Employee record
    and they cannot apply for other positions.
    
    Authentication:
        Candidates have their own authentication separate from staff users.
        Password is hashed using Django's make_password/check_password.
    """
    SOURCE_CHOICES = (
        ('WEBSITE', 'Company Website'),
        ('LINKEDIN', 'LinkedIn'),
        ('INDEED', 'Indeed'),
        ('REFERRAL', 'Employee Referral'),
        ('AGENCY', 'Recruitment Agency'),
        ('CAMPUS', 'Campus Hiring'),
        ('SOCIAL', 'Social Media'),
        ('OTHER', 'Other'),
    )
    
    # Basic Information
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True, error_messages={
        'unique': 'A candidate with this email already exists.'
    })
    password = models.CharField(max_length=128, blank=True)  # Hashed password for candidate portal login
    phone = models.CharField(max_length=20, blank=True, db_index=True)
    linkedin_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)
    skills = models.TextField(blank=True, help_text="Comma-separated list of skills")
    bio = models.TextField(blank=True)
    
    # Profile enhancements
    headline = models.CharField(max_length=200, blank=True)
    location = models.CharField(max_length=100, blank=True, db_index=True)
    experience_years = models.PositiveIntegerField(default=0)
    current_company = models.CharField(max_length=200, blank=True)
    current_position = models.CharField(max_length=200, blank=True)
    
    # Preferences
    expected_salary_min = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    expected_salary_max = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    willing_to_relocate = models.BooleanField(default=False)
    notice_period_days = models.PositiveIntegerField(default=30)
    
    # Tags for categorization
    tags = models.ManyToManyField(CandidateTag, blank=True, related_name='candidates')
    
    # Source tracking
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='WEBSITE')
    source_details = models.CharField(max_length=200, blank=True, help_text="Additional source info (referrer name, agency, etc.)")
    
    # Status
    is_active = models.BooleanField(default=True)
    is_email_verified = models.BooleanField(default=False)
    is_blacklisted = models.BooleanField(default=False, help_text="Blacklisted candidates cannot apply")
    blacklist_reason = models.TextField(blank=True)
    last_login = models.DateTimeField(null=True, blank=True)
    
    # Internal tracking
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_candidates'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def set_password(self, raw_password):
        self.password = make_password(raw_password)
    
    def check_password(self, raw_password):
        return check_password(raw_password, self.password)
    
    def clean(self):
        """Validate phone uniqueness if provided"""
        if self.phone:
            # Normalize phone number
            normalized_phone = ''.join(filter(str.isdigit, self.phone))
            existing = Candidate.objects.filter(phone__icontains=normalized_phone).exclude(pk=self.pk)
            if existing.exists():
                raise ValidationError({'phone': 'A candidate with this phone number already exists.'})
    
    def save(self, *args, **kwargs):
        # Normalize phone number on save
        if self.phone:
            self.phone = ''.join(filter(str.isdigit, self.phone))
        super().save(*args, **kwargs)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['phone']),
            models.Index(fields=['location']),
            models.Index(fields=['is_active', 'is_blacklisted']),
        ]
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def skills_list(self):
        """Return skills as a list"""
        if not self.skills:
            return []
        return [s.strip() for s in self.skills.split(',') if s.strip()]
    
    @property
    def active_applications_count(self):
        """Count of non-terminal applications"""
        return self.applications.exclude(status__in=['HIRED', 'REJECTED', 'WITHDRAWN']).count()
    
    @property
    def is_hired(self):
        """Check if candidate has been hired"""
        if hasattr(self, 'employee_record') and self.employee_record:
            return True
        return self.applications.filter(status='HIRED').exists()
    
    @property
    def tags_list(self):
        """Return tags as a list of names"""
        return list(self.tags.values_list('name', flat=True))
    
    def add_tags(self, tag_names):
        """Add tags from a list of names"""
        tags = CandidateTag.get_or_create_tags(tag_names)
        self.tags.add(*tags)
    
    def remove_tags(self, tag_names):
        """Remove tags by names"""
        self.tags.filter(name__in=tag_names).delete()
    
    def can_apply(self, job):
        """
        Check if candidate can apply to a job.
        
        Validation rules:
        1. Blacklisted candidates cannot apply
        2. Hired candidates cannot apply to other positions
        3. Job must be open for applications
        4. Cannot apply to the same job twice
        
        Args:
            job: Job instance to check
            
        Returns:
            Tuple (can_apply: bool, reason: str or None)
        """
        if self.is_blacklisted:
            return False, "You are not allowed to apply at this time."
        
        # Check if candidate has been hired (has employee record or hired application)
        if hasattr(self, 'employee_record') and self.employee_record:
            return False, "You have already been hired and cannot apply for other positions."
        
        if self.applications.filter(status='HIRED').exists():
            return False, "You have already been hired and cannot apply for other positions."
        
        if not job.is_accepting_applications:
            return False, "This job is no longer accepting applications."
        if self.applications.filter(job=job).exists():
            return False, "You have already applied to this job."
        return True, None


# =============================================================================
# APPLICATION MODEL - Job application tracking
# =============================================================================

class Application(models.Model):
    """
    Job application model tracking the hiring pipeline.
    
    Status Flow:
        NEW -> SCREENING -> INTERVIEW -> OFFER -> HIRED
                      \\-> REJECTED (can happen at any stage)
                      \\-> WITHDRAWN (candidate withdraws)
    
    When status changes to HIRED:
        - Employee record is automatically created
        - Candidate is restricted from applying to other jobs
        - Offer letter email is triggered (if feedback was positive)
    
    Resume Processing:
        - resume: The uploaded file
        - resume_text: Extracted plain text content
        - resume_parsed_data: Structured JSON from parsing (skills, experience, etc.)
    
    Scoring:
        - skills_score: Match percentage against job requirements
        - experience_score: Experience relevance score
        - education_score: Education match score
        - overall_score: Weighted combination of all scores
    """
    STATUS_CHOICES = (
        ('NEW', 'New'),
        ('SCREENING', 'Screening'),
        ('INTERVIEW', 'Interview'),
        ('OFFER', 'Offer'),
        ('HIRED', 'Hired'),
        ('REJECTED', 'Rejected'),
        ('WITHDRAWN', 'Withdrawn'),
    )
    
    REJECTION_REASONS = (
        ('SKILLS', 'Skills mismatch'),
        ('EXPERIENCE', 'Insufficient experience'),
        ('OVERQUALIFIED', 'Overqualified'),
        ('SALARY', 'Salary expectations too high'),
        ('CULTURE', 'Culture fit concerns'),
        ('NO_SHOW', 'No show for interview'),
        ('WITHDREW', 'Candidate withdrew'),
        ('POSITION_FILLED', 'Position filled'),
        ('OTHER', 'Other'),
    )
    
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name='applications')
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NEW')
    
    # Application documents
    resume = models.FileField(upload_to='application_resumes/', blank=True, null=True)
    resume_filename = models.CharField(max_length=255, blank=True)
    resume_text = models.TextField(blank=True, help_text="Extracted text from resume")
    resume_parsed_data = models.JSONField(default=dict, blank=True, help_text="Parsed resume data (skills, education, experience)")
    cover_letter = models.TextField(blank=True)
    
    # Scoring
    overall_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    skills_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    experience_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    education_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Rejection tracking
    rejection_reason = models.CharField(max_length=20, choices=REJECTION_REASONS, blank=True)
    rejection_notes = models.TextField(blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rejected_applications'
    )
    
    # HR tracking
    notes = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_applications'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    
    # Source tracking
    source = models.CharField(max_length=100, blank=True, help_text="How the candidate found this job")
    referral = models.CharField(max_length=200, blank=True)
    
    # Timestamps for pipeline tracking
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    screened_at = models.DateTimeField(null=True, blank=True)
    interviewed_at = models.DateTimeField(null=True, blank=True)
    offered_at = models.DateTimeField(null=True, blank=True)
    hired_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-applied_at']
        unique_together = ['candidate', 'job']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['applied_at']),
        ]
    
    def __str__(self):
        return f"{self.candidate} - {self.job}"
    
    def update_status(self, new_status, user=None, notes=None):
        """Update application status with timestamp tracking"""
        now = timezone.now()
        status_timestamp_map = {
            'SCREENING': 'screened_at',
            'INTERVIEW': 'interviewed_at',
            'OFFER': 'offered_at',
            'HIRED': 'hired_at',
            'REJECTED': 'rejected_at',
        }
        
        self.status = new_status
        if new_status in status_timestamp_map:
            setattr(self, status_timestamp_map[new_status], now)
        
        # Update notes if provided
        if notes:
            self.notes = notes
        
        # Track who reviewed it
        if user:
            self.reviewed_by = user
            self.reviewed_at = now
        
        self.save()
        
        # Auto-create employee when status changes to HIRED
        if new_status == 'HIRED':
            self._auto_create_employee(user)
        
        return self
    
    def _auto_create_employee(self, created_by=None):
        """Automatically create employee record when hired"""
        try:
            # Check if already has employee record
            if hasattr(self, 'employee_record') and self.employee_record:
                return
            
            from core.models import Employee
            Employee.create_from_application(self, created_by=created_by)
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"Auto-create employee failed: {e}")
    
    def reject(self, reason='OTHER', notes='', user=None):
        """Reject the application"""
        self.status = 'REJECTED'
        self.rejection_reason = reason
        self.rejection_notes = notes
        self.rejected_at = timezone.now()
        self.rejected_by = user
        self.save()
        return self
    
    def calculate_score(self):
        """Calculate overall score based on individual scores and weights"""
        from core.models import ScoringWeight
        
        scores = {
            'SKILLS': self.skills_score or 0,
            'EXPERIENCE': self.experience_score or 0,
            'EDUCATION': self.education_score or 0,
        }
        
        total_weight = 0
        weighted_sum = 0
        
        for weight in ScoringWeight.objects.filter(is_active=True):
            if weight.category in scores:
                weighted_sum += float(scores[weight.category]) * float(weight.weight)
                total_weight += float(weight.weight)
        
        if total_weight > 0:
            self.overall_score = weighted_sum / total_weight
            self.save(update_fields=['overall_score'])
        
        return self.overall_score
    
    @property
    def days_in_pipeline(self):
        """Calculate days since application"""
        return (timezone.now() - self.applied_at).days


# =============================================================================
# MODULE 7: INTERVIEWS + FEEDBACK
# =============================================================================

class Interview(models.Model):
    """Interview scheduling and tracking"""
    
    INTERVIEW_TYPES = [
        ('PHONE', 'Phone Screen'),
        ('VIDEO', 'Video Call'),
        ('ONSITE', 'On-site'),
        ('TECHNICAL', 'Technical Interview'),
        ('BEHAVIORAL', 'Behavioral Interview'),
        ('PANEL', 'Panel Interview'),
        ('FINAL', 'Final Round'),
    ]
    
    STATUS_CHOICES = [
        ('SCHEDULED', 'Scheduled'),
        ('CONFIRMED', 'Confirmed'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
        ('RESCHEDULED', 'Rescheduled'),
        ('NO_SHOW', 'No Show'),
    ]
    
    application = models.ForeignKey(
        Application, 
        on_delete=models.CASCADE, 
        related_name='interviews'
    )
    
    # Interview details
    interview_type = models.CharField(max_length=20, choices=INTERVIEW_TYPES, default='VIDEO')
    round_number = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True, help_text="Interview agenda, topics to cover, etc.")
    
    # Scheduling
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=60)
    location = models.CharField(max_length=255, blank=True, help_text="Room, video link, phone number, etc.")
    
    # Interviewers
    primary_interviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='interviews_as_primary'
    )
    additional_interviewers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='interviews_as_additional'
    )
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SCHEDULED')
    
    # Metadata
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_interviews'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Notes and reminders
    internal_notes = models.TextField(blank=True, help_text="Notes visible only to HR")
    reminder_sent = models.BooleanField(default=False)
    candidate_notified = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['scheduled_at']
        indexes = [
            models.Index(fields=['scheduled_at']),
            models.Index(fields=['status']),
            models.Index(fields=['application', 'round_number']),
        ]
    
    def __str__(self):
        return f"{self.application.candidate.full_name} - Round {self.round_number} ({self.get_interview_type_display()})"
    
    @property
    def end_time(self):
        """Calculate interview end time"""
        from datetime import timedelta
        return self.scheduled_at + timedelta(minutes=self.duration_minutes)
    
    @property
    def is_past(self):
        """Check if interview is in the past"""
        return timezone.now() > self.scheduled_at
    
    @property
    def is_upcoming(self):
        """Check if interview is in the future"""
        return timezone.now() < self.scheduled_at
    
    @property
    def all_interviewers(self):
        """Get all interviewers (primary + additional)"""
        interviewers = list(self.additional_interviewers.all())
        if self.primary_interviewer:
            interviewers.insert(0, self.primary_interviewer)
        return interviewers
    
    @property
    def average_rating(self):
        """Calculate average rating from all feedback"""
        from django.db.models import Avg
        avg = self.feedback.aggregate(avg=Avg('overall_rating'))['avg']
        return round(avg, 1) if avg else None
    
    @property
    def feedback_count(self):
        """Count feedback submissions"""
        return self.feedback.count()
    
    @property
    def pending_feedback(self):
        """Check if any interviewer hasn't submitted feedback"""
        submitted_by = set(self.feedback.values_list('interviewer_id', flat=True))
        all_interviewers = set([self.primary_interviewer_id] if self.primary_interviewer_id else [])
        all_interviewers.update(self.additional_interviewers.values_list('id', flat=True))
        return all_interviewers - submitted_by
    
    def complete(self, user=None):
        """Mark interview as completed"""
        self.status = 'COMPLETED'
        self.save(update_fields=['status', 'updated_at'])
    
    def cancel(self, reason='', user=None):
        """Cancel the interview"""
        self.status = 'CANCELLED'
        if reason:
            self.internal_notes = f"{self.internal_notes}\n\nCancellation reason: {reason}".strip()
        self.save(update_fields=['status', 'internal_notes', 'updated_at'])


class InterviewFeedback(models.Model):
    """Feedback from interviewers"""
    
    RATING_CHOICES = [
        (1, '1 - Poor'),
        (2, '2 - Below Average'),
        (3, '3 - Average'),
        (4, '4 - Good'),
        (5, '5 - Excellent'),
    ]
    
    RECOMMENDATION_CHOICES = [
        ('STRONG_YES', 'Strong Yes - Definitely Hire'),
        ('YES', 'Yes - Recommend Hiring'),
        ('MAYBE', 'Maybe - Need More Discussion'),
        ('NO', 'No - Do Not Recommend'),
        ('STRONG_NO', 'Strong No - Definitely Reject'),
    ]
    
    interview = models.ForeignKey(
        Interview, 
        on_delete=models.CASCADE, 
        related_name='feedback'
    )
    interviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='interview_feedback_given'
    )
    
    # Ratings (1-5 scale)
    technical_skills = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    communication = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    problem_solving = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    cultural_fit = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    experience_relevance = models.PositiveIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    overall_rating = models.PositiveIntegerField(choices=RATING_CHOICES)
    
    # Detailed feedback
    strengths = models.TextField(blank=True, help_text="Candidate's key strengths")
    weaknesses = models.TextField(blank=True, help_text="Areas for improvement")
    notes = models.TextField(blank=True, help_text="General interview notes")
    
    # Recommendation
    recommendation = models.CharField(max_length=20, choices=RECOMMENDATION_CHOICES)
    
    # Metadata
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_private = models.BooleanField(default=False, help_text="If true, only visible to HR/Admin")
    
    class Meta:
        ordering = ['-submitted_at']
        unique_together = ['interview', 'interviewer']
        verbose_name = 'Interview Feedback'
        verbose_name_plural = 'Interview Feedback'
    
    def __str__(self):
        return f"Feedback by {self.interviewer} for {self.interview}"
    
    @property
    def rating_average(self):
        """Calculate average of all category ratings"""
        ratings = [
            self.technical_skills,
            self.communication,
            self.problem_solving,
            self.cultural_fit,
            self.experience_relevance,
        ]
        valid_ratings = [r for r in ratings if r is not None]
        if valid_ratings:
            return round(sum(valid_ratings) / len(valid_ratings), 1)
        return self.overall_rating
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Trigger stage automation check after feedback is saved
        self._check_stage_automation()
        # Check for positive recommendations to send offer letter
        self._check_offer_letter_trigger()
    
    def _check_offer_letter_trigger(self):
        """
        Check if recommendation is Strong Yes or Yes and send offer letter.
        Also updates the application status to OFFER.
        """
        try:
            # Only process for final round interviews
            interview = self.interview
            if interview.interview_type != 'FINAL':
                return
            
            # Check if recommendation is positive
            if self.recommendation not in ['STRONG_YES', 'YES']:
                return
            
            application = interview.application
            
            # Don't send if already in OFFER, HIRED, or REJECTED status
            if application.status in ['OFFER', 'HIRED', 'REJECTED']:
                return
            
            # Get all feedback for this interview
            all_feedback = interview.feedback.all()
            
            # Check if all required feedback is submitted
            total_interviewers = 1 + interview.additional_interviewers.count()
            if all_feedback.count() < total_interviewers:
                return  # Wait for all feedback
            
            # Check if majority of feedback is positive (STRONG_YES or YES)
            positive_recommendations = [
                f for f in all_feedback 
                if f.recommendation in ['STRONG_YES', 'YES']
            ]
            
            # Require majority positive recommendations
            if len(positive_recommendations) < (total_interviewers / 2):
                return
            
            # Update application status to OFFER
            application.status = 'OFFER'
            application.offered_at = timezone.now()
            application.save(update_fields=['status', 'offered_at', 'updated_at'])
            
            # Send offer letter email
            from candidates.email_service import send_offer_letter_email
            send_offer_letter_email(application)
            
            # Create notification for HR
            from core.models import Notification, AuditLog
            try:
                Notification.objects.create(
                    title=f"Offer Letter Sent",
                    message=f"Offer letter automatically sent to {application.candidate.full_name} for {application.job.title} position based on positive interview feedback.",
                    notification_type='TASK'
                )
            except Exception:
                pass
            
            # Log the action
            try:
                AuditLog.objects.create(
                    action='UPDATE',
                    model_name='Application',
                    object_repr=f"Auto-offer sent to {application.candidate.full_name} for {application.job.title} (Recommendation: {self.recommendation})"
                )
            except Exception:
                pass
            
            import logging
            logging.getLogger(__name__).info(
                f"Offer letter sent to {application.candidate.email} for {application.job.title} "
                f"based on {self.recommendation} recommendation"
            )
            
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"Offer letter trigger error: {e}")
    
    def _check_stage_automation(self):
        """Check if stage automation rules should be applied"""
        try:
            # Get all feedback for this interview
            interview = self.interview
            all_feedback = interview.feedback.all()
            
            if not all_feedback.exists():
                return
            
            # Check if all required feedback is submitted
            total_interviewers = 1 + interview.additional_interviewers.count()
            if all_feedback.count() < total_interviewers:
                return  # Wait for all feedback
            
            # Get automation rules
            rules = InterviewAutomationRule.objects.filter(is_active=True)
            
            for rule in rules:
                if rule.should_apply(interview, all_feedback):
                    rule.apply(interview.application)
                    break  # Apply only the first matching rule
                    
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"Stage automation error: {e}")


class InterviewAutomationRule(models.Model):
    """Rules for automatic status updates based on feedback"""
    
    TRIGGER_CHOICES = [
        ('ALL_POSITIVE', 'All feedback positive (4+ rating)'),
        ('MAJORITY_POSITIVE', 'Majority feedback positive'),
        ('ANY_STRONG_YES', 'Any Strong Yes recommendation'),
        ('ALL_NEGATIVE', 'All feedback negative (2- rating)'),
        ('MAJORITY_NEGATIVE', 'Majority feedback negative'),
        ('ANY_STRONG_NO', 'Any Strong No recommendation'),
        ('AVERAGE_ABOVE', 'Average rating above threshold'),
        ('AVERAGE_BELOW', 'Average rating below threshold'),
    ]
    
    ACTION_CHOICES = [
        ('UPDATE_STATUS', 'Update Application Status'),
        ('SCHEDULE_NEXT', 'Schedule Next Interview Round'),
        ('NOTIFY_HR', 'Notify HR Team'),
    ]
    
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    
    # Trigger conditions
    trigger_type = models.CharField(max_length=30, choices=TRIGGER_CHOICES)
    threshold_value = models.DecimalField(
        max_digits=3, 
        decimal_places=1, 
        null=True, 
        blank=True,
        help_text="For threshold-based triggers"
    )
    interview_type = models.CharField(
        max_length=20, 
        choices=Interview.INTERVIEW_TYPES,
        blank=True,
        help_text="Apply only to specific interview types (leave blank for all)"
    )
    min_round = models.PositiveIntegerField(
        default=1,
        help_text="Minimum interview round for this rule to apply"
    )
    
    # Actions
    action_type = models.CharField(max_length=20, choices=ACTION_CHOICES)
    target_status = models.CharField(
        max_length=20,
        choices=Application.STATUS_CHOICES,
        blank=True
    )
    
    # Settings
    is_active = models.BooleanField(default=True)
    priority = models.PositiveIntegerField(default=10, help_text="Lower = higher priority")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['priority', 'name']
        verbose_name = 'Automation Rule'
        verbose_name_plural = 'Automation Rules'
    
    def __str__(self):
        return f"{self.name} ({self.get_trigger_type_display()})"
    
    def should_apply(self, interview, feedback_list):
        """Check if this rule should be applied"""
        # Check interview type filter
        if self.interview_type and interview.interview_type != self.interview_type:
            return False
        
        # Check minimum round
        if interview.round_number < self.min_round:
            return False
        
        # Evaluate trigger condition
        ratings = [f.overall_rating for f in feedback_list]
        recommendations = [f.recommendation for f in feedback_list]
        avg_rating = sum(ratings) / len(ratings) if ratings else 0
        
        if self.trigger_type == 'ALL_POSITIVE':
            return all(r >= 4 for r in ratings)
        
        elif self.trigger_type == 'MAJORITY_POSITIVE':
            positive_count = sum(1 for r in ratings if r >= 4)
            return positive_count > len(ratings) / 2
        
        elif self.trigger_type == 'ANY_STRONG_YES':
            return 'STRONG_YES' in recommendations
        
        elif self.trigger_type == 'ALL_NEGATIVE':
            return all(r <= 2 for r in ratings)
        
        elif self.trigger_type == 'MAJORITY_NEGATIVE':
            negative_count = sum(1 for r in ratings if r <= 2)
            return negative_count > len(ratings) / 2
        
        elif self.trigger_type == 'ANY_STRONG_NO':
            return 'STRONG_NO' in recommendations
        
        elif self.trigger_type == 'AVERAGE_ABOVE':
            return avg_rating >= float(self.threshold_value or 4)
        
        elif self.trigger_type == 'AVERAGE_BELOW':
            return avg_rating <= float(self.threshold_value or 2)
        
        return False
    
    def apply(self, application):
        """Apply the automation action"""
        from core.models import AuditLog
        
        if self.action_type == 'UPDATE_STATUS' and self.target_status:
            application.status = self.target_status
            if self.target_status == 'REJECTED':
                application.rejection_reason = 'INTERVIEW'
                application.rejection_notes = f"Auto-rejected by rule: {self.name}"
                application.rejected_at = timezone.now()
            application.save()
        
        elif self.action_type == 'NOTIFY_HR':
            from core.models import Notification
            try:
                Notification.objects.create(
                    title=f"Interview Automation: {self.name}",
                    message=f"Rule triggered for {application.candidate.full_name} - {application.job.title}",
                    notification_type='TASK'
                )
            except Exception:
                pass
        
        # Log the automation
        try:
            AuditLog.objects.create(
                action='UPDATE',
                model_name='Application',
                object_repr=f"Auto-action '{self.name}' applied to {application}"
            )
        except Exception:
            pass


