"""
Create default company profile
Run after migrations: python manage.py shell < create_defaults.py
"""

def create_default_data():
    from core.models import CompanyProfile
    
    # Create company profile if not exists
    profile = CompanyProfile.get_profile()
    if profile.name == 'Smart HR ATS':
        profile.tagline = 'Streamline Your Hiring Process'
        profile.description = 'A modern applicant tracking system to help you find and hire the best talent.'
        profile.save()
        print("Created default company profile")
    
    print("Default data creation completed!")

if __name__ == '__main__':
    import django
    import os
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smart_hr_ats.settings')
    django.setup()
    create_default_data()
