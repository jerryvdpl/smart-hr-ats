"""
Skill Taxonomy Module - Module 5
Provides skill normalization using taxonomy and synonyms.
"""

from typing import List, Set, Dict, Optional, Tuple
import re


# Main skill taxonomy with categories and synonyms
SKILL_TAXONOMY = {
    # Programming Languages
    "programming_languages": {
        "python": {
            "canonical": "Python",
            "synonyms": ["python3", "python 3", "py", "python2", "python 2"],
            "related": ["django", "flask", "fastapi"]
        },
        "javascript": {
            "canonical": "JavaScript",
            "synonyms": ["js", "ecmascript", "es6", "es2015", "es2016", "es2017", "es2018", "es2019", "es2020", "es2021", "es2022", "vanilla js"],
            "related": ["react", "node.js", "vue", "angular"]
        },
        "typescript": {
            "canonical": "TypeScript",
            "synonyms": ["ts"],
            "related": ["javascript", "angular", "react"]
        },
        "java": {
            "canonical": "Java",
            "synonyms": ["j2ee", "jee", "java ee", "java se", "core java", "advanced java"],
            "related": ["spring", "hibernate", "maven"]
        },
        "csharp": {
            "canonical": "C#",
            "synonyms": ["c sharp", "c-sharp", ".net c#", "csharp"],
            "related": [".net", "asp.net", "unity"]
        },
        "cpp": {
            "canonical": "C++",
            "synonyms": ["c plus plus", "cplusplus", "c++11", "c++14", "c++17", "c++20"],
            "related": ["c", "qt"]
        },
        "c": {
            "canonical": "C",
            "synonyms": ["c language", "ansi c"],
            "related": ["c++", "embedded"]
        },
        "go": {
            "canonical": "Go",
            "synonyms": ["golang", "go lang"],
            "related": ["kubernetes", "docker"]
        },
        "rust": {
            "canonical": "Rust",
            "synonyms": ["rust lang", "rust-lang"],
            "related": ["systems programming"]
        },
        "ruby": {
            "canonical": "Ruby",
            "synonyms": ["ruby lang"],
            "related": ["rails", "ruby on rails"]
        },
        "php": {
            "canonical": "PHP",
            "synonyms": ["php7", "php8", "php 7", "php 8"],
            "related": ["laravel", "symfony", "wordpress"]
        },
        "swift": {
            "canonical": "Swift",
            "synonyms": ["swift lang", "swift5"],
            "related": ["ios", "xcode"]
        },
        "kotlin": {
            "canonical": "Kotlin",
            "synonyms": ["kotlin lang"],
            "related": ["android", "java"]
        },
        "scala": {
            "canonical": "Scala",
            "synonyms": ["scala lang"],
            "related": ["spark", "akka", "java"]
        },
        "r": {
            "canonical": "R",
            "synonyms": ["r language", "r programming", "r-lang"],
            "related": ["statistics", "data science"]
        },
        "sql": {
            "canonical": "SQL",
            "synonyms": ["structured query language", "sql server", "t-sql", "pl/sql", "plsql"],
            "related": ["mysql", "postgresql", "oracle"]
        },
        "bash": {
            "canonical": "Bash",
            "synonyms": ["shell", "shell scripting", "sh", "bash scripting", "unix shell"],
            "related": ["linux", "unix"]
        },
        "perl": {
            "canonical": "Perl",
            "synonyms": ["perl5", "perl 5"],
            "related": ["regex"]
        },
        "matlab": {
            "canonical": "MATLAB",
            "synonyms": ["mat lab"],
            "related": ["simulink", "octave"]
        },
    },
    
    # Web Frameworks
    "web_frameworks": {
        "react": {
            "canonical": "React",
            "synonyms": ["reactjs", "react.js", "react js"],
            "related": ["redux", "javascript"]
        },
        "angular": {
            "canonical": "Angular",
            "synonyms": ["angularjs", "angular.js", "angular js", "angular 2", "angular2+"],
            "related": ["typescript", "rxjs"]
        },
        "vue": {
            "canonical": "Vue.js",
            "synonyms": ["vuejs", "vue.js", "vue js", "vue 3"],
            "related": ["vuex", "javascript"]
        },
        "django": {
            "canonical": "Django",
            "synonyms": ["django framework", "django rest framework", "drf"],
            "related": ["python"]
        },
        "flask": {
            "canonical": "Flask",
            "synonyms": ["flask framework"],
            "related": ["python"]
        },
        "fastapi": {
            "canonical": "FastAPI",
            "synonyms": ["fast api", "fast-api"],
            "related": ["python", "async"]
        },
        "spring": {
            "canonical": "Spring",
            "synonyms": ["spring boot", "springboot", "spring framework", "spring mvc"],
            "related": ["java"]
        },
        "rails": {
            "canonical": "Ruby on Rails",
            "synonyms": ["ror", "rails", "ruby rails"],
            "related": ["ruby"]
        },
        "express": {
            "canonical": "Express.js",
            "synonyms": ["expressjs", "express.js", "express js"],
            "related": ["node.js", "javascript"]
        },
        "nodejs": {
            "canonical": "Node.js",
            "synonyms": ["node", "node.js", "node js"],
            "related": ["javascript", "express"]
        },
        "nextjs": {
            "canonical": "Next.js",
            "synonyms": ["next.js", "next js"],
            "related": ["react", "javascript"]
        },
        "laravel": {
            "canonical": "Laravel",
            "synonyms": ["laravel framework"],
            "related": ["php"]
        },
        "dotnet": {
            "canonical": ".NET",
            "synonyms": [".net framework", ".net core", "dotnet core", "asp.net", "asp.net core"],
            "related": ["c#"]
        },
    },
    
    # Databases
    "databases": {
        "mysql": {
            "canonical": "MySQL",
            "synonyms": ["my sql", "mariadb"],
            "related": ["sql"]
        },
        "postgresql": {
            "canonical": "PostgreSQL",
            "synonyms": ["postgres", "psql", "postgre sql"],
            "related": ["sql"]
        },
        "mongodb": {
            "canonical": "MongoDB",
            "synonyms": ["mongo", "mongo db"],
            "related": ["nosql"]
        },
        "redis": {
            "canonical": "Redis",
            "synonyms": ["redis db", "redis cache"],
            "related": ["caching", "nosql"]
        },
        "oracle": {
            "canonical": "Oracle Database",
            "synonyms": ["oracle db", "oracle sql", "oracle 11g", "oracle 12c", "oracle 19c"],
            "related": ["sql", "pl/sql"]
        },
        "sqlserver": {
            "canonical": "SQL Server",
            "synonyms": ["mssql", "ms sql", "microsoft sql server", "sql server 2019"],
            "related": ["sql", "t-sql"]
        },
        "elasticsearch": {
            "canonical": "Elasticsearch",
            "synonyms": ["elastic search", "elastic"],
            "related": ["elk", "kibana"]
        },
        "cassandra": {
            "canonical": "Cassandra",
            "synonyms": ["apache cassandra"],
            "related": ["nosql"]
        },
        "dynamodb": {
            "canonical": "DynamoDB",
            "synonyms": ["dynamo db", "aws dynamodb"],
            "related": ["aws", "nosql"]
        },
        "sqlite": {
            "canonical": "SQLite",
            "synonyms": ["sqlite3"],
            "related": ["sql"]
        },
    },
    
    # Cloud & DevOps
    "cloud_devops": {
        "aws": {
            "canonical": "AWS",
            "synonyms": ["amazon web services", "amazon aws"],
            "related": ["ec2", "s3", "lambda"]
        },
        "azure": {
            "canonical": "Azure",
            "synonyms": ["microsoft azure", "ms azure"],
            "related": ["cloud"]
        },
        "gcp": {
            "canonical": "Google Cloud",
            "synonyms": ["google cloud platform", "gcp"],
            "related": ["cloud"]
        },
        "docker": {
            "canonical": "Docker",
            "synonyms": ["docker containers", "containerization"],
            "related": ["kubernetes", "containers"]
        },
        "kubernetes": {
            "canonical": "Kubernetes",
            "synonyms": ["k8s", "kube"],
            "related": ["docker", "containers"]
        },
        "jenkins": {
            "canonical": "Jenkins",
            "synonyms": ["jenkins ci"],
            "related": ["ci/cd"]
        },
        "terraform": {
            "canonical": "Terraform",
            "synonyms": ["terraform iac"],
            "related": ["iac", "infrastructure"]
        },
        "ansible": {
            "canonical": "Ansible",
            "synonyms": ["ansible automation"],
            "related": ["automation", "devops"]
        },
        "git": {
            "canonical": "Git",
            "synonyms": ["git version control", "git scm"],
            "related": ["github", "gitlab"]
        },
        "github": {
            "canonical": "GitHub",
            "synonyms": ["git hub"],
            "related": ["git"]
        },
        "gitlab": {
            "canonical": "GitLab",
            "synonyms": ["git lab"],
            "related": ["git", "ci/cd"]
        },
        "cicd": {
            "canonical": "CI/CD",
            "synonyms": ["ci cd", "continuous integration", "continuous deployment", "continuous delivery"],
            "related": ["jenkins", "github actions"]
        },
        "linux": {
            "canonical": "Linux",
            "synonyms": ["linux os", "unix", "ubuntu", "centos", "debian", "rhel", "red hat"],
            "related": ["bash", "shell"]
        },
    },
    
    # Data Science & ML
    "data_science_ml": {
        "machine_learning": {
            "canonical": "Machine Learning",
            "synonyms": ["ml", "machine-learning"],
            "related": ["deep learning", "ai"]
        },
        "deep_learning": {
            "canonical": "Deep Learning",
            "synonyms": ["dl", "deep-learning"],
            "related": ["machine learning", "neural networks"]
        },
        "tensorflow": {
            "canonical": "TensorFlow",
            "synonyms": ["tensor flow", "tf"],
            "related": ["deep learning", "keras"]
        },
        "pytorch": {
            "canonical": "PyTorch",
            "synonyms": ["torch", "py torch"],
            "related": ["deep learning"]
        },
        "keras": {
            "canonical": "Keras",
            "synonyms": ["keras api"],
            "related": ["tensorflow", "deep learning"]
        },
        "pandas": {
            "canonical": "Pandas",
            "synonyms": ["pandas python"],
            "related": ["python", "data analysis"]
        },
        "numpy": {
            "canonical": "NumPy",
            "synonyms": ["numpy python", "numerical python"],
            "related": ["python", "data science"]
        },
        "scikit_learn": {
            "canonical": "Scikit-learn",
            "synonyms": ["sklearn", "scikit learn", "scikit-learn"],
            "related": ["python", "machine learning"]
        },
        "nlp": {
            "canonical": "NLP",
            "synonyms": ["natural language processing", "text processing", "nlp processing"],
            "related": ["machine learning"]
        },
        "computer_vision": {
            "canonical": "Computer Vision",
            "synonyms": ["cv", "image processing", "image recognition"],
            "related": ["deep learning", "opencv"]
        },
        "data_analysis": {
            "canonical": "Data Analysis",
            "synonyms": ["data analytics", "analytics"],
            "related": ["python", "excel"]
        },
        "spark": {
            "canonical": "Apache Spark",
            "synonyms": ["spark", "pyspark"],
            "related": ["big data", "hadoop"]
        },
        "hadoop": {
            "canonical": "Hadoop",
            "synonyms": ["apache hadoop", "hdfs"],
            "related": ["big data", "spark"]
        },
        "tableau": {
            "canonical": "Tableau",
            "synonyms": ["tableau desktop", "tableau server"],
            "related": ["data visualization"]
        },
        "power_bi": {
            "canonical": "Power BI",
            "synonyms": ["powerbi", "microsoft power bi"],
            "related": ["data visualization"]
        },
    },
    
    # Soft Skills
    "soft_skills": {
        "communication": {
            "canonical": "Communication",
            "synonyms": ["communication skills", "verbal communication", "written communication", "interpersonal communication"],
            "related": ["presentation", "public speaking"]
        },
        "teamwork": {
            "canonical": "Teamwork",
            "synonyms": ["team work", "team collaboration", "team player", "collaborative"],
            "related": ["communication"]
        },
        "leadership": {
            "canonical": "Leadership",
            "synonyms": ["team leadership", "people management", "team management"],
            "related": ["management"]
        },
        "problem_solving": {
            "canonical": "Problem Solving",
            "synonyms": ["problem-solving", "analytical skills", "critical thinking"],
            "related": ["analytical"]
        },
        "time_management": {
            "canonical": "Time Management",
            "synonyms": ["time-management", "deadline management"],
            "related": ["organization"]
        },
        "project_management": {
            "canonical": "Project Management",
            "synonyms": ["project-management", "pm"],
            "related": ["agile", "scrum"]
        },
        "agile": {
            "canonical": "Agile",
            "synonyms": ["agile methodology", "agile development", "agile scrum"],
            "related": ["scrum", "kanban"]
        },
        "scrum": {
            "canonical": "Scrum",
            "synonyms": ["scrum master", "scrum methodology"],
            "related": ["agile"]
        },
    },
    
    # Testing
    "testing": {
        "unit_testing": {
            "canonical": "Unit Testing",
            "synonyms": ["unit tests", "unit-testing"],
            "related": ["testing", "tdd"]
        },
        "selenium": {
            "canonical": "Selenium",
            "synonyms": ["selenium webdriver", "selenium automation"],
            "related": ["testing", "automation"]
        },
        "jest": {
            "canonical": "Jest",
            "synonyms": ["jest testing"],
            "related": ["javascript", "testing"]
        },
        "pytest": {
            "canonical": "Pytest",
            "synonyms": ["py.test", "pytest framework"],
            "related": ["python", "testing"]
        },
        "junit": {
            "canonical": "JUnit",
            "synonyms": ["junit5", "junit4"],
            "related": ["java", "testing"]
        },
        "cypress": {
            "canonical": "Cypress",
            "synonyms": ["cypress.io"],
            "related": ["testing", "e2e"]
        },
    },
    
    # Mobile Development
    "mobile": {
        "ios": {
            "canonical": "iOS Development",
            "synonyms": ["ios", "ios app", "ios developer", "iphone development"],
            "related": ["swift", "xcode"]
        },
        "android": {
            "canonical": "Android Development",
            "synonyms": ["android", "android app", "android developer"],
            "related": ["kotlin", "java"]
        },
        "react_native": {
            "canonical": "React Native",
            "synonyms": ["react-native", "reactnative"],
            "related": ["react", "mobile"]
        },
        "flutter": {
            "canonical": "Flutter",
            "synonyms": ["flutter sdk", "flutter framework"],
            "related": ["dart", "mobile"]
        },
    },
    
    # Tools & Other
    "tools": {
        "jira": {
            "canonical": "Jira",
            "synonyms": ["atlassian jira"],
            "related": ["project management", "agile"]
        },
        "confluence": {
            "canonical": "Confluence",
            "synonyms": ["atlassian confluence"],
            "related": ["documentation"]
        },
        "slack": {
            "canonical": "Slack",
            "synonyms": ["slack communication"],
            "related": ["communication"]
        },
        "figma": {
            "canonical": "Figma",
            "synonyms": ["figma design"],
            "related": ["ui/ux", "design"]
        },
        "photoshop": {
            "canonical": "Photoshop",
            "synonyms": ["adobe photoshop", "ps"],
            "related": ["design", "graphics"]
        },
        "excel": {
            "canonical": "Microsoft Excel",
            "synonyms": ["ms excel", "excel", "advanced excel"],
            "related": ["data analysis"]
        },
        "vscode": {
            "canonical": "VS Code",
            "synonyms": ["visual studio code", "vscode"],
            "related": ["ide"]
        },
        "postman": {
            "canonical": "Postman",
            "synonyms": ["postman api"],
            "related": ["api testing"]
        },
    },
    
    # APIs & Protocols
    "apis": {
        "rest": {
            "canonical": "REST API",
            "synonyms": ["restful", "rest apis", "restful api", "rest web services"],
            "related": ["api"]
        },
        "graphql": {
            "canonical": "GraphQL",
            "synonyms": ["graph ql"],
            "related": ["api"]
        },
        "soap": {
            "canonical": "SOAP",
            "synonyms": ["soap api", "soap web services"],
            "related": ["xml", "api"]
        },
        "grpc": {
            "canonical": "gRPC",
            "synonyms": ["grpc api"],
            "related": ["api", "protobuf"]
        },
        "websocket": {
            "canonical": "WebSocket",
            "synonyms": ["web socket", "websockets"],
            "related": ["real-time"]
        },
    },
}


