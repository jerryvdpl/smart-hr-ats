"""
Analytics Services - Data analysis using Pandas and Matplotlib
"""
import io
import base64
from datetime import datetime, timedelta
from collections import Counter
import json

from django.db.models import Count, Avg, F, Q, Sum
from django.db.models.functions import TruncMonth, TruncWeek, TruncDate, ExtractWeekDay
from django.utils import timezone

try:
    import pandas as pd
    import matplotlib
    matplotlib.use('Agg')  # Use non-interactive backend
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

from jobs.models import Job, Skill
from candidates.models import Application, Candidate, Interview


class AnalyticsService:
    """Main analytics service for generating reports and charts"""
    
    def __init__(self, date_from=None, date_to=None, job_ids=None):
        self.date_from = date_from or (timezone.now().date() - timedelta(days=90))
        self.date_to = date_to or timezone.now().date()
        self.job_ids = job_ids
    
    def get_base_queryset(self, model):
        """Get base queryset with date filters"""
        qs = model.objects.all()
        
        if model == Application:
            qs = qs.filter(applied_at__date__gte=self.date_from, applied_at__date__lte=self.date_to)
            if self.job_ids:
                qs = qs.filter(job_id__in=self.job_ids)
        elif model == Job:
            qs = qs.filter(created_at__date__gte=self.date_from, created_at__date__lte=self.date_to)
            if self.job_ids:
                qs = qs.filter(id__in=self.job_ids)
        elif model == Interview:
            qs = qs.filter(scheduled_at__date__gte=self.date_from, scheduled_at__date__lte=self.date_to)
            if self.job_ids:
                qs = qs.filter(application__job_id__in=self.job_ids)
        
        return qs
    
    # ==================== SKILL TRENDS ====================
    
    def get_skill_trends(self):
        """Analyze skill trends from job requirements and candidate profiles"""
        # Skills required in jobs
        jobs = Job.objects.filter(status='OPEN')
        job_skills = {}
        
        for job in jobs:
            # From skills_required text field
            if job.skills_required:
                for skill in job.skills_required.split(','):
                    skill = skill.strip().lower()
                    if skill:
                        job_skills[skill] = job_skills.get(skill, 0) + 1
            
            # From ManyToMany skills
            for skill in job.skills.all():
                skill_name = skill.name.lower()
                job_skills[skill_name] = job_skills.get(skill_name, 0) + 1
        
        # Skills from candidates
        candidates = self.get_base_queryset(Candidate) if hasattr(self, 'get_base_queryset') else Candidate.objects.all()
        candidate_skills = {}
        
        for candidate in Candidate.objects.all():
            if candidate.skills:
                for skill in candidate.skills.split(','):
                    skill = skill.strip().lower()
                    if skill:
                        candidate_skills[skill] = candidate_skills.get(skill, 0) + 1
        
        # Top demanded skills (by jobs)
        top_demanded = sorted(job_skills.items(), key=lambda x: x[1], reverse=True)[:20]
        
        # Top available skills (by candidates)  
        top_available = sorted(candidate_skills.items(), key=lambda x: x[1], reverse=True)[:20]
        
        # Skill gap analysis
        skill_gaps = []
        for skill, demand in top_demanded[:15]:
            supply = candidate_skills.get(skill, 0)
            gap = demand - supply
            skill_gaps.append({
                'skill': skill.title(),
                'demand': demand,
                'supply': supply,
                'gap': gap,
                'gap_percentage': round((gap / demand * 100) if demand > 0 else 0, 1)
            })
        
        return {
            'top_demanded': [{'skill': s.title(), 'count': c} for s, c in top_demanded],
            'top_available': [{'skill': s.title(), 'count': c} for s, c in top_available],
            'skill_gaps': skill_gaps,
            'total_job_skills': len(job_skills),
            'total_candidate_skills': len(candidate_skills),
        }
    
    # ==================== STAGE FUNNEL ====================
    
    def get_stage_funnel(self):
        """Get application funnel by status stages"""
        applications = self.get_base_queryset(Application)
        total = applications.count()
        
        # Define funnel stages in order
        stages = [
            ('NEW', 'New Applications'),
            ('SCREENING', 'Screening'),
            ('INTERVIEW', 'Interview'),
            ('OFFER', 'Offer'),
            ('HIRED', 'Hired'),
        ]
        
        funnel_data = []
        for status, label in stages:
            # Count applications that reached this stage or beyond
            if status == 'NEW':
                count = total
            elif status == 'SCREENING':
                count = applications.exclude(status='NEW').count()
            elif status == 'INTERVIEW':
                count = applications.filter(status__in=['INTERVIEW', 'OFFER', 'HIRED']).count()
            elif status == 'OFFER':
                count = applications.filter(status__in=['OFFER', 'HIRED']).count()
            else:  # HIRED
                count = applications.filter(status='HIRED').count()
            
            percentage = round((count / total * 100) if total > 0 else 0, 1)
            conversion = round((count / total * 100) if total > 0 else 0, 1)
            
            funnel_data.append({
                'stage': label,
                'status': status,
                'count': count,
                'percentage': percentage,
            })
        
        # Calculate stage-to-stage conversion rates
        for i in range(1, len(funnel_data)):
            prev_count = funnel_data[i-1]['count']
            curr_count = funnel_data[i]['count']
            funnel_data[i]['conversion_rate'] = round(
                (curr_count / prev_count * 100) if prev_count > 0 else 0, 1
            )
        funnel_data[0]['conversion_rate'] = 100
        
        # Rejection analysis
        rejected = applications.filter(status='REJECTED')
        rejection_reasons = rejected.values('rejection_reason').annotate(
            count=Count('id')
        ).order_by('-count')
        
        return {
            'funnel': funnel_data,
            'total_applications': total,
            'hired_count': funnel_data[-1]['count'] if funnel_data else 0,
            'overall_conversion': funnel_data[-1]['percentage'] if funnel_data else 0,
            'rejection_reasons': list(rejection_reasons),
            'rejected_count': rejected.count(),
        }
    
    # ==================== HIRING VELOCITY ====================
    
    def get_hiring_velocity(self):
        """Calculate hiring velocity metrics"""
        applications = self.get_base_queryset(Application)
        
        # Time to hire (for hired candidates)
        hired_apps = applications.filter(status='HIRED', hired_at__isnull=False)
        
        time_to_hire_data = []
        for app in hired_apps:
            days = (app.hired_at.date() - app.applied_at.date()).days
            time_to_hire_data.append({
                'job': app.job.title,
                'candidate': app.candidate.full_name,
                'days': days,
            })
        
        avg_time_to_hire = sum(d['days'] for d in time_to_hire_data) / len(time_to_hire_data) if time_to_hire_data else 0
        
        # Hiring by month
        monthly_hires = applications.filter(status='HIRED').annotate(
            month=TruncMonth('hired_at')
        ).values('month').annotate(count=Count('id')).order_by('month')
        
        # Applications by week
        weekly_apps = applications.annotate(
            week=TruncWeek('applied_at')
        ).values('week').annotate(count=Count('id')).order_by('week')
        
        # Interview to offer ratio
        interview_count = Interview.objects.filter(
            scheduled_at__date__gte=self.date_from,
            scheduled_at__date__lte=self.date_to
        ).count()
        offer_count = applications.filter(status__in=['OFFER', 'HIRED']).count()
        interview_to_offer_ratio = round(
            (offer_count / interview_count * 100) if interview_count > 0 else 0, 1
        )
        
        # Hiring by job type
        hiring_by_job_type = applications.filter(status='HIRED').values(
            'job__job_type'
        ).annotate(count=Count('id')).order_by('-count')
        
        # Hiring by department
        hiring_by_dept = applications.filter(status='HIRED').values(
            'job__department'
        ).annotate(count=Count('id')).order_by('-count')
        
        return {
            'avg_time_to_hire': round(avg_time_to_hire, 1),
            'time_to_hire_details': time_to_hire_data[:10],  # Top 10 recent
            'monthly_hires': list(monthly_hires),
            'weekly_applications': list(weekly_apps),
            'interview_to_offer_ratio': interview_to_offer_ratio,
            'hiring_by_job_type': list(hiring_by_job_type),
            'hiring_by_department': list(hiring_by_dept),
            'total_hired': hired_apps.count(),
            'total_interviews': interview_count,
        }
    
    # ==================== JOB PERFORMANCE ====================
    
    def get_job_performance(self):
        """Analyze job posting performance"""
        jobs = Job.objects.filter(
            created_at__date__gte=self.date_from,
            created_at__date__lte=self.date_to
        )
        if self.job_ids:
            jobs = jobs.filter(id__in=self.job_ids)
        
        job_data = []
        for job in jobs.annotate(app_count=Count('applications')):
            hired = job.applications.filter(status='HIRED').count()
            interviewed = job.applications.filter(status__in=['INTERVIEW', 'OFFER', 'HIRED']).count()
            
            job_data.append({
                'id': job.id,
                'title': job.title,
                'department': job.department,
                'status': job.status,
                'created_at': job.created_at.date().isoformat(),
                'applications': job.app_count,
                'interviewed': interviewed,
                'hired': hired,
                'conversion_rate': round((hired / job.app_count * 100) if job.app_count > 0 else 0, 1),
                'days_open': (timezone.now().date() - job.created_at.date()).days if job.status == 'OPEN' else None,
            })
        
        # Top performing jobs (by applications)
        top_by_apps = sorted(job_data, key=lambda x: x['applications'], reverse=True)[:10]
        
        # Top by conversion rate (min 5 applications)
        qualified = [j for j in job_data if j['applications'] >= 5]
        top_by_conversion = sorted(qualified, key=lambda x: x['conversion_rate'], reverse=True)[:10]
        
        # Jobs by department
        dept_stats = {}
        for job in job_data:
            dept = job['department'] or 'Unspecified'
            if dept not in dept_stats:
                dept_stats[dept] = {'jobs': 0, 'applications': 0, 'hired': 0}
            dept_stats[dept]['jobs'] += 1
            dept_stats[dept]['applications'] += job['applications']
            dept_stats[dept]['hired'] += job['hired']
        
        return {
            'all_jobs': job_data,
            'top_by_applications': top_by_apps,
            'top_by_conversion': top_by_conversion,
            'department_stats': dept_stats,
            'total_jobs': len(job_data),
            'total_applications': sum(j['applications'] for j in job_data),
        }
    
    # ==================== EDA SUMMARY ====================
    
    def get_eda_summary(self):
        """Comprehensive Exploratory Data Analysis summary"""
        return {
            'skill_trends': self.get_skill_trends(),
            'stage_funnel': self.get_stage_funnel(),
            'hiring_velocity': self.get_hiring_velocity(),
            'job_performance': self.get_job_performance(),
            'generated_at': timezone.now().isoformat(),
            'date_range': {
                'from': self.date_from.isoformat(),
                'to': self.date_to.isoformat(),
            }
        }


