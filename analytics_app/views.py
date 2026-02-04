from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Avg, Q
from django.db.models.functions import TruncMonth, TruncWeek
from django.utils import timezone
from django.http import HttpResponse, JsonResponse
from datetime import timedelta, datetime
import json

from jobs.models import Job
from candidates.models import Candidate, Application, Interview
from .models import ActivityLog, ScheduledReport, ReportExport
from .services import AnalyticsService, ChartGenerator, ExportService, PANDAS_AVAILABLE


@login_required
def analytics_dashboard(request):
    """Main analytics dashboard with charts and metrics"""
    # Date range filters
    date_range = request.GET.get('range', '30')
    today = timezone.now().date()
    
    if date_range == '7':
        date_from = today - timedelta(days=7)
    elif date_range == '30':
        date_from = today - timedelta(days=30)
    elif date_range == '90':
        date_from = today - timedelta(days=90)
    elif date_range == '365':
        date_from = today - timedelta(days=365)
    else:
        date_from = today - timedelta(days=30)
    
    last_7_days = today - timedelta(days=7)
    
    # Job statistics
    job_stats = {
        'total': Job.objects.count(),
        'open': Job.objects.filter(status='OPEN').count(),
        'closed': Job.objects.filter(status='CLOSED').count(),
        'draft': Job.objects.filter(status='DRAFT').count(),
        'new_this_month': Job.objects.filter(created_at__date__gte=date_from).count(),
    }
    
    # Candidate statistics
    candidate_stats = {
        'total': Candidate.objects.count(),
        'new_this_month': Candidate.objects.filter(created_at__date__gte=date_from).count(),
        'with_applications': Candidate.objects.filter(applications__isnull=False).distinct().count(),
        'blacklisted': Candidate.objects.filter(is_blacklisted=True).count(),
    }
    
    # Application statistics
    total_applications = Application.objects.count()
    application_stats = {
        'total': total_applications,
        'new_this_week': Application.objects.filter(applied_at__date__gte=last_7_days).count(),
        'new_this_month': Application.objects.filter(applied_at__date__gte=date_from).count(),
        'hired': Application.objects.filter(status='HIRED').count(),
        'rejected': Application.objects.filter(status='REJECTED').count(),
        'in_progress': Application.objects.exclude(status__in=['HIRED', 'REJECTED', 'WITHDRAWN']).count(),
    }
    
    # Application status breakdown
    status_breakdown = Application.objects.values('status').annotate(
        count=Count('id')
    ).order_by('-count')
    
    # Applications per month (last 6 months)
    six_months_ago = today - timedelta(days=180)
    monthly_applications = Application.objects.filter(
        applied_at__date__gte=six_months_ago
    ).annotate(
        month=TruncMonth('applied_at')
    ).values('month').annotate(count=Count('id')).order_by('month')
    
    # Weekly applications (last 8 weeks)
    eight_weeks_ago = today - timedelta(weeks=8)
    weekly_applications = Application.objects.filter(
        applied_at__date__gte=eight_weeks_ago
    ).annotate(
        week=TruncWeek('applied_at')
    ).values('week').annotate(count=Count('id')).order_by('week')
    
    # Top jobs by applications
    top_jobs = Job.objects.annotate(
        app_count=Count('applications')
    ).filter(app_count__gt=0).order_by('-app_count')[:5]
    
    # Source breakdown (where candidates come from)
    source_breakdown = Candidate.objects.exclude(source='').values('source').annotate(
        count=Count('id')
    ).order_by('-count')[:5]
    
    # Conversion rates
    conversion_rates = {}
    if total_applications > 0:
        conversion_rates['screening_rate'] = round(
            Application.objects.exclude(status='NEW').count() / total_applications * 100, 1
        )
        conversion_rates['interview_rate'] = round(
            Application.objects.filter(status__in=['INTERVIEW', 'ASSESSMENT', 'OFFER', 'HIRED']).count() / total_applications * 100, 1
        )
        conversion_rates['hire_rate'] = round(
            Application.objects.filter(status='HIRED').count() / total_applications * 100, 1
        )
    
    # Recent activity
    recent_activity = ActivityLog.objects.select_related('user').order_by('-timestamp')[:15]
    
    context = {
        'job_stats': job_stats,
        'candidate_stats': candidate_stats,
        'application_stats': application_stats,
        'status_breakdown': status_breakdown,
        'monthly_applications': list(monthly_applications),
        'weekly_applications': list(weekly_applications),
        'top_jobs': top_jobs,
        'source_breakdown': source_breakdown,
        'conversion_rates': conversion_rates,
        'recent_activity': recent_activity,
        'date_range': date_range,
        'pandas_available': PANDAS_AVAILABLE,
    }
    return render(request, 'analytics/dashboard.html', context)


