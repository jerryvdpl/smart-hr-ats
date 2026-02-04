"""
Candidate Scoring and Ranking Module.

This module provides explainable, auditable scoring for candidate evaluation:

Scoring Components:
    - Skills Match (40%): How well candidate skills match job requirements
    - Experience Match (30%): Years and relevance of work experience
    - Education Match (15%): Educational background alignment
    - Keyword Match (15%): Resume keyword frequency analysis

Key Features:
    - Explainable Scores: Each score includes detailed breakdown
    - Audit Logging: All scoring operations are logged for compliance
    - Streaming Export: Generator-based export for large datasets
    - Performance Optimized: Uses sets/dicts for O(1) skill lookups

Classes:
    - ScoringResult: Complete scoring result with all components
    - SkillMatch: Individual skill matching result
    - ExperienceMatch: Experience evaluation result
    - CandidateRanking: Ranked list with recommendations

Functions:
    - calculate_candidate_score(): Main scoring entry point
    - match_skills(): Compare candidate vs job skills
    - rank_candidates(): Sort and rank candidate list
    - export_rankings(): Stream rankings to CSV/JSON

Usage:
    from resumes.scoring import calculate_candidate_score
    
    result = calculate_candidate_score(
        resume_data={'skills': [...], 'experience': [...]},
        job_requirements={'required_skills': [...], ...}
    )
    print(f"Score: {result.overall_score}%")
"""

import re
import json
import logging
import functools
from datetime import datetime
from typing import Dict, List, Any, Optional, Generator, Callable, Set, Tuple
from collections import Counter
from dataclasses import dataclass, field, asdict

logger = logging.getLogger(__name__)


# =============================================================================
# DECORATORS FOR AUDIT LOGGING
# =============================================================================

def audit_log(action: str):
    """
    Decorator for audit logging of scoring operations.
    
    Logs function calls with timestamps and duration for compliance,
    debugging, and performance monitoring.
    
    Args:
        action: Description of the action being performed
        
    Usage:
        @audit_log("calculate_score")
        def my_scoring_function(...):
            ...
            
    Log Format:
        [AUDIT] calculate_score - Starting my_scoring_function
        [AUDIT] calculate_score - Completed my_scoring_function in 0.123s
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = datetime.now()
            func_name = func.__name__
            
            # Log the start of operation
            logger.info(f"[AUDIT] {action} - Starting {func_name}")
            
            try:
                result = func(*args, **kwargs)
                
                # Log successful completion with duration
                duration = (datetime.now() - start_time).total_seconds()
                logger.info(
                    f"[AUDIT] {action} - Completed {func_name} in {duration:.3f}s"
                )
                
                return result
                
            except Exception as e:
                # Log failures with duration and error
                duration = (datetime.now() - start_time).total_seconds()
                logger.error(
                    f"[AUDIT] {action} - Failed {func_name} after {duration:.3f}s: {str(e)}"
                )
                raise
                
        return wrapper
    return decorator


def track_scoring_metrics(func: Callable) -> Callable:
    """
    Decorator to track and log scoring metrics for performance monitoring.
    
    Logs key metrics from ScoringResult objects for analysis and debugging.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        
        # If result is a ScoringResult, log key metrics
        if isinstance(result, ScoringResult):
            logger.debug(
                f"Scoring metrics - Overall: {result.overall_score:.1f}%, "
                f"Skills: {result.skills_score:.1f}%, "
                f"Experience: {result.experience_score:.1f}%, "
                f"Confidence: {result.confidence_level}"
            )
        
        return result
    return wrapper


# =============================================================================
# DATA CLASSES FOR STRUCTURED RESULTS
# =============================================================================