class ChartGenerator:
    """Generate charts using Matplotlib"""
    
    @staticmethod
    def _fig_to_base64(fig):
        """Convert matplotlib figure to base64 string"""
        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight', dpi=100, facecolor='white')
        buf.seek(0)
        img_str = base64.b64encode(buf.read()).decode('utf-8')
        plt.close(fig)
        return f"data:image/png;base64,{img_str}"
    
    @staticmethod
    def skill_trends_chart(skill_data):
        """Generate skill trends bar chart"""
        if not PANDAS_AVAILABLE:
            return None
        
        top_demanded = skill_data.get('top_demanded', [])[:10]
        if not top_demanded:
            return None
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        skills = [d['skill'] for d in top_demanded]
        counts = [d['count'] for d in top_demanded]
        
        colors = plt.cm.Blues([(c/max(counts)) * 0.7 + 0.3 for c in counts])
        bars = ax.barh(skills[::-1], counts[::-1], color=colors[::-1])
        
        ax.set_xlabel('Number of Jobs Requiring Skill', fontsize=11)
        ax.set_title('Top 10 In-Demand Skills', fontsize=14, fontweight='bold')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        # Add value labels
        for bar, count in zip(bars, counts[::-1]):
            ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2,
                   str(count), va='center', fontsize=10)
        
        plt.tight_layout()
        return ChartGenerator._fig_to_base64(fig)
    
    @staticmethod
    def skill_gap_chart(skill_data):
        """Generate skill gap analysis chart"""
        if not PANDAS_AVAILABLE:
            return None
        
        gaps = skill_data.get('skill_gaps', [])[:10]
        if not gaps:
            return None
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        skills = [g['skill'] for g in gaps]
        demand = [g['demand'] for g in gaps]
        supply = [g['supply'] for g in gaps]
        
        x = range(len(skills))
        width = 0.35
        
        bars1 = ax.bar([i - width/2 for i in x], demand, width, label='Demand (Jobs)', color='#667eea')
        bars2 = ax.bar([i + width/2 for i in x], supply, width, label='Supply (Candidates)', color='#10b981')
        
        ax.set_ylabel('Count', fontsize=11)
        ax.set_title('Skill Demand vs Supply Gap', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(skills, rotation=45, ha='right')
        ax.legend()
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        plt.tight_layout()
        return ChartGenerator._fig_to_base64(fig)
    
    @staticmethod
    def funnel_chart(funnel_data):
        """Generate application funnel chart"""
        if not PANDAS_AVAILABLE:
            return None
        
        funnel = funnel_data.get('funnel', [])
        if not funnel:
            return None
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        stages = [f['stage'] for f in funnel]
        counts = [f['count'] for f in funnel]
        
        # Create funnel-like appearance
        colors = ['#667eea', '#3b82f6', '#10b981', '#f59e0b', '#22c55e']
        
        bars = ax.barh(stages[::-1], counts[::-1], color=colors[::-1])
        
        ax.set_xlabel('Number of Applications', fontsize=11)
        ax.set_title('Hiring Funnel', fontsize=14, fontweight='bold')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        # Add value and percentage labels
        total = counts[0] if counts else 1
        for bar, count in zip(bars, counts[::-1]):
            pct = round(count / total * 100, 1) if total > 0 else 0
            ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2,
                   f'{count} ({pct}%)', va='center', fontsize=10)
        
        plt.tight_layout()
        return ChartGenerator._fig_to_base64(fig)
    
    @staticmethod
    def monthly_applications_chart(weekly_data):
        """Generate weekly applications trend chart"""
        if not PANDAS_AVAILABLE:
            return None
        
        if not weekly_data:
            return None
        
        fig, ax = plt.subplots(figsize=(12, 5))
        
        dates = [d['week'] for d in weekly_data if d['week']]
        counts = [d['count'] for d in weekly_data if d['week']]
        
        if not dates:
            return None
        
        ax.plot(dates, counts, marker='o', linewidth=2, markersize=6, color='#667eea')
        ax.fill_between(dates, counts, alpha=0.3, color='#667eea')
        
        ax.set_xlabel('Week', fontsize=11)
        ax.set_ylabel('Applications', fontsize=11)
        ax.set_title('Weekly Application Trends', fontsize=14, fontweight='bold')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        # Format dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
        plt.xticks(rotation=45)
        
        plt.tight_layout()
        return ChartGenerator._fig_to_base64(fig)
    
    @staticmethod
    def hiring_by_department_chart(dept_data):
        """Generate hiring by department pie chart"""
        if not PANDAS_AVAILABLE:
            return None
        
        if not dept_data:
            return None
        
        fig, ax = plt.subplots(figsize=(8, 8))
        
        labels = [d['job__department'] or 'Unspecified' for d in dept_data]
        sizes = [d['count'] for d in dept_data]
        
        colors = plt.cm.Set3(range(len(labels)))
        
        wedges, texts, autotexts = ax.pie(sizes, labels=labels, autopct='%1.1f%%',
                                          colors=colors, startangle=90)
        
        ax.set_title('Hiring by Department', fontsize=14, fontweight='bold')
        
        plt.tight_layout()
        return ChartGenerator._fig_to_base64(fig)
    
    @staticmethod
    def time_to_hire_chart(velocity_data):
        """Generate time to hire distribution chart"""
        if not PANDAS_AVAILABLE:
            return None
        
        details = velocity_data.get('time_to_hire_details', [])
        if not details:
            return None
        
        fig, ax = plt.subplots(figsize=(10, 5))
        
        days = [d['days'] for d in details]
        
        ax.hist(days, bins=10, color='#667eea', edgecolor='white', alpha=0.8)
        
        ax.axvline(velocity_data['avg_time_to_hire'], color='#dc2626', linestyle='--',
                  linewidth=2, label=f"Avg: {velocity_data['avg_time_to_hire']:.1f} days")
        
        ax.set_xlabel('Days to Hire', fontsize=11)
        ax.set_ylabel('Count', fontsize=11)
        ax.set_title('Time to Hire Distribution', fontsize=14, fontweight='bold')
        ax.legend()
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        plt.tight_layout()
        return ChartGenerator._fig_to_base64(fig)


