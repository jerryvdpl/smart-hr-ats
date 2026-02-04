"""
Context processors to make company profile data available globally in templates.
"""

def company_profile_context(request):
    """
    Add company profile to all template contexts.
    This makes the logo and branding available on every page.
    """
    from .models import CompanyProfile
    
    try:
        profile = CompanyProfile.get_profile()
    except Exception:
        profile = None
    
    return {
        'company_profile': profile,
    }
