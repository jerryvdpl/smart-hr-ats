"""
DRF API Views for Candidates and Applications
"""
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q, Count
from django.utils import timezone

from .models import Candidate, CandidateTag, Application
from .serializers import (
    CandidateListSerializer, CandidateDetailSerializer, CandidateCreateUpdateSerializer,
    CandidateTagSerializer,
    ApplicationListSerializer, ApplicationDetailSerializer, 
    ApplicationCreateSerializer, ApplicationUpdateSerializer,
    BulkUpdateStatusSerializer, BulkRejectSerializer, 
    BulkAddTagsSerializer, BulkRemoveTagsSerializer
)
from core.models import AuditLog
from accounts.permissions import IsAdmin, IsHROrAbove


class CandidateTagViewSet(viewsets.ModelViewSet):
    """
    API endpoint for candidate tags management
    """
    queryset = CandidateTag.objects.filter(is_active=True)
    serializer_class = CandidateTagSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name']
    ordering_fields = ['name', 'created_at']
    ordering = ['name']
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated()]
        return [IsHROrAbove()]


class CandidateViewSet(viewsets.ModelViewSet):
    """
    API endpoint for candidate management
    
    list: Get all candidates with filters
    create: Create a new candidate
    retrieve: Get candidate details
    update: Update a candidate
    destroy: Soft-delete a candidate
    
    Custom actions:
    - bulk_add_tags: Add tags to multiple candidates
    - bulk_remove_tags: Remove tags from multiple candidates
    - search: Advanced search
    - stats: Get candidate statistics
    """
    queryset = Candidate.objects.prefetch_related('tags', 'applications')
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['first_name', 'last_name', 'email', 'phone', 'skills', 'headline']
    ordering_fields = ['first_name', 'last_name', 'created_at', 'experience_years']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return CandidateListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return CandidateCreateUpdateSerializer
        return CandidateDetailSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by active status
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        # Filter by blacklist status
        is_blacklisted = self.request.query_params.get('is_blacklisted')
        if is_blacklisted is not None:
            queryset = queryset.filter(is_blacklisted=is_blacklisted.lower() == 'true')
        
        # Filter by source
        source = self.request.query_params.get('source')
        if source:
            queryset = queryset.filter(source=source)
        
        # Filter by location
        location = self.request.query_params.get('location')
        if location:
            queryset = queryset.filter(location__icontains=location)
        
        # Filter by experience range
        exp_min = self.request.query_params.get('experience_min')
        exp_max = self.request.query_params.get('experience_max')
        if exp_min:
            queryset = queryset.filter(experience_years__gte=int(exp_min))
        if exp_max:
            queryset = queryset.filter(experience_years__lte=int(exp_max))
        
        # Filter by skills
        skills = self.request.query_params.get('skills')
        if skills:
            skill_list = [s.strip().lower() for s in skills.split(',')]
            q = Q()
            for skill in skill_list:
                q |= Q(skills__icontains=skill)
            queryset = queryset.filter(q)
        
        # Filter by tags
        tags = self.request.query_params.get('tags')
        if tags:
            tag_list = [t.strip() for t in tags.split(',')]
            queryset = queryset.filter(tags__name__in=tag_list).distinct()
        
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
        
        # Log action
        AuditLog.log_action(
            user=self.request.user,
            action='CREATE',
            model_name='Candidate',
            object_id=serializer.instance.id,
            object_repr=str(serializer.instance)
        )
    
    def perform_update(self, serializer):
        serializer.save()
        
        # Log action
        AuditLog.log_action(
            user=self.request.user,
            action='UPDATE',
            model_name='Candidate',
            object_id=serializer.instance.id,
            object_repr=str(serializer.instance)
        )
    
    def perform_destroy(self, instance):
        # Soft delete
        instance.is_active = False
        instance.save()
        
        # Log action
        AuditLog.log_action(
            user=self.request.user,
            action='DELETE',
            model_name='Candidate',
            object_id=instance.id,
            object_repr=str(instance)
        )
    
    @action(detail=False, methods=['post'], permission_classes=[IsHROrAbove])
    def bulk_add_tags(self, request):
        """Add tags to multiple candidates"""
        serializer = BulkAddTagsSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        candidate_ids = serializer.validated_data['candidate_ids']
        tag_names = serializer.validated_data['tags']
        
        candidates = Candidate.objects.filter(id__in=candidate_ids, is_active=True)
        tags = CandidateTag.get_or_create_tags(tag_names)
        
        updated_count = 0
        for candidate in candidates:
            candidate.tags.add(*tags)
            updated_count += 1
        
        # Log action
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Candidate',
            object_repr=f"Bulk add tags to {updated_count} candidates"
        )
        
        return Response({
            'message': f'Tags added to {updated_count} candidates',
            'tags': [t.name for t in tags],
            'updated_count': updated_count
        })
    
    @action(detail=False, methods=['post'], permission_classes=[IsHROrAbove])
    def bulk_remove_tags(self, request):
        """Remove tags from multiple candidates"""
        serializer = BulkRemoveTagsSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        candidate_ids = serializer.validated_data['candidate_ids']
        tag_names = serializer.validated_data['tags']
        
        candidates = Candidate.objects.filter(id__in=candidate_ids)
        tags = CandidateTag.objects.filter(name__in=tag_names)
        
        updated_count = 0
        for candidate in candidates:
            candidate.tags.remove(*tags)
            updated_count += 1
        
        return Response({
            'message': f'Tags removed from {updated_count} candidates',
            'updated_count': updated_count
        })
    
    @action(detail=True, methods=['post'], permission_classes=[IsHROrAbove])
    def blacklist(self, request, pk=None):
        """Blacklist a candidate"""
        candidate = self.get_object()
        reason = request.data.get('reason', '')
        
        candidate.is_blacklisted = True
        candidate.blacklist_reason = reason
        candidate.save()
        
        # Log action
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Candidate',
            object_id=candidate.id,
            object_repr=f"Blacklisted: {candidate.full_name}"
        )
        
        return Response({'message': 'Candidate has been blacklisted'})
    
    @action(detail=True, methods=['post'], permission_classes=[IsHROrAbove])
    def unblacklist(self, request, pk=None):
        """Remove candidate from blacklist"""
        candidate = self.get_object()
        
        candidate.is_blacklisted = False
        candidate.blacklist_reason = ''
        candidate.save()
        
        return Response({'message': 'Candidate has been removed from blacklist'})
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get candidate statistics"""
        total = Candidate.objects.count()
        active = Candidate.objects.filter(is_active=True).count()
        blacklisted = Candidate.objects.filter(is_blacklisted=True).count()
        
        # By source
        by_source = Candidate.objects.values('source').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # By location (top 10)
        by_location = Candidate.objects.exclude(location='').values('location').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Recent candidates
        recent_week = Candidate.objects.filter(
            created_at__gte=timezone.now() - timezone.timedelta(days=7)
        ).count()
        
        return Response({
            'total': total,
            'active': active,
            'blacklisted': blacklisted,
            'recent_week': recent_week,
            'by_source': list(by_source),
            'by_location': list(by_location)
        })


class ApplicationViewSet(viewsets.ModelViewSet):
    """
    API endpoint for application management
    
    Custom actions:
    - bulk_update_status: Update status for multiple applications
    - bulk_reject: Reject multiple applications
    - update_status: Update single application status
    - reject: Reject single application
    """
    queryset = Application.objects.select_related(
        'candidate', 'job', 'reviewed_by', 'rejected_by'
    )
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['candidate__first_name', 'candidate__last_name', 'candidate__email', 'job__title']
    ordering_fields = ['applied_at', 'updated_at', 'overall_score']
    ordering = ['-applied_at']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ApplicationListSerializer
        elif self.action == 'create':
            return ApplicationCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ApplicationUpdateSerializer
        return ApplicationDetailSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by job
        job_id = self.request.query_params.get('job')
        if job_id:
            queryset = queryset.filter(job_id=job_id)
        
        # Filter by candidate
        candidate_id = self.request.query_params.get('candidate')
        if candidate_id:
            queryset = queryset.filter(candidate_id=candidate_id)
        
        # Filter by status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by score range
        score_min = self.request.query_params.get('score_min')
        score_max = self.request.query_params.get('score_max')
        if score_min:
            queryset = queryset.filter(overall_score__gte=float(score_min))
        if score_max:
            queryset = queryset.filter(overall_score__lte=float(score_max))
        
        # Filter by date range
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            queryset = queryset.filter(applied_at__gte=date_from)
        if date_to:
            queryset = queryset.filter(applied_at__lte=date_to)
        
        return queryset
    
    @action(detail=True, methods=['post'], permission_classes=[IsHROrAbove])
    def update_status(self, request, pk=None):
        """Update application status"""
        application = self.get_object()
        new_status = request.data.get('status')
        
        if not new_status:
            return Response(
                {'error': 'Status is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        application.update_status(new_status, user=request.user)
        
        # Log action
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Application',
            object_id=application.id,
            object_repr=f"Status updated to {new_status}: {application}"
        )
        
        return Response(ApplicationDetailSerializer(application).data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsHROrAbove])
    def reject(self, request, pk=None):
        """Reject an application"""
        application = self.get_object()
        reason = request.data.get('reason', 'OTHER')
        notes = request.data.get('notes', '')
        
        application.reject(reason=reason, notes=notes, user=request.user)
        
        # Log action
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Application',
            object_id=application.id,
            object_repr=f"Rejected: {application}"
        )
        
        return Response(ApplicationDetailSerializer(application).data)
    
    @action(detail=False, methods=['post'], permission_classes=[IsHROrAbove])
    def bulk_update_status(self, request):
        """Update status for multiple applications"""
        serializer = BulkUpdateStatusSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        application_ids = serializer.validated_data['application_ids']
        new_status = serializer.validated_data['status']
        
        applications = Application.objects.filter(id__in=application_ids)
        
        updated_count = 0
        for app in applications:
            app.update_status(new_status, user=request.user)
            updated_count += 1
        
        # Log action
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Application',
            object_repr=f"Bulk status update {updated_count} applications to {new_status}"
        )
        
        return Response({
            'message': f'{updated_count} applications updated to {new_status}',
            'updated_count': updated_count,
        })
    
    @action(detail=False, methods=['post'], permission_classes=[IsHROrAbove])
    def bulk_reject(self, request):
        """Reject multiple applications"""
        serializer = BulkRejectSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        application_ids = serializer.validated_data['application_ids']
        reason = serializer.validated_data['reason']
        notes = serializer.validated_data.get('notes', '')
        
        applications = Application.objects.filter(
            id__in=application_ids
        ).exclude(
            status__in=['REJECTED', 'HIRED', 'WITHDRAWN']
        )
        
        rejected_count = 0
        for app in applications:
            app.reject(reason=reason, notes=notes, user=request.user)
            rejected_count += 1
        
        # Log action
        AuditLog.log_action(
            user=request.user,
            action='UPDATE',
            model_name='Application',
            object_repr=f"Bulk rejected {rejected_count} applications: {reason}"
        )
        
        return Response({
            'message': f'{rejected_count} applications rejected',
            'rejected_count': rejected_count,
            'reason': reason
        })
    
    @action(detail=False, methods=['get'])
    def status_overview(self, request):
        """Get applications grouped by status"""
        job_id = request.query_params.get('job')
        
        statuses = ['NEW', 'SCREENING', 'INTERVIEW', 'OFFER', 'HIRED', 'REJECTED', 'WITHDRAWN']
        result = []
        
        for status_code in statuses:
            apps = Application.objects.filter(status=status_code)
            if job_id:
                apps = apps.filter(job_id=job_id)
            
            result.append({
                'status': status_code,
                'count': apps.count(),
                'applications': ApplicationListSerializer(apps[:10], many=True).data
            })
        
        return Response(result)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get application statistics"""
        job_id = request.query_params.get('job')
        
        queryset = Application.objects.all()
        if job_id:
            queryset = queryset.filter(job_id=job_id)
        
        total = queryset.count()
        by_status = dict(queryset.values_list('status').annotate(count=Count('id')))
        
        # Average time in pipeline
        from django.db.models import Avg, F
        avg_days = queryset.filter(
            status__in=['HIRED', 'REJECTED']
        ).annotate(
            days=(F('updated_at') - F('applied_at'))
        ).aggregate(avg=Avg('days'))
        
        return Response({
            'total': total,
            'by_status': by_status,
            'new': by_status.get('NEW', 0),
            'screening': by_status.get('SCREENING', 0),
            'interview': by_status.get('INTERVIEW', 0),
            'offer': by_status.get('OFFER', 0),
            'hired': by_status.get('HIRED', 0),
            'rejected': by_status.get('REJECTED', 0),
        })
