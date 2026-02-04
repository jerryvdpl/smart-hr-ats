"""
Resume Processing Service - Text extraction, parsing, and skill matching.

This module provides comprehensive resume processing capabilities:

Text Extraction:
    - extract_text_from_pdf(): Extract text from PDF files using PyPDF2
    - extract_text_from_docx(): Extract text from DOCX files using python-docx
    - process_and_parse_resume(): Main entry point for resume processing

Resume Parsing:
    - parse_resume_text(): Extract structured data from resume text
    - Extract contact info, skills, experience, education
    - Normalize and clean extracted data

Skill Matching:
    - calculate_skill_match(): Compare resume skills against job requirements
    - match_resume_to_job(): Full matching with scores and recommendations

Supported File Types:
    - PDF (.pdf) - Uses PyPDF2, falls back to pdfplumber
    - DOCX (.docx) - Uses python-docx

Error Handling:
    - TextExtractionError: Custom exception for extraction failures
    - Graceful degradation when optional libraries unavailable

Dependencies:
    Required: PyPDF2, python-docx
    Optional: pdfplumber (better PDF extraction for complex layouts)
"""
import os
import hashlib
import logging
import json
from io import BytesIO
from typing import Optional, Tuple, Dict, Any, List

# Configure logging
logger = logging.getLogger(__name__)


class TextExtractionError(Exception):
    """
    Custom exception for text extraction errors.
    
    Attributes:
        message: Human-readable error description
        file_type: Type of file that failed (pdf, docx)
        original_error: The underlying exception, if any
    """
    def __init__(self, message, file_type=None, original_error=None):
        self.message = message
        self.file_type = file_type
        self.original_error = original_error
        super().__init__(self.message)