@dataclass
class SkillMatch:
    """
    Represents a skill matching result with explanation.
    
    Attributes:
        skill: The skill being evaluated
        matched: Whether the skill was found in requirements
        match_type: How it matched (exact, synonym, partial, related)
        confidence: Confidence level 0.0 to 1.0
    """
    skill: str
    matched: bool
    match_type: str  # 'exact', 'synonym', 'partial', 'related'
    confidence: float  # 0.0 to 1.0
    explanation: str
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class ExperienceMatch:
    """Represents experience matching result with explanation"""
    required_years: float
    actual_years: float
    score: float
    meets_requirement: bool
    explanation: str
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass 
class KeywordAnalysis:
    """Represents keyword frequency analysis"""
    keyword: str
    frequency: int
    relevance_score: float
    found_in_sections: List[str]
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class ScoringResult:
    """Complete scoring result with full explainability"""
    overall_score: float
    skills_score: float
    experience_score: float
    education_score: float
    keyword_score: float
    
    # Detailed breakdowns
    matched_skills: List[SkillMatch] = field(default_factory=list)
    missing_skills: List[str] = field(default_factory=list)
    extra_skills: List[str] = field(default_factory=list)
    experience_match: Optional[ExperienceMatch] = None
    keyword_analysis: List[KeywordAnalysis] = field(default_factory=list)
    
    # Metadata
    confidence_level: str = "medium"  # low, medium, high
    recommendation: str = "review"  # strong_match, good_match, potential, not_recommended
    explanation_summary: str = ""
    scoring_breakdown: Dict[str, float] = field(default_factory=dict)
    
    # Timestamps
    scored_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict:
        result = asdict(self)
        result['matched_skills'] = [s.to_dict() if isinstance(s, SkillMatch) else s for s in self.matched_skills]
        result['keyword_analysis'] = [k.to_dict() if isinstance(k, KeywordAnalysis) else k for k in self.keyword_analysis]
        if self.experience_match:
            result['experience_match'] = self.experience_match.to_dict() if isinstance(self.experience_match, ExperienceMatch) else self.experience_match
        return result


# =============================================================================
# SKILL MATCHING ENGINE - Using Sets for Fast Operations
# =============================================================================