@login_required
def activity_log(request):
    logs = ActivityLog.objects.select_related('user').all()
    
    action = request.GET.get('action')
    if action:
        logs = logs.filter(action=action)
    
    return render(request, 'analytics/activity_log.html', {'logs': logs})


# ==================== EDA ANALYTICS ====================

@login_required
def eda_dashboard(request):
    """Comprehensive EDA (Exploratory Data Analysis) dashboard"""
    # Date filters
    date_from_str = request.GET.get('date_from')
    date_to_str = request.GET.get('date_to')
    job_id = request.GET.get('job')
    
    today = timezone.now().date()
    date_from = datetime.strptime(date_from_str, '%Y-%m-%d').date() if date_from_str else (today - timedelta(days=90))
    date_to = datetime.strptime(date_to_str, '%Y-%m-%d').date() if date_to_str else today
    
    job_ids = [int(job_id)] if job_id else None
    
    # Initialize analytics service
    analytics = AnalyticsService(date_from=date_from, date_to=date_to, job_ids=job_ids)
    
    # Get all analytics data
    skill_trends = analytics.get_skill_trends()
    stage_funnel = analytics.get_stage_funnel()
    hiring_velocity = analytics.get_hiring_velocity()
    job_performance = analytics.get_job_performance()
    
    # Generate charts
    charts = {}
    if PANDAS_AVAILABLE:
        charts['skill_trends'] = ChartGenerator.skill_trends_chart(skill_trends)
        charts['skill_gap'] = ChartGenerator.skill_gap_chart(skill_trends)
        charts['funnel'] = ChartGenerator.funnel_chart(stage_funnel)
        charts['weekly_apps'] = ChartGenerator.monthly_applications_chart(hiring_velocity.get('weekly_applications', []))
        charts['dept_hiring'] = ChartGenerator.hiring_by_department_chart(hiring_velocity.get('hiring_by_department', []))
        charts['time_to_hire'] = ChartGenerator.time_to_hire_chart(hiring_velocity)
    
    context = {
        'skill_trends': skill_trends,
        'stage_funnel': stage_funnel,
        'hiring_velocity': hiring_velocity,
        'job_performance': job_performance,
        'charts': charts,
        'date_from': date_from,
        'date_to': date_to,
        'selected_job': job_id,
        'jobs': Job.objects.all().order_by('title'),
        'pandas_available': PANDAS_AVAILABLE,
    }
    return render(request, 'analytics/eda_dashboard.html', context)


@login_required
def skill_trends_view(request):
    """Detailed skill trends analysis"""
    analytics = AnalyticsService()
    skill_trends = analytics.get_skill_trends()
    
    charts = {}
    if PANDAS_AVAILABLE:
        charts['skill_trends'] = ChartGenerator.skill_trends_chart(skill_trends)
        charts['skill_gap'] = ChartGenerator.skill_gap_chart(skill_trends)
    
    return render(request, 'analytics/skill_trends.html', {
        'skill_trends': skill_trends,
        'charts': charts,
        'pandas_available': PANDAS_AVAILABLE,
    })


@login_required
def hiring_velocity_view(request):
    """Detailed hiring velocity analysis"""
    analytics = AnalyticsService()
    velocity = analytics.get_hiring_velocity()
    
    charts = {}
    if PANDAS_AVAILABLE:
        charts['weekly_apps'] = ChartGenerator.monthly_applications_chart(velocity.get('weekly_applications', []))
        charts['time_to_hire'] = ChartGenerator.time_to_hire_chart(velocity)
        charts['dept_hiring'] = ChartGenerator.hiring_by_department_chart(velocity.get('hiring_by_department', []))
    
    return render(request, 'analytics/hiring_velocity.html', {
        'velocity': velocity,
        'charts': charts,
        'pandas_available': PANDAS_AVAILABLE,
    })


# ==================== EXPORTS ====================

@login_required
def export_data(request):
    """Export data page with options"""
    return render(request, 'analytics/export_data.html', {
        'jobs': Job.objects.all().order_by('title'),
        'recent_exports': ReportExport.objects.filter(created_by=request.user)[:10],
    })


