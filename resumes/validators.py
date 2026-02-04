"""
Resume File Validators - Module 4
Provides validation for resume file uploads (PDF/DOCX).
"""
import os
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

# Try to import python-magic for content type detection
try:
    import magic
    HAS_MAGIC = True
except ImportError:
    HAS_MAGIC = False


# Configuration constants
MAX_FILE_SIZE_MB = 10  # Maximum file size in megabytes
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

# Allowed file extensions
ALLOWED_EXTENSIONS = ['.pdf', '.doc', '.docx']

# MIME types mapping
ALLOWED_MIME_TYPES = {
    'application/pdf': '.pdf',
    'application/msword': '.doc',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': '.docx',
}


class ResumeValidationError(Exception):
    """Custom exception for resume validation errors."""
    def __init__(self, message, code=None):
        self.message = message
        self.code = code
        super().__init__(self.message)


def validate_file_extension(file):
    """
    Validate that the file has an allowed extension (PDF, DOC, DOCX).
    
    Args:
        file: The uploaded file object
        
    Raises:
        ValidationError: If the file extension is not allowed
    """
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            _('Invalid file type "%(ext)s". Allowed types: %(allowed)s'),
            code='invalid_extension',
            params={
                'ext': ext,
                'allowed': ', '.join(ALLOWED_EXTENSIONS)
            }
        )


def validate_file_size(file):
    """
    Validate that the file size is within the allowed limit.
    
    Args:
        file: The uploaded file object
        
    Raises:
        ValidationError: If the file exceeds the maximum size
    """
    if file.size > MAX_FILE_SIZE_BYTES:
        raise ValidationError(
            _('File size %(size)s MB exceeds maximum allowed size of %(max_size)s MB.'),
            code='file_too_large',
            params={
                'size': round(file.size / (1024 * 1024), 2),
                'max_size': MAX_FILE_SIZE_MB
            }
        )


def validate_file_content_type(file):
    """
    Validate that the file's actual content type matches allowed MIME types.
    Uses python-magic to detect the real file type regardless of extension.
    
    Args:
        file: The uploaded file object
        
    Raises:
        ValidationError: If the file content type is not allowed
    """
    if not HAS_MAGIC:
        # If magic is not installed, fall back to extension validation
        import logging
        logger = logging.getLogger(__name__)
        logger.info("python-magic not installed. Using extension-based validation only.")
        validate_file_extension(file)
        return
    
    try:
        # Read the first chunk to detect MIME type
        file.seek(0)
        file_content = file.read(2048)  # Read first 2KB for magic detection
        file.seek(0)  # Reset file pointer
        
        # Detect MIME type using python-magic
        mime = magic.Magic(mime=True)
        detected_mime = mime.from_buffer(file_content)
        
        if detected_mime not in ALLOWED_MIME_TYPES:
            raise ValidationError(
                _('Invalid file content type "%(mime)s". The file appears to be corrupted or is not a valid resume document.'),
                code='invalid_content_type',
                params={'mime': detected_mime}
            )
            
    except (AttributeError, Exception) as e:
        # If magic detection fails, fall back to extension-based validation
        # but log the error for debugging
        import logging
        logger = logging.getLogger(__name__)
        logger.warning(f"Magic file detection failed: {e}. Falling back to extension check.")
        validate_file_extension(file)


def validate_file_not_empty(file):
    """
    Validate that the file is not empty.
    
    Args:
        file: The uploaded file object
        
    Raises:
        ValidationError: If the file is empty
    """
    if file.size == 0:
        raise ValidationError(
            _('The uploaded file is empty.'),
            code='empty_file'
        )


def validate_filename(filename):
    """
    Validate that the filename is safe and doesn't contain malicious characters.
    
    Args:
        filename: The original filename
        
    Raises:
        ValidationError: If the filename contains invalid characters
    """
    # Check for directory traversal attempts
    if '..' in filename or '/' in filename or '\\' in filename:
        raise ValidationError(
            _('Invalid filename. Filename cannot contain path separators.'),
            code='invalid_filename'
        )
    
    # Check filename length
    if len(filename) > 255:
        raise ValidationError(
            _('Filename is too long. Maximum length is 255 characters.'),
            code='filename_too_long'
        )


def validate_resume_file(file):
    """
    Run all validations on a resume file.
    
    Args:
        file: The uploaded file object
        
    Returns:
        dict: Validation result with file metadata
        
    Raises:
        ResumeValidationError: If any validation fails, with detailed error info
    """
    errors = []
    
    try:
        validate_file_not_empty(file)
    except ValidationError as e:
        errors.append({'field': 'file', 'message': str(e.message), 'code': e.code})
    
    try:
        validate_filename(file.name)
    except ValidationError as e:
        errors.append({'field': 'filename', 'message': str(e.message), 'code': e.code})
    
    try:
        validate_file_extension(file)
    except ValidationError as e:
        errors.append({'field': 'extension', 'message': str(e.message), 'code': e.code})
    
    try:
        validate_file_size(file)
    except ValidationError as e:
        errors.append({'field': 'size', 'message': str(e.message), 'code': e.code})
    
    # Only check content type if other validations pass
    if not errors:
        try:
            validate_file_content_type(file)
        except ValidationError as e:
            errors.append({'field': 'content_type', 'message': str(e.message), 'code': e.code})
    
    if errors:
        raise ResumeValidationError(
            message=errors[0]['message'],  # Primary error message
            code='validation_failed'
        )
    
    # Return file metadata on successful validation
    ext = os.path.splitext(file.name)[1].lower()
    return {
        'original_filename': file.name,
        'file_size': file.size,
        'file_extension': ext,
        'is_valid': True
    }


def get_file_info(file):
    """
    Get detailed information about an uploaded file.
    
    Args:
        file: The uploaded file object
        
    Returns:
        dict: File information including size, extension, and MIME type
    """
    ext = os.path.splitext(file.name)[1].lower()
    
    info = {
        'original_filename': file.name,
        'file_size': file.size,
        'file_size_formatted': format_file_size(file.size),
        'file_extension': ext,
        'mime_type': 'unknown',
    }
    
    # Try to detect MIME type if magic is available
    if HAS_MAGIC:
        try:
            file.seek(0)
            file_content = file.read(2048)
            file.seek(0)
            mime_detector = magic.Magic(mime=True)
            info['mime_type'] = mime_detector.from_buffer(file_content)
        except Exception:
            pass
    
    return info


def format_file_size(size_bytes):
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes: File size in bytes
        
    Returns:
        str: Formatted file size (e.g., "1.5 MB")
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