def build_synonym_lookup() -> Dict[str, str]:
    """
    Build a lookup dictionary mapping all synonyms to their canonical skill names.
    
    Returns:
        Dict mapping lowercase synonym to canonical name
    """
    lookup = {}
    
    for category, skills in SKILL_TAXONOMY.items():
        for skill_key, skill_data in skills.items():
            canonical = skill_data["canonical"]
            # Add canonical name itself (lowercase)
            lookup[canonical.lower()] = canonical
            # Add all synonyms
            for synonym in skill_data.get("synonyms", []):
                lookup[synonym.lower()] = canonical
    
    return lookup


def build_skill_patterns() -> List[Tuple[re.Pattern, str]]:
    """
    Build compiled regex patterns for skill detection.
    
    Returns:
        List of (compiled_pattern, canonical_name) tuples
    """
    patterns = []
    
    for category, skills in SKILL_TAXONOMY.items():
        for skill_key, skill_data in skills.items():
            canonical = skill_data["canonical"]
            
            # Create pattern from canonical and synonyms
            all_terms = [canonical] + skill_data.get("synonyms", [])
            
            for term in all_terms:
                # Escape special regex characters
                escaped = re.escape(term)
                # Word boundary pattern
                pattern = re.compile(r'\b' + escaped + r'\b', re.IGNORECASE)
                patterns.append((pattern, canonical))
    
    return patterns