def extract_text_from_pdf(file_obj) -> str:
    """
    Extract text from a PDF file.
    
    Uses PyPDF2 as the primary extraction method. Falls back to
    pdfplumber for complex PDFs with tables or special formatting.
    
    Args:
        file_obj: File object or path to PDF file
        
    Returns:
        str: Extracted text content, cleaned and normalized
        
    Raises:
        TextExtractionError: If text extraction fails
    """
    try:
        import PyPDF2
        
        # Reset file pointer if it's a file object
        if hasattr(file_obj, 'seek'):
            file_obj.seek(0)
        
        # Create PDF reader
        if hasattr(file_obj, 'read'):
            pdf_reader = PyPDF2.PdfReader(file_obj)
        else:
            with open(file_obj, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
        
        # Extract text from all pages
        text_content = []
        for page_num, page in enumerate(pdf_reader.pages, 1):
            try:
                page_text = page.extract_text()
                if page_text:
                    text_content.append(page_text)
            except Exception as e:
                logger.warning(f"Failed to extract text from page {page_num}: {e}")
                continue
        
        # Reset file pointer
        if hasattr(file_obj, 'seek'):
            file_obj.seek(0)
        
        extracted_text = '\n\n'.join(text_content)
        
        if not extracted_text.strip():
            # Try alternative extraction method using pdfplumber
            extracted_text = _extract_pdf_with_pdfplumber(file_obj)
        
        return extracted_text.strip()
        
    except ImportError:
        raise TextExtractionError(
            "PyPDF2 library is not installed. Please install it with: pip install PyPDF2",
            file_type='pdf'
        )
    except Exception as e:
        logger.error(f"PDF text extraction failed: {e}")
        raise TextExtractionError(
            f"Failed to extract text from PDF: {str(e)}",
            file_type='pdf',
            original_error=e
        )


def _extract_pdf_with_pdfplumber(file_obj) -> str:
    """
    Alternative PDF text extraction using pdfplumber library.
    Better for complex PDFs with tables and formatting.
    """
    try:
        import pdfplumber
        
        if hasattr(file_obj, 'seek'):
            file_obj.seek(0)
        
        text_content = []
        with pdfplumber.open(file_obj) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_content.append(page_text)
        
        if hasattr(file_obj, 'seek'):
            file_obj.seek(0)
        
        return '\n\n'.join(text_content)
        
    except ImportError:
        logger.warning("pdfplumber not installed, skipping alternative extraction")
        return ""
    except Exception as e:
        logger.warning(f"pdfplumber extraction failed: {e}")
        return ""


def extract_text_from_docx(file_obj) -> str:
    """
    Extract text from a DOCX file.
    
    Args:
        file_obj: File object or path to DOCX file
        
    Returns:
        str: Extracted text content
        
    Raises:
        TextExtractionError: If text extraction fails
    """
    try:
        from docx import Document
        
        # Reset file pointer if it's a file object
        if hasattr(file_obj, 'seek'):
            file_obj.seek(0)
        
        # Load the document
        doc = Document(file_obj)
        
        # Extract text from paragraphs
        text_content = []
        
        # Get text from paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                text_content.append(para.text)
        
        # Get text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    if cell.text.strip():
                        row_text.append(cell.text.strip())
                if row_text:
                    text_content.append(' | '.join(row_text))
        
        # Reset file pointer
        if hasattr(file_obj, 'seek'):
            file_obj.seek(0)
        
        return '\n'.join(text_content).strip()
        
    except ImportError:
        raise TextExtractionError(
            "python-docx library is not installed. Please install it with: pip install python-docx",
            file_type='docx'
        )
    except Exception as e:
        logger.error(f"DOCX text extraction failed: {e}")
        raise TextExtractionError(
            f"Failed to extract text from DOCX: {str(e)}",
            file_type='docx',
            original_error=e
        )


def extract_text_from_doc(file_obj) -> str:
    """
    Extract text from a legacy DOC file.
    Uses antiword or textract for extraction.
    
    Args:
        file_obj: File object or path to DOC file
        
    Returns:
        str: Extracted text content
        
    Raises:
        TextExtractionError: If text extraction fails
    """
    try:
        # Try using textract first
        import textract
        
        if hasattr(file_obj, 'read'):
            # Save to temp file for textract
            import tempfile
            if hasattr(file_obj, 'seek'):
                file_obj.seek(0)
            content = file_obj.read()
            if hasattr(file_obj, 'seek'):
                file_obj.seek(0)
            
            with tempfile.NamedTemporaryFile(suffix='.doc', delete=False) as tmp:
                tmp.write(content)
                tmp_path = tmp.name
            
            try:
                text = textract.process(tmp_path).decode('utf-8')
            finally:
                os.unlink(tmp_path)
        else:
            text = textract.process(file_obj).decode('utf-8')
        
        return text.strip()
        
    except ImportError:
        logger.warning("textract not installed, trying alternative method")
        # Fall back to simple extraction for .doc files
        return _extract_doc_fallback(file_obj)
    except Exception as e:
        logger.error(f"DOC text extraction failed: {e}")
        raise TextExtractionError(
            f"Failed to extract text from DOC file: {str(e)}. "
            "Consider converting to DOCX format for better compatibility.",
            file_type='doc',
            original_error=e
        )


def _extract_doc_fallback(file_obj) -> str:
    """
    Fallback method for DOC extraction when textract is not available.
    Attempts basic text extraction from the binary content.
    """
    try:
        if hasattr(file_obj, 'seek'):
            file_obj.seek(0)
        
        if hasattr(file_obj, 'read'):
            content = file_obj.read()
        else:
            with open(file_obj, 'rb') as f:
                content = f.read()
        
        if hasattr(file_obj, 'seek'):
            file_obj.seek(0)
        
        # Try to extract ASCII text from the binary content
        # This is a very basic fallback and may not work well
        import re
        text = content.decode('latin-1', errors='ignore')
        # Extract readable text portions
        readable = re.findall(r'[\x20-\x7E\n\r\t]+', text)
        cleaned = ' '.join(readable)
        
        if len(cleaned) < 100:
            raise TextExtractionError(
                "Could not extract meaningful text from DOC file. "
                "Please install textract or convert to DOCX format.",
                file_type='doc'
            )
        
        return cleaned
        
    except Exception as e:
        raise TextExtractionError(
            f"DOC extraction failed: {str(e)}",
            file_type='doc',
            original_error=e
        )


def extract_text(file_obj, file_extension: str) -> str:
    """
    Extract text from a resume file based on its extension.
    
    Args:
        file_obj: File object or path to the file
        file_extension: File extension (e.g., '.pdf', '.docx', '.doc')
        
    Returns:
        str: Extracted text content
        
    Raises:
        TextExtractionError: If extraction fails or file type is unsupported
    """
    ext = file_extension.lower()
    
    if ext == '.pdf':
        return extract_text_from_pdf(file_obj)
    elif ext == '.docx':
        return extract_text_from_docx(file_obj)
    elif ext == '.doc':
        return extract_text_from_doc(file_obj)
    else:
        raise TextExtractionError(
            f"Unsupported file type: {ext}. Supported types: .pdf, .doc, .docx",
            file_type=ext
        )


def calculate_file_hash(file_obj) -> str:
    """
    Calculate SHA-256 hash of a file for duplicate detection.
    
    Args:
        file_obj: File object to hash
        
    Returns:
        str: Hexadecimal hash string
    """
    if hasattr(file_obj, 'seek'):
        file_obj.seek(0)
    
    sha256_hash = hashlib.sha256()
    
    # Read in chunks for memory efficiency
    if hasattr(file_obj, 'read'):
        for chunk in iter(lambda: file_obj.read(4096), b''):
            sha256_hash.update(chunk)
        file_obj.seek(0)
    else:
        with open(file_obj, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b''):
                sha256_hash.update(chunk)
    
    return sha256_hash.hexdigest()


def process_resume_file(file_obj, filename: str) -> dict:
    """
    Process a resume file - extract text and calculate metadata.
    
    Args:
        file_obj: The uploaded file object
        filename: Original filename
        
    Returns:
        dict: Processing results including extracted text and metadata
    """
    result = {
        'success': False,
        'extracted_text': '',
        'file_hash': '',
        'error_message': '',
        'file_extension': ''
    }
    
    try:
        # Get file extension
        ext = os.path.splitext(filename)[1].lower()
        result['file_extension'] = ext
        
        # Calculate file hash
        result['file_hash'] = calculate_file_hash(file_obj)
        
        # Extract text
        result['extracted_text'] = extract_text(file_obj, ext)
        result['success'] = True
        
    except TextExtractionError as e:
        result['error_message'] = e.message
        logger.error(f"Text extraction error for {filename}: {e.message}")
        
    except Exception as e:
        result['error_message'] = f"Unexpected error during processing: {str(e)}"
        logger.exception(f"Unexpected error processing {filename}")
    
    return result


def clean_extracted_text(text: str) -> str:
    """
    Clean and normalize extracted text.
    
    Args:
        text: Raw extracted text
        
    Returns:
        str: Cleaned text
    """
    import re
    
    if not text:
        return ''
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters that might be artifacts
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)
    
    # Normalize line endings
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    
    # Remove excessive blank lines
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    return text.strip()


