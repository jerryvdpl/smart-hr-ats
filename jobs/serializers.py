"""
DRF Serializers for Jobs API
"""
from rest_framework import serializers
from .models import Job, Skill


class SkillSerializer(serializers.ModelSerializer):
    """Serializer for Skill model"""
    
    class Meta:
        model = Skill
        fields = ['id', 'name', 'slug', 'category', 'is_active']
        read_only_fields = ['slug']


class SkillCreateSerializer(serializers.Serializer):
    """Serializer for creating skills from comma-separated string"""
    skills = serializers.CharField(help_text="Comma-separated skill names")
    
    def create(self, validated_data):
        skills_string = validated_data['skills']
        return Skill.get_or_create_from_string(skills_string)


class JobListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for job listings"""
    skills = SkillSerializer(many=True, read_only=True)
    department_name = serializers.ReadOnlyField()
    experience_range = serializers.ReadOnlyField()
    salary_range = serializers.ReadOnlyField()
    is_accepting_applications = serializers.ReadOnlyField()
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = Job
        fields = [
            'id', 'title', 'department', 'department_name', 'location',
            'job_type', 'experience_level', 'experience_range', 'salary_range',
            'status', 'is_active', 'skills', 'applications_count', 'views_count',
            'is_accepting_applications', 'created_by_name', 'created_at', 'published_at'
        ]


class JobDetailSerializer(serializers.ModelSerializer):
    """Full serializer for job details"""
    skills = SkillSerializer(many=True, read_only=True)
    skills_list = serializers.ReadOnlyField()
    department_name = serializers.ReadOnlyField()
    experience_range = serializers.ReadOnlyField()
    salary_range = serializers.ReadOnlyField()
    is_accepting_applications = serializers.ReadOnlyField()
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = Job
        fields = [
            'id', 'title', 'description', 'requirements', 'responsibilities',
            'department', 'department_name', 'department_ref',
            'location', 'job_type', 'experience_level',
            'experience_min', 'experience_max', 'experience_range',
            'salary_min', 'salary_max', 'salary_range',
            'status', 'is_active', 'is_accepting_applications',
            'skills', 'skills_list', 'skills_required',
            'benefits', 'nice_to_have',
            'application_deadline', 'max_applications',
            'applications_count', 'views_count',
            'created_by', 'created_by_name', 'created_at', 'updated_at', 'published_at'
        ]
        read_only_fields = ['created_by', 'applications_count', 'views_count', 'published_at']


class JobCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating jobs"""
    skills_input = serializers.CharField(
        write_only=True, 
        required=False,
        help_text="Comma-separated skill names"
    )
    
    class Meta:
        model = Job
        fields = [
            'id', 'title', 'description', 'requirements', 'responsibilities',
            'department', 'department_ref', 'location',
            'job_type', 'experience_level',
            'experience_min', 'experience_max',
            'salary_min', 'salary_max',
            'status', 'is_active',
            'skills_input', 'skills_required',
            'benefits', 'nice_to_have',
            'application_deadline', 'max_applications'
        ]
    
    def create(self, validated_data):
        skills_input = validated_data.pop('skills_input', None)
        job = Job.objects.create(**validated_data)
        
        # Handle skills
        if skills_input:
            skills = Skill.get_or_create_from_string(skills_input)
            job.skills.set(skills)
            job.skills_required = skills_input
            job.save()
        elif job.skills_required:
            job.sync_skills_from_text()
        
        return job
    
    def update(self, instance, validated_data):
        skills_input = validated_data.pop('skills_input', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Handle skills
        if skills_input:
            skills = Skill.get_or_create_from_string(skills_input)
            instance.skills.set(skills)
            instance.skills_required = skills_input
            instance.save()
        elif instance.skills_required and not instance.skills.exists():
            instance.sync_skills_from_text()
        
        return instance


class JobMatchSerializer(serializers.Serializer):
    """Serializer for job matching with candidate skills"""
    candidate_skills = serializers.CharField(help_text="Comma-separated candidate skills")
    
    def validate_candidate_skills(self, value):
        skills = [s.strip() for s in value.split(',') if s.strip()]
        if not skills:
            raise serializers.ValidationError("At least one skill is required")
        return skills


class JobSearchSerializer(serializers.Serializer):
    """Serializer for job search parameters"""
    q = serializers.CharField(required=False, help_text="Search query (title, description)")
    status = serializers.ChoiceField(choices=Job.STATUS_CHOICES, required=False)
    job_type = serializers.ChoiceField(choices=Job.JOB_TYPE_CHOICES, required=False)
    experience_level = serializers.ChoiceField(choices=Job.EXPERIENCE_LEVEL_CHOICES, required=False)
    location = serializers.CharField(required=False)
    department = serializers.CharField(required=False)
    skills = serializers.CharField(required=False, help_text="Comma-separated skills")
    experience_min = serializers.IntegerField(required=False, min_value=0)
    experience_max = serializers.IntegerField(required=False)
    salary_min = serializers.DecimalField(required=False, max_digits=10, decimal_places=2)
    salary_max = serializers.DecimalField(required=False, max_digits=10, decimal_places=2)
    is_active = serializers.BooleanField(required=False)
    ordering = serializers.ChoiceField(
        choices=[
            ('created_at', 'Oldest first'),
            ('-created_at', 'Newest first'),
            ('title', 'Title A-Z'),
            ('-title', 'Title Z-A'),
            ('-applications_count', 'Most applications'),
            ('-views_count', 'Most views'),
        ],
        required=False,
        default='-created_at'
    )