class SkillMatcher:
    """
    Fast skill matching using sets and dictionaries.
    Supports exact, synonym, partial, and related skill matching.
    """
    
    # Skill synonyms and related terms (expandable)
    SKILL_SYNONYMS: Dict[str, Set[str]] = {
        'python': {'python3', 'py', 'python programming'},
        'javascript': {'js', 'ecmascript', 'es6', 'es2015'},
        'typescript': {'ts'},
        'react': {'reactjs', 'react.js'},
        'angular': {'angularjs', 'angular.js'},
        'vue': {'vuejs', 'vue.js'},
        'node': {'nodejs', 'node.js'},
        'sql': {'mysql', 'postgresql', 'postgres', 'mssql', 'oracle'},
        'nosql': {'mongodb', 'cassandra', 'dynamodb', 'redis'},
        'aws': {'amazon web services', 'amazon aws'},
        'azure': {'microsoft azure', 'ms azure'},
        'gcp': {'google cloud', 'google cloud platform'},
        'docker': {'containerization', 'containers'},
        'kubernetes': {'k8s'},
        'machine learning': {'ml', 'deep learning', 'ai', 'artificial intelligence'},
        'data science': {'data analysis', 'data analytics'},
        'agile': {'scrum', 'kanban', 'agile methodology'},
        'ci/cd': {'continuous integration', 'continuous deployment', 'jenkins', 'github actions'},
        'rest': {'restful', 'rest api', 'restful api'},
        'graphql': {'graph ql'},
    }
    
    # Skill categories for related matching
    SKILL_CATEGORIES: Dict[str, Set[str]] = {
        'frontend': {'html', 'css', 'javascript', 'react', 'angular', 'vue', 'typescript', 'sass', 'less'},
        'backend': {'python', 'java', 'node', 'go', 'rust', 'php', 'ruby', 'c#', '.net'},
        'database': {'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch'},
        'devops': {'docker', 'kubernetes', 'aws', 'azure', 'gcp', 'terraform', 'ansible'},
        'mobile': {'ios', 'android', 'react native', 'flutter', 'swift', 'kotlin'},
        'data': {'python', 'r', 'sql', 'spark', 'hadoop', 'tableau', 'power bi'},
    }
    
    def __init__(self):
        # Build reverse lookup for synonyms
        self._synonym_lookup: Dict[str, str] = {}
        for canonical, synonyms in self.SKILL_SYNONYMS.items():
            self._synonym_lookup[canonical.lower()] = canonical.lower()
            for syn in synonyms:
                self._synonym_lookup[syn.lower()] = canonical.lower()
        
        # Build reverse lookup for categories
        self._category_lookup: Dict[str, str] = {}
        for category, skills in self.SKILL_CATEGORIES.items():
            for skill in skills:
                self._category_lookup[skill.lower()] = category
    
    def normalize_skill(self, skill: str) -> str:
        """Normalize a skill name to its canonical form"""
        skill_lower = skill.lower().strip()
        return self._synonym_lookup.get(skill_lower, skill_lower)
    
    def get_skill_category(self, skill: str) -> Optional[str]:
        """Get the category of a skill"""
        skill_lower = skill.lower().strip()
        normalized = self.normalize_skill(skill_lower)
        return self._category_lookup.get(normalized) or self._category_lookup.get(skill_lower)
    
    @audit_log("skill_matching")
    def match_skills(
        self,
        resume_skills: List[str],
        required_skills: List[str],
        nice_to_have_skills: Optional[List[str]] = None
    ) -> Tuple[List[SkillMatch], List[str], List[str], float]:
        """
        Match resume skills against required skills using optimized set operations.
        
        Args:
            resume_skills: Skills from the resume
            required_skills: Required skills for the job
            nice_to_have_skills: Optional nice-to-have skills
            
        Returns:
            Tuple of (matched_skills, missing_skills, extra_skills, match_percentage)
        """
        # Normalize all skills using sets for O(1) lookups
        resume_set: Set[str] = {self.normalize_skill(s) for s in resume_skills}
        required_set: Set[str] = {self.normalize_skill(s) for s in required_skills}
        nice_to_have_set: Set[str] = {self.normalize_skill(s) for s in (nice_to_have_skills or [])}
        
        matched_skills: List[SkillMatch] = []
        missing_skills: List[str] = []
        
        # Check each required skill
        for req_skill in required_skills:
            normalized_req = self.normalize_skill(req_skill)
            match_result = self._find_skill_match(normalized_req, resume_set)
            
            if match_result:
                matched_skills.append(match_result)
            else:
                missing_skills.append(req_skill)
        
        # Find extra skills (in resume but not required)
        all_required = required_set | nice_to_have_set
        extra_skills = [s for s in resume_skills if self.normalize_skill(s) not in all_required]
        
        # Calculate match percentage
        if required_skills:
            match_percentage = (len(matched_skills) / len(required_skills)) * 100
        else:
            match_percentage = 100.0  # No requirements = 100% match
        
        return matched_skills, missing_skills, extra_skills, match_percentage
    
    def _find_skill_match(self, required_skill: str, resume_skills: Set[str]) -> Optional[SkillMatch]:
        """Find a match for a required skill in the resume skills set"""
        
        # Exact match (O(1) lookup)
        if required_skill in resume_skills:
            return SkillMatch(
                skill=required_skill,
                matched=True,
                match_type='exact',
                confidence=1.0,
                explanation=f"Exact match found for '{required_skill}'"
            )
        
        # Synonym match
        for resume_skill in resume_skills:
            if self.normalize_skill(resume_skill) == required_skill:
                return SkillMatch(
                    skill=required_skill,
                    matched=True,
                    match_type='synonym',
                    confidence=0.95,
                    explanation=f"Synonym match: '{resume_skill}' matches '{required_skill}'"
                )
        
        # Partial match (substring)
        for resume_skill in resume_skills:
            if required_skill in resume_skill or resume_skill in required_skill:
                return SkillMatch(
                    skill=required_skill,
                    matched=True,
                    match_type='partial',
                    confidence=0.75,
                    explanation=f"Partial match: '{resume_skill}' partially matches '{required_skill}'"
                )
        
        # Related category match
        req_category = self.get_skill_category(required_skill)
        if req_category:
            for resume_skill in resume_skills:
                if self.get_skill_category(resume_skill) == req_category:
                    return SkillMatch(
                        skill=required_skill,
                        matched=True,
                        match_type='related',
                        confidence=0.5,
                        explanation=f"Related skill: '{resume_skill}' in same category ({req_category}) as '{required_skill}'"
                    )
        
        return None


