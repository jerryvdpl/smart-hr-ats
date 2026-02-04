from django.db import models
from django.conf import settings
from django.utils import timezone


class Skill(models.Model):
    """Skill/Tag model for job requirements and candidate matching"""
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    category = models.CharField(max_length=50, blank=True, help_text="e.g., Programming, Soft Skills, Tools")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    @classmethod
    def get_or_create_from_string(cls, skill_string):
        """Parse comma-separated skills and get or create Skill objects"""
        from django.utils.text import slugify
        skills = []
        for name in skill_string.split(','):
            name = name.strip()
            if name:
                skill, created = cls.objects.get_or_create(
                    slug=slugify(name),
                    defaults={'name': name}
                )
                skills.append(skill)
        return skills


class Job(models.Model):
    STATUS_CHOICES = (
        ('OPEN', 'Open'),
        ('CLOSED', 'Closed'),
        ('DRAFT', 'Draft'),
        ('PAUSED', 'Paused'),
    )
    
    JOB_TYPE_CHOICES = (
        ('FULL_TIME', 'Full Time'),
        ('PART_TIME', 'Part Time'),
        ('CONTRACT', 'Contract'),
        ('INTERNSHIP', 'Internship'),
        ('REMOTE', 'Remote'),
    )
    
    EXPERIENCE_LEVEL_CHOICES = (
        ('ENTRY', 'Entry Level'),
        ('MID', 'Mid Level'),
        ('SENIOR', 'Senior Level'),
        ('LEAD', 'Lead/Principal'),
        ('EXECUTIVE', 'Executive'),
    )
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    requirements = models.TextField()
    
    # Department fields
    department = models.CharField(max_length=100)
    department_ref = models.ForeignKey(
        'core.Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='jobs'
    )
    
    location = models.CharField(max_length=200)
    job_type = models.CharField(max_length=20, choices=JOB_TYPE_CHOICES, default='FULL_TIME')
    experience_level = models.CharField(max_length=20, choices=EXPERIENCE_LEVEL_CHOICES, default='MID')
    salary_min = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    salary_max = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='DRAFT')
    is_active = models.BooleanField(default=True)
    
    # Experience range
    experience_min = models.PositiveIntegerField(default=0, help_text="Minimum years of experience")
    experience_max = models.PositiveIntegerField(null=True, blank=True, help_text="Maximum years of experience")
    
    # Skills - both as tags (ManyToMany) and text field for backward compatibility
    skills = models.ManyToManyField(Skill, blank=True, related_name='jobs')
    skills_required = models.TextField(blank=True, help_text="Comma-separated skills (legacy)")
    
    # Additional details
    benefits = models.TextField(blank=True)
    responsibilities = models.TextField(blank=True)
    nice_to_have = models.TextField(blank=True, help_text="Nice-to-have qualifications")
    
    # Application settings
    application_deadline = models.DateField(null=True, blank=True)
    max_applications = models.PositiveIntegerField(null=True, blank=True, help_text="Maximum applications to accept")
    
    # Tracking
    views_count = models.PositiveIntegerField(default=0)
    applications_count = models.PositiveIntegerField(default=0)
    
    # Metadata
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='jobs_created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'is_active']),
            models.Index(fields=['location']),
            models.Index(fields=['department']),
            models.Index(fields=['job_type']),
            models.Index(fields=['experience_level']),
        ]
    
    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        # Set published_at when status changes to OPEN
        if self.status == 'OPEN' and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)
    
    def increment_views(self):
        self.views_count += 1
        self.save(update_fields=['views_count'])
    
    def increment_applications(self):
        self.applications_count += 1
        self.save(update_fields=['applications_count'])
    
    @property
    def department_name(self):
        """Get department name from relation or original field"""
        if self.department_ref:
            return self.department_ref.name
        return self.department or 'N/A'
    
    @property
    def is_accepting_applications(self):
        """Check if job is still accepting applications"""
        if self.status != 'OPEN' or not self.is_active:
            return False
        if self.application_deadline and self.application_deadline < timezone.now().date():
            return False
        if self.max_applications and self.applications_count >= self.max_applications:
            return False
        return True
    
    @property
    def skills_list(self):
        """Get skills as a list from ManyToMany or text field"""
        skill_names = list(self.skills.values_list('name', flat=True))
        if not skill_names and self.skills_required:
            skill_names = [s.strip() for s in self.skills_required.split(',') if s.strip()]
        return skill_names
    
    @property
    def experience_range(self):
        """Get experience range as string"""
        if self.experience_max:
            return f"{self.experience_min}-{self.experience_max} years"
        elif self.experience_min > 0:
            return f"{self.experience_min}+ years"
        return "Entry level"
    
    @property
    def salary_range(self):
        """Get salary range as string"""
        if self.salary_min and self.salary_max:
            return f"₹{self.salary_min:,.0f} - ₹{self.salary_max:,.0f}"
        elif self.salary_min:
            return f"₹{self.salary_min:,.0f}+"
        elif self.salary_max:
            return f"Up to ₹{self.salary_max:,.0f}"
        return "Not disclosed"
    
    def sync_skills_from_text(self):
        """Sync ManyToMany skills from skills_required text field"""
        if self.skills_required:
            skills = Skill.get_or_create_from_string(self.skills_required)
            self.skills.set(skills)
    
    def match_score(self, candidate_skills):
        """Calculate match score between job skills and candidate skills"""
        job_skills = set(s.lower() for s in self.skills_list)
        candidate_skills_set = set(s.lower().strip() for s in candidate_skills)
        
        if not job_skills:
            return 0
        
        matched = job_skills.intersection(candidate_skills_set)
        return int((len(matched) / len(job_skills)) * 100)