@login_required
def export_applications(request):
    """Export applications to CSV or JSON"""
    format_type = request.GET.get('format', 'csv')
    status = request.GET.get('status') or None
    job_id = request.GET.get('job') or None
    date_from = request.GET.get('date_from') or None
    date_to = request.GET.get('date_to') or None
    
    applications = Application.objects.select_related('candidate', 'job').all()
    
    if status:
        applications = applications.filter(status=status)
    if job_id:
        applications = applications.filter(job_id=job_id)
    if date_from:
        applications = applications.filter(applied_at__date__gte=date_from)
    if date_to:
        applications = applications.filter(applied_at__date__lte=date_to)
    
    if format_type == 'json':
        content = ExportService.export_applications_json(applications)
        response = HttpResponse(content, content_type='application/json')
        response['Content-Disposition'] = f'attachment; filename="applications_{timezone.now().strftime("%Y%m%d")}.json"'
    else:
        content = ExportService.export_applications_csv(applications)
        response = HttpResponse(content, content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="applications_{timezone.now().strftime("%Y%m%d")}.csv"'
    
    # Log export
    ReportExport.objects.create(
        report_type='APPLICATIONS',
        format=format_type.upper(),
        file_path=f'applications_{timezone.now().strftime("%Y%m%d")}.{format_type}',
        file_size=len(content),
        date_from=date_from,
        date_to=date_to,
        job_id=job_id,
        created_by=request.user,
    )
    
    return response


@login_required
def export_candidates(request):
    """Export candidates to CSV or JSON"""
    format_type = request.GET.get('format', 'csv')
    source = request.GET.get('source') or None
    date_from = request.GET.get('date_from') or None
    date_to = request.GET.get('date_to') or None
    
    candidates = Candidate.objects.all()
    
    if source:
        candidates = candidates.filter(source=source)
    if date_from:
        candidates = candidates.filter(created_at__date__gte=date_from)
    if date_to:
        candidates = candidates.filter(created_at__date__lte=date_to)
    
    if format_type == 'json':
        content = ExportService.export_candidates_json(candidates)
        response = HttpResponse(content, content_type='application/json')
        response['Content-Disposition'] = f'attachment; filename="candidates_{timezone.now().strftime("%Y%m%d")}.json"'
    else:
        content = ExportService.export_candidates_csv(candidates)
        response = HttpResponse(content, content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="candidates_{timezone.now().strftime("%Y%m%d")}.csv"'
    
    # Log export
    ReportExport.objects.create(
        report_type='CANDIDATES',
        format=format_type.upper(),
        file_path=f'candidates_{timezone.now().strftime("%Y%m%d")}.{format_type}',
        file_size=len(content),
        date_from=date_from,
        date_to=date_to,
        created_by=request.user,
    )
    
    return response


@login_required
def export_hiring_report(request):
    """Export comprehensive hiring report"""
    format_type = request.GET.get('format', 'csv')
    date_from_str = request.GET.get('date_from')
    date_to_str = request.GET.get('date_to')
    
    today = timezone.now().date()
    date_from = datetime.strptime(date_from_str, '%Y-%m-%d').date() if date_from_str else (today - timedelta(days=90))
    date_to = datetime.strptime(date_to_str, '%Y-%m-%d').date() if date_to_str else today
    
    analytics = AnalyticsService(date_from=date_from, date_to=date_to)
    
    if format_type == 'json':
        content = ExportService.export_eda_summary_json(analytics)
        response = HttpResponse(content, content_type='application/json')
        response['Content-Disposition'] = f'attachment; filename="hiring_report_{timezone.now().strftime("%Y%m%d")}.json"'
    else:
        content = ExportService.export_hiring_report_csv(analytics)
        response = HttpResponse(content, content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="hiring_report_{timezone.now().strftime("%Y%m%d")}.csv"'
    
    # Log export
    ReportExport.objects.create(
        report_type='HIRING_SUMMARY',
        format=format_type.upper(),
        file_path=f'hiring_report_{timezone.now().strftime("%Y%m%d")}.{format_type}',
        file_size=len(content),
        date_from=date_from,
        date_to=date_to,
        created_by=request.user,
    )
    
    return response


@login_required
def export_eda_json(request):
    """Export full EDA summary as JSON (API endpoint)"""
    date_from_str = request.GET.get('date_from')
    date_to_str = request.GET.get('date_to')
    
    today = timezone.now().date()
    date_from = datetime.strptime(date_from_str, '%Y-%m-%d').date() if date_from_str else (today - timedelta(days=90))
    date_to = datetime.strptime(date_to_str, '%Y-%m-%d').date() if date_to_str else today
    
    analytics = AnalyticsService(date_from=date_from, date_to=date_to)
    summary = analytics.get_eda_summary()
    
    return JsonResponse(summary)


# ==================== SCHEDULED REPORTS ====================

@login_required
def scheduled_reports_list(request):
    """List scheduled reports"""
    reports = ScheduledReport.objects.filter(
        Q(created_by=request.user) | Q(recipients=request.user)
    ).distinct().order_by('-created_at')
    
    return render(request, 'analytics/scheduled_reports.html', {
        'reports': reports,
    })


@login_required
def scheduled_report_create(request):
    """Create a new scheduled report"""
    from accounts.models import User
    
    if request.method == 'POST':
        report = ScheduledReport.objects.create(
            name=request.POST.get('name'),
            report_type=request.POST.get('report_type'),
            frequency=request.POST.get('frequency', 'WEEKLY'),
            format=request.POST.get('format', 'CSV'),
            email_recipients=request.POST.get('email_recipients', ''),
            date_range_days=int(request.POST.get('date_range_days', 30)),
            include_all_jobs=request.POST.get('include_all_jobs') == 'on',
            is_active=True,
            created_by=request.user,
        )
        
        # Set recipients
        recipient_ids = request.POST.getlist('recipients')
        if recipient_ids:
            report.recipients.set(recipient_ids)
        
        # Set jobs if not including all
        if not report.include_all_jobs:
            job_ids = request.POST.getlist('jobs')
            if job_ids:
                report.jobs.set(job_ids)
        
        # Calculate next run
        now = timezone.now()
        if report.frequency == 'DAILY':
            report.next_run = now + timedelta(days=1)
        elif report.frequency == 'WEEKLY':
            report.next_run = now + timedelta(weeks=1)
        else:  # MONTHLY
            report.next_run = now + timedelta(days=30)
        report.save()
        
        messages.success(request, f'Scheduled report "{report.name}" created successfully!')
        return redirect('scheduled_reports_list')
    
    return render(request, 'analytics/scheduled_report_form.html', {
        'users': User.objects.filter(is_active=True),
        'jobs': Job.objects.all().order_by('title'),
        'report_types': ScheduledReport.REPORT_TYPE_CHOICES,
        'frequency_choices': ScheduledReport.FREQUENCY_CHOICES,
        'format_choices': ScheduledReport.FORMAT_CHOICES,
    })


@login_required
def scheduled_report_toggle(request, pk):
    """Toggle scheduled report active status"""
    report = get_object_or_404(ScheduledReport, pk=pk, created_by=request.user)
    report.is_active = not report.is_active
    report.save()
    
    status = 'activated' if report.is_active else 'deactivated'
    messages.success(request, f'Report "{report.name}" has been {status}.')
    return redirect('scheduled_reports_list')


@login_required
def scheduled_report_delete(request, pk):
    """Delete a scheduled report"""
    report = get_object_or_404(ScheduledReport, pk=pk, created_by=request.user)
    name = report.name
    report.delete()
    
    messages.success(request, f'Report "{name}" has been deleted.')
    return redirect('scheduled_reports_list')


@login_required
def scheduled_report_run_now(request, pk):
    """Run a scheduled report immediately"""
    report = get_object_or_404(ScheduledReport, pk=pk)
    
    # Get date range
    date_to = timezone.now().date()
    date_from = date_to - timedelta(days=report.date_range_days)
    
    # Get job IDs
    job_ids = None
    if not report.include_all_jobs:
        job_ids = list(report.jobs.values_list('id', flat=True))
    
    analytics = AnalyticsService(date_from=date_from, date_to=date_to, job_ids=job_ids)
    
    # Generate report based on type
    if report.format == 'JSON':
        content = ExportService.export_eda_summary_json(analytics)
        content_type = 'application/json'
        ext = 'json'
    else:
        content = ExportService.export_hiring_report_csv(analytics)
        content_type = 'text/csv'
        ext = 'csv'
    
    filename = f"{report.report_type.lower()}_{timezone.now().strftime('%Y%m%d_%H%M')}.{ext}"
    
    # Log export
    ReportExport.objects.create(
        report_type=report.report_type,
        format=report.format,
        file_path=filename,
        file_size=len(content),
        date_from=date_from,
        date_to=date_to,
        scheduled_report=report,
        created_by=request.user,
    )
    
    # Update last run
    report.last_run = timezone.now()
    report.save()
    
    response = HttpResponse(content, content_type=content_type)
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


# ==================== API ENDPOINTS ====================

@login_required
def api_chart_data(request, chart_type):
    """API endpoint for chart data (for dynamic updates)"""
    date_from_str = request.GET.get('date_from')
    date_to_str = request.GET.get('date_to')
    
    today = timezone.now().date()
    date_from = datetime.strptime(date_from_str, '%Y-%m-%d').date() if date_from_str else (today - timedelta(days=90))
    date_to = datetime.strptime(date_to_str, '%Y-%m-%d').date() if date_to_str else today
    
    analytics = AnalyticsService(date_from=date_from, date_to=date_to)
    
    if chart_type == 'skill_trends':
        data = analytics.get_skill_trends()
    elif chart_type == 'funnel':
        data = analytics.get_stage_funnel()
    elif chart_type == 'velocity':
        data = analytics.get_hiring_velocity()
    elif chart_type == 'job_performance':
        data = analytics.get_job_performance()
    else:
        return JsonResponse({'error': 'Unknown chart type'}, status=400)
    
    return JsonResponse(data)
