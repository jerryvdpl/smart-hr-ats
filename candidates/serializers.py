"""
DRF Serializers for Candidates API
"""
from rest_framework import serializers
from django.utils import timezone
from .models import Candidate, CandidateTag, Application
from jobs.models import Job


class CandidateTagSerializer(serializers.ModelSerializer):
    """Serializer for Candidate Tags"""
    
    class Meta:
        model = CandidateTag
        fields = ['id', 'name', 'slug', 'color', 'description', 'is_active']
        read_only_fields = ['slug']


class CandidateListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for candidate listings"""
    tags = CandidateTagSerializer(many=True, read_only=True)
    applications_count = serializers.SerializerMethodField()
    active_applications_count = serializers.ReadOnlyField()
    
    class Meta:
        model = Candidate
        fields = [
            'id', 'first_name', 'last_name', 'full_name', 'email', 'phone',
            'headline', 'location', 'experience_years', 'current_company',
            'current_position', 'source', 'tags', 'skills_list',
            'applications_count', 'active_applications_count',
            'is_active', 'is_blacklisted', 'created_at'
        ]
    
    def get_applications_count(self, obj):
        return obj.applications.count()


class CandidateDetailSerializer(serializers.ModelSerializer):
    """Full serializer for candidate details"""
    tags = CandidateTagSerializer(many=True, read_only=True)
    applications_count = serializers.SerializerMethodField()
    active_applications_count = serializers.ReadOnlyField()
    
    class Meta:
        model = Candidate
        fields = [
            'id', 'first_name', 'last_name', 'full_name', 'email', 'phone',
            'linkedin_url', 'portfolio_url', 'skills', 'skills_list', 'bio',
            'headline', 'location', 'experience_years', 'current_company',
            'current_position', 'expected_salary_min', 'expected_salary_max',
            'willing_to_relocate', 'notice_period_days',
            'source', 'source_details', 'tags',
            'is_active', 'is_email_verified', 'is_blacklisted', 'blacklist_reason',
            'applications_count', 'active_applications_count',
            'created_by', 'created_at', 'updated_at', 'last_login'
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at', 'last_login']
    
    def get_applications_count(self, obj):
        return obj.applications.count()


class CandidateCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating candidates"""
    tags_input = serializers.ListField(
        child=serializers.CharField(),
        write_only=True,
        required=False,
        help_text="List of tag names to assign"
    )
    password = serializers.CharField(write_only=True, required=False)
    
    class Meta:
        model = Candidate
        fields = [
            'id', 'first_name', 'last_name', 'email', 'phone', 'password',
            'linkedin_url', 'portfolio_url', 'skills', 'bio',
            'headline', 'location', 'experience_years', 'current_company',
            'current_position', 'expected_salary_min', 'expected_salary_max',
            'willing_to_relocate', 'notice_period_days',
            'source', 'source_details', 'tags_input',
            'is_active', 'is_blacklisted', 'blacklist_reason'
        ]
    
    def validate_email(self, value):
        """Check email uniqueness"""
        instance = getattr(self, 'instance', None)
        if Candidate.objects.filter(email__iexact=value).exclude(pk=instance.pk if instance else None).exists():
            raise serializers.ValidationError("A candidate with this email already exists.")
        return value.lower()
    
    def validate_phone(self, value):
        """Check phone uniqueness if provided"""
        if not value:
            return value
        normalized = ''.join(filter(str.isdigit, value))
        instance = getattr(self, 'instance', None)
        if Candidate.objects.filter(phone__icontains=normalized).exclude(pk=instance.pk if instance else None).exists():
            raise serializers.ValidationError("A candidate with this phone number already exists.")
        return normalized
    
    def create(self, validated_data):
        tags_input = validated_data.pop('tags_input', [])
        password = validated_data.pop('password', None)
        
        candidate = Candidate.objects.create(**validated_data)
        
        if password:
            candidate.set_password(password)
            candidate.save()
        
        if tags_input:
            candidate.add_tags(tags_input)
        
        return candidate
    
    def update(self, instance, validated_data):
        tags_input = validated_data.pop('tags_input', None)
        password = validated_data.pop('password', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if password:
            instance.set_password(password)
        
        instance.save()
        
        if tags_input is not None:
            instance.tags.clear()
            instance.add_tags(tags_input)
        
        return instance


# ============ Application Serializers ============

class ApplicationListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for application listings"""
    candidate_name = serializers.CharField(source='candidate.full_name', read_only=True)
    candidate_email = serializers.CharField(source='candidate.email', read_only=True)
    job_title = serializers.CharField(source='job.title', read_only=True)
    days_in_pipeline = serializers.ReadOnlyField()
    
    class Meta:
        model = Application
        fields = [
            'id', 'candidate', 'candidate_name', 'candidate_email',
            'job', 'job_title',
            'status', 'overall_score', 'days_in_pipeline',
            'applied_at', 'updated_at'
        ]


class ApplicationDetailSerializer(serializers.ModelSerializer):
    """Full serializer for application details"""
    candidate = CandidateListSerializer(read_only=True)
    job_title = serializers.CharField(source='job.title', read_only=True)
    job_department = serializers.CharField(source='job.department', read_only=True)
    reviewed_by_name = serializers.CharField(source='reviewed_by.get_full_name', read_only=True)
    rejected_by_name = serializers.CharField(source='rejected_by.get_full_name', read_only=True)
    days_in_pipeline = serializers.ReadOnlyField()
    
    class Meta:
        model = Application
        fields = [
            'id', 'candidate', 'job', 'job_title', 'job_department',
            'status',
            'resume', 'resume_filename', 'cover_letter',
            'overall_score', 'skills_score', 'experience_score', 'education_score',
            'rejection_reason', 'rejection_notes', 'rejected_at', 'rejected_by', 'rejected_by_name',
            'notes', 'reviewed_by', 'reviewed_by_name', 'reviewed_at',
            'source', 'referral',
            'applied_at', 'updated_at', 'screened_at', 'interviewed_at', 'offered_at', 'hired_at',
            'days_in_pipeline'
        ]
        read_only_fields = ['applied_at', 'updated_at']


class ApplicationCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating applications"""
    
    class Meta:
        model = Application
        fields = [
            'candidate', 'job',
            'resume', 'cover_letter', 'source', 'referral', 'notes'
        ]
    
    def validate(self, data):
        candidate = data.get('candidate')
        job = data.get('job')
        
        # Check if candidate can apply
        if candidate and job:
            can_apply, reason = candidate.can_apply(job)
            if not can_apply:
                raise serializers.ValidationError(reason)
        
        return data
    
    def create(self, validated_data):
        application = Application.objects.create(**validated_data)
        
        return application


class ApplicationUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating applications"""
    
    class Meta:
        model = Application
        fields = [
            'status', 'notes',
            'overall_score', 'skills_score', 'experience_score', 'education_score',
            'reviewed_by', 'reviewed_at'
        ]


# ============ Bulk Action Serializers ============

class BulkUpdateStatusSerializer(serializers.Serializer):
    """Serializer for bulk status update"""
    application_ids = serializers.ListField(
        child=serializers.IntegerField(),
        help_text="List of application IDs to update"
    )
    status = serializers.ChoiceField(
        choices=Application.STATUS_CHOICES,
        help_text="Target status"
    )


class BulkRejectSerializer(serializers.Serializer):
    """Serializer for bulk rejection"""
    application_ids = serializers.ListField(
        child=serializers.IntegerField(),
        help_text="List of application IDs to reject"
    )
    reason = serializers.ChoiceField(
        choices=Application.REJECTION_REASONS,
        default='OTHER'
    )
    notes = serializers.CharField(required=False, allow_blank=True, default='')


class BulkAddTagsSerializer(serializers.Serializer):
    """Serializer for bulk tag addition to candidates"""
    candidate_ids = serializers.ListField(
        child=serializers.IntegerField(),
        help_text="List of candidate IDs"
    )
    tags = serializers.ListField(
        child=serializers.CharField(),
        help_text="List of tag names to add"
    )


class BulkRemoveTagsSerializer(serializers.Serializer):
    """Serializer for bulk tag removal from candidates"""
    candidate_ids = serializers.ListField(
        child=serializers.IntegerField(),
        help_text="List of candidate IDs"
    )
    tags = serializers.ListField(
        child=serializers.CharField(),
        help_text="List of tag names to remove"
    )


class CandidateSearchSerializer(serializers.Serializer):
    """Serializer for candidate search parameters"""
    q = serializers.CharField(required=False, help_text="Search query")
    skills = serializers.CharField(required=False, help_text="Comma-separated skills")
    location = serializers.CharField(required=False)
    experience_min = serializers.IntegerField(required=False, min_value=0)
    experience_max = serializers.IntegerField(required=False, min_value=0)
    source = serializers.ChoiceField(choices=Candidate.SOURCE_CHOICES, required=False)
    tags = serializers.CharField(required=False, help_text="Comma-separated tag names")
    is_active = serializers.BooleanField(required=False)