def get_text_preview(text: str, max_length: int = 500) -> str:
    """
    Get a preview of the extracted text.
    
    Args:
        text: Full extracted text
        max_length: Maximum preview length
        
    Returns:
        str: Text preview with ellipsis if truncated
    """
    if not text:
        return ''
    
    if len(text) <= max_length:
        return text
    
    # Find a good breaking point
    truncated = text[:max_length]
    last_space = truncated.rfind(' ')
    
    if last_space > max_length * 0.8:
        truncated = truncated[:last_space]
    
    return truncated + '...'


# =============================================================================
# RESUME PARSING AND STRUCTURED EXTRACTION - Module 5
# =============================================================================

def parse_resume_text(text: str) -> Dict[str, Any]:
    """
    Parse resume text and extract structured data.
    
    Uses rule-based extraction to identify:
    - Contact information (email, phone, LinkedIn, etc.)
    - Skills (with normalization via skill taxonomy)
    - Education history
    - Work experience
    - Certifications
    - Projects
    
    Args:
        text: Raw extracted resume text
        
    Returns:
        Dict containing structured resume data
    """
    try:
        from .parser import parse_resume
        return parse_resume(text)
    except Exception as e:
        logger.error(f"Resume parsing failed: {e}")
        return {
            "error": str(e),
            "contact": {},
            "skills": [],
            "education": [],
            "experience": [],
            "experience_years": 0,
        }


