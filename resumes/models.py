from django.db import models
from django.core.validators import FileExtensionValidator
from candidates.models import Candidate
import os
import uuid


def resume_upload_path(instance, filename):
    """
    Generate a unique path for uploaded resume files.
    Format: resumes/{candidate_id}/{uuid}_{filename}
    """
    ext = os.path.splitext(filename)[1].lower()
    unique_name = f"{uuid.uuid4().hex[:12]}_{filename}"
    if instance.candidate_id:
        return f"resumes/candidate_{instance.candidate_id}/{unique_name}"
    return f"resumes/unassigned/{unique_name}"


class Resume(models.Model):
    """
    Resume model for storing candidate resume files with metadata.
    Supports PDF, DOC, and DOCX file formats with validation.
    """
    
    # Processing status choices
    STATUS_CHOICES = (
        ('pending', 'Pending Processing'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Processing Failed'),
    )
    
    # Relationships
    candidate = models.ForeignKey(
        Candidate, 
        on_delete=models.CASCADE, 
        related_name='resumes',
        help_text="The candidate this resume belongs to"
    )
    
    # File storage
    file = models.FileField(
        upload_to=resume_upload_path,
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'doc', 'docx'])],
        help_text="Resume file (PDF, DOC, DOCX)"
    )
    original_filename = models.CharField(
        max_length=255, 
        help_text="Original filename as uploaded"
    )
    
    # File metadata
    file_size = models.PositiveIntegerField(
        default=0,
        help_text="File size in bytes"
    )
    file_extension = models.CharField(
        max_length=10, 
        blank=True,
        help_text="File extension (e.g., .pdf, .docx)"
    )
    mime_type = models.CharField(
        max_length=100, 
        blank=True,
        help_text="MIME type of the file"
    )
    file_hash = models.CharField(
        max_length=64, 
        blank=True, 
        db_index=True,
        help_text="SHA-256 hash for duplicate detection"
    )
    
    # Extracted content
    parsed_text = models.TextField(
        blank=True,
        help_text="Raw text extracted from the resume"
    )
    text_extraction_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text="Status of text extraction process"
    )
    text_extraction_error = models.TextField(
        blank=True,
        help_text="Error message if text extraction failed"
    )
    
    # Parsed data (for future AI processing)
    skills = models.JSONField(default=list, blank=True)
    experience_years = models.IntegerField(null=True, blank=True)
    education = models.JSONField(default=list, blank=True)
    contact_info = models.JSONField(
        default=dict, 
        blank=True,
        help_text="Extracted contact information"
    )
    
    # Full parsed resume data (Module 5)
    parsed_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Complete parsed resume data including skills, education, experience"
    )
    skills_extraction_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text="Status of skills/data extraction process"
    )
    
    # Tracking
    is_primary = models.BooleanField(
        default=False,
        help_text="Whether this is the candidate's primary/active resume"
    )
    version = models.PositiveIntegerField(
        default=1,
        help_text="Resume version number for the candidate"
    )
    
    # Timestamps
    uploaded_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(
        null=True, 
        blank=True,
        help_text="When the resume was processed for text extraction"
    )
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Resume'
        verbose_name_plural = 'Resumes'
        indexes = [
            models.Index(fields=['candidate', '-uploaded_at']),
            models.Index(fields=['text_extraction_status']),
            models.Index(fields=['file_hash']),
        ]
    
    def __str__(self):
        return f"Resume: {self.candidate} - {self.original_filename}"
    
    def save(self, *args, **kwargs):
        # Extract file metadata before saving
        if self.file and not self.file_size:
            self.file_size = self.file.size
        if self.original_filename and not self.file_extension:
            self.file_extension = os.path.splitext(self.original_filename)[1].lower()
        
        # Auto-increment version for same candidate
        if not self.pk:
            existing_count = Resume.objects.filter(candidate=self.candidate).count()
            self.version = existing_count + 1
        
        super().save(*args, **kwargs)
    
    @property
    def file_size_formatted(self):
        """Return human-readable file size."""
        size = self.file_size
        if size < 1024:
            return f"{size} B"
        elif size < 1024 * 1024:
            return f"{size / 1024:.1f} KB"
        else:
            return f"{size / (1024 * 1024):.2f} MB"
    
    @property
    def is_processed(self):
        """Check if resume text has been extracted."""
        return self.text_extraction_status == 'completed'
    
    @property
    def file_type_icon(self):
        """Return Font Awesome icon class based on file type."""
        icons = {
            '.pdf': 'fa-file-pdf',
            '.doc': 'fa-file-word',
            '.docx': 'fa-file-word',
        }
        return icons.get(self.file_extension, 'fa-file')
    
    def set_as_primary(self):
        """Set this resume as the candidate's primary resume."""
        # Remove primary flag from other resumes
        Resume.objects.filter(candidate=self.candidate, is_primary=True).update(is_primary=False)
        self.is_primary = True
        self.save(update_fields=['is_primary'])
    
    def mark_processing_started(self):
        """Mark resume as being processed."""
        self.text_extraction_status = 'processing'
        self.save(update_fields=['text_extraction_status'])
    
    def mark_processing_completed(self, extracted_text):
        """Mark resume processing as completed with extracted text."""
        from django.utils import timezone
        self.parsed_text = extracted_text
        self.text_extraction_status = 'completed'
        self.text_extraction_error = ''
        self.processed_at = timezone.now()
        self.save(update_fields=[
            'parsed_text', 'text_extraction_status', 
            'text_extraction_error', 'processed_at'
        ])
    
    def mark_processing_failed(self, error_message):
        """Mark resume processing as failed with error message."""
        from django.utils import timezone
        self.text_extraction_status = 'failed'
        self.text_extraction_error = error_message
        self.processed_at = timezone.now()
        self.save(update_fields=[
            'text_extraction_status', 'text_extraction_error', 'processed_at'
        ])
