from django.urls import path
from . import views

urlpatterns = [
    # Main Dashboard
    path('', views.analytics_dashboard, name='analytics_dashboard'),
    path('activity/', views.activity_log, name='activity_log'),
    
    # EDA Analytics
    path('eda/', views.eda_dashboard, name='eda_dashboard'),
    path('skill-trends/', views.skill_trends_view, name='skill_trends'),
    path('hiring-velocity/', views.hiring_velocity_view, name='hiring_velocity'),
    
    # Data Exports
    path('export/', views.export_data, name='export_data'),
    path('export/applications/', views.export_applications, name='export_applications'),
    path('export/candidates/', views.export_candidates, name='export_candidates'),
    path('export/hiring-report/', views.export_hiring_report, name='export_hiring_report'),
    path('export/eda-json/', views.export_eda_json, name='export_eda_json'),
    
    # Scheduled Reports
    path('scheduled-reports/', views.scheduled_reports_list, name='scheduled_reports_list'),
    path('scheduled-reports/create/', views.scheduled_report_create, name='scheduled_report_create'),
    path('scheduled-reports/<int:pk>/toggle/', views.scheduled_report_toggle, name='scheduled_report_toggle'),
    path('scheduled-reports/<int:pk>/delete/', views.scheduled_report_delete, name='scheduled_report_delete'),
    path('scheduled-reports/<int:pk>/run/', views.scheduled_report_run_now, name='scheduled_report_run_now'),
    
    # API Endpoints
    path('api/chart/<str:chart_type>/', views.api_chart_data, name='api_chart_data'),
]