# =============================================================================
# EXPERIENCE MATCHING
# =============================================================================

class ExperienceMatcher:
    """
    Match candidate experience against job requirements.
    """
    
    @staticmethod
    @audit_log("experience_matching")
    def match_experience(
        required_years: float,
        actual_years: float,
        max_years: Optional[float] = None
    ) -> ExperienceMatch:
        """
        Calculate experience match score with explanation.
        
        Args:
            required_years: Minimum required years of experience
            actual_years: Candidate's years of experience
            max_years: Optional maximum years (for overqualification check)
            
        Returns:
            ExperienceMatch with score and explanation
        """
        # Calculate base score
        if required_years == 0:
            score = 100.0
            explanation = "No experience requirement - all candidates qualify"
            meets_requirement = True
        elif actual_years >= required_years:
            # Meets or exceeds requirement
            if max_years and actual_years > max_years:
                # Potentially overqualified
                over_years = actual_years - max_years
                penalty = min(over_years * 5, 20)  # Max 20% penalty
                score = max(80.0, 100.0 - penalty)
                explanation = f"Exceeds maximum experience ({actual_years:.1f} years vs {max_years:.1f} max). May be overqualified."
            else:
                # Perfect fit
                score = 100.0
                explanation = f"Meets experience requirement ({actual_years:.1f} years vs {required_years:.1f} required)"
            meets_requirement = True
        else:
            # Below requirement
            ratio = actual_years / required_years
            score = min(ratio * 100, 99.0)  # Cap at 99% if below requirement
            
            gap = required_years - actual_years
            if gap <= 1:
                explanation = f"Slightly below requirement ({actual_years:.1f} vs {required_years:.1f} years). Consider if other factors compensate."
                score = max(score, 70.0)  # Boost score for near-misses
            else:
                explanation = f"Below experience requirement ({actual_years:.1f} vs {required_years:.1f} years). Gap of {gap:.1f} years."
            meets_requirement = False
        
        return ExperienceMatch(
            required_years=required_years,
            actual_years=actual_years,
            score=score,
            meets_requirement=meets_requirement,
            explanation=explanation
        )


# =============================================================================
# KEYWORD FREQUENCY ANALYSIS
# =============================================================================

