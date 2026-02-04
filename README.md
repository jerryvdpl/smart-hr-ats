# Smart HR ATS - Applicant Tracking System

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Django](https://img.shields.io/badge/Django-6.0.1-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

A modern, full-featured Applicant Tracking System (ATS) built with Django. Streamline your hiring process with intelligent resume parsing, candidate ranking, interview scheduling, and comprehensive analytics.

## 📸 Screenshots

### Login Page
![Login Page](screenshots/login.png)
*Secure authentication with role-based access control*

### Dashboard
![Dashboard](screenshots/dashboard.png)
*Overview of recruitment metrics and recent activities*

### Candidate Ranking (ATS Analysis)
![Candidate Ranking](screenshots/ranking.png)
*AI-powered candidate scoring and ranking system at `/candidates/ats-analyses/`*

## ✨ Features

### Core Features
- **Job Management** - Create, edit, and manage job postings with detailed requirements
- **Candidate Management** - Track candidates through the entire hiring pipeline
- **Application Tracking** - Monitor application status from submission to hire
- **Employee Management** - Convert hired candidates to employees automatically

### Resume Processing
- **Multi-format Support** - Parse PDF and DOCX resume files
- **Intelligent Parsing** - Extract contact info, skills, experience, and education
- **Skill Matching** - Match candidate skills against job requirements
- **ATS Scoring** - Automated candidate ranking based on job fit

### Interview Management
- **Interview Scheduling** - Schedule and manage interviews with calendar integration
- **Feedback Collection** - Structured interviewer feedback forms
- **Recommendation System** - Automated offer letter trigger on positive feedback

### Analytics & Reporting
- **Recruitment Dashboard** - Visual metrics on hiring pipeline
- **Time-to-Hire Analytics** - Track recruitment efficiency
- **Source Analysis** - Identify best candidate sources
- **Export Reports** - Generate PDF/Excel reports

### Candidate Portal
- **Self-Service Portal** - Candidates can apply and track applications
- **Resume Checker** - ATS compatibility check before applying
- **Job Matching** - Smart job recommendations based on skills

### Security & Access Control
- **Role-Based Access** - Admin, HR, Recruiter, Hiring Manager, Interviewer roles
- **Permission System** - Granular permission controls
- **Audit Logging** - Track all system changes
- **Secure Authentication** - Password hashing and session management

## 🛠️ Tech Stack

- **Backend**: Django 6.0.1, Django REST Framework
- **Database**: SQLite (development), PostgreSQL (production ready)
- **Frontend**: Bootstrap 5, Font Awesome, Chart.js
- **Resume Parsing**: PyPDF2, pdfplumber, python-docx
- **Email**: SMTP (Gmail compatible)

## 📋 Requirements

```
Python 3.10+
Django 6.0.1
djangorestframework
PyPDF2
pdfplumber
python-docx
Pillow
```

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/smart_hr_ats.git
cd smart_hr_ats
```

### 2. Create Virtual Environment
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment
Create a `.env` file in the project root:
```env
SECRET_KEY=your-secret-key-here
DEBUG=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

### 5. Run Migrations
```bash
python manage.py migrate
```

### 6. Create Superuser
```bash
python manage.py createsuperuser
```

### 7. Initialize Default Data
```bash
python create_defaults.py
```

### 8. Run Development Server
```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000` to access the application.

## 📁 Project Structure

```
smart_hr_ats/
├── accounts/           # User authentication & permissions
│   ├── models.py       # Custom User model with roles
│   ├── permissions.py  # RBAC permission decorators
│   └── views.py        # Auth views (login, register, profile)
│
├── candidates/         # Candidate & application management
│   ├── models.py       # Candidate, Application, Interview models
│   ├── views.py        # CRUD views for candidates
│   ├── email_service.py # Email notifications (offer letters, etc.)
│   └── api_views.py    # REST API endpoints
│
├── jobs/               # Job posting management
│   ├── models.py       # Job, Skill models
│   ├── views.py        # Job CRUD operations
│   └── api_views.py    # REST API for jobs
│
├── resumes/            # Resume processing
│   ├── services.py     # Text extraction & parsing
│   ├── scoring.py      # Candidate scoring algorithms
│   └── skill_taxonomy.py # Skill matching & categorization
│
├── analytics_app/      # Reporting & analytics
│   ├── services.py     # Analytics calculations
│   └── views.py        # Dashboard & report views
│
├── core/               # System settings & utilities
│   ├── models.py       # Department, Company, Employee models
│   └── views.py        # Settings & employee management
│
├── templates/          # HTML templates
│   ├── base.html       # Base template with navigation
│   ├── accounts/       # Auth templates
│   ├── candidates/     # Candidate management templates
│   ├── jobs/           # Job templates
│   └── analytics/      # Dashboard & report templates
│
├── static/             # CSS, JS, images
├── media/              # Uploaded files (resumes, avatars)
└── smart_hr_ats/       # Django project settings
```

## 👥 User Roles

| Role | Permissions |
|------|-------------|
| **Admin** | Full system access, user management, settings |
| **HR** | Job management, candidate management, reports |
| **Recruiter** | Job posting, candidate sourcing, screening |
| **Hiring Manager** | Review candidates, interview feedback, hiring decisions |
| **Interviewer** | View assigned interviews, submit feedback |

## 🔄 Hiring Workflow

```
1. Job Creation → 2. Applications Received → 3. Resume Screening
                                                    ↓
6. Offer Letter ← 5. Interview Feedback ← 4. Interview Scheduled
        ↓
7. Candidate Hired → 8. Employee Created (Auto)
```

## 📧 Email Notifications

The system sends automated emails for:
- **Application Received** - Confirmation to candidates
- **Interview Scheduled** - Interview details to candidates
- **Offer Letter** - Triggered on positive interview feedback
- **Status Updates** - Application status changes

Configure SMTP in `settings.py`:
```python
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your-email@gmail.com'
EMAIL_HOST_PASSWORD = 'your-app-password'
```

## 🔌 API Endpoints

### Jobs API
- `GET /api/jobs/` - List all jobs
- `POST /api/jobs/` - Create job
- `GET /api/jobs/<id>/` - Job details
- `PUT /api/jobs/<id>/` - Update job

### Candidates API
- `GET /api/candidates/` - List candidates
- `POST /api/applications/` - Submit application
- `GET /api/applications/<id>/` - Application details

### Analytics API
- `GET /api/analytics/dashboard/` - Dashboard metrics
- `GET /api/analytics/reports/` - Generate reports

## 🧪 Testing

```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test candidates
python manage.py test jobs
```

## 🔧 Configuration

### Database (PostgreSQL)
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'smart_hr_ats',
        'USER': 'your_user',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### Static Files (Production)
```bash
python manage.py collectstatic
```

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📞 Support

For support, email support@smarthrats.com or open an issue on GitHub.

---

**Built with ❤️ using Django**