class ExportService:
    """Service for exporting data to CSV/JSON"""
    
    @staticmethod
    def export_applications_csv(applications_qs):
        """Export applications to CSV format"""
        if not PANDAS_AVAILABLE:
            # Fallback to manual CSV
            import csv
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                'ID', 'Candidate', 'Email', 'Job', 'Status', 'Applied At', 
                'Source', 'Experience Years', 'Skills'
            ])
            for app in applications_qs.select_related('candidate', 'job'):
                writer.writerow([
                    app.id,
                    app.candidate.full_name,
                    app.candidate.email,
                    app.job.title,
                    app.status,
                    app.applied_at.strftime('%Y-%m-%d %H:%M'),
                    app.candidate.source,
                    app.candidate.experience_years,
                    app.candidate.skills,
                ])
            return output.getvalue()
        
        # Using Pandas
        data = []
        for app in applications_qs.select_related('candidate', 'job'):
            data.append({
                'ID': app.id,
                'Candidate': app.candidate.full_name,
                'Email': app.candidate.email,
                'Phone': app.candidate.phone,
                'Job': app.job.title,
                'Department': app.job.department,
                'Status': app.status,
                'Applied At': app.applied_at.strftime('%Y-%m-%d %H:%M'),
                'Source': app.candidate.source,
                'Experience Years': app.candidate.experience_years,
                'Location': app.candidate.location,
                'Skills': app.candidate.skills,
            })
        
        df = pd.DataFrame(data)
        return df.to_csv(index=False)
    
    @staticmethod
    def export_applications_json(applications_qs):
        """Export applications to JSON format"""
        data = []
        for app in applications_qs.select_related('candidate', 'job'):
            data.append({
                'id': app.id,
                'candidate': {
                    'id': app.candidate.id,
                    'name': app.candidate.full_name,
                    'email': app.candidate.email,
                    'phone': app.candidate.phone,
                    'source': app.candidate.source,
                    'experience_years': app.candidate.experience_years,
                    'location': app.candidate.location,
                    'skills': app.candidate.skills_list,
                },
                'job': {
                    'id': app.job.id,
                    'title': app.job.title,
                    'department': app.job.department,
                },
                'status': app.status,
                'applied_at': app.applied_at.isoformat(),
                'rejection_reason': app.rejection_reason,
            })
        
        return json.dumps(data, indent=2)
    
    @staticmethod
    def export_candidates_csv(candidates_qs):
        """Export candidates to CSV format"""
        if not PANDAS_AVAILABLE:
            import csv
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                'ID', 'Name', 'Email', 'Phone', 'Location', 'Source',
                'Experience Years', 'Skills', 'Applications Count', 'Created At'
            ])
            for c in candidates_qs.annotate(app_count=Count('applications')):
                writer.writerow([
                    c.id, c.full_name, c.email, c.phone, c.location,
                    c.source, c.experience_years, c.skills, c.app_count,
                    c.created_at.strftime('%Y-%m-%d')
                ])
            return output.getvalue()
        
        data = []
        for c in candidates_qs.annotate(app_count=Count('applications')):
            data.append({
                'ID': c.id,
                'Name': c.full_name,
                'Email': c.email,
                'Phone': c.phone,
                'Location': c.location,
                'Source': c.source,
                'Experience Years': c.experience_years,
                'Current Company': c.current_company,
                'Current Position': c.current_position,
                'Skills': c.skills,
                'Applications Count': c.app_count,
                'Created At': c.created_at.strftime('%Y-%m-%d'),
            })
        
        df = pd.DataFrame(data)
        return df.to_csv(index=False)
    
    @staticmethod
    def export_candidates_json(candidates_qs):
        """Export candidates to JSON format"""
        data = []
        for c in candidates_qs.annotate(app_count=Count('applications')):
            data.append({
                'id': c.id,
                'name': c.full_name,
                'email': c.email,
                'phone': c.phone,
                'location': c.location,
                'source': c.source,
                'experience_years': c.experience_years,
                'current_company': c.current_company,
                'current_position': c.current_position,
                'skills': c.skills_list,
                'applications_count': c.app_count,
                'created_at': c.created_at.isoformat(),
            })
        
        return json.dumps(data, indent=2)
    
    @staticmethod
    def export_eda_summary_json(analytics_service):
        """Export full EDA summary as JSON"""
        summary = analytics_service.get_eda_summary()
        return json.dumps(summary, indent=2, default=str)
    
    @staticmethod
    def export_hiring_report_csv(analytics_service):
        """Export hiring summary report as CSV"""
        funnel = analytics_service.get_stage_funnel()
        velocity = analytics_service.get_hiring_velocity()
        
        if not PANDAS_AVAILABLE:
            import csv
            output = io.StringIO()
            writer = csv.writer(output)
            
            writer.writerow(['HIRING SUMMARY REPORT'])
            writer.writerow([f"Generated: {timezone.now().strftime('%Y-%m-%d %H:%M')}"])
            writer.writerow([])
            
            writer.writerow(['APPLICATION FUNNEL'])
            writer.writerow(['Stage', 'Count', 'Percentage', 'Conversion Rate'])
            for stage in funnel['funnel']:
                writer.writerow([
                    stage['stage'], stage['count'], 
                    f"{stage['percentage']}%", f"{stage.get('conversion_rate', 100)}%"
                ])
            
            writer.writerow([])
            writer.writerow(['HIRING METRICS'])
            writer.writerow(['Metric', 'Value'])
            writer.writerow(['Average Time to Hire (days)', velocity['avg_time_to_hire']])
            writer.writerow(['Total Hired', velocity['total_hired']])
            writer.writerow(['Total Interviews', velocity['total_interviews']])
            writer.writerow(['Interview to Offer Ratio', f"{velocity['interview_to_offer_ratio']}%"])
            
            return output.getvalue()
        
        # Using Pandas
        output = io.StringIO()
        
        # Funnel data
        funnel_df = pd.DataFrame(funnel['funnel'])
        
        # Metrics
        metrics_data = {
            'Metric': [
                'Average Time to Hire (days)',
                'Total Hired',
                'Total Interviews', 
                'Interview to Offer Ratio (%)',
                'Overall Conversion Rate (%)',
            ],
            'Value': [
                velocity['avg_time_to_hire'],
                velocity['total_hired'],
                velocity['total_interviews'],
                velocity['interview_to_offer_ratio'],
                funnel['overall_conversion'],
            ]
        }
        metrics_df = pd.DataFrame(metrics_data)
        
        output.write(f"HIRING SUMMARY REPORT\n")
        output.write(f"Generated: {timezone.now().strftime('%Y-%m-%d %H:%M')}\n\n")
        output.write("APPLICATION FUNNEL\n")
        output.write(funnel_df.to_csv(index=False))
        output.write("\nHIRING METRICS\n")
        output.write(metrics_df.to_csv(index=False))
        
        return output.getvalue()