class KeywordAnalyzer:
    """
    Analyze keyword frequency in resume text for relevance scoring.
    """
    
    # Common words to ignore
    STOP_WORDS: Set[str] = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
        'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
        'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need',
        'dare', 'ought', 'used', 'i', 'you', 'he', 'she', 'it', 'we', 'they',
        'what', 'which', 'who', 'whom', 'this', 'that', 'these', 'those',
        'am', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
    }
    
    @classmethod
    @audit_log("keyword_analysis")
    def analyze_keywords(
        cls,
        resume_text: str,
        job_keywords: List[str],
        section_texts: Optional[Dict[str, str]] = None
    ) -> Tuple[List[KeywordAnalysis], float]:
        """
        Analyze keyword frequency and relevance.
        
        Args:
            resume_text: Full resume text
            job_keywords: Keywords from job description
            section_texts: Optional dict mapping section names to text
            
        Returns:
            Tuple of (keyword_analysis_list, overall_keyword_score)
        """
        # Tokenize and normalize resume text
        resume_words = cls._tokenize(resume_text)
        word_freq = Counter(resume_words)
        
        analyses: List[KeywordAnalysis] = []
        found_keywords = 0
        total_relevance = 0.0
        
        for keyword in job_keywords:
            keyword_lower = keyword.lower()
            keyword_tokens = cls._tokenize(keyword)
            
            # Calculate frequency (handle multi-word keywords)
            if len(keyword_tokens) == 1:
                frequency = word_freq.get(keyword_tokens[0], 0)
            else:
                # Multi-word keyword - count phrase occurrences
                frequency = resume_text.lower().count(keyword_lower)
            
            # Determine which sections contain this keyword
            found_in_sections = []
            if section_texts:
                for section_name, section_text in section_texts.items():
                    if keyword_lower in section_text.lower():
                        found_in_sections.append(section_name)
            
            # Calculate relevance score
            if frequency > 0:
                found_keywords += 1
                # Higher frequency = higher relevance, with diminishing returns
                relevance = min(1.0, 0.5 + (frequency * 0.1))
                # Bonus for appearing in relevant sections
                if 'skills' in [s.lower() for s in found_in_sections]:
                    relevance = min(1.0, relevance + 0.2)
                if 'experience' in [s.lower() for s in found_in_sections]:
                    relevance = min(1.0, relevance + 0.1)
            else:
                relevance = 0.0
            
            total_relevance += relevance
            
            analyses.append(KeywordAnalysis(
                keyword=keyword,
                frequency=frequency,
                relevance_score=relevance,
                found_in_sections=found_in_sections
            ))
        
        # Calculate overall keyword score
        if job_keywords:
            keyword_score = (found_keywords / len(job_keywords)) * 100
            # Adjust by average relevance
            avg_relevance = total_relevance / len(job_keywords)
            keyword_score = keyword_score * (0.7 + 0.3 * avg_relevance)
        else:
            keyword_score = 100.0
        
        return analyses, keyword_score
    
    @classmethod
    def _tokenize(cls, text: str) -> List[str]:
        """Tokenize text into lowercase words, removing stop words"""
        words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
        return [w for w in words if w not in cls.STOP_WORDS and len(w) > 2]


# =============================================================================
# MAIN SCORING ENGINE
# =============================================================================

