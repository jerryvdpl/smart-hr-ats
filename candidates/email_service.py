"""
Email Service Module - Candidate notification emails.

This module provides functions to send various email notifications to candidates:

Functions:
    - send_interview_scheduled_email(): Interview invitation with details
    - send_status_update_email(): Application status change notification
    - send_application_confirmation_email(): Application received confirmation
    - send_offer_letter_email(): Job offer letter (triggered by positive feedback)

Email Configuration:
    Configure SMTP settings in settings.py:
    - EMAIL_HOST: SMTP server (default: smtp.gmail.com)
    - EMAIL_PORT: SMTP port (default: 587)
    - EMAIL_USE_TLS: Enable TLS (default: True)
    - EMAIL_HOST_USER: Sender email address
    - EMAIL_HOST_PASSWORD: App-specific password

All emails use HTML templates with inline CSS for maximum compatibility
across email clients.
"""
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


def get_email_base_styles():
    """
    Return common CSS styles for email templates.
    
    These styles are inlined in emails for compatibility with
    email clients that strip <style> tags.
    """
    return """
        /* Reset */
        body, table, td, p, a, li { -webkit-text-size-adjust: 100%; -ms-text-size-adjust: 100%; }
        table, td { mso-table-lspace: 0pt; mso-table-rspace: 0pt; }
        img { -ms-interpolation-mode: bicubic; border: 0; outline: none; text-decoration: none; }
        
        /* Base */
        body { margin: 0; padding: 0; width: 100% !important; background-color: #f4f7fa; }
        .email-container { max-width: 600px; margin: 0 auto; }
    """


def send_interview_scheduled_email(interview):
    """
    Send interview scheduling notification to candidate.
    
    Includes:
        - Interview date, time, and duration
        - Interview type (Phone, Video, In-Person, etc.)
        - Interviewer name
        - Meeting link (for video interviews)
        - Location (for in-person interviews)
        - Preparation tips
    
    Args:
        interview: Interview model instance with related application
        
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        candidate = interview.application.candidate
        job = interview.application.job
        
        # Get interviewer name
        interviewer_name = "The Hiring Team"
        if interview.primary_interviewer:
            interviewer_name = interview.primary_interviewer.get_full_name() or interview.primary_interviewer.username
        
        # Format date and time
        interview_date = interview.scheduled_at.strftime("%A, %B %d, %Y")
        interview_time = interview.scheduled_at.strftime("%I:%M %p")
        short_date = interview.scheduled_at.strftime("%b %d")
        day_name = interview.scheduled_at.strftime("%A")
        
        # Get interview type display
        interview_type_display = dict(interview.INTERVIEW_TYPES).get(
            interview.interview_type, interview.interview_type
        )
        
        # Interview type icons
        type_icons = {
            'PHONE': '📞',
            'VIDEO': '🎥',
            'IN_PERSON': '🏢',
            'TECHNICAL': '💻',
            'HR': '👥',
            'PANEL': '👨‍👩‍👧‍👦',
        }
        type_icon = type_icons.get(interview.interview_type, '📅')
        
        company_name = getattr(settings, 'COMPANY_NAME', 'Smart HR ATS')
        
        # Build context for email
        context = {
            'candidate_name': candidate.first_name,
            'candidate_full_name': candidate.full_name,
            'job_title': job.title,
            'company_name': company_name,
            'interview_type': interview_type_display,
            'interview_date': interview_date,
            'interview_time': interview_time,
            'interview_duration': interview.duration_minutes,
            'interview_location': interview.location or 'To be confirmed',
            'interviewer_name': interviewer_name,
            'round_number': interview.round_number,
            'interview_title': interview.title,
            'interview_description': interview.description,
        }
        
        # Plain text email
        subject = f"🎉 Interview Scheduled - {job.title} at {context['company_name']}"
        
        plain_message = f"""
Dear {candidate.first_name},

Great news! We are pleased to inform you that your interview for the position of {job.title} has been scheduled.

INTERVIEW DETAILS
-----------------
Position: {job.title}
Interview Type: {interview_type_display}
Round: {interview.round_number}
Date: {interview_date}
Time: {interview_time}
Duration: {interview.duration_minutes} minutes
Location/Link: {context['interview_location']}
Interviewer: {interviewer_name}

{f'Description: {interview.description}' if interview.description else ''}

PREPARATION TIPS
----------------
• Please confirm your attendance by replying to this email
• Ensure you have a stable internet connection (for video interviews)
• Have your resume and relevant documents ready
• Prepare questions about the role and company
• Join the meeting 5 minutes early

If you need to reschedule or have any questions, please contact us as soon as possible.

We look forward to speaking with you!

Best regards,
The Hiring Team
{context['company_name']}