# Pre-built lookup tables for performance
SYNONYM_LOOKUP = build_synonym_lookup()
SKILL_PATTERNS = build_skill_patterns()


class SkillNormalizer:
    """
    Normalizes skills from resume text using taxonomy and synonyms.
    """
    
    def __init__(self):
        self.synonym_lookup = SYNONYM_LOOKUP
        self.skill_patterns = SKILL_PATTERNS
        self._category_skills = self._build_category_skills()
    
    def _build_category_skills(self) -> Dict[str, Set[str]]:
        """Build mapping of categories to canonical skill names."""
        category_skills = {}
        for category, skills in SKILL_TAXONOMY.items():
            category_skills[category] = {
                skill_data["canonical"]
                for skill_data in skills.values()
            }
        return category_skills
    
    def normalize_skill(self, skill: str) -> Optional[str]:
        """
        Normalize a single skill string to its canonical form.
        
        Args:
            skill: Raw skill string
            
        Returns:
            Canonical skill name or None if not found
        """
        if not skill:
            return None
        
        skill_lower = skill.strip().lower()
        return self.synonym_lookup.get(skill_lower)
    
    def extract_skills_from_text(self, text: str) -> List[Dict[str, str]]:
        """
        Extract and normalize skills from free-form text.
        
        Args:
            text: Resume text content
            
        Returns:
            List of dicts with 'skill', 'category', and 'match' keys
        """
        if not text:
            return []
        
        found_skills = {}
        
        # Use patterns to find skills
        for pattern, canonical in self.skill_patterns:
            match = pattern.search(text)
            if match and canonical not in found_skills:
                category = self.get_skill_category(canonical)
                found_skills[canonical] = {
                    "skill": canonical,
                    "category": category,
                    "match": match.group()
                }
        
        return list(found_skills.values())
    
    def get_skill_category(self, canonical_skill: str) -> Optional[str]:
        """
        Get the category of a canonical skill.
        
        Args:
            canonical_skill: Canonical skill name
            
        Returns:
            Category name or None
        """
        for category, skills in self._category_skills.items():
            if canonical_skill in skills:
                return category
        return None
    
    def normalize_skill_list(self, skills: List[str]) -> List[str]:
        """
        Normalize a list of skills, removing duplicates.
        
        Args:
            skills: List of raw skill strings
            
        Returns:
            List of unique canonical skill names
        """
        normalized = set()
        
        for skill in skills:
            canonical = self.normalize_skill(skill)
            if canonical:
                normalized.add(canonical)
            else:
                # Keep original if not in taxonomy (might be domain-specific)
                cleaned = skill.strip()
                if cleaned:
                    normalized.add(cleaned)
        
        return sorted(list(normalized))
    
    def categorize_skills(self, skills: List[str]) -> Dict[str, List[str]]:
        """
        Categorize a list of skills by their taxonomy category.
        
        Args:
            skills: List of canonical skill names
            
        Returns:
            Dict mapping category to list of skills
        """
        categorized = {}
        uncategorized = []
        
        for skill in skills:
            category = self.get_skill_category(skill)
            if category:
                if category not in categorized:
                    categorized[category] = []
                categorized[category].append(skill)
            else:
                uncategorized.append(skill)
        
        if uncategorized:
            categorized["other"] = uncategorized
        
        return categorized
    
    def calculate_skill_match(
        self, 
        resume_skills: List[str], 
        required_skills: List[str]
    ) -> Dict:
        """
        Calculate match score between resume skills and required skills.
        
        Args:
            resume_skills: Skills extracted from resume
            required_skills: Skills required for the job
            
        Returns:
            Dict with match percentage and matched/missing skills
        """
        # Normalize both lists
        normalized_resume = set(
            self.normalize_skill(s) or s.lower().strip()
            for s in resume_skills
        )
        normalized_required = set(
            self.normalize_skill(s) or s.lower().strip()
            for s in required_skills
        )
        
        matched = normalized_resume & normalized_required
        missing = normalized_required - normalized_resume
        extra = normalized_resume - normalized_required
        
        match_percentage = 0
        if normalized_required:
            match_percentage = round(len(matched) / len(normalized_required) * 100, 1)
        
        return {
            "match_percentage": match_percentage,
            "matched_skills": sorted(list(matched)),
            "missing_skills": sorted(list(missing)),
            "extra_skills": sorted(list(extra)),
            "total_required": len(normalized_required),
            "total_matched": len(matched)
        }


def get_all_canonical_skills() -> List[str]:
    """Get list of all canonical skill names in the taxonomy."""
    skills = []
    for category, category_skills in SKILL_TAXONOMY.items():
        for skill_data in category_skills.values():
            skills.append(skill_data["canonical"])
    return sorted(skills)


def get_skills_by_category(category: str) -> List[str]:
    """Get all canonical skills in a category."""
    if category in SKILL_TAXONOMY:
        return [
            skill_data["canonical"]
            for skill_data in SKILL_TAXONOMY[category].values()
        ]
    return []


def get_all_categories() -> List[str]:
    """Get all skill categories."""
    return list(SKILL_TAXONOMY.keys())


# Singleton normalizer instance
_normalizer_instance = None


def get_normalizer() -> SkillNormalizer:
    """Get the singleton SkillNormalizer instance."""
    global _normalizer_instance
    if _normalizer_instance is None:
        _normalizer_instance = SkillNormalizer()
    return _normalizer_instance