class ScoringEngine:
    """
    Main scoring engine that combines all matching and scoring components.
    Provides fully explainable scores with detailed breakdowns.
    """
    
    # Default weights for scoring components
    DEFAULT_WEIGHTS = {
        'skills': 0.40,
        'experience': 0.30,
        'education': 0.15,
        'keywords': 0.15,
    }
    
    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = weights or self.DEFAULT_WEIGHTS
        self.skill_matcher = SkillMatcher()
        self.experience_matcher = ExperienceMatcher()
        self.keyword_analyzer = KeywordAnalyzer()
    
    @audit_log("full_scoring")
    @track_scoring_metrics
    def score_candidate(
        self,
        parsed_resume: Dict[str, Any],
        job_requirements: Dict[str, Any],
        resume_text: str = ""
    ) -> ScoringResult:
        """
        Calculate comprehensive score for a candidate against job requirements.
        
        Args:
            parsed_resume: Parsed resume data with skills, experience, education
            job_requirements: Job requirements dict
            resume_text: Optional full resume text for keyword analysis
            
        Returns:
            ScoringResult with full explainability
        """
        # Extract data
        resume_skills = [s.get('skill', s) if isinstance(s, dict) else s 
                       for s in parsed_resume.get('skills', [])]
        required_skills = job_requirements.get('skills', [])
        nice_to_have = job_requirements.get('nice_to_have_skills', [])
        
        resume_exp_years = parsed_resume.get('experience_years', 0)
        required_exp_years = job_requirements.get('experience_years', 0)
        max_exp_years = job_requirements.get('max_experience_years')
        
        job_keywords = job_requirements.get('keywords', [])
        
        # 1. Skill Matching
        matched_skills, missing_skills, extra_skills, skills_score = self.skill_matcher.match_skills(
            resume_skills, required_skills, nice_to_have
        )
        
        # 2. Experience Matching
        experience_match = self.experience_matcher.match_experience(
            required_exp_years, resume_exp_years, max_exp_years
        )
        experience_score = experience_match.score
        
        # 3. Education Matching (simplified)
        education_score = self._score_education(
            parsed_resume.get('education', []),
            job_requirements.get('education_level', '')
        )
        
        # 4. Keyword Analysis
        if resume_text and job_keywords:
            keyword_analysis, keyword_score = self.keyword_analyzer.analyze_keywords(
                resume_text, job_keywords
            )
        else:
            keyword_analysis = []
            keyword_score = 100.0  # No keywords = neutral score
        
        # 5. Calculate weighted overall score
        overall_score = (
            skills_score * self.weights['skills'] +
            experience_score * self.weights['experience'] +
            education_score * self.weights['education'] +
            keyword_score * self.weights['keywords']
        )
        
        # 6. Determine confidence level and recommendation
        confidence_level = self._calculate_confidence(
            len(resume_skills), len(required_skills), resume_text
        )
        recommendation = self._determine_recommendation(overall_score, experience_match.meets_requirement)
        
        # 7. Generate explanation summary
        explanation_summary = self._generate_explanation(
            overall_score, skills_score, experience_match, 
            len(matched_skills), len(missing_skills)
        )
        
        return ScoringResult(
            overall_score=round(overall_score, 1),
            skills_score=round(skills_score, 1),
            experience_score=round(experience_score, 1),
            education_score=round(education_score, 1),
            keyword_score=round(keyword_score, 1),
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            extra_skills=extra_skills,
            experience_match=experience_match,
            keyword_analysis=keyword_analysis,
            confidence_level=confidence_level,
            recommendation=recommendation,
            explanation_summary=explanation_summary,
            scoring_breakdown={
                'skills_weight': self.weights['skills'],
                'experience_weight': self.weights['experience'],
                'education_weight': self.weights['education'],
                'keywords_weight': self.weights['keywords'],
            }
        )
    
    def _score_education(self, education: List[Dict], required_level: str) -> float:
        """Score education match"""
        education_levels = {
            "high school": 1,
            "associate": 2,
            "diploma": 2,
            "bachelor": 3,
            "bachelor's": 3,
            "master": 4,
            "master's": 4,
            "mba": 4,
            "phd": 5,
            "ph.d.": 5,
            "doctorate": 5,
        }
        
        if not required_level:
            return 100.0  # No requirement
        
        required_level_num = education_levels.get(required_level.lower(), 0)
        
        if not education:
            return 50.0 if required_level_num <= 1 else 30.0
        
        # Find highest education level
        max_level = 0
        for edu in education:
            degree = edu.get('degree', '').lower()
            for level_name, level_num in education_levels.items():
                if level_name in degree:
                    max_level = max(max_level, level_num)
        
        if max_level >= required_level_num:
            return 100.0
        elif max_level == required_level_num - 1:
            return 75.0
        else:
            return max(30.0, (max_level / required_level_num) * 100)
    
    def _calculate_confidence(
        self, 
        resume_skills_count: int, 
        required_skills_count: int,
        resume_text: str
    ) -> str:
        """Calculate confidence level in the scoring"""
        confidence_score = 0
        
        # More skills = higher confidence
        if resume_skills_count >= 5:
            confidence_score += 30
        elif resume_skills_count >= 3:
            confidence_score += 20
        else:
            confidence_score += 10
        
        # Having requirements to compare against
        if required_skills_count >= 3:
            confidence_score += 30
        elif required_skills_count >= 1:
            confidence_score += 20
        else:
            confidence_score += 10
        
        # Having substantial resume text
        if len(resume_text) >= 1000:
            confidence_score += 40
        elif len(resume_text) >= 500:
            confidence_score += 30
        else:
            confidence_score += 15
        
        if confidence_score >= 80:
            return "high"
        elif confidence_score >= 50:
            return "medium"
        else:
            return "low"
    
    def _determine_recommendation(self, overall_score: float, meets_experience: bool) -> str:
        """Determine recommendation based on scores"""
        if overall_score >= 80 and meets_experience:
            return "strong_match"
        elif overall_score >= 65:
            return "good_match"
        elif overall_score >= 50:
            return "potential"
        else:
            return "not_recommended"
    
    def _generate_explanation(
        self,
        overall_score: float,
        skills_score: float,
        experience_match: ExperienceMatch,
        matched_count: int,
        missing_count: int
    ) -> str:
        """Generate human-readable explanation of the score"""
        parts = []
        
        # Overall assessment
        if overall_score >= 80:
            parts.append("Excellent match for this position.")
        elif overall_score >= 65:
            parts.append("Good match for this position.")
        elif overall_score >= 50:
            parts.append("Moderate match with some gaps.")
        else:
            parts.append("Limited match for this position.")
        
        # Skills detail
        if matched_count > 0 and missing_count == 0:
            parts.append(f"All {matched_count} required skills matched.")
        elif matched_count > 0:
            parts.append(f"Matched {matched_count} skills, missing {missing_count}.")
        else:
            parts.append(f"Missing {missing_count} required skills.")
        
        # Experience detail
        parts.append(experience_match.explanation)
        
        return " ".join(parts)