def extract_skills_from_text(text: str) -> List[Dict[str, str]]:
    """
    Extract and normalize skills from resume text.
    
    Args:
        text: Resume text content
        
    Returns:
        List of skill dicts with 'skill', 'category', 'match' keys
    """
    try:
        from .skill_taxonomy import get_normalizer
        normalizer = get_normalizer()
        return normalizer.extract_skills_from_text(text)
    except Exception as e:
        logger.error(f"Skill extraction failed: {e}")
        return []


def normalize_skills(skills: List[str]) -> List[str]:
    """
    Normalize a list of skill strings to canonical forms.
    
    Args:
        skills: List of raw skill strings
        
    Returns:
        List of normalized canonical skill names
    """
    try:
        from .skill_taxonomy import get_normalizer
        normalizer = get_normalizer()
        return normalizer.normalize_skill_list(skills)
    except Exception as e:
        logger.error(f"Skill normalization failed: {e}")
        return skills


def calculate_skill_match(resume_skills: List[str], required_skills: List[str]) -> Dict:
    """
    Calculate match score between resume skills and required skills.
    
    Args:
        resume_skills: Skills from the resume
        required_skills: Skills required for the job
        
    Returns:
        Dict with match percentage and matched/missing skills
    """
    try:
        from .skill_taxonomy import get_normalizer
        normalizer = get_normalizer()
        return normalizer.calculate_skill_match(resume_skills, required_skills)
    except Exception as e:
        logger.error(f"Skill match calculation failed: {e}")
        return {
            "match_percentage": 0,
            "matched_skills": [],
            "missing_skills": [],
            "extra_skills": [],
        }


def process_and_parse_resume(file_obj, filename: str) -> Dict[str, Any]:
    """
    Complete resume processing pipeline:
    1. Extract text from file (PDF/DOCX/DOC)
    2. Clean and normalize text
    3. Parse and extract structured data
    
    Args:
        file_obj: The uploaded file object
        filename: Original filename
        
    Returns:
        Dict with processing results including extracted text and parsed data
    """
    result = {
        'success': False,
        'extracted_text': '',
        'cleaned_text': '',
        'file_hash': '',
        'parsed_data': {},
        'error_message': '',
        'file_extension': ''
    }
    
    try:
        # Step 1: Get file extension
        ext = os.path.splitext(filename)[1].lower()
        result['file_extension'] = ext
        
        # Step 2: Calculate file hash
        result['file_hash'] = calculate_file_hash(file_obj)
        
        # Step 3: Extract raw text
        raw_text = extract_text(file_obj, ext)
        result['extracted_text'] = raw_text
        
        # Step 4: Clean the text
        cleaned = clean_extracted_text(raw_text)
        result['cleaned_text'] = cleaned
        
        # Step 5: Parse and extract structured data
        if cleaned:
            result['parsed_data'] = parse_resume_text(cleaned)
        
        result['success'] = True
        
    except TextExtractionError as e:
        result['error_message'] = e.message
        logger.error(f"Text extraction error for {filename}: {e.message}")
        
    except Exception as e:
        result['error_message'] = f"Unexpected error during processing: {str(e)}"
        logger.exception(f"Unexpected error processing {filename}")
    
    return result


