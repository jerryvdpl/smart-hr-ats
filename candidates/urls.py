from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .api_views import CandidateViewSet, CandidateTagViewSet, ApplicationViewSet

# DRF Router for API endpoints
router = DefaultRouter()
router.register(r'candidates', CandidateViewSet, basename='api-candidate')
router.register(r'applications', ApplicationViewSet, basename='api-application')
router.register(r'tags', CandidateTagViewSet, basename='api-candidate-tag')

urlpatterns = [
    # Candidate Portal (Public)
    path('portal/login/', views.candidate_login, name='candidate_login'),
    path('portal/register/', views.candidate_register, name='candidate_register'),
    path('portal/logout/', views.candidate_logout, name='candidate_logout'),
    path('portal/dashboard/', views.candidate_dashboard, name='candidate_dashboard'),
    path('portal/profile/', views.candidate_profile, name='candidate_profile'),
    path('portal/my-applications/', views.candidate_my_applications, name='candidate_my_applications'),
    path('portal/resume-check/', views.candidate_resume_check, name='candidate_resume_check'),
    path('portal/jobs/', views.candidate_browse_jobs, name='candidate_browse_jobs'),
    path('portal/jobs/<int:job_id>/apply/', views.candidate_apply_job, name='candidate_apply_job'),
    
    # HR/Admin Management (Requires login)
    path('', views.candidate_list, name='candidate_list'),
    path('create/', views.candidate_create, name='candidate_create'),
    path('<int:pk>/', views.candidate_detail, name='candidate_detail'),
    path('<int:pk>/edit/', views.candidate_update, name='candidate_update'),
    path('<int:pk>/delete/', views.candidate_delete, name='candidate_delete'),
    
    # Applications
    path('applications/', views.application_list, name='application_list'),
    path('applications/create/', views.application_create, name='application_create'),
    path('applications/<int:pk>/', views.application_detail, name='application_detail'),
    path('applications/<int:pk>/status/', views.application_update_status, name='application_update_status'),
    
    # Bulk actions
    path('bulk/add-tags/', views.bulk_add_tags, name='bulk_add_tags'),
    path('bulk/move-stage/', views.bulk_move_stage, name='bulk_move_stage'),
    path('bulk/reject/', views.bulk_reject, name='bulk_reject'),
    
    # ATS Analysis
    path('ats-check/', views.ats_check, name='ats_check'),
    path('ats-analyses/', views.ats_analysis_list, name='ats_analysis_list'),
    path('ats-analyses/<int:pk>/', views.ats_analysis_detail, name='ats_analysis_detail'),
    path('ats-results/<int:pk>/', views.ats_result_detail, name='ats_result_detail'),
    path('bulk-schedule/', views.bulk_schedule_form, name='bulk_schedule_form'),
    path('quick-schedule/', views.quick_schedule_interview, name='quick_schedule_interview'),
    
    # Module 6: Advanced Scoring and Shortlisting
    path('jobs/<int:job_id>/advanced-scoring/', views.advanced_scoring, name='advanced_scoring'),
    path('jobs/<int:job_id>/shortlist/', views.shortlist_candidates, name='shortlist_candidates'),
    
    # Module 7: Interviews + Feedback
    path('interviews/', views.interview_list, name='interview_list'),
    path('interviews/calendar/', views.interview_calendar, name='interview_calendar'),
    path('interviews/my/', views.my_interviews, name='my_interviews'),
    path('interviews/schedule/', views.interview_schedule, name='interview_schedule'),
    path('interviews/schedule/<int:application_id>/', views.interview_schedule, name='interview_schedule_for_app'),
    path('interviews/bulk-action/', views.bulk_interview_action, name='bulk_interview_action'),
    path('interviews/<int:pk>/', views.interview_detail, name='interview_detail'),
    path('interviews/<int:pk>/edit/', views.interview_update, name='interview_update'),
    path('interviews/<int:interview_id>/feedback/', views.interview_feedback_submit, name='interview_feedback_submit'),
    path('feedback/<int:pk>/', views.interview_feedback_detail, name='interview_feedback_detail'),
    
    # Automation Rules
    path('automation-rules/', views.automation_rules_list, name='automation_rules_list'),
    path('automation-rules/create/', views.automation_rule_create, name='automation_rule_create'),
    path('automation-rules/<int:pk>/', views.automation_rule_update, name='automation_rule_update'),
    
    # API endpoints
    path('api/', include(router.urls)),
]
