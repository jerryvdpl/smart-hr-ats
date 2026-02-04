from django.urls import path
from . import views

urlpatterns = [
    path('', views.resume_list, name='resume_list'),
    path('upload/', views.resume_upload, name='resume_upload'),
    path('<int:pk>/', views.resume_detail, name='resume_detail'),
    path('<int:pk>/download/', views.resume_download, name='resume_download'),
    path('<int:pk>/delete/', views.resume_delete, name='resume_delete'),
    path('<int:pk>/reprocess/', views.resume_reprocess, name='resume_reprocess'),
    path('<int:pk>/set-primary/', views.resume_set_primary, name='resume_set_primary'),
    path('<int:pk>/preview-text/', views.resume_preview_text, name='resume_preview_text'),
    
    # Module 5: Resume Parsing endpoints
    path('<int:pk>/parse/', views.resume_parse, name='resume_parse'),
    path('<int:pk>/parsed-data/', views.resume_parsed_data, name='resume_parsed_data'),
    path('<int:pk>/skills/', views.resume_skills, name='resume_skills'),
    path('<int:pk>/match-job/<int:job_id>/', views.resume_match_job, name='resume_match_job'),
    
    # Skill Taxonomy
    path('skill-taxonomy/', views.skill_taxonomy_view, name='skill_taxonomy'),
    
    # Batch Processing
    path('batch-parse/', views.batch_parse_resumes, name='batch_parse_resumes'),
    
    # AJAX endpoints
    path('api/upload/', views.resume_upload_ajax, name='resume_upload_ajax'),
    path('api/normalize-skills/', views.normalize_skill_api, name='normalize_skill_api'),
]

