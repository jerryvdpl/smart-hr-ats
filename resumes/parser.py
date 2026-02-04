"""
Resume Parser Module - Module 5
Rule-based extraction of structured data from resume text.
Extracts skills, education, experience, and contact information.
"""

import re
import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from dateutil import parser as date_parser
from dateutil.relativedelta import relativedelta

from .skill_taxonomy import get_normalizer, SkillNormalizer


logger = logging.getLogger(__name__)


# =============================================================================
# SECTION DETECTION PATTERNS
# =============================================================================

SECTION_HEADERS = {
    "contact": [
        r"contact\s*(info|information|details)?",
        r"personal\s*(info|information|details)?",
        r"profile",
    ],
    "summary": [
        r"(professional\s+)?summary",
        r"(career\s+)?objective",
        r"about\s+me",
        r"profile\s+summary",
        r"executive\s+summary",
    ],
    "experience": [
        r"(work\s+)?experience",
        r"(professional\s+)?experience",
        r"employment\s+(history|record)",
        r"work\s+history",
        r"career\s+history",
        r"positions?\s+held",
    ],
    "education": [
        r"education(al)?\s*(background|qualifications|history)?",
        r"academic\s+(background|qualifications|history)",
        r"qualifications?",
        r"degrees?",
    ],
    "skills": [
        r"(technical\s+)?skills?",
        r"(core\s+)?competenc(ies|y)",
        r"expertise",
        r"technologies",
        r"tools?\s*(and|&)\s*technologies",
        r"technical\s+proficiency",
        r"areas?\s+of\s+expertise",
    ],
    "certifications": [
        r"certifications?",
        r"certificates?",
        r"licenses?\s*(and|&)?\s*certifications?",
        r"professional\s+certifications?",
    ],
    "projects": [
        r"projects?",
        r"personal\s+projects?",
        r"notable\s+projects?",
        r"key\s+projects?",
    ],
    "awards": [
        r"awards?\s*(and|&)?\s*honors?",
        r"honors?\s*(and|&)?\s*awards?",
        r"achievements?",
        r"accomplishments?",
        r"recognitions?",
    ],
    "languages": [
        r"languages?",
        r"language\s+skills?",
    ],
    "references": [
        r"references?",
        r"referees?",
    ],
}


# =============================================================================
# CONTACT INFORMATION PATTERNS
# =============================================================================

EMAIL_PATTERN = re.compile(
    r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
)