# =============================================================================
# SHORTLISTING AND RANKING
# =============================================================================

class ShortlistManager:
    """
    Manage candidate shortlisting with ranking and filtering.
    Uses sorting algorithms for efficient ranking.
    """
    
    @staticmethod
    @audit_log("shortlisting")
    def rank_candidates(
        scored_candidates: List[Tuple[Any, ScoringResult]],
        min_score: float = 0.0,
        max_results: Optional[int] = None,
        sort_by: str = 'overall_score',
        require_experience: bool = False
    ) -> List[Tuple[Any, ScoringResult, int]]:
        """
        Rank and filter candidates based on scores.
        
        Args:
            scored_candidates: List of (candidate_data, ScoringResult) tuples
            min_score: Minimum score threshold
            max_results: Maximum number of results to return
            sort_by: Field to sort by (overall_score, skills_score, experience_score)
            require_experience: Only include candidates meeting experience requirements
            
        Returns:
            List of (candidate_data, ScoringResult, rank) tuples
        """
        # Filter candidates
        filtered = [
            (candidate, result)
            for candidate, result in scored_candidates
            if result.overall_score >= min_score
            and (not require_experience or result.experience_match.meets_requirement)
        ]
        
        # Sort by specified field (descending)
        sort_key = {
            'overall_score': lambda x: x[1].overall_score,
            'skills_score': lambda x: x[1].skills_score,
            'experience_score': lambda x: x[1].experience_score,
            'education_score': lambda x: x[1].education_score,
        }.get(sort_by, lambda x: x[1].overall_score)
        
        sorted_candidates = sorted(filtered, key=sort_key, reverse=True)
        
        # Apply max results limit
        if max_results:
            sorted_candidates = sorted_candidates[:max_results]
        
        # Add ranks
        ranked = [
            (candidate, result, rank + 1)
            for rank, (candidate, result) in enumerate(sorted_candidates)
        ]
        
        return ranked
    
    @staticmethod
    def categorize_candidates(
        scored_candidates: List[Tuple[Any, ScoringResult]]
    ) -> Dict[str, List[Tuple[Any, ScoringResult]]]:
        """
        Categorize candidates by recommendation level.
        
        Returns:
            Dict with keys: strong_match, good_match, potential, not_recommended
        """
        categories = {
            'strong_match': [],
            'good_match': [],
            'potential': [],
            'not_recommended': [],
        }
        
        for candidate, result in scored_candidates:
            categories[result.recommendation].append((candidate, result))
        
        # Sort each category by overall score
        for category in categories:
            categories[category].sort(key=lambda x: x[1].overall_score, reverse=True)
        
        return categories


# =============================================================================
# GENERATORS FOR STREAMING EXPORTS
# =============================================================================

def stream_scoring_results(
    candidates: List[Dict],
    job_requirements: Dict[str, Any],
    scoring_engine: Optional[ScoringEngine] = None,
    batch_size: int = 10
) -> Generator[Dict[str, Any], None, None]:
    """
    Generator for streaming scoring results.
    Useful for processing large numbers of candidates without loading all into memory.
    
    Args:
        candidates: List of candidate dicts with parsed resume data
        job_requirements: Job requirements dict
        scoring_engine: Optional scoring engine instance
        batch_size: Number of candidates to process before yielding
        
    Yields:
        Dict with candidate data and scoring result
    """
    engine = scoring_engine or ScoringEngine()
    
    for i, candidate in enumerate(candidates):
        result = engine.score_candidate(
            parsed_resume=candidate.get('parsed_resume', candidate),
            job_requirements=job_requirements,
            resume_text=candidate.get('resume_text', '')
        )
        
        yield {
            'candidate': candidate,
            'scoring_result': result.to_dict(),
            'index': i,
        }


