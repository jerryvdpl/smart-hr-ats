"""
DRF API Views for Jobs
"""
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db.models import Q
from django.utils import timezone

from .models import Job, Skill
from .serializers import (
    JobListSerializer, JobDetailSerializer, JobCreateUpdateSerializer,
    SkillSerializer, SkillCreateSerializer, JobMatchSerializer
)
from accounts.permissions import (
    IsAdmin, IsHROrAbove, CanCreateJobs, CanEditJobs, CanDeleteJobs
)
from core.models import AuditLog


class SkillViewSet(viewsets.ModelViewSet):
    """
    API endpoint for skills/tags management
    
    list: Get all skills
    create: Create a new skill
    retrieve: Get a specific skill
    update: Update a skill
    destroy: Delete a skill
    bulk_create: Create multiple skills from comma-separated string
    """
    queryset = Skill.objects.filter(is_active=True)
    serializer_class = SkillSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'category']
    ordering_fields = ['name', 'category', 'created_at']
    ordering = ['name']
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated()]
        return [IsHROrAbove()]
    
    @action(detail=False, methods=['post'])
    def bulk_create(self, request):
        """Create multiple skills from comma-separated string"""
        serializer = SkillCreateSerializer(data=request.data)
        if serializer.is_valid():
            skills = serializer.save()
            return Response(
                SkillSerializer(skills, many=True).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def categories(self, request):
        """Get all unique skill categories"""
        categories = Skill.objects.filter(
            is_active=True
        ).exclude(
            category=''
        ).values_list('category', flat=True).distinct()
        return Response(list(categories))


class JobViewSet(viewsets.ModelViewSet):
    """
    API endpoint for job management
    
    list: Get all jobs (with filters)
    create: Create a new job
    retrieve: Get a specific job
    update: Update a job
    partial_update: Partially update a job
    destroy: Delete a job
    """
    queryset = Job.objects.select_related('created_by', 'department_ref').prefetch_related('skills')
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'description', 'requirements', 'location', 'department']
    ordering_fields = ['created_at', 'title', 'applications_count', 'views_count', 'published_at']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return JobListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return JobCreateUpdateSerializer
        return JobDetailSerializer
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'public', 'match_skills']:
            return [IsAuthenticated()]
        elif self.action == 'create':
            return [CanCreateJobs()]
        elif self.action in ['update', 'partial_update']:
            return [CanEditJobs()]
        elif self.action == 'destroy':
            return [CanDeleteJobs()]
        return [IsHROrAbove()]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        request = self.request
        
        # Apply filters from query params
        status_filter = request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        job_type = request.query_params.get('job_type')
        if job_type:
            queryset = queryset.filter(job_type=job_type)
        
        experience_level = request.query_params.get('experience_level')
        if experience_level:
            queryset = queryset.filter(experience_level=experience_level)
        
        location = request.query_params.get('location')
        if location:
            queryset = queryset.filter(location__icontains=location)
        
        department = request.query_params.get('department')
        if department:
            queryset = queryset.filter(
                Q(department__icontains=department) |
                Q(department_ref__name__icontains=department)
            )
        
        # Filter by skills
        skills = request.query_params.get('skills')
        if skills:
            skill_list = [s.strip().lower() for s in skills.split(',')]
            queryset = queryset.filter(
                Q(skills__name__iregex=r'(' + '|'.join(skill_list) + ')') |
                Q(skills_required__iregex=r'(' + '|'.join(skill_list) + ')')
            ).distinct()
        
        # Experience range filter
        exp_min = request.query_params.get('experience_min')
        if exp_min:
            queryset = queryset.filter(experience_min__gte=int(exp_min))
        
        exp_max = request.query_params.get('experience_max')
        if exp_max:
            queryset = queryset.filter(
                Q(experience_max__lte=int(exp_max)) |
                Q(experience_max__isnull=True)
            )
        
        # Salary range filter
        salary_min = request.query_params.get('salary_min')
        if salary_min:
            queryset = queryset.filter(salary_min__gte=salary_min)
        
        salary_max = request.query_params.get('salary_max')
        if salary_max:
            queryset = queryset.filter(salary_max__lte=salary_max)
        
        # Active filter
        is_active = request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset
    
    def perform_create(self, serializer):
        job = serializer.save(created_by=self.request.user)
        
        # Log action
        AuditLog.log_action(
            user=self.request.user,
            action='CREATE',
            model_name='Job',
            object_id=job.id,
            object_repr=job.title
        )
    
    def perform_update(self, serializer):
        job = serializer.save()
        
        # Log action
        AuditLog.log_action(
            user=self.request.user,
            action='UPDATE',
            model_name='Job',
            object_id=job.id,
            object_repr=job.title
        )
    
    def perform_destroy(self, instance):
        title = instance.title
        job_id = instance.id
        instance.delete()
        
        # Log action
        AuditLog.log_action(
            user=self.request.user,
            action='DELETE',
            model_name='Job',
            object_id=job_id,
            object_repr=title
        )
    
    @action(detail=False, methods=['get'], permission_classes=[AllowAny])
    def public(self, request):
        """
        Get public job listings (open and active jobs only)
        No authentication required
        """
        queryset = self.get_queryset().filter(
            status='OPEN',
            is_active=True
        )
        
        # Check deadline
        queryset = queryset.filter(
            Q(application_deadline__isnull=True) |
            Q(application_deadline__gte=timezone.now().date())
        )
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = JobListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = JobListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def match_skills(self, request, pk=None):
        """
        Calculate match score between job requirements and candidate skills
        """
        job = self.get_object()
        serializer = JobMatchSerializer(data=request.data)
        
        if serializer.is_valid():
            candidate_skills = serializer.validated_data['candidate_skills']
            match_score = job.match_score(candidate_skills)
            
            return Response({
                'job_id': job.id,
                'job_title': job.title,
                'job_skills': job.skills_list,
                'candidate_skills': candidate_skills,
                'match_score': match_score,
                'match_percentage': f"{match_score}%"
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        """Publish a job (set status to OPEN)"""
        job = self.get_object()
        job.status = 'OPEN'
        job.is_active = True
        job.published_at = timezone.now()
        job.save()
        
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Job',
            object_id=job.id,
            object_repr=f"Published: {job.title}"
        )
        
        return Response({'status': 'Job published successfully'})
    
    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        """Close a job"""
        job = self.get_object()
        job.status = 'CLOSED'
        job.save()
        
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Job',
            object_id=job.id,
            object_repr=f"Closed: {job.title}"
        )
        
        return Response({'status': 'Job closed successfully'})
    
    @action(detail=True, methods=['post'])
    def pause(self, request, pk=None):
        """Pause a job"""
        job = self.get_object()
        job.status = 'PAUSED'
        job.save()
        
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Job',
            object_id=job.id,
            object_repr=f"Paused: {job.title}"
        )
        
        return Response({'status': 'Job paused successfully'})
    
    @action(detail=True, methods=['post'])
    def duplicate(self, request, pk=None):
        """Duplicate a job as draft"""
        original = self.get_object()
        
        # Create new job as copy
        new_job = Job.objects.create(
            title=f"{original.title} (Copy)",
            description=original.description,
            requirements=original.requirements,
            responsibilities=original.responsibilities,
            department=original.department,
            department_ref=original.department_ref,
            location=original.location,
            job_type=original.job_type,
            experience_level=original.experience_level,
            experience_min=original.experience_min,
            experience_max=original.experience_max,
            salary_min=original.salary_min,
            salary_max=original.salary_max,
            skills_required=original.skills_required,
            benefits=original.benefits,
            nice_to_have=original.nice_to_have,
            status='DRAFT',
            is_active=False,
            created_by=request.user
        )
        
        # Copy skills
        new_job.skills.set(original.skills.all())
        
        AuditLog.log_action(
            user=request.user,
            action='CREATE',
            model_name='Job',
            object_id=new_job.id,
            object_repr=f"Duplicated from: {original.title}"
        )
        
        serializer = JobDetailSerializer(new_job)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get job statistics"""
        total = Job.objects.count()
        open_jobs = Job.objects.filter(status='OPEN', is_active=True).count()
        closed_jobs = Job.objects.filter(status='CLOSED').count()
        draft_jobs = Job.objects.filter(status='DRAFT').count()
        paused_jobs = Job.objects.filter(status='PAUSED').count()
        
        # Jobs by type
        by_type = {}
        for choice in Job.JOB_TYPE_CHOICES:
            by_type[choice[0]] = Job.objects.filter(job_type=choice[0]).count()
        
        # Jobs by experience level
        by_level = {}
        for choice in Job.EXPERIENCE_LEVEL_CHOICES:
            by_level[choice[0]] = Job.objects.filter(experience_level=choice[0]).count()
        
        # Top locations
        top_locations = Job.objects.values('location').annotate(
            count=models.Count('id')
        ).order_by('-count')[:10]
        
        # Top skills
        top_skills = Skill.objects.filter(
            jobs__isnull=False
        ).annotate(
            job_count=models.Count('jobs')
        ).order_by('-job_count')[:10]
        
        return Response({
            'total': total,
            'by_status': {
                'open': open_jobs,
                'closed': closed_jobs,
                'draft': draft_jobs,
                'paused': paused_jobs
            },
            'by_type': by_type,
            'by_experience_level': by_level,
            'top_locations': list(top_locations),
            'top_skills': SkillSerializer(top_skills, many=True).data
        })


# Import models for stats aggregation
from django.db import models