PHONE_PATTERNS = [
    # International format: +1-234-567-8901, +91 98765 43210
    re.compile(r'\+?[1-9]\d{0,2}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}'),
    # US format: (123) 456-7890, 123-456-7890
    re.compile(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'),
    # Indian format: 98765 43210
    re.compile(r'\b\d{5}[-.\s]?\d{5}\b'),
]

LINKEDIN_PATTERN = re.compile(
    r'(?:https?://)?(?:www\.)?linkedin\.com/in/[\w-]+/?',
    re.IGNORECASE
)

GITHUB_PATTERN = re.compile(
    r'(?:https?://)?(?:www\.)?github\.com/[\w-]+/?',
    re.IGNORECASE
)

WEBSITE_PATTERN = re.compile(
    r'(?:https?://)?(?:www\.)?[\w-]+\.[\w.-]+(?:/[\w.-]*)*',
    re.IGNORECASE
)


# =============================================================================
# EDUCATION PATTERNS
# =============================================================================

DEGREE_PATTERNS = {
    # Doctorates
    "Ph.D.": [
        r"\bph\.?d\.?\b",
        r"\bdoctorate\b",
        r"\bdoctor\s+of\s+philosophy\b",
    ],
    # Master's Degrees
    "Master's": [
        r"\bm\.?s\.?\b(?!\s*excel)",  # Exclude MS Excel
        r"\bm\.?sc\.?\b",
        r"\bm\.?a\.?\b",
        r"\bmaster'?s?\b",
        r"\bm\.?tech\.?\b",
        r"\bm\.?e\.?\b",
        r"\bmba\b",
        r"\bm\.?b\.?a\.?\b",
        r"\bm\.?c\.?a\.?\b",
        r"\bm\.?com\.?\b",
        r"\bpg\b",
        r"\bpost\s*graduate\b",
    ],
    # Bachelor's Degrees
    "Bachelor's": [
        r"\bb\.?s\.?\b",
        r"\bb\.?sc\.?\b",
        r"\bb\.?a\.?\b",
        r"\bbachelor'?s?\b",
        r"\bb\.?tech\.?\b",
        r"\bb\.?e\.?\b",
        r"\bb\.?c\.?a\.?\b",
        r"\bb\.?com\.?\b",
        r"\bundergraduate\b",
        r"\bgraduate\b(?!.*post)",
    ],
    # Associate Degrees
    "Associate's": [
        r"\bassociate'?s?\b",
        r"\ba\.?a\.?\b",
        r"\ba\.?s\.?\b",
    ],
    # Diploma
    "Diploma": [
        r"\bdiploma\b",
        r"\badvanced\s+diploma\b",
        r"\bpost\s+graduate\s+diploma\b",
        r"\bpg\s+diploma\b",
    ],
    # High School
    "High School": [
        r"\bhigh\s*school\b",
        r"\b12th\b",
        r"\bxii\b",
        r"\bhsc\b",
        r"\bsenior\s+secondary\b",
        r"\b10\+2\b",
    ],
}

FIELD_OF_STUDY_PATTERNS = [
    r"computer\s+science",
    r"information\s+technology",
    r"software\s+engineering",
    r"electrical\s+engineering",
    r"electronics",
    r"mechanical\s+engineering",
    r"civil\s+engineering",
    r"chemical\s+engineering",
    r"data\s+science",
    r"artificial\s+intelligence",
    r"machine\s+learning",
    r"mathematics",
    r"statistics",
    r"physics",
    r"chemistry",
    r"biology",
    r"business\s+administration",
    r"management",
    r"finance",
    r"accounting",
    r"marketing",
    r"economics",
    r"commerce",
    r"arts",
    r"humanities",
    r"psychology",
    r"english",
]

# Year patterns for education
YEAR_PATTERN = re.compile(r'\b((?:19|20)\d{2})\b')
YEAR_RANGE_PATTERN = re.compile(r'\b((?:19|20)\d{2})\s*[-–—to]+\s*((?:19|20)\d{2})\b')


# =============================================================================
# EXPERIENCE PATTERNS
# =============================================================================

# Job titles - common patterns
JOB_TITLE_PATTERNS = [
    r"software\s+(developer|engineer|architect)",
    r"senior\s+software\s+(developer|engineer)",
    r"junior\s+software\s+(developer|engineer)",
    r"lead\s+(developer|engineer)",
    r"full\s*stack\s+(developer|engineer)",
    r"front\s*end\s+(developer|engineer)",
    r"back\s*end\s+(developer|engineer)",
    r"web\s+developer",
    r"mobile\s+(developer|engineer)",
    r"ios\s+(developer|engineer)",
    r"android\s+(developer|engineer)",
    r"devops\s+(engineer|specialist)",
    r"cloud\s+(engineer|architect)",
    r"data\s+(scientist|analyst|engineer)",
    r"machine\s+learning\s+engineer",
    r"ai\s+engineer",
    r"qa\s+(engineer|analyst|tester)",
    r"test\s+(engineer|analyst|automation)",
    r"automation\s+(engineer|tester)",
    r"product\s+manager",
    r"project\s+manager",
    r"scrum\s+master",
    r"technical\s+(lead|manager|architect)",
    r"engineering\s+manager",
    r"team\s+lead",
    r"cto",
    r"chief\s+technology\s+officer",
    r"vp\s+of\s+engineering",
    r"director\s+of\s+engineering",
    r"solutions?\s+architect",
    r"system\s+administrator",
    r"database\s+administrator",
    r"network\s+(engineer|administrator)",
    r"security\s+(engineer|analyst)",
    r"business\s+analyst",
    r"consultant",
    r"intern",
    r"trainee",
    r"junior\s+(developer|engineer|programmer)",
    r"associate\s+(developer|engineer)",
    r"staff\s+(developer|engineer)",
    r"principal\s+(developer|engineer)",
    r"architect",
]

# Duration patterns
DURATION_PATTERNS = [
    # Month Year - Month Year (Jan 2020 - Dec 2021)
    re.compile(
        r'(?P<start_month>Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)'
        r'\s*(?P<start_year>\d{4})\s*[-–—to]+\s*'
        r'(?P<end>(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s*\d{4}|Present|Current|Now|Ongoing)',
        re.IGNORECASE
    ),
    # Year - Year (2020 - 2021)
    re.compile(
        r'(?P<start_year>\d{4})\s*[-–—to]+\s*(?P<end_year>\d{4}|Present|Current|Now|Ongoing)',
        re.IGNORECASE
    ),
    # MM/YYYY - MM/YYYY
    re.compile(
        r'(?P<start_month>\d{1,2})/(?P<start_year>\d{4})\s*[-–—to]+\s*'
        r'(?P<end_month>\d{1,2})/(?P<end_year>\d{4})|Present|Current',
        re.IGNORECASE
    ),
]

# Company indicators
COMPANY_INDICATORS = [
    r"at\s+",
    r"@\s+",
    r"with\s+",
    r"for\s+",
    r",\s+",  # Company name often after comma
]


# =============================================================================
# MAIN PARSER CLASS
# =============================================================================

class ResumeParser:
    """
    Rule-based resume parser that extracts structured data from resume text.
    """
    
    def __init__(self):
        self.skill_normalizer = get_normalizer()
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Pre-compile regex patterns for performance."""
        # Section header patterns
        self.section_patterns = {}
        for section, patterns in SECTION_HEADERS.items():
            combined = '|'.join(f'({p})' for p in patterns)
            self.section_patterns[section] = re.compile(
                rf'^[\s•\-*]*({combined})[\s:]*$',
                re.IGNORECASE | re.MULTILINE
            )
        
        # Degree patterns
        self.degree_patterns = {}
        for degree, patterns in DEGREE_PATTERNS.items():
            combined = '|'.join(patterns)
            self.degree_patterns[degree] = re.compile(combined, re.IGNORECASE)
        
        # Field of study
        field_combined = '|'.join(FIELD_OF_STUDY_PATTERNS)
        self.field_pattern = re.compile(field_combined, re.IGNORECASE)
        
        # Job titles
        title_combined = '|'.join(JOB_TITLE_PATTERNS)
        self.job_title_pattern = re.compile(title_combined, re.IGNORECASE)
    
    def parse(self, text: str) -> Dict[str, Any]:
        """
        Parse resume text and extract structured data.
        
        Args:
            text: Raw resume text content
            
        Returns:
            Dict containing extracted information
        """
        if not text:
            return self._empty_result()
        
        # Clean the text
        text = self._preprocess_text(text)
        
        # Detect sections
        sections = self._detect_sections(text)
        
        # Extract data from each section
        result = {
            "contact": self._extract_contact_info(text),
            "summary": self._extract_summary(sections.get("summary", "")),
            "skills": self._extract_skills(text, sections.get("skills", "")),
            "education": self._extract_education(sections.get("education", text)),
            "experience": self._extract_experience(sections.get("experience", text)),
            "certifications": self._extract_certifications(sections.get("certifications", "")),
            "projects": self._extract_projects(sections.get("projects", "")),
            "languages": self._extract_languages(sections.get("languages", "")),
            "metadata": {
                "parsed_at": datetime.now().isoformat(),
                "text_length": len(text),
                "sections_found": list(sections.keys()),
            }
        }
        
        # Calculate experience years
        result["experience_years"] = self._calculate_total_experience(result["experience"])
        
        return result
    
    def _empty_result(self) -> Dict[str, Any]:
        """Return empty result structure."""
        return {
            "contact": {},
            "summary": "",
            "skills": [],
            "education": [],
            "experience": [],
            "experience_years": 0,
            "certifications": [],
            "projects": [],
            "languages": [],
            "metadata": {
                "parsed_at": datetime.now().isoformat(),
                "text_length": 0,
                "sections_found": [],
            }
        }
    
    def _preprocess_text(self, text: str) -> str:
        """Clean and normalize the text."""
        # Normalize whitespace
        text = re.sub(r'\r\n', '\n', text)
        text = re.sub(r'\r', '\n', text)
        
        # Remove multiple spaces
        text = re.sub(r'[ \t]+', ' ', text)
        
        # Remove special characters that might be artifacts
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)
        
        # Normalize bullet points
        text = re.sub(r'[•●○◆◇▪▫►▻]', '•', text)
        
        return text.strip()
    
    def _detect_sections(self, text: str) -> Dict[str, str]:
        """
        Detect and extract sections from the resume.
        
        Returns:
            Dict mapping section name to section content
        """
        sections = {}
        section_positions = []
        
        # Find all section headers
        for section_name, pattern in self.section_patterns.items():
            for match in pattern.finditer(text):
                section_positions.append({
                    "name": section_name,
                    "start": match.start(),
                    "header_end": match.end(),
                })
        
        # Sort by position
        section_positions.sort(key=lambda x: x["start"])
        
        # Extract section content
        for i, section in enumerate(section_positions):
            start = section["header_end"]
            if i + 1 < len(section_positions):
                end = section_positions[i + 1]["start"]
            else:
                end = len(text)
            
            content = text[start:end].strip()
            
            # Keep the section with more content if duplicate
            if section["name"] not in sections or len(content) > len(sections[section["name"]]):
                sections[section["name"]] = content
        
        return sections
    
    def _extract_contact_info(self, text: str) -> Dict[str, Any]:
        """Extract contact information from the resume."""
        contact = {}
        
        # Email
        email_match = EMAIL_PATTERN.search(text)
        if email_match:
            contact["email"] = email_match.group()
        
        # Phone
        for pattern in PHONE_PATTERNS:
            phone_match = pattern.search(text)
            if phone_match:
                phone = phone_match.group()
                # Clean phone number
                phone = re.sub(r'[^\d+\-\s()]', '', phone)
                if len(re.sub(r'[^\d]', '', phone)) >= 10:
                    contact["phone"] = phone.strip()
                    break
        
        # LinkedIn
        linkedin_match = LINKEDIN_PATTERN.search(text)
        if linkedin_match:
            contact["linkedin"] = linkedin_match.group()
        
        # GitHub
        github_match = GITHUB_PATTERN.search(text)
        if github_match:
            contact["github"] = github_match.group()
        
        # Try to extract name from first lines
        name = self._extract_name(text)
        if name:
            contact["name"] = name
        
        # Location (basic extraction)
        location = self._extract_location(text[:500])
        if location:
            contact["location"] = location
        
        return contact
    
    def _extract_name(self, text: str) -> Optional[str]:
        """Try to extract candidate name from resume."""
        # Get first few lines
        lines = text.split('\n')[:10]
        
        for line in lines:
            line = line.strip()
            
            # Skip empty lines and lines with common header words
            if not line:
                continue
            if re.search(r'resume|cv|curriculum|vitae|profile', line, re.IGNORECASE):
                continue
            
            # Check if line looks like a name (2-4 words, title case or upper)
            words = line.split()
            if 2 <= len(words) <= 4:
                # Check if words are proper names (title case or uppercase)
                if all(w[0].isupper() for w in words if len(w) > 1):
                    # Avoid emails, phone numbers, etc.
                    if not EMAIL_PATTERN.search(line) and not re.search(r'\d{5,}', line):
                        return line
        
        return None
    
    def _extract_location(self, text: str) -> Optional[str]:
        """Extract location from text."""
        # Common city/location patterns
        location_patterns = [
            r'(?:located?\s+(?:in|at)?\s*:?\s*)([A-Z][a-z]+(?:[\s,]+[A-Z][a-z]+)*)',
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*[A-Z]{2,})',  # City, State/Country
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_summary(self, text: str) -> str:
        """Extract professional summary."""
        if not text:
            return ""
        
        # Clean and truncate if needed
        summary = text.strip()
        
        # Remove common prefixes
        summary = re.sub(r'^[\s•\-*]+', '', summary)
        
        # Limit to first paragraph or ~500 chars
        paragraphs = summary.split('\n\n')
        if paragraphs:
            summary = paragraphs[0].strip()
        
        if len(summary) > 500:
            # Cut at sentence boundary
            sentences = re.split(r'(?<=[.!?])\s+', summary)
            summary = ""
            for sentence in sentences:
                if len(summary) + len(sentence) < 500:
                    summary += sentence + " "
                else:
                    break
        
        return summary.strip()
    
    def _extract_skills(self, full_text: str, skills_section: str) -> List[Dict[str, str]]:
        """Extract and normalize skills."""
        # First try to get skills from the skills section
        skills_text = skills_section if skills_section else full_text
        
        # Extract using taxonomy-based patterns
        extracted_skills = self.skill_normalizer.extract_skills_from_text(skills_text)
        
        # Also try to parse comma/bullet separated skills from skills section
        if skills_section:
            # Split by common delimiters
            raw_skills = re.split(r'[,•●○\n|;]', skills_section)
            for skill in raw_skills:
                skill = skill.strip()
                if skill and len(skill) < 50:  # Reasonable skill length
                    normalized = self.skill_normalizer.normalize_skill(skill)
                    if normalized:
                        # Check if already extracted
                        if not any(s["skill"] == normalized for s in extracted_skills):
                            category = self.skill_normalizer.get_skill_category(normalized)
                            extracted_skills.append({
                                "skill": normalized,
                                "category": category,
                                "match": skill
                            })
        
        return extracted_skills
    
    def _extract_education(self, text: str) -> List[Dict[str, Any]]:
        """Extract education entries."""
        if not text:
            return []
        
        education = []
        
        # Split into potential entries
        entries = re.split(r'\n{2,}', text)
        
        for entry in entries:
            entry = entry.strip()
            if not entry:
                continue
            
            edu_entry = {}
            
            # Find degree
            for degree_name, pattern in self.degree_patterns.items():
                if pattern.search(entry):
                    edu_entry["degree"] = degree_name
                    break
            
            if not edu_entry.get("degree"):
                # Skip if no degree found
                continue
            
            # Find field of study
            field_match = self.field_pattern.search(entry)
            if field_match:
                edu_entry["field"] = field_match.group().title()
            
            # Find years
            year_range_match = YEAR_RANGE_PATTERN.search(entry)
            if year_range_match:
                edu_entry["start_year"] = year_range_match.group(1)
                edu_entry["end_year"] = year_range_match.group(2)
            else:
                years = YEAR_PATTERN.findall(entry)
                if years:
                    edu_entry["year"] = years[-1]  # Take most recent year
            
            # Try to find institution name
            institution = self._extract_institution(entry)
            if institution:
                edu_entry["institution"] = institution
            
            # Find GPA/CGPA
            gpa_match = re.search(r'(?:gpa|cgpa|grade)[\s:]*(\d+\.?\d*)\s*/?\s*(\d+\.?\d*)?', entry, re.IGNORECASE)
            if gpa_match:
                gpa = gpa_match.group(1)
                if gpa_match.group(2):
                    gpa += f"/{gpa_match.group(2)}"
                edu_entry["gpa"] = gpa
            
            if edu_entry:
                education.append(edu_entry)
        
        return education
    
    def _extract_institution(self, text: str) -> Optional[str]:
        """Extract institution name from education entry."""
        # Common university/college indicators
        indicators = [
            r'(university\s+of\s+[\w\s]+)',
            r'([\w\s]+\s+university)',
            r'([\w\s]+\s+college)',
            r'([\w\s]+\s+institute\s+of\s+[\w\s]+)',
            r'(iit\s+[\w]+)',
            r'(nit\s+[\w]+)',
        ]
        
        for indicator in indicators:
            match = re.search(indicator, text, re.IGNORECASE)
            if match:
                return match.group(1).strip().title()
        
        return None
    
    def _extract_experience(self, text: str) -> List[Dict[str, Any]]:
        """Extract work experience entries."""
        if not text:
            return []
        
        experiences = []
        
        # Split into potential entries
        entries = re.split(r'\n{2,}', text)
        
        current_experience = None
        
        for entry in entries:
            entry = entry.strip()
            if not entry:
                continue
            
            # Check if this looks like a new experience entry
            has_duration = any(p.search(entry) for p in DURATION_PATTERNS)
            has_title = self.job_title_pattern.search(entry)
            
            if has_duration or has_title:
                # Save previous experience
                if current_experience:
                    experiences.append(current_experience)
                
                current_experience = self._parse_experience_entry(entry)
            elif current_experience:
                # Add as description to current experience
                if "description" not in current_experience:
                    current_experience["description"] = []
                
                # Clean bullet points
                lines = entry.split('\n')
                for line in lines:
                    line = re.sub(r'^[\s•\-*]+', '', line).strip()
                    if line:
                        current_experience["description"].append(line)
        
        # Don't forget the last one
        if current_experience:
            experiences.append(current_experience)
        
        return experiences
    
    def _parse_experience_entry(self, text: str) -> Dict[str, Any]:
        """Parse a single experience entry."""
        experience = {}
        
        lines = text.split('\n')
        
        # Find job title
        title_match = self.job_title_pattern.search(text)
        if title_match:
            experience["title"] = title_match.group().title()
        
        # Find duration
        for pattern in DURATION_PATTERNS:
            duration_match = pattern.search(text)
            if duration_match:
                experience["duration"] = duration_match.group()
                experience["dates"] = self._parse_dates(duration_match)
                break
        
        # Try to find company name
        company = self._extract_company(text, experience.get("title", ""))
        if company:
            experience["company"] = company
        
        # Check if current position
        if re.search(r'\b(present|current|now|ongoing)\b', text, re.IGNORECASE):
            experience["is_current"] = True
        
        return experience
    
    def _parse_dates(self, match) -> Dict[str, Optional[str]]:
        """Parse dates from a duration match."""
        dates = {}
        groups = match.groupdict()
        
        if "start_year" in groups and groups.get("start_year"):
            dates["start_year"] = groups.get("start_year")
        if "start_month" in groups and groups.get("start_month"):
            dates["start_month"] = groups.get("start_month")
        
        # Handle end date - could be in 'end_year' or combined in 'end'
        end_value = groups.get("end_year") or groups.get("end", "")
        if end_value:
            if end_value.lower() in ["present", "current", "now", "ongoing"]:
                dates["end_year"] = "Present"
            else:
                # Try to extract year from combined end string (e.g., "Dec 2019")
                year_match = re.search(r'(\d{4})', end_value)
                if year_match:
                    dates["end_year"] = year_match.group(1)
                else:
                    dates["end_year"] = end_value
        
        if "end_month" in groups and groups.get("end_month"):
            dates["end_month"] = groups.get("end_month")
            dates["end_month"] = groups.get("end_month")
        
        return dates
    
    def _extract_company(self, text: str, title: str) -> Optional[str]:
        """Extract company name from experience entry."""
        # Remove the title from consideration
        if title:
            text = text.replace(title, "")
        
        # Common patterns for company names
        # "at Company Name" or "@ Company"
        patterns = [
            r'(?:at|@|with)\s+([A-Z][A-Za-z0-9\s&]+?)(?:\n|,|\s+-)',
            r'^([A-Z][A-Za-z0-9\s&]+?)(?:\n|$)',  # First line might be company
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                company = match.group(1).strip()
                # Validate it looks like a company name
                if len(company) > 2 and len(company) < 100:
                    # Exclude common non-company words
                    if not re.match(r'^(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)\b', company, re.IGNORECASE):
                        return company
        
        return None
    
    def _calculate_total_experience(self, experiences: List[Dict]) -> float:
        """Calculate total years of experience."""
        if not experiences:
            return 0
        
        total_months = 0
        
        for exp in experiences:
            dates = exp.get("dates", {})
            
            # Try to calculate from dates
            start_year = dates.get("start_year")
            end_year = dates.get("end_year")
            
            if start_year:
                try:
                    start = int(start_year)
                    if end_year and end_year.lower() != "present":
                        end = int(end_year)
                    else:
                        end = datetime.now().year
                    
                    years = end - start
                    if 0 <= years <= 50:  # Sanity check
                        total_months += years * 12
                except ValueError:
                    pass
        
        # Return in years, rounded to 1 decimal
        return round(total_months / 12, 1)
    
    def _extract_certifications(self, text: str) -> List[Dict[str, str]]:
        """Extract certifications."""
        if not text:
            return []
        
        certifications = []
        
        # Common certification patterns
        cert_patterns = [
            r'(aws\s+certified\s+[\w\s\-]+)',
            r'(google\s+cloud\s+certified\s+[\w\s\-]+)',
            r'(microsoft\s+certified\s+[\w\s\-]+)',
            r'(azure\s+[\w\s\-]+certification)',
            r'(cisco\s+certified\s+[\w\s\-]+)',
            r'(pmp|project\s+management\s+professional)',
            r'(scrum\s+master\s+certified)',
            r'(certified\s+[\w\s]+)',
            r'([\w\s]+\s+certification)',
        ]
        
        for pattern in cert_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                cert = match.group(1).strip()
                if cert and len(cert) < 100:
                    # Check for year
                    year_match = YEAR_PATTERN.search(text[match.end():match.end()+20])
                    cert_entry = {"name": cert.title()}
                    if year_match:
                        cert_entry["year"] = year_match.group()
                    certifications.append(cert_entry)
        
        return certifications
    
    def _extract_projects(self, text: str) -> List[Dict[str, str]]:
        """Extract project information."""
        if not text:
            return []
        
        projects = []
        
        # Split into entries
        entries = re.split(r'\n{2,}', text)
        
        for entry in entries:
            entry = entry.strip()
            if not entry or len(entry) < 10:
                continue
            
            # First line is usually project name
            lines = entry.split('\n')
            project = {
                "name": lines[0].strip(),
            }
            
            if len(lines) > 1:
                project["description"] = '\n'.join(lines[1:]).strip()
            
            # Try to find technologies used
            techs = self.skill_normalizer.extract_skills_from_text(entry)
            if techs:
                project["technologies"] = [t["skill"] for t in techs[:10]]
            
            projects.append(project)
        
        return projects
    
    def _extract_languages(self, text: str) -> List[Dict[str, str]]:
        """Extract spoken languages."""
        if not text:
            return []
        
        languages = []
        
        # Common languages
        language_list = [
            "english", "hindi", "spanish", "french", "german", "chinese",
            "japanese", "korean", "arabic", "portuguese", "russian", "italian",
            "dutch", "swedish", "polish", "turkish", "tamil", "telugu",
            "bengali", "marathi", "gujarati", "kannada", "malayalam", "punjabi"
        ]
        
        # Proficiency levels
        proficiency_pattern = r'(native|fluent|advanced|intermediate|basic|beginner|professional|working)'
        
        for lang in language_list:
            if re.search(rf'\b{lang}\b', text, re.IGNORECASE):
                lang_entry = {"language": lang.title()}
                
                # Try to find proficiency near the language
                start = text.lower().find(lang)
                if start >= 0:
                    context = text[max(0, start-30):start+len(lang)+30]
                    prof_match = re.search(proficiency_pattern, context, re.IGNORECASE)
                    if prof_match:
                        lang_entry["proficiency"] = prof_match.group().title()
                
                languages.append(lang_entry)
        
        return languages


def parse_resume(text: str) -> Dict[str, Any]:
    """
    Convenience function to parse resume text.
    
    Args:
        text: Raw resume text
        
    Returns:
        Structured data dictionary
    """
    parser = ResumeParser()
    return parser.parse(text)


def get_skills_summary(parsed_data: Dict[str, Any]) -> Dict[str, List[str]]:
    """
    Get a categorized summary of skills from parsed data.
    
    Args:
        parsed_data: Output from parse_resume()
        
    Returns:
        Dict mapping categories to skill lists
    """
    skills = parsed_data.get("skills", [])
    
    categorized = {}
    for skill_info in skills:
        category = skill_info.get("category") or "other"
        if category not in categorized:
            categorized[category] = []
        categorized[category].append(skill_info["skill"])
    
    return categorized


def calculate_job_match(parsed_resume: Dict[str, Any], job_requirements: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculate how well a parsed resume matches job requirements.
    
    Args:
        parsed_resume: Output from parse_resume()
        job_requirements: Dict with 'skills', 'experience_years', 'education' keys
        
    Returns:
        Match result with scores and details
    """
    normalizer = get_normalizer()
    
    # Extract skill names from parsed resume
    resume_skills = [s["skill"] for s in parsed_resume.get("skills", [])]
    required_skills = job_requirements.get("skills", [])
    
    # Skill match
    skill_match = normalizer.calculate_skill_match(resume_skills, required_skills)
    
    # Experience match
    required_exp = job_requirements.get("experience_years", 0)
    actual_exp = parsed_resume.get("experience_years", 0)
    
    exp_score = 100
    if required_exp > 0:
        if actual_exp >= required_exp:
            exp_score = 100
        else:
            exp_score = max(0, int((actual_exp / required_exp) * 100))
    
    # Education match (simplified)
    education_levels = ["High School", "Associate's", "Diploma", "Bachelor's", "Master's", "Ph.D."]
    required_edu = job_requirements.get("education_level", "")
    actual_edu_list = parsed_resume.get("education", [])
    
    edu_score = 0
    if actual_edu_list:
        actual_degrees = [e.get("degree", "") for e in actual_edu_list]
        for degree in actual_degrees:
            if degree in education_levels:
                actual_level = education_levels.index(degree)
                if required_edu in education_levels:
                    required_level = education_levels.index(required_edu)
                    if actual_level >= required_level:
                        edu_score = 100
                    else:
                        edu_score = max(edu_score, int((actual_level / required_level) * 100))
                else:
                    edu_score = 100  # If no requirement, any education is fine
    
    # Overall score (weighted)
    overall_score = (
        skill_match["match_percentage"] * 0.5 +
        exp_score * 0.3 +
        edu_score * 0.2
    )
    
    return {
        "overall_score": round(overall_score, 1),
        "skill_match": skill_match,
        "experience_score": exp_score,
        "experience_required": required_exp,
        "experience_actual": actual_exp,
        "education_score": edu_score,
    }