---
This is an automated message from {context['company_name']} Applicant Tracking System.
"""

        # Futuristic HTML email with cyberpunk/tech aesthetic
        html_message = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="X-UA-Compatible" content="IE=edge">
    <title>Interview Scheduled</title>
    <!--[if mso]>
    <noscript>
        <xml>
            <o:OfficeDocumentSettings>
                <o:PixelsPerInch>96</o:PixelsPerInch>
            </o:OfficeDocumentSettings>
        </xml>
    </noscript>
    <![endif]-->
</head>
<body style="margin: 0; padding: 0; background-color: #0a0a0f; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;">
    
    <!-- Preview Text -->
    <div style="display: none; max-height: 0; overflow: hidden;">
        🚀 Your interview for {job.title} is scheduled for {interview_date} at {interview_time}
    </div>
    
    <!-- Email Container -->
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background: linear-gradient(180deg, #0a0a0f 0%, #0d1117 50%, #0a0a0f 100%);">
        <tr>
            <td align="center" style="padding: 40px 20px;">
                
                <!-- Main Card -->
                <table role="presentation" width="600" cellspacing="0" cellpadding="0" style="max-width: 600px; width: 100%;">
                    
                    <!-- Futuristic Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%); padding: 0; border-radius: 24px 24px 0 0; border: 1px solid rgba(0, 255, 255, 0.1); border-bottom: none; position: relative;">
                            
                            <!-- Glowing Top Border -->
                            <div style="height: 3px; background: linear-gradient(90deg, transparent, #00ffff, #8b5cf6, #ff006e, transparent); border-radius: 24px 24px 0 0;"></div>
                            
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                                <tr>
                                    <td style="padding: 50px 40px; text-align: center;">
                                        
                                        <!-- Holographic Badge -->
                                        <div style="width: 100px; height: 100px; margin: 0 auto 25px; position: relative;">
                                            <div style="width: 100px; height: 100px; background: linear-gradient(135deg, rgba(0, 255, 255, 0.2) 0%, rgba(139, 92, 246, 0.2) 50%, rgba(255, 0, 110, 0.2) 100%); border-radius: 50%; border: 2px solid rgba(0, 255, 255, 0.5); display: flex; align-items: center; justify-content: center;">
                                                <span style="font-size: 50px; display: block; text-align: center; line-height: 100px;">🚀</span>
                                            </div>
                                        </div>
                                        
                                        <!-- Status Badge -->
                                        <div style="display: inline-block; background: linear-gradient(90deg, rgba(0, 255, 255, 0.15), rgba(139, 92, 246, 0.15)); border: 1px solid rgba(0, 255, 255, 0.3); padding: 8px 20px; border-radius: 50px; margin-bottom: 20px;">
                                            <span style="color: #00ffff; font-size: 11px; text-transform: uppercase; letter-spacing: 3px; font-weight: 600;">✦ INTERVIEW CONFIRMED ✦</span>
                                        </div>
                                        
                                        <h1 style="color: #ffffff; margin: 0; font-size: 32px; font-weight: 700; letter-spacing: -1px; text-shadow: 0 0 40px rgba(0, 255, 255, 0.3);">
                                            You're In!
                                        </h1>
                                        <p style="color: #8892b0; margin: 15px 0 0; font-size: 16px; letter-spacing: 0.5px;">
                                            Your next career milestone awaits
                                        </p>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Body Content -->
                    <tr>
                        <td style="background: linear-gradient(180deg, #1a1a2e 0%, #16162a 100%); padding: 0; border: 1px solid rgba(0, 255, 255, 0.1); border-top: none; border-bottom: none;">
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                                <tr>
                                    <td style="padding: 40px;">
                            
                                        <!-- Greeting -->
                                        <p style="font-size: 18px; color: #e6e6e6; margin: 0 0 20px; line-height: 1.6;">
                                            Hello <span style="color: #00ffff; font-weight: 600;">{candidate.first_name}</span>,
                                        </p>
                                        
                                        <p style="font-size: 15px; color: #8892b0; margin: 0 0 35px; line-height: 1.8;">
                                            We're thrilled to move forward with your application! Your interview for 
                                            <span style="color: #8b5cf6; font-weight: 600;">{job.title}</span> has been scheduled. 
                                            Get ready to showcase your potential.
                                        </p>
                                        
                                        <!-- Futuristic Interview Card -->
                                        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background: linear-gradient(135deg, rgba(15, 15, 26, 0.8) 0%, rgba(26, 26, 46, 0.8) 100%); border-radius: 20px; border: 1px solid rgba(0, 255, 255, 0.15); overflow: hidden;">
                                            <tr>
                                                <td style="padding: 0;">
                                                    
                                                    <!-- Date Display - Holographic Style -->
                                                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                                                        <tr>
                                                            <td style="background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%); padding: 30px; text-align: center; border-bottom: 1px solid rgba(0, 255, 255, 0.1);">
                                                                <table role="presentation" cellspacing="0" cellpadding="0" align="center">
                                                                    <tr>
                                                                        <td style="text-align: center;">
                                                                            <p style="color: #00ffff; margin: 0; font-size: 12px; text-transform: uppercase; letter-spacing: 4px; font-weight: 600;">
                                                                                ◈ {day_name} ◈
                                                                            </p>
                                                                            <p style="color: #ffffff; margin: 12px 0; font-size: 52px; font-weight: 700; text-shadow: 0 0 30px rgba(0, 255, 255, 0.4); letter-spacing: -2px;">
                                                                                {short_date}
                                                                            </p>
                                                                            <div style="background: linear-gradient(90deg, #00ffff, #8b5cf6); color: #0a0a0f; padding: 10px 28px; border-radius: 25px; display: inline-block; font-size: 18px; font-weight: 700; letter-spacing: 1px;">
                                                                                {interview_time}
                                                                            </div>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                            </td>
                                                        </tr>
                                                    </table>
                                                    
                                                    <!-- Interview Details Grid -->
                                                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="padding: 30px;">
                                                        <tr>
                                                            <td>
                                                                <!-- Detail Row: Position -->
                                                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-bottom: 20px;">
                                                                    <tr>
                                                                        <td width="55" style="vertical-align: top;">
                                                                            <div style="width: 45px; height: 45px; background: linear-gradient(135deg, rgba(139, 92, 246, 0.2) 0%, rgba(139, 92, 246, 0.1) 100%); border: 1px solid rgba(139, 92, 246, 0.3); border-radius: 12px; text-align: center; line-height: 45px; font-size: 20px;">
                                                                                💼
                                                                            </div>
                                                                        </td>
                                                                        <td style="vertical-align: middle; padding-left: 15px;">
                                                                            <p style="margin: 0; color: #64748b; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;">Position</p>
                                                                            <p style="margin: 5px 0 0; color: #e6e6e6; font-size: 15px; font-weight: 600;">{job.title}</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                                
                                                                <!-- Detail Row: Interview Type -->
                                                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-bottom: 20px;">
                                                                    <tr>
                                                                        <td width="55" style="vertical-align: top;">
                                                                            <div style="width: 45px; height: 45px; background: linear-gradient(135deg, rgba(0, 255, 255, 0.2) 0%, rgba(0, 255, 255, 0.1) 100%); border: 1px solid rgba(0, 255, 255, 0.3); border-radius: 12px; text-align: center; line-height: 45px; font-size: 20px;">
                                                                                {type_icon}
                                                                            </div>
                                                                        </td>
                                                                        <td style="vertical-align: middle; padding-left: 15px;">
                                                                            <p style="margin: 0; color: #64748b; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;">Interview Type</p>
                                                                            <p style="margin: 5px 0 0; color: #e6e6e6; font-size: 15px; font-weight: 600;">
                                                                                {interview_type_display} 
                                                                                <span style="background: linear-gradient(90deg, rgba(0, 255, 255, 0.2), rgba(139, 92, 246, 0.2)); border: 1px solid rgba(0, 255, 255, 0.3); color: #00ffff; padding: 4px 12px; border-radius: 15px; font-size: 11px; margin-left: 10px; font-weight: 600;">
                                                                                    ROUND {interview.round_number}
                                                                                </span>
                                                                            </p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                                
                                                                <!-- Detail Row: Duration -->
                                                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-bottom: 20px;">
                                                                    <tr>
                                                                        <td width="55" style="vertical-align: top;">
                                                                            <div style="width: 45px; height: 45px; background: linear-gradient(135deg, rgba(255, 0, 110, 0.2) 0%, rgba(255, 0, 110, 0.1) 100%); border: 1px solid rgba(255, 0, 110, 0.3); border-radius: 12px; text-align: center; line-height: 45px; font-size: 20px;">
                                                                                ⏱️
                                                                            </div>
                                                                        </td>
                                                                        <td style="vertical-align: middle; padding-left: 15px;">
                                                                            <p style="margin: 0; color: #64748b; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;">Duration</p>
                                                                            <p style="margin: 5px 0 0; color: #e6e6e6; font-size: 15px; font-weight: 600;">{interview.duration_minutes} minutes</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                                
                                                                <!-- Detail Row: Location -->
                                                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-bottom: 20px;">
                                                                    <tr>
                                                                        <td width="55" style="vertical-align: top;">
                                                                            <div style="width: 45px; height: 45px; background: linear-gradient(135deg, rgba(16, 185, 129, 0.2) 0%, rgba(16, 185, 129, 0.1) 100%); border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 12px; text-align: center; line-height: 45px; font-size: 20px;">
                                                                                📍
                                                                            </div>
                                                                        </td>
                                                                        <td style="vertical-align: middle; padding-left: 15px;">
                                                                            <p style="margin: 0; color: #64748b; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;">Location / Link</p>
                                                                            <p style="margin: 5px 0 0; color: #e6e6e6; font-size: 15px; font-weight: 600;">{context['interview_location']}</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                                
                                                                <!-- Detail Row: Interviewer -->
                                                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                                                                    <tr>
                                                                        <td width="55" style="vertical-align: top;">
                                                                            <div style="width: 45px; height: 45px; background: linear-gradient(135deg, rgba(251, 191, 36, 0.2) 0%, rgba(251, 191, 36, 0.1) 100%); border: 1px solid rgba(251, 191, 36, 0.3); border-radius: 12px; text-align: center; line-height: 45px; font-size: 20px;">
                                                                                👤
                                                                            </div>
                                                                        </td>
                                                                        <td style="vertical-align: middle; padding-left: 15px;">
                                                                            <p style="margin: 0; color: #64748b; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;">Interviewer</p>
                                                                            <p style="margin: 5px 0 0; color: #e6e6e6; font-size: 15px; font-weight: 600;">{interviewer_name}</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                                
                                                                {f'''
                                                                <!-- Description if available -->
                                                                <div style="margin-top: 25px; padding-top: 25px; border-top: 1px solid rgba(0, 255, 255, 0.1);">
                                                                    <p style="margin: 0; color: #64748b; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;">📋 Additional Notes</p>
                                                                    <p style="margin: 10px 0 0; color: #8892b0; font-size: 14px; line-height: 1.7;">{interview.description}</p>
                                                                </div>
                                                                ''' if interview.description else ''}
                                                            </td>
                                                        </tr>
                                                    </table>
                                                </td>
                                            </tr>
                                        </table>
                                        
                                        <!-- Mission Briefing Section -->
                                        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top: 35px;">
                                            <tr>
                                                <td>
                                                    <div style="display: flex; align-items: center; margin-bottom: 20px;">
                                                        <h3 style="color: #e6e6e6; font-size: 16px; margin: 0; font-weight: 600; letter-spacing: 0.5px;">
                                                            <span style="color: #00ffff;">▸</span> MISSION BRIEFING
                                                        </h3>
                                                    </div>
                                                    
                                                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background: linear-gradient(135deg, rgba(0, 255, 255, 0.03) 0%, rgba(139, 92, 246, 0.03) 100%); border: 1px solid rgba(0, 255, 255, 0.1); border-radius: 16px; padding: 5px;">
                                                        <tr>
                                                            <td style="padding: 15px 20px; border-bottom: 1px solid rgba(0, 255, 255, 0.05);">
                                                                <table role="presentation" cellspacing="0" cellpadding="0">
                                                                    <tr>
                                                                        <td width="30" style="vertical-align: middle;">
                                                                            <span style="color: #00ffff; font-size: 14px;">◆</span>
                                                                        </td>
                                                                        <td style="color: #8892b0; font-size: 14px;">
                                                                            <strong style="color: #e6e6e6;">Confirm attendance</strong> by replying to this transmission
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                            </td>
                                                        </tr>
                                                        <tr>
                                                            <td style="padding: 15px 20px; border-bottom: 1px solid rgba(0, 255, 255, 0.05);">
                                                                <table role="presentation" cellspacing="0" cellpadding="0">
                                                                    <tr>
                                                                        <td width="30" style="vertical-align: middle;">
                                                                            <span style="color: #8b5cf6; font-size: 14px;">◆</span>
                                                                        </td>
                                                                        <td style="color: #8892b0; font-size: 14px;">
                                                                            <strong style="color: #e6e6e6;">System check:</strong> Test camera, microphone & connection
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                            </td>
                                                        </tr>
                                                        <tr>
                                                            <td style="padding: 15px 20px; border-bottom: 1px solid rgba(0, 255, 255, 0.05);">
                                                                <table role="presentation" cellspacing="0" cellpadding="0">
                                                                    <tr>
                                                                        <td width="30" style="vertical-align: middle;">
                                                                            <span style="color: #ff006e; font-size: 14px;">◆</span>
                                                                        </td>
                                                                        <td style="color: #8892b0; font-size: 14px;">
                                                                            <strong style="color: #e6e6e6;">Prepare arsenal:</strong> Resume, portfolio & achievements ready
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                            </td>
                                                        </tr>
                                                        <tr>
                                                            <td style="padding: 15px 20px; border-bottom: 1px solid rgba(0, 255, 255, 0.05);">
                                                                <table role="presentation" cellspacing="0" cellpadding="0">
                                                                    <tr>
                                                                        <td width="30" style="vertical-align: middle;">
                                                                            <span style="color: #10b981; font-size: 14px;">◆</span>
                                                                        </td>
                                                                        <td style="color: #8892b0; font-size: 14px;">
                                                                            <strong style="color: #e6e6e6;">Intel gathering:</strong> Research company & prepare questions
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                            </td>
                                                        </tr>
                                                        <tr>
                                                            <td style="padding: 15px 20px;">
                                                                <table role="presentation" cellspacing="0" cellpadding="0">
                                                                    <tr>
                                                                        <td width="30" style="vertical-align: middle;">
                                                                            <span style="color: #fbbf24; font-size: 14px;">◆</span>
                                                                        </td>
                                                                        <td style="color: #8892b0; font-size: 14px;">
                                                                            <strong style="color: #e6e6e6;">Early arrival:</strong> Join 5 minutes before scheduled time
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                            </td>
                                                        </tr>
                                                    </table>
                                                </td>
                                            </tr>
                                        </table>
                                        
                                        <!-- CTA Button - Neon Style -->
                                        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top: 40px;">
                                            <tr>
                                                <td align="center">
                                                    <a href="mailto:{settings.DEFAULT_FROM_EMAIL}?subject=✓ Interview Confirmed - {job.title}&body=Dear Hiring Team,%0D%0A%0D%0AI confirm my attendance for the interview scheduled on {interview_date} at {interview_time}.%0D%0A%0D%0ABest regards,%0D%0A{candidate.full_name}" 
                                                       style="display: inline-block; background: linear-gradient(90deg, #00ffff, #8b5cf6); color: #0a0a0f; padding: 18px 50px; border-radius: 30px; text-decoration: none; font-weight: 700; font-size: 15px; text-transform: uppercase; letter-spacing: 2px; box-shadow: 0 0 30px rgba(0, 255, 255, 0.4), 0 0 60px rgba(139, 92, 246, 0.2);">
                                                        ⚡ CONFIRM ATTENDANCE
                                                    </a>
                                                </td>
                                            </tr>
                                        </table>
                                        
                                        <!-- Reschedule Note -->
                                        <p style="font-size: 13px; color: #64748b; margin: 30px 0 0; text-align: center; line-height: 1.6;">
                                            Need to reschedule? Contact mission control at 
                                            <a href="mailto:{settings.DEFAULT_FROM_EMAIL}" style="color: #00ffff; text-decoration: none; border-bottom: 1px solid rgba(0, 255, 255, 0.3);">{settings.DEFAULT_FROM_EMAIL.split('<')[-1].replace('>', '') if '<' in settings.DEFAULT_FROM_EMAIL else settings.DEFAULT_FROM_EMAIL}</a>
                                        </p>
                                    </td>
                                </tr>
                            </table>
                            
                            <!-- Signature Section -->
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                                <tr>
                                    <td style="padding: 30px 40px; border-top: 1px solid rgba(0, 255, 255, 0.1);">
                                        <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                                            <tr>
                                                <td>
                                                    <p style="color: #8892b0; margin: 0; font-size: 14px;">Ready to witness your potential 🌟</p>
                                                    <p style="color: #e6e6e6; margin: 12px 0 5px; font-weight: 600; font-size: 15px;">The Talent Acquisition Team</p>
                                                    <p style="background: linear-gradient(90deg, #00ffff, #8b5cf6); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; margin: 0; font-size: 14px; font-weight: 700;">{company_name}</p>
                                                </td>
                                            </tr>
                                        </table>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Futuristic Footer -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #0f0f1a 0%, #0a0a0f 100%); padding: 30px; border-radius: 0 0 24px 24px; border: 1px solid rgba(0, 255, 255, 0.1); border-top: none;">
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                                <tr>
                                    <td align="center">
                                        <!-- Tech Logo Bar -->
                                        <div style="margin-bottom: 15px;">
                                            <span style="display: inline-block; width: 40px; height: 2px; background: linear-gradient(90deg, transparent, #00ffff, transparent); margin: 0 5px;"></span>
                                            <span style="color: #00ffff; font-size: 12px; letter-spacing: 3px;">◈</span>
                                            <span style="display: inline-block; width: 40px; height: 2px; background: linear-gradient(90deg, transparent, #8b5cf6, transparent); margin: 0 5px;"></span>
                                        </div>
                                        <p style="color: #64748b; font-size: 12px; margin: 0 0 8px; letter-spacing: 1px;">
                                            POWERED BY <span style="color: #00ffff; font-weight: 600;">{company_name}</span> NEURAL ATS
                                        </p>
                                        <p style="color: #3f4756; font-size: 11px; margin: 0;">
                                            Automated transmission • Encrypted & Secure • © {timezone.now().year}
                                        </p>
                                    </td>
                                </tr>
                            </table>
                            
                            <!-- Bottom Glow -->
                            <div style="height: 2px; background: linear-gradient(90deg, transparent, #00ffff, #8b5cf6, #ff006e, transparent); margin-top: 25px; border-radius: 0 0 24px 24px;"></div>
                        </td>
                    </tr>
                    
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
"""

        # Send email
        email = EmailMultiAlternatives(
            subject=subject,
            body=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[candidate.email],
        )
        email.attach_alternative(html_message, "text/html")
        email.send(fail_silently=False)
        
        logger.info(f"Interview notification sent to {candidate.email} for interview {interview.pk}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send interview email to {candidate.email}: {str(e)}")
        return False