def update_resume_with_parsed_data(resume, parsed_data: Dict[str, Any]) -> None:
    """
    Update a Resume model instance with parsed data.
    
    Args:
        resume: Resume model instance
        parsed_data: Output from parse_resume_text()
    """
    from django.utils import timezone
    
    try:
        # Update skills
        skills = parsed_data.get("skills", [])
        resume.skills = [s.get("skill") for s in skills if s.get("skill")]
        
        # Update education
        resume.education = parsed_data.get("education", [])
        
        # Update experience years
        exp_years = parsed_data.get("experience_years", 0)
        resume.experience_years = int(exp_years) if exp_years else None
        
        # Update contact info
        resume.contact_info = parsed_data.get("contact", {})
        
        # Store full parsed data in a JSON field if available
        if hasattr(resume, 'parsed_data'):
            resume.parsed_data = parsed_data
        
        # Update metadata fields
        if hasattr(resume, 'skills_extraction_status'):
            resume.skills_extraction_status = 'completed'
        
        resume.save()
        
        logger.info(f"Updated resume {resume.pk} with parsed data: "
                   f"{len(skills)} skills, {len(resume.education)} education entries")
        
    except Exception as e:
        logger.error(f"Failed to update resume with parsed data: {e}")
        raise


def get_resume_summary(parsed_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Get a concise summary of parsed resume data.
    
    Args:
        parsed_data: Output from parse_resume_text()
        
    Returns:
        Dict with summary information
    """
    skills = parsed_data.get("skills", [])
    education = parsed_data.get("education", [])
    experience = parsed_data.get("experience", [])
    
    # Categorize skills
    skills_by_category = {}
    for skill_info in skills:
        category = skill_info.get("category") or "other"
        if category not in skills_by_category:
            skills_by_category[category] = []
        skills_by_category[category].append(skill_info.get("skill"))
    
    # Get highest education
    highest_edu = None
    edu_order = ["Ph.D.", "Master's", "Bachelor's", "Associate's", "Diploma", "High School"]
    for level in edu_order:
        for edu in education:
            if edu.get("degree") == level:
                highest_edu = edu
                break
        if highest_edu:
            break
    
    return {
        "total_skills": len(skills),
        "skills_by_category": skills_by_category,
        "skill_categories": list(skills_by_category.keys()),
        "total_experience_years": parsed_data.get("experience_years", 0),
        "total_positions": len(experience),
        "current_position": next((e for e in experience if e.get("is_current")), None),
        "highest_education": highest_edu,
        "education_count": len(education),
        "contact": parsed_data.get("contact", {}),
        "has_email": bool(parsed_data.get("contact", {}).get("email")),
        "has_phone": bool(parsed_data.get("contact", {}).get("phone")),
        "has_linkedin": bool(parsed_data.get("contact", {}).get("linkedin")),
    }


def match_resume_to_job(parsed_resume: Dict[str, Any], job) -> Dict[str, Any]:
    """
    Calculate match score between a parsed resume and a job.
    
    Args:
        parsed_resume: Parsed resume data
        job: Job model instance
        
    Returns:
        Match result with scores
    """
    try:
        from .parser import calculate_job_match
        
        # Build job requirements dict
        job_requirements = {
            "skills": [],
            "experience_years": job.experience_min if hasattr(job, 'experience_min') else 0,
            "education_level": "",
        }
        
        # Get job skills
        if hasattr(job, 'skills_list'):
            job_requirements["skills"] = job.skills_list
        elif hasattr(job, 'skills'):
            job_requirements["skills"] = list(job.skills.values_list('name', flat=True))
        
        return calculate_job_match(parsed_resume, job_requirements)
        
    except Exception as e:
        logger.error(f"Job matching failed: {e}")
        return {
            "overall_score": 0,
            "error": str(e)
        }