def stream_csv_export(
    scored_candidates: List[Tuple[Any, ScoringResult]],
    include_details: bool = False
) -> Generator[str, None, None]:
    """
    Generator for streaming CSV export of scoring results.
    
    Args:
        scored_candidates: List of (candidate, ScoringResult) tuples
        include_details: Include detailed skill breakdown
        
    Yields:
        CSV rows as strings
    """
    # Header row
    headers = [
        'Rank', 'Candidate', 'Overall Score', 'Skills Score',
        'Experience Score', 'Education Score', 'Recommendation',
        'Confidence', 'Explanation'
    ]
    if include_details:
        headers.extend(['Matched Skills', 'Missing Skills', 'Extra Skills'])
    
    yield ','.join(headers) + '\n'
    
    # Data rows
    for rank, (candidate, result) in enumerate(scored_candidates, 1):
        candidate_name = candidate.get('name', str(candidate))
        
        row = [
            str(rank),
            f'"{candidate_name}"',
            f'{result.overall_score:.1f}',
            f'{result.skills_score:.1f}',
            f'{result.experience_score:.1f}',
            f'{result.education_score:.1f}',
            result.recommendation,
            result.confidence_level,
            f'"{result.explanation_summary}"'
        ]
        
        if include_details:
            matched = [m.skill for m in result.matched_skills if isinstance(m, SkillMatch)]
            row.extend([
                f'"{"; ".join(matched)}"',
                f'"{"; ".join(result.missing_skills)}"',
                f'"{"; ".join(result.extra_skills)}"'
            ])
        
        yield ','.join(row) + '\n'


def stream_json_export(
    scored_candidates: List[Tuple[Any, ScoringResult]]
) -> Generator[str, None, None]:
    """
    Generator for streaming JSON export of scoring results.
    
    Yields:
        JSON strings (one object per line - JSONL format)
    """
    for rank, (candidate, result) in enumerate(scored_candidates, 1):
        record = {
            'rank': rank,
            'candidate': candidate if isinstance(candidate, dict) else str(candidate),
            'scores': {
                'overall': result.overall_score,
                'skills': result.skills_score,
                'experience': result.experience_score,
                'education': result.education_score,
                'keywords': result.keyword_score,
            },
            'recommendation': result.recommendation,
            'confidence': result.confidence_level,
            'explanation': result.explanation_summary,
            'details': {
                'matched_skills': [m.skill for m in result.matched_skills if isinstance(m, SkillMatch)],
                'missing_skills': result.missing_skills,
                'extra_skills': result.extra_skills,
            }
        }
        yield json.dumps(record) + '\n'


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def quick_score(
    resume_skills: List[str],
    job_skills: List[str],
    resume_experience: float = 0,
    required_experience: float = 0
) -> Dict[str, Any]:
    """
    Quick scoring function for simple use cases.
    
    Args:
        resume_skills: List of candidate skills
        job_skills: List of required skills
        resume_experience: Years of candidate experience
        required_experience: Required years of experience
        
    Returns:
        Dict with scores and basic analysis
    """
    engine = ScoringEngine()
    
    result = engine.score_candidate(
        parsed_resume={
            'skills': [{'skill': s} for s in resume_skills],
            'experience_years': resume_experience,
        },
        job_requirements={
            'skills': job_skills,
            'experience_years': required_experience,
        }
    )
    
    return {
        'overall_score': result.overall_score,
        'skills_score': result.skills_score,
        'experience_score': result.experience_score,
        'recommendation': result.recommendation,
        'matched_skills': [m.skill for m in result.matched_skills],
        'missing_skills': result.missing_skills,
    }