def send_interview_rescheduled_email(interview, old_datetime):
    """
    Send interview rescheduling notification to candidate.
    
    Args:
        interview: Interview model instance (with updated schedule)
        old_datetime: Previous scheduled datetime
    """
    try:
        candidate = interview.application.candidate
        job = interview.application.job
        
        # Format dates
        old_date = old_datetime.strftime("%A, %B %d, %Y at %I:%M %p")
        new_date = interview.scheduled_at.strftime("%A, %B %d, %Y")
        new_time = interview.scheduled_at.strftime("%I:%M %p")
        short_date = interview.scheduled_at.strftime("%b %d")
        day_name = interview.scheduled_at.strftime("%A")
        
        interview_type_display = dict(interview.INTERVIEW_TYPES).get(
            interview.interview_type, interview.interview_type
        )
        
        company_name = getattr(settings, 'COMPANY_NAME', 'Smart HR ATS')
        
        subject = f"📅 Interview Rescheduled - {job.title} at {company_name}"
        
        plain_message = f"""
Dear {candidate.first_name},

Your interview for the position of {job.title} has been rescheduled.

PREVIOUS SCHEDULE
-----------------
{old_date}

NEW SCHEDULE
------------
Date: {new_date}
Time: {new_time}
Duration: {interview.duration_minutes} minutes
Location/Link: {interview.location or 'To be confirmed'}

Please confirm your availability for the new time.

If you have any questions or concerns, please don't hesitate to contact us.

Best regards,
The Hiring Team
{company_name}
"""

        html_message = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Interview Rescheduled</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f0f4f8; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;">
    
    <!-- Preview Text -->
    <div style="display: none; max-height: 0; overflow: hidden;">
        Your interview has been rescheduled to {new_date} at {new_time}
    </div>
    
    <!-- Email Container -->
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #f0f4f8;">
        <tr>
            <td align="center" style="padding: 40px 20px;">
                
                <!-- Main Card -->
                <table role="presentation" width="600" cellspacing="0" cellpadding="0" style="max-width: 600px; width: 100%;">
                    
                    <!-- Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%); padding: 50px 40px; border-radius: 20px 20px 0 0; text-align: center;">
                            <div style="width: 80px; height: 80px; background: rgba(255,255,255,0.2); border-radius: 50%; margin: 0 auto 20px; line-height: 80px; font-size: 40px;">
                                🔄
                            </div>
                            <h1 style="color: #ffffff; margin: 0; font-size: 28px; font-weight: 700;">
                                Interview Rescheduled
                            </h1>
                            <p style="color: rgba(255,255,255,0.9); margin: 15px 0 0; font-size: 16px;">
                                New date and time for your interview
                            </p>
                        </td>
                    </tr>
                    
                    <!-- Body -->
                    <tr>
                        <td style="background-color: #ffffff; padding: 40px;">
                            
                            <p style="font-size: 18px; color: #1e293b; margin: 0 0 20px;">
                                Dear <strong>{candidate.first_name}</strong>,
                            </p>
                            
                            <p style="font-size: 16px; color: #475569; margin: 0 0 30px; line-height: 1.7;">
                                Your interview for <strong style="color: #f59e0b;">{job.title}</strong> has been rescheduled. 
                                Please review the new details below.
                            </p>
                            
                            <!-- Old vs New Schedule -->
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-bottom: 30px;">
                                <tr>
                                    <td width="48%" style="vertical-align: top;">
                                        <!-- Old Schedule -->
                                        <div style="background: #fef2f2; border-radius: 12px; padding: 20px; border: 2px dashed #fecaca;">
                                            <p style="color: #dc2626; font-weight: 600; margin: 0 0 10px; font-size: 14px; text-transform: uppercase;">
                                                ❌ Previous
                                            </p>
                                            <p style="color: #991b1b; margin: 0; text-decoration: line-through; font-size: 14px;">
                                                {old_date}
                                            </p>
                                        </div>
                                    </td>
                                    <td width="4%"></td>
                                    <td width="48%" style="vertical-align: top;">
                                        <!-- New Schedule -->
                                        <div style="background: #ecfdf5; border-radius: 12px; padding: 20px; border: 2px solid #10b981;">
                                            <p style="color: #059669; font-weight: 600; margin: 0 0 10px; font-size: 14px; text-transform: uppercase;">
                                                ✅ New
                                            </p>
                                            <p style="color: #065f46; margin: 0; font-weight: 600; font-size: 14px;">
                                                {new_date}<br>at {new_time}
                                            </p>
                                        </div>
                                    </td>
                                </tr>
                            </table>
                            
                            <!-- New Interview Card -->
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background: linear-gradient(135deg, #1e293b 0%, #334155 100%); border-radius: 16px; overflow: hidden;">
                                <tr>
                                    <td style="padding: 30px; text-align: center;">
                                        <p style="color: #94a3b8; margin: 0; font-size: 14px; text-transform: uppercase; letter-spacing: 2px;">
                                            {day_name}
                                        </p>
                                        <p style="color: #ffffff; margin: 10px 0; font-size: 48px; font-weight: 700;">
                                            {short_date}
                                        </p>
                                        <div style="background: #f59e0b; color: white; padding: 10px 25px; border-radius: 25px; display: inline-block; font-size: 18px; font-weight: 600;">
                                            {new_time}
                                        </div>
                                        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top: 25px;">
                                            <tr>
                                                <td style="border-top: 1px solid rgba(255,255,255,0.2); padding-top: 20px;">
                                                    <p style="color: #94a3b8; margin: 0 0 5px; font-size: 13px;">Duration</p>
                                                    <p style="color: #ffffff; margin: 0; font-size: 16px; font-weight: 600;">{interview.duration_minutes} minutes</p>
                                                </td>
                                                <td style="border-top: 1px solid rgba(255,255,255,0.2); padding-top: 20px;">
                                                    <p style="color: #94a3b8; margin: 0 0 5px; font-size: 13px;">Location</p>
                                                    <p style="color: #ffffff; margin: 0; font-size: 16px; font-weight: 600;">{interview.location or 'To be confirmed'}</p>
                                                </td>
                                            </tr>
                                        </table>
                                    </td>
                                </tr>
                            </table>
                            
                            <!-- CTA -->
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top: 35px;">
                                <tr>
                                    <td align="center">
                                        <a href="mailto:{settings.DEFAULT_FROM_EMAIL}?subject=Re: Interview Rescheduled - {job.title}&body=Dear Hiring Team,%0D%0A%0D%0AI confirm my availability for the rescheduled interview on {new_date} at {new_time}.%0D%0A%0D%0ABest regards,%0D%0A{candidate.full_name}" 
                                           style="display: inline-block; background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%); color: #ffffff; padding: 16px 40px; border-radius: 12px; text-decoration: none; font-weight: 600; font-size: 16px; box-shadow: 0 4px 15px rgba(245, 158, 11, 0.4);">
                                            Confirm New Schedule
                                        </a>
                                    </td>
                                </tr>
                            </table>
                            
                            <p style="font-size: 14px; color: #64748b; margin: 30px 0 0; text-align: center;">
                                Can't make it? Let us know and we'll find another time.
                            </p>
                            
                            <!-- Signature -->
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top: 40px; padding-top: 30px; border-top: 1px solid #e2e8f0;">
                                <tr>
                                    <td>
                                        <p style="color: #1e293b; margin: 0 0 5px; font-weight: 600;">The Hiring Team</p>
                                        <p style="color: #f59e0b; margin: 0; font-size: 14px; font-weight: 600;">{company_name}</p>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="background: #f8fafc; padding: 25px; border-radius: 0 0 20px 20px; text-align: center; border-top: 1px solid #e2e8f0;">
                            <p style="color: #94a3b8; font-size: 12px; margin: 0;">
                                This is an automated message from {company_name} ATS
                            </p>
                        </td>
                    </tr>
                    
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
"""

        email = EmailMultiAlternatives(
            subject=subject,
            body=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[candidate.email],
        )
        email.attach_alternative(html_message, "text/html")
        email.send(fail_silently=False)
        
        logger.info(f"Interview reschedule notification sent to {candidate.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send reschedule email: {str(e)}")
        return False


def send_interview_cancelled_email(interview, reason=""):
    """
    Send interview cancellation notification to candidate.
    
    Args:
        interview: Interview model instance
        reason: Optional cancellation reason
    """
    try:
        candidate = interview.application.candidate
        job = interview.application.job
        
        company_name = getattr(settings, 'COMPANY_NAME', 'Smart HR ATS')
        interview_date = interview.scheduled_at.strftime("%A, %B %d, %Y at %I:%M %p")
        
        subject = f"Interview Update - {job.title}"
        
        plain_message = f"""
Dear {candidate.first_name},

We regret to inform you that your interview scheduled for {interview_date} for the position of {job.title} has been cancelled.

{f'Reason: {reason}' if reason else ''}

Our team will reach out to you shortly with further updates regarding next steps.

We apologize for any inconvenience this may cause.

Best regards,
The Hiring Team
{company_name}
"""

        html_message = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Interview Update</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f0f4f8; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;">
    
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #f0f4f8;">
        <tr>
            <td align="center" style="padding: 40px 20px;">
                
                <table role="presentation" width="600" cellspacing="0" cellpadding="0" style="max-width: 600px; width: 100%;">
                    
                    <!-- Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #64748b 0%, #475569 100%); padding: 50px 40px; border-radius: 20px 20px 0 0; text-align: center;">
                            <div style="width: 80px; height: 80px; background: rgba(255,255,255,0.2); border-radius: 50%; margin: 0 auto 20px; line-height: 80px; font-size: 40px;">
                                📋
                            </div>
                            <h1 style="color: #ffffff; margin: 0; font-size: 28px; font-weight: 700;">
                                Interview Update
                            </h1>
                        </td>
                    </tr>
                    
                    <!-- Body -->
                    <tr>
                        <td style="background-color: #ffffff; padding: 40px;">
                            
                            <p style="font-size: 18px; color: #1e293b; margin: 0 0 20px;">
                                Dear <strong>{candidate.first_name}</strong>,
                            </p>
                            
                            <p style="font-size: 16px; color: #475569; margin: 0 0 25px; line-height: 1.7;">
                                We regret to inform you that your interview scheduled for 
                                <strong>{interview_date}</strong> for the position of 
                                <strong>{job.title}</strong> has been cancelled.
                            </p>
                            
                            {f'''
                            <div style="background: #f8fafc; border-left: 4px solid #64748b; padding: 20px; border-radius: 0 12px 12px 0; margin: 25px 0;">
                                <p style="color: #64748b; margin: 0 0 8px; font-size: 13px; font-weight: 600; text-transform: uppercase;">
                                    Reason
                                </p>
                                <p style="color: #334155; margin: 0; font-size: 15px; line-height: 1.6;">
                                    {reason}
                                </p>
                            </div>
                            ''' if reason else ''}
                            
                            <!-- What's Next -->
                            <div style="background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); padding: 25px; border-radius: 12px; margin: 25px 0;">
                                <h3 style="color: #1e40af; margin: 0 0 15px; font-size: 16px;">
                                    💡 What's Next?
                                </h3>
                                <p style="color: #1e3a8a; margin: 0; font-size: 14px; line-height: 1.7;">
                                    Our team will reach out to you shortly with further updates regarding next steps. 
                                    We appreciate your patience and understanding.
                                </p>
                            </div>
                            
                            <p style="font-size: 15px; color: #475569; margin: 25px 0 0; line-height: 1.7;">
                                We sincerely apologize for any inconvenience this may cause. Your candidacy is still 
                                being considered and we value your interest in joining our team.
                            </p>
                            
                            <p style="font-size: 14px; color: #64748b; margin: 25px 0; text-align: center;">
                                Questions? Contact us at 
                                <a href="mailto:{settings.DEFAULT_FROM_EMAIL}" style="color: #6366f1;">{settings.DEFAULT_FROM_EMAIL.split('<')[-1].replace('>', '') if '<' in settings.DEFAULT_FROM_EMAIL else settings.DEFAULT_FROM_EMAIL}</a>
                            </p>
                            
                            <!-- Signature -->
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top: 40px; padding-top: 30px; border-top: 1px solid #e2e8f0;">
                                <tr>
                                    <td>
                                        <p style="color: #475569; margin: 0 0 10px; font-size: 15px;">With apologies,</p>
                                        <p style="color: #1e293b; margin: 0 0 5px; font-weight: 600;">The Hiring Team</p>
                                        <p style="color: #64748b; margin: 0; font-size: 14px;">{company_name}</p>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="background: #f8fafc; padding: 25px; border-radius: 0 0 20px 20px; text-align: center; border-top: 1px solid #e2e8f0;">
                            <p style="color: #94a3b8; font-size: 12px; margin: 0;">
                                This is an automated message from {company_name} ATS
                            </p>
                        </td>
                    </tr>
                    
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
"""

        email = EmailMultiAlternatives(
            subject=subject,
            body=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[candidate.email],
        )
        email.attach_alternative(html_message, "text/html")
        email.send(fail_silently=False)
        
        logger.info(f"Interview cancellation notification sent to {candidate.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send cancellation email: {str(e)}")
        return False


def send_offer_letter_email(application, offer_details=None):
    """
    Send offer letter to candidate when recommendation is Strong Yes or Yes.
    
    Args:
        application: Application model instance
        offer_details: Optional dict with offer details (salary, start_date, etc.)
    """
    try:
        candidate = application.candidate
        job = application.job
        
        company_name = getattr(settings, 'COMPANY_NAME', 'Smart HR ATS')
        
        # Default offer details
        if offer_details is None:
            offer_details = {}
        
        # Use job salary or provided salary
        salary_min = offer_details.get('salary_min') or job.salary_min
        salary_max = offer_details.get('salary_max') or job.salary_max
        
        # Format salary
        if salary_min and salary_max:
            salary_range = f"${salary_min:,.0f} - ${salary_max:,.0f}"
        elif salary_min:
            salary_range = f"${salary_min:,.0f}"
        elif salary_max:
            salary_range = f"${salary_max:,.0f}"
        else:
            salary_range = "Competitive compensation package"
        
        # Get job type display
        job_type_display = dict(job.JOB_TYPE_CHOICES).get(job.job_type, job.job_type)
        
        # Start date (default to 2 weeks from now if not specified)
        start_date = offer_details.get('start_date')
        if not start_date:
            from datetime import timedelta
            start_date = (timezone.now() + timedelta(days=14)).strftime("%B %d, %Y")
        
        # Response deadline (default to 5 business days if not specified)
        response_deadline = offer_details.get('response_deadline')
        if not response_deadline:
            from datetime import timedelta
            response_deadline = (timezone.now() + timedelta(days=5)).strftime("%B %d, %Y")
        
        subject = f"🎉 Job Offer - {job.title} at {company_name}"
        
        plain_message = f"""
Dear {candidate.first_name},

Congratulations! 🎉

We are thrilled to extend an offer of employment for the position of {job.title} at {company_name}.

After careful consideration of your qualifications, experience, and the impressive performance during your interviews, we are confident that you will be an excellent addition to our team.

OFFER DETAILS
-------------
Position: {job.title}
Department: {job.department}
Employment Type: {job_type_display}
Location: {job.location}
Compensation: {salary_range} per year
Proposed Start Date: {start_date}

{f"Benefits: {job.benefits}" if job.benefits else ""}

NEXT STEPS
----------
1. Please review the attached offer letter carefully
2. Sign and return the offer letter by {response_deadline}
3. Complete the pre-employment documentation
4. We'll send you onboarding details before your start date

If you have any questions about this offer or need any clarification, please don't hesitate to reach out to us.

We look forward to welcoming you to the {company_name} team!

Best regards,
The Hiring Team
{company_name}

---
This is an automated message from {company_name} Applicant Tracking System.
To accept or discuss this offer, please reply to this email.
"""

        # Professional HTML email with celebration theme
        html_message = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="X-UA-Compatible" content="IE=edge">
    <title>Job Offer - {job.title}</title>
</head>
<body style="margin: 0; padding: 0; background-color: #0a0a0f; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;">
    
    <!-- Preview Text -->
    <div style="display: none; max-height: 0; overflow: hidden;">
        🎉 Congratulations! You've been selected for {job.title} at {company_name}
    </div>
    
    <!-- Email Container -->
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background: linear-gradient(180deg, #0a0a0f 0%, #0d1117 50%, #0a0a0f 100%);">
        <tr>
            <td align="center" style="padding: 40px 20px;">
                
                <!-- Main Card -->
                <table role="presentation" width="600" cellspacing="0" cellpadding="0" style="max-width: 600px; width: 100%;">
                    
                    <!-- Celebration Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%); padding: 0; border-radius: 24px 24px 0 0; border: 1px solid rgba(16, 185, 129, 0.2); border-bottom: none;">
                            
                            <!-- Glowing Top Border - Green/Gold for success -->
                            <div style="height: 4px; background: linear-gradient(90deg, transparent, #10b981, #fbbf24, #10b981, transparent); border-radius: 24px 24px 0 0;"></div>
                            
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                                <tr>
                                    <td style="padding: 50px 40px; text-align: center;">
                                        
                                        <!-- Celebration Icon -->
                                        <div style="width: 120px; height: 120px; margin: 0 auto 25px; position: relative;">
                                            <div style="width: 120px; height: 120px; background: linear-gradient(135deg, rgba(16, 185, 129, 0.2) 0%, rgba(251, 191, 36, 0.2) 50%, rgba(16, 185, 129, 0.2) 100%); border-radius: 50%; border: 3px solid rgba(16, 185, 129, 0.5); text-align: center; line-height: 120px;">
                                                <span style="font-size: 60px;">🎉</span>
                                            </div>
                                        </div>
                                        
                                        <!-- Status Badge -->
                                        <div style="display: inline-block; background: linear-gradient(90deg, rgba(16, 185, 129, 0.2), rgba(251, 191, 36, 0.2)); border: 1px solid rgba(16, 185, 129, 0.4); padding: 10px 25px; border-radius: 50px; margin-bottom: 20px;">
                                            <span style="color: #10b981; font-size: 12px; text-transform: uppercase; letter-spacing: 3px; font-weight: 700;">★ JOB OFFER ★</span>
                                        </div>
                                        
                                        <h1 style="color: #ffffff; margin: 0; font-size: 36px; font-weight: 700; letter-spacing: -1px; text-shadow: 0 0 40px rgba(16, 185, 129, 0.4);">
                                            Congratulations!
                                        </h1>
                                        <p style="color: #8892b0; margin: 15px 0 0; font-size: 18px; letter-spacing: 0.5px;">
                                            You've been selected to join our team
                                        </p>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Body Content -->
                    <tr>
                        <td style="background: linear-gradient(180deg, #1a1a2e 0%, #16162a 100%); padding: 0; border: 1px solid rgba(16, 185, 129, 0.1); border-top: none; border-bottom: none;">
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                                <tr>
                                    <td style="padding: 40px;">
                            
                                        <!-- Greeting -->
                                        <p style="font-size: 18px; color: #e6e6e6; margin: 0 0 20px; line-height: 1.6;">
                                            Dear <span style="color: #10b981; font-weight: 600;">{candidate.first_name}</span>,
                                        </p>
                                        
                                        <p style="font-size: 15px; color: #8892b0; margin: 0 0 35px; line-height: 1.8;">
                                            We are thrilled to extend an official offer of employment for the position of 
                                            <span style="color: #fbbf24; font-weight: 600;">{job.title}</span> at {company_name}. 
                                            Your skills, experience, and interview performance impressed our team, and we're excited 
                                            to have you join us!
                                        </p>
                                        
                                        <!-- Offer Details Card -->
                                        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background: linear-gradient(135deg, rgba(15, 15, 26, 0.8) 0%, rgba(26, 26, 46, 0.8) 100%); border-radius: 20px; border: 1px solid rgba(16, 185, 129, 0.2); overflow: hidden;">
                                            <tr>
                                                <td style="padding: 0;">
                                                    
                                                    <!-- Card Header -->
                                                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                                                        <tr>
                                                            <td style="background: linear-gradient(135deg, rgba(16, 185, 129, 0.1) 0%, rgba(251, 191, 36, 0.1) 100%); padding: 20px 30px; border-bottom: 1px solid rgba(16, 185, 129, 0.1); text-align: center;">
                                                                <h3 style="color: #10b981; margin: 0; font-size: 14px; text-transform: uppercase; letter-spacing: 3px; font-weight: 600;">
                                                                    ◈ OFFER DETAILS ◈
                                                                </h3>
                                                            </td>
                                                        </tr>
                                                    </table>
                                                    
                                                    <!-- Offer Details Grid -->
                                                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="padding: 30px;">
                                                        <tr>
                                                            <td>
                                                                <!-- Position -->
                                                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-bottom: 20px;">
                                                                    <tr>
                                                                        <td width="55" style="vertical-align: top;">
                                                                            <div style="width: 45px; height: 45px; background: linear-gradient(135deg, rgba(16, 185, 129, 0.2) 0%, rgba(16, 185, 129, 0.1) 100%); border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 12px; text-align: center; line-height: 45px; font-size: 20px;">
                                                                                💼
                                                                            </div>
                                                                        </td>
                                                                        <td style="vertical-align: middle; padding-left: 15px;">
                                                                            <p style="margin: 0; color: #64748b; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;">Position</p>
                                                                            <p style="margin: 5px 0 0; color: #e6e6e6; font-size: 16px; font-weight: 600;">{job.title}</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                                
                                                                <!-- Department -->
                                                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-bottom: 20px;">
                                                                    <tr>
                                                                        <td width="55" style="vertical-align: top;">
                                                                            <div style="width: 45px; height: 45px; background: linear-gradient(135deg, rgba(139, 92, 246, 0.2) 0%, rgba(139, 92, 246, 0.1) 100%); border: 1px solid rgba(139, 92, 246, 0.3); border-radius: 12px; text-align: center; line-height: 45px; font-size: 20px;">
                                                                                🏢
                                                                            </div>
                                                                        </td>
                                                                        <td style="vertical-align: middle; padding-left: 15px;">
                                                                            <p style="margin: 0; color: #64748b; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;">Department</p>
                                                                            <p style="margin: 5px 0 0; color: #e6e6e6; font-size: 16px; font-weight: 600;">{job.department}</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                                
                                                                <!-- Employment Type -->
                                                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-bottom: 20px;">
                                                                    <tr>
                                                                        <td width="55" style="vertical-align: top;">
                                                                            <div style="width: 45px; height: 45px; background: linear-gradient(135deg, rgba(0, 255, 255, 0.2) 0%, rgba(0, 255, 255, 0.1) 100%); border: 1px solid rgba(0, 255, 255, 0.3); border-radius: 12px; text-align: center; line-height: 45px; font-size: 20px;">
                                                                                📋
                                                                            </div>
                                                                        </td>
                                                                        <td style="vertical-align: middle; padding-left: 15px;">
                                                                            <p style="margin: 0; color: #64748b; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;">Employment Type</p>
                                                                            <p style="margin: 5px 0 0; color: #e6e6e6; font-size: 16px; font-weight: 600;">{job_type_display}</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                                
                                                                <!-- Location -->
                                                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-bottom: 20px;">
                                                                    <tr>
                                                                        <td width="55" style="vertical-align: top;">
                                                                            <div style="width: 45px; height: 45px; background: linear-gradient(135deg, rgba(251, 191, 36, 0.2) 0%, rgba(251, 191, 36, 0.1) 100%); border: 1px solid rgba(251, 191, 36, 0.3); border-radius: 12px; text-align: center; line-height: 45px; font-size: 20px;">
                                                                                📍
                                                                            </div>
                                                                        </td>
                                                                        <td style="vertical-align: middle; padding-left: 15px;">
                                                                            <p style="margin: 0; color: #64748b; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;">Location</p>
                                                                            <p style="margin: 5px 0 0; color: #e6e6e6; font-size: 16px; font-weight: 600;">{job.location}</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                                
                                                                <!-- Compensation - Highlighted -->
                                                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-bottom: 20px; background: linear-gradient(135deg, rgba(16, 185, 129, 0.1) 0%, rgba(251, 191, 36, 0.1) 100%); border-radius: 12px; padding: 15px;">
                                                                    <tr>
                                                                        <td width="55" style="vertical-align: top;">
                                                                            <div style="width: 45px; height: 45px; background: linear-gradient(135deg, rgba(16, 185, 129, 0.3) 0%, rgba(251, 191, 36, 0.3) 100%); border: 1px solid rgba(16, 185, 129, 0.5); border-radius: 12px; text-align: center; line-height: 45px; font-size: 20px;">
                                                                                💰
                                                                            </div>
                                                                        </td>
                                                                        <td style="vertical-align: middle; padding-left: 15px;">
                                                                            <p style="margin: 0; color: #10b981; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px; font-weight: 600;">Compensation</p>
                                                                            <p style="margin: 5px 0 0; color: #fbbf24; font-size: 20px; font-weight: 700;">{salary_range}</p>
                                                                            <p style="margin: 3px 0 0; color: #8892b0; font-size: 12px;">per year</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                                
                                                                <!-- Start Date -->
                                                                <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                                                                    <tr>
                                                                        <td width="55" style="vertical-align: top;">
                                                                            <div style="width: 45px; height: 45px; background: linear-gradient(135deg, rgba(255, 0, 110, 0.2) 0%, rgba(255, 0, 110, 0.1) 100%); border: 1px solid rgba(255, 0, 110, 0.3); border-radius: 12px; text-align: center; line-height: 45px; font-size: 20px;">
                                                                                📅
                                                                            </div>
                                                                        </td>
                                                                        <td style="vertical-align: middle; padding-left: 15px;">
                                                                            <p style="margin: 0; color: #64748b; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;">Proposed Start Date</p>
                                                                            <p style="margin: 5px 0 0; color: #e6e6e6; font-size: 16px; font-weight: 600;">{start_date}</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                            </td>
                                                        </tr>
                                                    </table>
                                                </td>
                                            </tr>
                                        </table>
                                        
                                        {f'''
                                        <!-- Benefits Section -->
                                        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top: 30px;">
                                            <tr>
                                                <td>
                                                    <h3 style="color: #e6e6e6; font-size: 16px; margin: 0 0 15px; font-weight: 600;">
                                                        <span style="color: #10b981;">▸</span> BENEFITS PACKAGE
                                                    </h3>
                                                    <div style="background: linear-gradient(135deg, rgba(16, 185, 129, 0.05) 0%, rgba(16, 185, 129, 0.02) 100%); border: 1px solid rgba(16, 185, 129, 0.1); border-radius: 12px; padding: 20px;">
                                                        <p style="color: #8892b0; margin: 0; font-size: 14px; line-height: 1.8;">
                                                            {job.benefits}
                                                        </p>
                                                    </div>
                                                </td>
                                            </tr>
                                        </table>
                                        ''' if job.benefits else ''}
                                        
                                        <!-- Next Steps Section -->
                                        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top: 35px;">
                                            <tr>
                                                <td>
                                                    <h3 style="color: #e6e6e6; font-size: 16px; margin: 0 0 20px; font-weight: 600;">
                                                        <span style="color: #fbbf24;">▸</span> NEXT STEPS
                                                    </h3>
                                                    
                                                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background: linear-gradient(135deg, rgba(251, 191, 36, 0.05) 0%, rgba(16, 185, 129, 0.05) 100%); border: 1px solid rgba(251, 191, 36, 0.15); border-radius: 16px;">
                                                        <tr>
                                                            <td style="padding: 20px 25px; border-bottom: 1px solid rgba(251, 191, 36, 0.1);">
                                                                <table role="presentation" cellspacing="0" cellpadding="0">
                                                                    <tr>
                                                                        <td width="35" style="vertical-align: top;">
                                                                            <div style="width: 28px; height: 28px; background: linear-gradient(135deg, #10b981, #059669); border-radius: 50%; text-align: center; line-height: 28px; color: white; font-size: 14px; font-weight: 700;">1</div>
                                                                        </td>
                                                                        <td style="padding-left: 12px;">
                                                                            <p style="color: #e6e6e6; margin: 0; font-size: 15px; font-weight: 600;">Review this offer carefully</p>
                                                                            <p style="color: #8892b0; margin: 5px 0 0; font-size: 13px;">Take your time to review all the details</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                            </td>
                                                        </tr>
                                                        <tr>
                                                            <td style="padding: 20px 25px; border-bottom: 1px solid rgba(251, 191, 36, 0.1);">
                                                                <table role="presentation" cellspacing="0" cellpadding="0">
                                                                    <tr>
                                                                        <td width="35" style="vertical-align: top;">
                                                                            <div style="width: 28px; height: 28px; background: linear-gradient(135deg, #fbbf24, #f59e0b); border-radius: 50%; text-align: center; line-height: 28px; color: #0a0a0f; font-size: 14px; font-weight: 700;">2</div>
                                                                        </td>
                                                                        <td style="padding-left: 12px;">
                                                                            <p style="color: #e6e6e6; margin: 0; font-size: 15px; font-weight: 600;">Respond by {response_deadline}</p>
                                                                            <p style="color: #8892b0; margin: 5px 0 0; font-size: 13px;">Reply to this email to accept or discuss</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                            </td>
                                                        </tr>
                                                        <tr>
                                                            <td style="padding: 20px 25px; border-bottom: 1px solid rgba(251, 191, 36, 0.1);">
                                                                <table role="presentation" cellspacing="0" cellpadding="0">
                                                                    <tr>
                                                                        <td width="35" style="vertical-align: top;">
                                                                            <div style="width: 28px; height: 28px; background: linear-gradient(135deg, #8b5cf6, #7c3aed); border-radius: 50%; text-align: center; line-height: 28px; color: white; font-size: 14px; font-weight: 700;">3</div>
                                                                        </td>
                                                                        <td style="padding-left: 12px;">
                                                                            <p style="color: #e6e6e6; margin: 0; font-size: 15px; font-weight: 600;">Complete pre-employment paperwork</p>
                                                                            <p style="color: #8892b0; margin: 5px 0 0; font-size: 13px;">We'll send documentation upon acceptance</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                            </td>
                                                        </tr>
                                                        <tr>
                                                            <td style="padding: 20px 25px;">
                                                                <table role="presentation" cellspacing="0" cellpadding="0">
                                                                    <tr>
                                                                        <td width="35" style="vertical-align: top;">
                                                                            <div style="width: 28px; height: 28px; background: linear-gradient(135deg, #00ffff, #06b6d4); border-radius: 50%; text-align: center; line-height: 28px; color: #0a0a0f; font-size: 14px; font-weight: 700;">4</div>
                                                                        </td>
                                                                        <td style="padding-left: 12px;">
                                                                            <p style="color: #e6e6e6; margin: 0; font-size: 15px; font-weight: 600;">Welcome aboard!</p>
                                                                            <p style="color: #8892b0; margin: 5px 0 0; font-size: 13px;">Onboarding details will follow before your start date</p>
                                                                        </td>
                                                                    </tr>
                                                                </table>
                                                            </td>
                                                        </tr>
                                                    </table>
                                                </td>
                                            </tr>
                                        </table>
                                        
                                        <!-- Contact & Questions -->
                                        <p style="font-size: 14px; color: #8892b0; margin: 35px 0 0; text-align: center; line-height: 1.7;">
                                            Questions about this offer? We're here to help!<br>
                                            Simply reply to this email or contact us at 
                                            <a href="mailto:{settings.DEFAULT_FROM_EMAIL}" style="color: #10b981; text-decoration: none;">{settings.DEFAULT_FROM_EMAIL.split('<')[-1].replace('>', '') if '<' in str(settings.DEFAULT_FROM_EMAIL) else settings.DEFAULT_FROM_EMAIL}</a>
                                        </p>
                                        
                                        <!-- Signature -->
                                        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top: 40px; padding-top: 30px; border-top: 1px solid rgba(16, 185, 129, 0.1);">
                                            <tr>
                                                <td>
                                                    <p style="color: #8892b0; margin: 0 0 12px; font-size: 15px;">We look forward to having you on the team!</p>
                                                    <p style="color: #e6e6e6; margin: 0 0 5px; font-weight: 600; font-size: 16px;">The Hiring Team</p>
                                                    <p style="color: #10b981; margin: 0; font-size: 14px;">{company_name}</p>
                                                </td>
                                            </tr>
                                        </table>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%); padding: 30px; border-radius: 0 0 24px 24px; border: 1px solid rgba(16, 185, 129, 0.1); border-top: none; text-align: center;">
                            <p style="color: #64748b; margin: 0 0 15px; font-size: 13px; line-height: 1.6;">
                                This is an automated message from {company_name} Applicant Tracking System.<br>
                                Please do not share this email with others.
                            </p>
                            <p style="color: #475569; margin: 0; font-size: 11px;">
                                © {timezone.now().year} {company_name}. All rights reserved.
                            </p>
                        </td>
                    </tr>
                    
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
"""

        email = EmailMultiAlternatives(
            subject=subject,
            body=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[candidate.email],
        )
        email.attach_alternative(html_message, "text/html")
        email.send(fail_silently=False)
        
        logger.info(f"Offer letter sent to {candidate.email} for {job.title}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send offer letter email: {str(e)}")
        return False