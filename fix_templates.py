#!/usr/bin/env python
"""Script to fix all Django templates with proper formatting."""

import os

BASE_DIR = r'e:\PythonProject\smart_hr_ats\templates'

templates = {
    'base.html': '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}Smart HR ATS{% endblock %}</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: linear-gradient(135deg, #f5f7fa 0%, #e4e8ec 100%);
            min-height: 100vh;
            color: #1a202c;
        }
        
        /* Sidebar */
        .sidebar {
            position: fixed;
            left: 0;
            top: 0;
            width: 260px;
            height: 100vh;
            background: linear-gradient(180deg, #1e1e2d 0%, #1a1a27 100%);
            padding: 1.5rem;
            z-index: 1000;
            overflow-y: auto;
        }
        
        .sidebar-brand {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            color: white;
            font-size: 1.4rem;
            font-weight: 700;
            text-decoration: none;
            padding: 0.5rem 0 1.5rem;
            border-bottom: 1px solid rgba(255,255,255,0.1);
            margin-bottom: 1.5rem;
        }
        
        .sidebar-brand i {
            font-size: 1.8rem;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        
        .nav-section {
            margin-bottom: 1.5rem;
        }
        
        .nav-section-title {
            color: #6b7280;
            font-size: 0.7rem;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            padding: 0.5rem 0.75rem;
            font-weight: 600;
        }
        
        .nav-item {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            color: #9ca3af;
            text-decoration: none;
            padding: 0.75rem 1rem;
            border-radius: 8px;
            margin-bottom: 0.25rem;
            transition: all 0.2s ease;
            font-size: 0.95rem;
        }
        
        .nav-item:hover, .nav-item.active {
            background: rgba(102, 126, 234, 0.15);
            color: #667eea;
        }
        
        .nav-item i {
            width: 20px;
            text-align: center;
            font-size: 1rem;
        }
        
        /* Main Content */
        .main-content {
            margin-left: 260px;
            min-height: 100vh;
        }
        
        /* Top Header */
        .top-header {
            background: white;
            padding: 1rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 1px 3px rgba(0,0,0,0.08);
            position: sticky;
            top: 0;
            z-index: 100;
        }
        
        .search-box {
            display: flex;
            align-items: center;
            background: #f3f4f6;
            border-radius: 10px;
            padding: 0.5rem 1rem;
            width: 300px;
        }
        
        .search-box i {
            color: #9ca3af;
            margin-right: 0.5rem;
        }
        
        .search-box input {
            border: none;
            background: transparent;
            outline: none;
            width: 100%;
            font-size: 0.9rem;
        }
        
        .header-actions {
            display: flex;
            align-items: center;
            gap: 1.5rem;
        }
        
        .header-icon {
            width: 40px;
            height: 40px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: #f3f4f6;
            border-radius: 10px;
            color: #6b7280;
            cursor: pointer;
            transition: all 0.2s;
            text-decoration: none;
        }
        
        .header-icon:hover {
            background: #e5e7eb;
            color: #374151;
        }
        
        .user-menu {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            padding: 0.5rem;
            border-radius: 10px;
            cursor: pointer;
        }
        
        .user-avatar {
            width: 40px;
            height: 40px;
            border-radius: 10px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: 600;
        }
        
        .user-info {
            text-align: left;
        }
        
        .user-name {
            font-weight: 600;
            font-size: 0.9rem;
            color: #1a202c;
        }
        
        .user-role {
            font-size: 0.75rem;
            color: #6b7280;
        }
        
        /* Content Area */
        .content-area {
            padding: 2rem;
        }
        
        .page-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 2rem;
        }
        
        .page-title {
            font-size: 1.75rem;
            font-weight: 700;
            color: #1a202c;
        }
        
        .page-subtitle {
            color: #6b7280;
            font-size: 0.9rem;
            margin-top: 0.25rem;
        }
        
        /* Buttons */
        .btn {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.65rem 1.25rem;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            text-decoration: none;
            font-size: 0.9rem;
            font-weight: 500;
            transition: all 0.2s ease;
        }
        
        .btn-primary {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.35);
        }
        
        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.45);
        }
        
        .btn-success {
            background: linear-gradient(135deg, #10b981 0%, #059669 100%);
            color: white;
        }
        
        .btn-danger {
            background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
            color: white;
        }
        
        .btn-secondary {
            background: #f3f4f6;
            color: #374151;
        }
        
        .btn-secondary:hover {
            background: #e5e7eb;
        }
        
        .btn-sm {
            padding: 0.4rem 0.75rem;
            font-size: 0.8rem;
        }
        
        /* Cards */
        .card {
            background: white;
            border-radius: 16px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
            overflow: hidden;
            margin-bottom: 1.5rem;
        }
        
        .card-header {
            padding: 1.25rem 1.5rem;
            font-weight: 600;
            font-size: 1rem;
            color: #1a202c;
            border-bottom: 1px solid #f3f4f6;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .card-body {
            padding: 1.5rem;
        }
        
        /* Stats Grid */
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }
        
        .stat-card {
            background: white;
            padding: 1.5rem;
            border-radius: 16px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
            display: flex;
            align-items: center;
            gap: 1rem;
        }
        
        .stat-icon {
            width: 60px;
            height: 60px;
            border-radius: 14px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5rem;
        }
        
        .stat-icon.blue { background: rgba(102, 126, 234, 0.15); color: #667eea; }
        .stat-icon.green { background: rgba(16, 185, 129, 0.15); color: #10b981; }
        .stat-icon.purple { background: rgba(139, 92, 246, 0.15); color: #8b5cf6; }
        .stat-icon.orange { background: rgba(249, 115, 22, 0.15); color: #f97316; }
        
        .stat-details {
            flex: 1;
        }
        
        .stat-value {
            font-size: 1.75rem;
            font-weight: 700;
            color: #1a202c;
        }
        
        .stat-label {
            color: #6b7280;
            font-size: 0.85rem;
            margin-top: 0.25rem;
        }
        
        /* Tables */
        .table {
            width: 100%;
            border-collapse: collapse;
        }
        
        .table th {
            padding: 1rem 1.5rem;
            text-align: left;
            font-weight: 600;
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            color: #6b7280;
            background: #f9fafb;
            border-bottom: 1px solid #e5e7eb;
        }
        
        .table td {
            padding: 1rem 1.5rem;
            border-bottom: 1px solid #f3f4f6;
            font-size: 0.9rem;
        }
        
        .table tbody tr:hover {
            background: #f9fafb;
        }
        
        .table a {
            color: #667eea;
            text-decoration: none;
            font-weight: 500;
        }
        
        .table a:hover {
            text-decoration: underline;
        }
        
        /* Badges */
        .badge {
            display: inline-flex;
            align-items: center;
            padding: 0.35rem 0.75rem;
            border-radius: 6px;
            font-size: 0.75rem;
            font-weight: 600;
        }
        
        .badge-success { background: #d1fae5; color: #065f46; }
        .badge-warning { background: #fef3c7; color: #92400e; }
        .badge-danger { background: #fee2e2; color: #991b1b; }
        .badge-info { background: #dbeafe; color: #1e40af; }
        .badge-secondary { background: #f3f4f6; color: #374151; }
        
        /* Forms */
        .form-group {
            margin-bottom: 1.25rem;
        }
        
        .form-group label {
            display: block;
            margin-bottom: 0.5rem;
            font-weight: 500;
            color: #374151;
            font-size: 0.9rem;
        }
        
        .form-control {
            width: 100%;
            padding: 0.75rem 1rem;
            border: 2px solid #e5e7eb;
            border-radius: 10px;
            font-size: 0.95rem;
            transition: all 0.2s;
        }
        
        .form-control:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.1);
        }
        
        textarea.form-control {
            min-height: 120px;
            resize: vertical;
        }
        
        select.form-control {
            appearance: none;
            background-image: url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 20 20'%3e%3cpath stroke='%236b7280' stroke-linecap='round' stroke-linejoin='round' stroke-width='1.5' d='M6 8l4 4 4-4'/%3e%3c/svg%3e");
            background-position: right 0.75rem center;
            background-repeat: no-repeat;
            background-size: 1.5em 1.5em;
            padding-right: 2.5rem;
        }
        
        .form-actions {
            display: flex;
            gap: 1rem;
            margin-top: 1.5rem;
            padding-top: 1.5rem;
            border-top: 1px solid #e5e7eb;
        }
        
        /* Alerts */
        .alert {
            padding: 1rem 1.25rem;
            border-radius: 10px;
            margin-bottom: 1.5rem;
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }
        
        .alert-success { background: #d1fae5; color: #065f46; }
        .alert-error { background: #fee2e2; color: #991b1b; }
        .alert-warning { background: #fef3c7; color: #92400e; }
        .alert-info { background: #dbeafe; color: #1e40af; }
        
        /* Empty State */
        .empty-state {
            text-align: center;
            padding: 3rem;
            color: #6b7280;
        }
        
        .empty-state i {
            font-size: 3rem;
            margin-bottom: 1rem;
            color: #d1d5db;
        }
        
        .empty-state h3 {
            margin-bottom: 0.5rem;
            color: #374151;
        }
        
        /* Quick Actions */
        .quick-actions {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-bottom: 2rem;
        }
        
        .quick-action-card {
            background: white;
            border-radius: 12px;
            padding: 1.25rem;
            display: flex;
            align-items: center;
            gap: 1rem;
            text-decoration: none;
            color: #1a202c;
            transition: all 0.2s;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        }
        
        .quick-action-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 8px 25px rgba(0,0,0,0.1);
        }
        
        .quick-action-icon {
            width: 45px;
            height: 45px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.25rem;
        }
        
        /* Pagination */
        .pagination {
            display: flex;
            justify-content: center;
            gap: 0.5rem;
            margin-top: 1.5rem;
        }
        
        .pagination a, .pagination span {
            padding: 0.5rem 1rem;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            text-decoration: none;
            color: #374151;
            font-size: 0.9rem;
        }
        
        .pagination a:hover {
            background: #f3f4f6;
        }
        
        .pagination .current {
            background: #667eea;
            color: white;
            border-color: #667eea;
        }
        
        /* Grid layouts */
        .grid-2 {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 1.5rem;
        }
        
        @media (max-width: 1024px) {
            .grid-2 { grid-template-columns: 1fr; }
        }
        
        @media (max-width: 768px) {
            .sidebar { display: none; }
            .main-content { margin-left: 0; }
        }
    </style>
</head>
<body>
    {% if user.is_authenticated %}
    <aside class="sidebar">
        <a href="/" class="sidebar-brand">
            <i class="fas fa-users-cog"></i>
            <span>Smart HR ATS</span>
        </a>
        
        <div class="nav-section">
            <div class="nav-section-title">Main Menu</div>
            <a href="{% url 'home' %}" class="nav-item">
                <i class="fas fa-home"></i>
                <span>Dashboard</span>
            </a>
            <a href="{% url 'job_list' %}" class="nav-item">
                <i class="fas fa-briefcase"></i>
                <span>Jobs</span>
            </a>
            <a href="{% url 'candidate_list' %}" class="nav-item">
                <i class="fas fa-user-tie"></i>
                <span>Candidates</span>
            </a>
            <a href="{% url 'application_list' %}" class="nav-item">
                <i class="fas fa-file-alt"></i>
                <span>Applications</span>
            </a>
            <a href="{% url 'resume_list' %}" class="nav-item">
                <i class="fas fa-file-pdf"></i>
                <span>Resumes</span>
            </a>
        </div>
        
        <div class="nav-section">
            <div class="nav-section-title">Analytics</div>
            <a href="{% url 'analytics_dashboard' %}" class="nav-item">
                <i class="fas fa-chart-bar"></i>
                <span>Reports</span>
            </a>
        </div>
        
        {% if user.role == 'ADMIN' %}
        <div class="nav-section">
            <div class="nav-section-title">Administration</div>
            <a href="{% url 'user_list' %}" class="nav-item">
                <i class="fas fa-users"></i>
                <span>Manage Users</span>
            </a>
        </div>
        {% endif %}
    </aside>
    
    <main class="main-content">
        <header class="top-header">
            <div class="search-box">
                <i class="fas fa-search"></i>
                <input type="text" placeholder="Search...">
            </div>
            
            <div class="header-actions">
                <a href="#" class="header-icon" title="Notifications">
                    <i class="fas fa-bell"></i>
                </a>
                <div class="user-menu">
                    <div class="user-avatar">{{ user.username|slice:":1"|upper }}</div>
                    <div class="user-info">
                        <div class="user-name">{{ user.username }}</div>
                        <div class="user-role">{{ user.role }}</div>
                    </div>
                </div>
                <a href="{% url 'logout' %}" class="header-icon" title="Logout">
                    <i class="fas fa-sign-out-alt"></i>
                </a>
            </div>
        </header>
        
        <div class="content-area">
            {% if messages %}
                {% for message in messages %}
                <div class="alert alert-{{ message.tags }}">
                    <i class="fas fa-info-circle"></i>
                    {{ message }}
                </div>
                {% endfor %}
            {% endif %}
            
            {% block content %}{% endblock %}
        </div>
    </main>
    {% else %}
    <div class="content-area" style="margin-left: 0; display: flex; align-items: center; justify-content: center; min-height: 100vh;">
        {% block login_content %}{% endblock %}
    </div>
    {% endif %}
</body>
</html>
''',
    'accounts/admin_dashboard.html': '''{% extends 'base.html' %}

{% block title %}Admin Dashboard - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <div>
        <h1 class="page-title">Welcome back, {{ user.username }}!</h1>
        <p class="page-subtitle">Here's what's happening with your recruitment today.</p>
    </div>
    <a href="{% url 'user_list' %}" class="btn btn-primary">
        <i class="fas fa-users-cog"></i> Manage Users
    </a>
</div>

<div class="stats-grid">
    <div class="stat-card">
        <div class="stat-icon blue">
            <i class="fas fa-briefcase"></i>
        </div>
        <div class="stat-details">
            <div class="stat-value">{{ total_jobs }}</div>
            <div class="stat-label">Total Jobs</div>
        </div>
    </div>
    <div class="stat-card">
        <div class="stat-icon green">
            <i class="fas fa-door-open"></i>
        </div>
        <div class="stat-details">
            <div class="stat-value">{{ open_jobs }}</div>
            <div class="stat-label">Open Positions</div>
        </div>
    </div>
    <div class="stat-card">
        <div class="stat-icon purple">
            <i class="fas fa-user-tie"></i>
        </div>
        <div class="stat-details">
            <div class="stat-value">{{ total_candidates }}</div>
            <div class="stat-label">Total Candidates</div>
        </div>
    </div>
    <div class="stat-card">
        <div class="stat-icon orange">
            <i class="fas fa-file-alt"></i>
        </div>
        <div class="stat-details">
            <div class="stat-value">{{ total_applications }}</div>
            <div class="stat-label">Applications</div>
        </div>
    </div>
</div>

<div class="quick-actions">
    <a href="{% url 'job_create' %}" class="quick-action-card">
        <div class="quick-action-icon" style="background: rgba(102, 126, 234, 0.15); color: #667eea;">
            <i class="fas fa-plus"></i>
        </div>
        <div>
            <strong>Post New Job</strong>
            <p style="color: #6b7280; font-size: 0.8rem; margin: 0;">Create a job listing</p>
        </div>
    </a>
    <a href="{% url 'candidate_create' %}" class="quick-action-card">
        <div class="quick-action-icon" style="background: rgba(16, 185, 129, 0.15); color: #10b981;">
            <i class="fas fa-user-plus"></i>
        </div>
        <div>
            <strong>Add Candidate</strong>
            <p style="color: #6b7280; font-size: 0.8rem; margin: 0;">Register new candidate</p>
        </div>
    </a>
    <a href="{% url 'resume_upload' %}" class="quick-action-card">
        <div class="quick-action-icon" style="background: rgba(139, 92, 246, 0.15); color: #8b5cf6;">
            <i class="fas fa-upload"></i>
        </div>
        <div>
            <strong>Upload Resume</strong>
            <p style="color: #6b7280; font-size: 0.8rem; margin: 0;">Add a new resume</p>
        </div>
    </a>
    <a href="{% url 'analytics_dashboard' %}" class="quick-action-card">
        <div class="quick-action-icon" style="background: rgba(249, 115, 22, 0.15); color: #f97316;">
            <i class="fas fa-chart-line"></i>
        </div>
        <div>
            <strong>View Analytics</strong>
            <p style="color: #6b7280; font-size: 0.8rem; margin: 0;">Check reports</p>
        </div>
    </a>
</div>

<div class="grid-2">
    <div class="card">
        <div class="card-header">
            <span><i class="fas fa-briefcase" style="margin-right: 0.5rem; color: #667eea;"></i> Recent Jobs</span>
            <a href="{% url 'job_list' %}" class="btn btn-sm btn-secondary">View All</a>
        </div>
        {% if recent_jobs %}
        <table class="table">
            <thead>
                <tr>
                    <th>Title</th>
                    <th>Status</th>
                    <th>Date</th>
                </tr>
            </thead>
            <tbody>
                {% for job in recent_jobs %}
                <tr>
                    <td><a href="{% url 'job_detail' job.pk %}">{{ job.title }}</a></td>
                    <td>
                        {% if job.status == 'OPEN' %}
                            <span class="badge badge-success">Open</span>
                        {% elif job.status == 'CLOSED' %}
                            <span class="badge badge-danger">Closed</span>
                        {% else %}
                            <span class="badge badge-secondary">Draft</span>
                        {% endif %}
                    </td>
                    <td>{{ job.created_at|date:"M d" }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
        {% else %}
        <div class="empty-state">
            <i class="fas fa-briefcase"></i>
            <h3>No jobs yet</h3>
            <p>Create your first job posting</p>
        </div>
        {% endif %}
    </div>
    
    <div class="card">
        <div class="card-header">
            <span><i class="fas fa-file-alt" style="margin-right: 0.5rem; color: #8b5cf6;"></i> Recent Applications</span>
            <a href="{% url 'application_list' %}" class="btn btn-sm btn-secondary">View All</a>
        </div>
        {% if recent_applications %}
        <table class="table">
            <thead>
                <tr>
                    <th>Candidate</th>
                    <th>Job</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
                {% for app in recent_applications %}
                <tr>
                    <td><a href="{% url 'candidate_detail' app.candidate.pk %}">{{ app.candidate.full_name }}</a></td>
                    <td>{{ app.job.title|truncatechars:20 }}</td>
                    <td>
                        {% if app.status == 'NEW' %}
                            <span class="badge badge-info">New</span>
                        {% elif app.status == 'HIRED' %}
                            <span class="badge badge-success">Hired</span>
                        {% elif app.status == 'REJECTED' %}
                            <span class="badge badge-danger">Rejected</span>
                        {% else %}
                            <span class="badge badge-warning">{{ app.status }}</span>
                        {% endif %}
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
        {% else %}
        <div class="empty-state">
            <i class="fas fa-file-alt"></i>
            <h3>No applications yet</h3>
            <p>Applications will appear here</p>
        </div>
        {% endif %}
    </div>
</div>
{% endblock %}
''',
    'accounts/hr_dashboard.html': '''{% extends 'base.html' %}

{% block title %}HR Dashboard - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <div>
        <h1 class="page-title">Welcome back, {{ user.username }}!</h1>
        <p class="page-subtitle">Your recruitment overview for today.</p>
    </div>
</div>

<div class="stats-grid">
    <div class="stat-card">
        <div class="stat-icon green">
            <i class="fas fa-door-open"></i>
        </div>
        <div class="stat-details">
            <div class="stat-value">{{ open_jobs }}</div>
            <div class="stat-label">Open Positions</div>
        </div>
    </div>
    <div class="stat-card">
        <div class="stat-icon orange">
            <i class="fas fa-hourglass-half"></i>
        </div>
        <div class="stat-details">
            <div class="stat-value">{{ pending_applications }}</div>
            <div class="stat-label">Pending Review</div>
        </div>
    </div>
</div>

<div class="quick-actions">
    <a href="{% url 'job_create' %}" class="quick-action-card">
        <div class="quick-action-icon" style="background: rgba(102, 126, 234, 0.15); color: #667eea;">
            <i class="fas fa-plus"></i>
        </div>
        <div>
            <strong>Post New Job</strong>
            <p style="color: #6b7280; font-size: 0.8rem; margin: 0;">Create a job listing</p>
        </div>
    </a>
    <a href="{% url 'candidate_create' %}" class="quick-action-card">
        <div class="quick-action-icon" style="background: rgba(16, 185, 129, 0.15); color: #10b981;">
            <i class="fas fa-user-plus"></i>
        </div>
        <div>
            <strong>Add Candidate</strong>
            <p style="color: #6b7280; font-size: 0.8rem; margin: 0;">Register new candidate</p>
        </div>
    </a>
    <a href="{% url 'application_list' %}" class="quick-action-card">
        <div class="quick-action-icon" style="background: rgba(249, 115, 22, 0.15); color: #f97316;">
            <i class="fas fa-tasks"></i>
        </div>
        <div>
            <strong>Review Applications</strong>
            <p style="color: #6b7280; font-size: 0.8rem; margin: 0;">Process pending apps</p>
        </div>
    </a>
</div>

<div class="card">
    <div class="card-header">
        <span><i class="fas fa-file-alt" style="margin-right: 0.5rem; color: #667eea;"></i> Recent Applications</span>
        <a href="{% url 'application_list' %}" class="btn btn-sm btn-secondary">View All</a>
    </div>
    {% if recent_applications %}
    <table class="table">
        <thead>
            <tr>
                <th>Candidate</th>
                <th>Job</th>
                <th>Status</th>
                <th>Applied</th>
            </tr>
        </thead>
        <tbody>
            {% for app in recent_applications %}
            <tr>
                <td><a href="{% url 'candidate_detail' app.candidate.pk %}">{{ app.candidate.full_name }}</a></td>
                <td>{{ app.job.title }}</td>
                <td>
                    {% if app.status == 'NEW' %}
                        <span class="badge badge-info">New</span>
                    {% elif app.status == 'HIRED' %}
                        <span class="badge badge-success">Hired</span>
                    {% elif app.status == 'REJECTED' %}
                        <span class="badge badge-danger">Rejected</span>
                    {% else %}
                        <span class="badge badge-warning">{{ app.status }}</span>
                    {% endif %}
                </td>
                <td>{{ app.applied_at|date:"M d, Y" }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
    {% else %}
    <div class="empty-state">
        <i class="fas fa-file-alt"></i>
        <h3>No applications yet</h3>
        <p>Applications will appear here when candidates apply</p>
    </div>
    {% endif %}
</div>
{% endblock %}
''',
    'accounts/login.html': '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Login - Smart HR ATS</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        
        body {
            font-family: 'Inter', sans-serif;
            min-height: 100vh;
            display: flex;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
        
        .login-container {
            display: flex;
            width: 100%;
            min-height: 100vh;
        }
        
        .login-left {
            flex: 1;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            padding: 3rem;
            color: white;
        }
        
        .login-left h1 {
            font-size: 3rem;
            margin-bottom: 1rem;
        }
        
        .login-left p {
            font-size: 1.2rem;
            opacity: 0.9;
            max-width: 400px;
            text-align: center;
        }
        
        .login-left i {
            font-size: 5rem;
            margin-bottom: 2rem;
            opacity: 0.9;
        }
        
        .login-right {
            width: 500px;
            background: white;
            display: flex;
            flex-direction: column;
            justify-content: center;
            padding: 3rem;
        }
        
        .login-form h2 {
            font-size: 1.75rem;
            margin-bottom: 0.5rem;
            color: #1a202c;
        }
        
        .login-form p {
            color: #6b7280;
            margin-bottom: 2rem;
        }
        
        .form-group {
            margin-bottom: 1.5rem;
        }
        
        .form-group label {
            display: block;
            margin-bottom: 0.5rem;
            font-weight: 500;
            color: #374151;
        }
        
        .form-group input {
            width: 100%;
            padding: 0.875rem 1rem;
            border: 2px solid #e5e7eb;
            border-radius: 10px;
            font-size: 1rem;
            transition: all 0.2s;
        }
        
        .form-group input:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.1);
        }
        
        .btn-login {
            width: 100%;
            padding: 1rem;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .btn-login:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4);
        }
        
        .error-message {
            background: #fee2e2;
            color: #991b1b;
            padding: 1rem;
            border-radius: 10px;
            margin-bottom: 1.5rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        @media (max-width: 900px) {
            .login-left { display: none; }
            .login-right { width: 100%; }
        }
    </style>
</head>
<body>
    <div class="login-container">
        <div class="login-left">
            <i class="fas fa-users-cog"></i>
            <h1>Smart HR ATS</h1>
            <p>Streamline your recruitment process with our powerful applicant tracking system</p>
        </div>
        <div class="login-right">
            <div class="login-form">
                <h2>Welcome back!</h2>
                <p>Please enter your credentials to continue</p>
                
                {% if error %}
                <div class="error-message">
                    <i class="fas fa-exclamation-circle"></i>
                    {{ error }}
                </div>
                {% endif %}
                
                <form method="post">
                    {% csrf_token %}
                    <div class="form-group">
                        <label for="username">Username</label>
                        <input type="text" id="username" name="username" required placeholder="Enter your username">
                    </div>
                    <div class="form-group">
                        <label for="password">Password</label>
                        <input type="password" id="password" name="password" required placeholder="Enter your password">
                    </div>
                    <button type="submit" class="btn-login">
                        <i class="fas fa-sign-in-alt"></i> Sign In
                    </button>
                </form>
            </div>
        </div>
    </div>
</body>
</html>
''',
    'jobs/job_detail.html': '''{% extends 'base.html' %}

{% block title %}{{ job.title }} - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">{{ job.title }}</h1>
    <div>
        <a href="{% url 'job_update' job.pk %}" class="btn btn-secondary">Edit</a>
        <a href="{% url 'job_delete' job.pk %}" class="btn btn-danger">Delete</a>
    </div>
</div>

<div class="card">
    <div class="card-header">Job Details</div>
    <table class="table">
        <tr>
            <th style="width: 200px;">Status</th>
            <td>
                {% if job.status == 'OPEN' %}
                    <span class="badge badge-success">Open</span>
                {% elif job.status == 'CLOSED' %}
                    <span class="badge badge-danger">Closed</span>
                {% else %}
                    <span class="badge badge-secondary">Draft</span>
                {% endif %}
            </td>
        </tr>
        <tr>
            <th>Department</th>
            <td>{{ job.department|default:"-" }}</td>
        </tr>
        <tr>
            <th>Location</th>
            <td>{{ job.location|default:"-" }}</td>
        </tr>
        <tr>
            <th>Salary Range</th>
            <td>{{ job.salary_min|default:"" }} - {{ job.salary_max|default:"" }}</td>
        </tr>
        <tr>
            <th>Created</th>
            <td>{{ job.created_at|date:"M d, Y" }}</td>
        </tr>
    </table>
</div>

<div class="card" style="margin-top: 1.5rem;">
    <div class="card-header">Description</div>
    <div style="padding: 1rem;">
        {{ job.description|linebreaks }}
    </div>
</div>

<div class="card" style="margin-top: 1.5rem;">
    <div class="card-header">Requirements</div>
    <div style="padding: 1rem;">
        {{ job.requirements|linebreaks }}
    </div>
</div>

<div class="card" style="margin-top: 1.5rem;">
    <div class="card-header">Applications ({{ job.applications.count }})</div>
    {% if job.applications.exists %}
    <table class="table">
        <thead>
            <tr>
                <th>Candidate</th>
                <th>Status</th>
                <th>Applied</th>
            </tr>
        </thead>
        <tbody>
            {% for app in job.applications.all %}
            <tr>
                <td><a href="{% url 'candidate_detail' app.candidate.pk %}">{{ app.candidate.full_name }}</a></td>
                <td>{{ app.status }}</td>
                <td>{{ app.applied_at|date:"M d, Y" }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
    {% else %}
    <div class="empty-state" style="padding: 2rem; text-align: center;">No applications yet</div>
    {% endif %}
</div>

<div style="margin-top: 1.5rem;">
    <a href="{% url 'job_list' %}" class="btn btn-secondary">&larr; Back to Jobs</a>
</div>
{% endblock %}
''',
    'jobs/job_list.html': '''{% extends 'base.html' %}

{% block title %}Jobs - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">Jobs</h1>
    <a href="{% url 'job_create' %}" class="btn btn-primary">+ Create Job</a>
</div>

<div class="card">
    <table class="table">
        <thead>
            <tr>
                <th>Title</th>
                <th>Department</th>
                <th>Location</th>
                <th>Status</th>
                <th>Applications</th>
                <th>Created</th>
                <th>Actions</th>
            </tr>
        </thead>
        <tbody>
            {% for job in jobs %}
            <tr>
                <td><a href="{% url 'job_detail' job.pk %}">{{ job.title }}</a></td>
                <td>{{ job.department }}</td>
                <td>{{ job.location }}</td>
                <td>
                    {% if job.status == 'OPEN' %}
                        <span class="badge badge-success">Open</span>
                    {% elif job.status == 'CLOSED' %}
                        <span class="badge badge-danger">Closed</span>
                    {% else %}
                        <span class="badge badge-secondary">Draft</span>
                    {% endif %}
                </td>
                <td>{{ job.applications.count }}</td>
                <td>{{ job.created_at|date:"M d, Y" }}</td>
                <td>
                    <a href="{% url 'job_update' job.pk %}" class="btn btn-sm btn-secondary">Edit</a>
                    <a href="{% url 'job_delete' job.pk %}" class="btn btn-sm btn-danger">Delete</a>
                </td>
            </tr>
            {% empty %}
            <tr>
                <td colspan="7" class="empty-state">No jobs yet. <a href="{% url 'job_create' %}">Create one</a></td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>
{% endblock %}
''',
    'accounts/user_list.html': '''{% extends 'base.html' %}

{% block title %}Manage Users - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">Manage Users</h1>
    <a href="{% url 'user_create' %}" class="btn btn-primary">+ Add New User</a>
</div>

{% if messages %}
<div class="messages">
    {% for message in messages %}
    <div class="alert alert-{{ message.tags }}">{{ message }}</div>
    {% endfor %}
</div>
{% endif %}

<div class="card">
    <table class="table">
        <thead>
            <tr>
                <th>Username</th>
                <th>Email</th>
                <th>Name</th>
                <th>Role</th>
                <th>Status</th>
                <th>Joined</th>
                <th>Actions</th>
            </tr>
        </thead>
        <tbody>
            {% for user in users %}
            <tr>
                <td><strong>{{ user.username }}</strong></td>
                <td>{{ user.email }}</td>
                <td>{{ user.first_name }} {{ user.last_name }}</td>
                <td>
                    {% if user.role == 'ADMIN' %}
                        <span class="badge badge-danger">Admin</span>
                    {% else %}
                        <span class="badge badge-info">HR</span>
                    {% endif %}
                </td>
                <td>
                    {% if user.is_active %}
                        <span class="badge badge-success">Active</span>
                    {% else %}
                        <span class="badge badge-secondary">Inactive</span>
                    {% endif %}
                </td>
                <td>{{ user.date_joined|date:"M d, Y" }}</td>
                <td>
                    <a href="{% url 'user_edit' user.pk %}" class="btn btn-sm btn-secondary">Edit</a>
                    {% if user != request.user %}
                    <a href="{% url 'user_delete' user.pk %}" class="btn btn-sm btn-danger">Delete</a>
                    {% endif %}
                </td>
            </tr>
            {% empty %}
            <tr>
                <td colspan="7" class="text-center">No users found</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>
{% endblock %}
''',
    'accounts/user_form.html': '''{% extends 'base.html' %}

{% block title %}{% if edit_mode %}Edit User{% else %}Create User{% endif %} - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">{% if edit_mode %}Edit User{% else %}Create New User{% endif %}</h1>
</div>

{% if messages %}
<div class="messages">
    {% for message in messages %}
    <div class="alert alert-{{ message.tags }}">{{ message }}</div>
    {% endfor %}
</div>
{% endif %}

<div class="form-card">
    <div class="form-card-header">
        <i class="fas fa-user-plus"></i>
        <div>
            <h2>{% if edit_mode %}Edit User Details{% else %}New User Information{% endif %}</h2>
            <p>{% if edit_mode %}Update user account settings{% else %}Fill in the details to create a new user{% endif %}</p>
        </div>
    </div>
    <div class="form-card-body">
        <form method="post">
            {% csrf_token %}
            <div class="form-row">
                <div class="form-group">
                    <label for="username">Username <span class="required">*</span></label>
                    <input type="text" name="username" id="username" class="form-control" 
                           value="{{ user_obj.username|default:'' }}" placeholder="Enter username" required>
                </div>
                <div class="form-group">
                    <label for="email">Email <span class="required">*</span></label>
                    <input type="email" name="email" id="email" class="form-control" 
                           value="{{ user_obj.email|default:'' }}" placeholder="user@example.com" required>
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label for="first_name">First Name</label>
                    <input type="text" name="first_name" id="first_name" class="form-control" 
                           value="{{ user_obj.first_name|default:'' }}" placeholder="Enter first name">
                </div>
                <div class="form-group">
                    <label for="last_name">Last Name</label>
                    <input type="text" name="last_name" id="last_name" class="form-control" 
                           value="{{ user_obj.last_name|default:'' }}" placeholder="Enter last name">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label for="password">Password {% if edit_mode %}<span style="font-weight:400;color:#6b7280;">(leave blank to keep current)</span>{% else %}<span class="required">*</span>{% endif %}</label>
                    <input type="password" name="password" id="password" class="form-control" 
                           placeholder="{% if edit_mode %}Enter new password{% else %}Enter password{% endif %}"
                           {% if not edit_mode %}required{% endif %}>
                </div>
                <div class="form-group">
                    <label for="role">Role <span class="required">*</span></label>
                    <select name="role" id="role" class="form-control" required>
                        {% for value, label in roles %}
                        <option value="{{ value }}" {% if user_obj.role == value %}selected{% endif %}>{{ label }}</option>
                        {% endfor %}
                    </select>
                </div>
            </div>
            {% if edit_mode %}
            <div class="form-group">
                <div class="form-check">
                    <input type="checkbox" name="is_active" id="is_active" {% if user_obj.is_active %}checked{% endif %}>
                    <label for="is_active">Account Active</label>
                </div>
            </div>
            {% endif %}
            <div class="form-actions">
                <button type="submit" class="btn btn-primary">
                    <i class="fas fa-save"></i>
                    {% if edit_mode %}Update User{% else %}Create User{% endif %}
                </button>
                <a href="{% url 'user_list' %}" class="btn btn-secondary">Cancel</a>
            </div>
        </form>
    </div>
</div>
{% endblock %}
''',
    'accounts/user_confirm_delete.html': '''{% extends 'base.html' %}

{% block title %}Delete User - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">Delete User</h1>
</div>

<div class="form-card">
    <div class="form-card-body" style="text-align: center; padding: 3rem;">
        <i class="fas fa-exclamation-triangle" style="font-size: 3rem; color: #ef4444; margin-bottom: 1.5rem;"></i>
        <h3 style="margin-bottom: 0.5rem;">Delete User Account</h3>
        <p style="color: #6b7280; margin-bottom: 1.5rem;">
            Are you sure you want to delete <strong>{{ user_obj.username }}</strong>?
        </p>
        <p style="color: #ef4444; font-size: 0.9rem; margin-bottom: 2rem;">This action cannot be undone.</p>
        <form method="post">
            {% csrf_token %}
            <button type="submit" class="btn btn-danger"><i class="fas fa-trash"></i> Yes, Delete</button>
            <a href="{% url 'user_list' %}" class="btn btn-secondary">Cancel</a>
        </form>
    </div>
</div>
{% endblock %}
''',
    'jobs/job_form.html': '''{% extends 'base.html' %}

{% block title %}{% if job %}Edit Job{% else %}Create Job{% endif %} - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">{% if job %}Edit Job{% else %}Create New Job{% endif %}</h1>
</div>

<div class="form-card">
    <div class="form-card-header">
        <i class="fas fa-briefcase"></i>
        <div>
            <h2>{% if job %}Edit Job Details{% else %}New Job Posting{% endif %}</h2>
            <p>{% if job %}Update the job information{% else %}Fill in the details to create a new job opening{% endif %}</p>
        </div>
    </div>
    <div class="form-card-body">
        <form method="post">
            {% csrf_token %}
            <div class="form-group">
                <label for="title">Job Title <span class="required">*</span></label>
                <input type="text" name="title" id="title" class="form-control" 
                       value="{{ job.title|default:'' }}" placeholder="e.g. Senior Software Engineer" required>
            </div>
            
            <div class="form-row">
                <div class="form-group">
                    <label for="department">Department <span class="required">*</span></label>
                    <input type="text" name="department" id="department" class="form-control" 
                           value="{{ job.department|default:'' }}" placeholder="e.g. Engineering" required>
                </div>
                <div class="form-group">
                    <label for="location">Location <span class="required">*</span></label>
                    <input type="text" name="location" id="location" class="form-control" 
                           value="{{ job.location|default:'' }}" placeholder="e.g. New York, NY" required>
                </div>
            </div>
            
            <div class="form-row-3">
                <div class="form-group">
                    <label for="salary_min">Minimum Salary</label>
                    <input type="number" name="salary_min" id="salary_min" class="form-control" 
                           step="0.01" value="{{ job.salary_min|default:'' }}" placeholder="50000">
                    <p class="form-hint">Annual salary in USD</p>
                </div>
                <div class="form-group">
                    <label for="salary_max">Maximum Salary</label>
                    <input type="number" name="salary_max" id="salary_max" class="form-control" 
                           step="0.01" value="{{ job.salary_max|default:'' }}" placeholder="80000">
                    <p class="form-hint">Annual salary in USD</p>
                </div>
                <div class="form-group">
                    <label for="status">Status <span class="required">*</span></label>
                    <select name="status" id="status" class="form-control" required>
                        <option value="DRAFT" {% if job.status == 'DRAFT' %}selected{% endif %}>Draft</option>
                        <option value="OPEN" {% if job.status == 'OPEN' %}selected{% endif %}>Open</option>
                        <option value="CLOSED" {% if job.status == 'CLOSED' %}selected{% endif %}>Closed</option>
                    </select>
                </div>
            </div>
            
            <div class="form-group">
                <label for="description">Job Description <span class="required">*</span></label>
                <textarea name="description" id="description" class="form-control" 
                          placeholder="Describe the role, responsibilities, and what makes this opportunity exciting..." required>{{ job.description|default:'' }}</textarea>
            </div>
            
            <div class="form-group">
                <label for="requirements">Requirements</label>
                <textarea name="requirements" id="requirements" class="form-control" 
                          placeholder="List the skills, experience, and qualifications needed...">{{ job.requirements|default:'' }}</textarea>
            </div>
            
            <div class="form-actions">
                <button type="submit" class="btn btn-primary">
                    <i class="fas fa-save"></i>
                    {% if job %}Update Job{% else %}Create Job{% endif %}
                </button>
                <a href="{% url 'job_list' %}" class="btn btn-secondary">Cancel</a>
            </div>
        </form>
    </div>
</div>
{% endblock %}
''',
    'jobs/job_confirm_delete.html': '''{% extends 'base.html' %}

{% block title %}Delete Job - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">Delete Job</h1>
</div>

<div class="form-card">
    <div class="form-card-body" style="text-align: center; padding: 3rem;">
        <i class="fas fa-exclamation-triangle" style="font-size: 3rem; color: #ef4444; margin-bottom: 1.5rem;"></i>
        <h3 style="margin-bottom: 0.5rem;">Delete Job Posting</h3>
        <p style="color: #6b7280; margin-bottom: 1.5rem;">
            Are you sure you want to delete <strong>{{ job.title }}</strong>?
        </p>
        <p style="color: #ef4444; font-size: 0.9rem; margin-bottom: 2rem;">This will also delete all related applications.</p>
        <form method="post">
            {% csrf_token %}
            <button type="submit" class="btn btn-danger"><i class="fas fa-trash"></i> Yes, Delete</button>
            <a href="{% url 'job_list' %}" class="btn btn-secondary">Cancel</a>
        </form>
    </div>
</div>
{% endblock %}
''',
    'candidates/candidate_form.html': '''{% extends 'base.html' %}

{% block title %}{% if candidate %}Edit Candidate{% else %}Add Candidate{% endif %} - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">{% if candidate %}Edit Candidate{% else %}Add New Candidate{% endif %}</h1>
</div>

<div class="form-card">
    <div class="form-card-header">
        <i class="fas fa-user"></i>
        <div>
            <h2>{% if candidate %}Edit Candidate Details{% else %}New Candidate Information{% endif %}</h2>
            <p>{% if candidate %}Update candidate profile{% else %}Enter the candidate's details{% endif %}</p>
        </div>
    </div>
    <div class="form-card-body">
        <form method="post">
            {% csrf_token %}
            <div class="form-row">
                <div class="form-group">
                    <label for="first_name">First Name <span class="required">*</span></label>
                    <input type="text" name="first_name" id="first_name" class="form-control" 
                           value="{{ candidate.first_name|default:'' }}" placeholder="Enter first name" required>
                </div>
                <div class="form-group">
                    <label for="last_name">Last Name <span class="required">*</span></label>
                    <input type="text" name="last_name" id="last_name" class="form-control" 
                           value="{{ candidate.last_name|default:'' }}" placeholder="Enter last name" required>
                </div>
            </div>
            
            <div class="form-row">
                <div class="form-group">
                    <label for="email">Email <span class="required">*</span></label>
                    <input type="email" name="email" id="email" class="form-control" 
                           value="{{ candidate.email|default:'' }}" placeholder="candidate@example.com" required>
                </div>
                <div class="form-group">
                    <label for="phone">Phone Number</label>
                    <input type="tel" name="phone" id="phone" class="form-control" 
                           value="{{ candidate.phone|default:'' }}" placeholder="+1 (555) 000-0000">
                </div>
            </div>
            
            <div class="form-group">
                <label for="linkedin_url">LinkedIn Profile</label>
                <input type="url" name="linkedin_url" id="linkedin_url" class="form-control" 
                       value="{{ candidate.linkedin_url|default:'' }}" placeholder="https://linkedin.com/in/username">
                <p class="form-hint">Paste the full LinkedIn profile URL</p>
            </div>
            
            <div class="form-actions">
                <button type="submit" class="btn btn-primary">
                    <i class="fas fa-save"></i>
                    {% if candidate %}Update Candidate{% else %}Add Candidate{% endif %}
                </button>
                <a href="{% url 'candidate_list' %}" class="btn btn-secondary">Cancel</a>
            </div>
        </form>
    </div>
</div>
{% endblock %}
''',
    'candidates/candidate_confirm_delete.html': '''{% extends 'base.html' %}

{% block title %}Delete Candidate - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">Delete Candidate</h1>
</div>

<div class="form-card">
    <div class="form-card-body" style="text-align: center; padding: 3rem;">
        <i class="fas fa-exclamation-triangle" style="font-size: 3rem; color: #ef4444; margin-bottom: 1.5rem;"></i>
        <h3 style="margin-bottom: 0.5rem;">Delete Candidate</h3>
        <p style="color: #6b7280; margin-bottom: 1.5rem;">
            Are you sure you want to delete <strong>{{ candidate.full_name }}</strong>?
        </p>
        <p style="color: #ef4444; font-size: 0.9rem; margin-bottom: 2rem;">This will also delete all their applications and resumes.</p>
        <form method="post">
            {% csrf_token %}
            <button type="submit" class="btn btn-danger"><i class="fas fa-trash"></i> Yes, Delete</button>
            <a href="{% url 'candidate_list' %}" class="btn btn-secondary">Cancel</a>
        </form>
    </div>
</div>
{% endblock %}
''',
    'candidates/application_form.html': '''{% extends 'base.html' %}

{% block title %}{% if application %}Edit Application{% else %}New Application{% endif %} - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">{% if application %}Edit Application{% else %}Create New Application{% endif %}</h1>
</div>

<div class="form-card">
    <div class="form-card-header">
        <i class="fas fa-file-alt"></i>
        <div>
            <h2>{% if application %}Update Application{% else %}Submit Application{% endif %}</h2>
            <p>{% if application %}Modify application details{% else %}Link a candidate to a job opening{% endif %}</p>
        </div>
    </div>
    <div class="form-card-body">
        <form method="post">
            {% csrf_token %}
            <div class="form-row">
                <div class="form-group">
                    <label for="candidate">Candidate <span class="required">*</span></label>
                    <select name="candidate" id="candidate" class="form-control" required>
                        <option value="">Select a candidate...</option>
                        {% for c in candidates %}
                        <option value="{{ c.pk }}" {% if application.candidate_id == c.pk %}selected{% endif %}>{{ c.full_name }}</option>
                        {% endfor %}
                    </select>
                </div>
                <div class="form-group">
                    <label for="job">Job Position <span class="required">*</span></label>
                    <select name="job" id="job" class="form-control" required>
                        <option value="">Select a job...</option>
                        {% for j in jobs %}
                        <option value="{{ j.pk }}" {% if application.job_id == j.pk %}selected{% endif %}>{{ j.title }}</option>
                        {% endfor %}
                    </select>
                </div>
            </div>
            
            <div class="form-group">
                <label for="status">Application Status <span class="required">*</span></label>
                <select name="status" id="status" class="form-control" required>
                    <option value="NEW" {% if application.status == 'NEW' %}selected{% endif %}>New</option>
                    <option value="SCREENING" {% if application.status == 'SCREENING' %}selected{% endif %}>Screening</option>
                    <option value="INTERVIEW" {% if application.status == 'INTERVIEW' %}selected{% endif %}>Interview</option>
                    <option value="OFFER" {% if application.status == 'OFFER' %}selected{% endif %}>Offer</option>
                    <option value="HIRED" {% if application.status == 'HIRED' %}selected{% endif %}>Hired</option>
                    <option value="REJECTED" {% if application.status == 'REJECTED' %}selected{% endif %}>Rejected</option>
                </select>
            </div>
            
            <div class="form-group">
                <label for="notes">Notes</label>
                <textarea name="notes" id="notes" class="form-control" 
                          placeholder="Add any notes about this application...">{{ application.notes|default:'' }}</textarea>
            </div>
            
            <div class="form-actions">
                <button type="submit" class="btn btn-primary">
                    <i class="fas fa-save"></i>
                    {% if application %}Update Application{% else %}Submit Application{% endif %}
                </button>
                <a href="{% url 'application_list' %}" class="btn btn-secondary">Cancel</a>
            </div>
        </form>
    </div>
</div>
{% endblock %}
''',
    'resumes/resume_form.html': '''{% extends 'base.html' %}

{% block title %}Upload Resume - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">Upload Resume</h1>
</div>

<div class="form-card">
    <div class="form-card-header">
        <i class="fas fa-file-upload"></i>
        <div>
            <h2>Upload New Resume</h2>
            <p>Attach a resume file to a candidate profile</p>
        </div>
    </div>
    <div class="form-card-body">
        <form method="post" enctype="multipart/form-data">
            {% csrf_token %}
            <div class="form-group">
                <label for="candidate">Candidate <span class="required">*</span></label>
                <select name="candidate" id="candidate" class="form-control" required>
                    <option value="">Select a candidate...</option>
                    {% for c in candidates %}
                    <option value="{{ c.pk }}">{{ c.full_name }}</option>
                    {% endfor %}
                </select>
            </div>
            
            <div class="form-group">
                <label>Resume File <span class="required">*</span></label>
                <div class="file-upload">
                    <input type="file" name="file" id="file" accept=".pdf,.doc,.docx" required>
                    <i class="fas fa-cloud-upload-alt"></i>
                    <p>Click to upload or drag and drop</p>
                    <p class="file-types">PDF, DOC, DOCX (Max 10MB)</p>
                </div>
            </div>
            
            <div class="form-actions">
                <button type="submit" class="btn btn-primary">
                    <i class="fas fa-upload"></i> Upload Resume
                </button>
                <a href="{% url 'resume_list' %}" class="btn btn-secondary">Cancel</a>
            </div>
        </form>
    </div>
</div>
{% endblock %}
''',
    'candidates/application_detail.html': '''{% extends 'base.html' %}

{% block title %}Application Details - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">Application: {{ application.candidate.full_name }}</h1>
    <a href="{% url 'application_list' %}" class="btn btn-secondary"><i class="fas fa-arrow-left"></i> Back to Applications</a>
</div>

<div style="display: grid; grid-template-columns: 2fr 1fr; gap: 1.5rem;">
    <div>
        <div class="card">
            <div class="card-header">
                <span><i class="fas fa-file-alt" style="margin-right: 0.5rem; color: #667eea;"></i> Application Details</span>
            </div>
            <div class="card-body">
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;">
                    <div>
                        <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 0.25rem;">Candidate</p>
                        <p style="font-weight: 600;"><a href="{% url 'candidate_detail' application.candidate.pk %}">{{ application.candidate.full_name }}</a></p>
                    </div>
                    <div>
                        <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 0.25rem;">Job Position</p>
                        <p style="font-weight: 600;"><a href="{% url 'job_detail' application.job.pk %}">{{ application.job.title }}</a></p>
                    </div>
                    <div>
                        <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 0.25rem;">Applied On</p>
                        <p style="font-weight: 600;">{{ application.applied_at|date:"F d, Y" }}</p>
                    </div>
                    <div>
                        <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 0.25rem;">Current Status</p>
                        <p>
                            {% if application.status == 'NEW' %}
                                <span class="badge badge-info">New</span>
                            {% elif application.status == 'SCREENING' %}
                                <span class="badge badge-warning">Screening</span>
                            {% elif application.status == 'INTERVIEW' %}
                                <span class="badge badge-warning">Interview</span>
                            {% elif application.status == 'OFFER' %}
                                <span class="badge badge-success">Offer</span>
                            {% elif application.status == 'HIRED' %}
                                <span class="badge badge-success">Hired</span>
                            {% elif application.status == 'REJECTED' %}
                                <span class="badge badge-danger">Rejected</span>
                            {% else %}
                                <span class="badge badge-secondary">{{ application.status }}</span>
                            {% endif %}
                        </p>
                    </div>
                </div>
            </div>
        </div>

        {% if application.cover_letter %}
        <div class="card">
            <div class="card-header">
                <span><i class="fas fa-envelope-open-text" style="margin-right: 0.5rem; color: #667eea;"></i> Cover Letter</span>
            </div>
            <div class="card-body">
                {{ application.cover_letter|linebreaks }}
            </div>
        </div>
        {% endif %}

        {% if application.notes %}
        <div class="card">
            <div class="card-header">
                <span><i class="fas fa-sticky-note" style="margin-right: 0.5rem; color: #667eea;"></i> Notes</span>
            </div>
            <div class="card-body">
                {{ application.notes|linebreaks }}
            </div>
        </div>
        {% endif %}
    </div>

    <div>
        <div class="card">
            <div class="card-header">
                <span><i class="fas fa-edit" style="margin-right: 0.5rem; color: #667eea;"></i> Update Status</span>
            </div>
            <div class="card-body">
                <form method="post" action="{% url 'application_update_status' application.pk %}">
                    {% csrf_token %}
                    <div class="form-group">
                        <label for="status">Status</label>
                        <select name="status" id="status" class="form-control">
                            <option value="NEW" {% if application.status == 'NEW' %}selected{% endif %}>New</option>
                            <option value="SCREENING" {% if application.status == 'SCREENING' %}selected{% endif %}>Screening</option>
                            <option value="INTERVIEW" {% if application.status == 'INTERVIEW' %}selected{% endif %}>Interview</option>
                            <option value="OFFER" {% if application.status == 'OFFER' %}selected{% endif %}>Offer</option>
                            <option value="HIRED" {% if application.status == 'HIRED' %}selected{% endif %}>Hired</option>
                            <option value="REJECTED" {% if application.status == 'REJECTED' %}selected{% endif %}>Rejected</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label for="notes">Notes</label>
                        <textarea name="notes" id="notes" class="form-control" rows="4" placeholder="Add notes about this application...">{{ application.notes|default:'' }}</textarea>
                    </div>
                    <button type="submit" class="btn btn-primary" style="width: 100%;">
                        <i class="fas fa-save"></i> Update Status
                    </button>
                </form>
            </div>
        </div>

        <div class="card">
            <div class="card-header">
                <span><i class="fas fa-user" style="margin-right: 0.5rem; color: #667eea;"></i> Candidate Info</span>
            </div>
            <div class="card-body">
                <p><strong>{{ application.candidate.full_name }}</strong></p>
                <p style="color: #6b7280; font-size: 0.9rem;"><i class="fas fa-envelope" style="width: 20px;"></i> {{ application.candidate.email }}</p>
                {% if application.candidate.phone %}
                <p style="color: #6b7280; font-size: 0.9rem;"><i class="fas fa-phone" style="width: 20px;"></i> {{ application.candidate.phone }}</p>
                {% endif %}
                <a href="{% url 'candidate_detail' application.candidate.pk %}" class="btn btn-secondary btn-sm" style="margin-top: 1rem;">View Full Profile</a>
            </div>
        </div>
    </div>
</div>
{% endblock %}
''',
    'candidates/candidate_list.html': '''{% extends 'base.html' %}

{% block title %}Candidates - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">Candidates</h1>
    <a href="{% url 'candidate_create' %}" class="btn btn-primary"><i class="fas fa-plus"></i> Add Candidate</a>
</div>

<div class="card">
    {% if candidates %}
    <table class="table">
        <thead>
            <tr>
                <th>Name</th>
                <th>Email</th>
                <th>Phone</th>
                <th>Applications</th>
                <th>Added</th>
                <th>Actions</th>
            </tr>
        </thead>
        <tbody>
            {% for candidate in candidates %}
            <tr>
                <td><a href="{% url 'candidate_detail' candidate.pk %}">{{ candidate.full_name }}</a></td>
                <td>{{ candidate.email }}</td>
                <td>{{ candidate.phone|default:"-" }}</td>
                <td>{{ candidate.applications.count }}</td>
                <td>{{ candidate.created_at|date:"M d, Y" }}</td>
                <td>
                    <a href="{% url 'candidate_update' candidate.pk %}" class="btn btn-sm btn-secondary">Edit</a>
                    <a href="{% url 'candidate_delete' candidate.pk %}" class="btn btn-sm btn-danger">Delete</a>
                </td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
    {% else %}
    <div class="empty-state">
        <i class="fas fa-user-tie"></i>
        <h3>No candidates yet</h3>
        <p>Add your first candidate to get started</p>
        <a href="{% url 'candidate_create' %}" class="btn btn-primary" style="margin-top: 1rem;">Add Candidate</a>
    </div>
    {% endif %}
</div>
{% endblock %}
''',
    'candidates/candidate_detail.html': '''{% extends 'base.html' %}

{% block title %}{{ candidate.full_name }} - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">{{ candidate.full_name }}</h1>
    <div>
        <a href="{% url 'candidate_update' candidate.pk %}" class="btn btn-secondary"><i class="fas fa-edit"></i> Edit</a>
        <a href="{% url 'candidate_delete' candidate.pk %}" class="btn btn-danger"><i class="fas fa-trash"></i> Delete</a>
    </div>
</div>

<div style="display: grid; grid-template-columns: 1fr 2fr; gap: 1.5rem;">
    <div>
        <div class="card">
            <div class="card-header">
                <span><i class="fas fa-user" style="margin-right: 0.5rem; color: #667eea;"></i> Contact Info</span>
            </div>
            <div class="card-body">
                <p style="margin-bottom: 1rem;"><i class="fas fa-envelope" style="width: 24px; color: #6b7280;"></i> {{ candidate.email }}</p>
                <p style="margin-bottom: 1rem;"><i class="fas fa-phone" style="width: 24px; color: #6b7280;"></i> {{ candidate.phone|default:"Not provided" }}</p>
                {% if candidate.linkedin_url %}
                <p><i class="fab fa-linkedin" style="width: 24px; color: #6b7280;"></i> <a href="{{ candidate.linkedin_url }}" target="_blank">LinkedIn Profile</a></p>
                {% endif %}
                <p style="margin-top: 1.5rem; color: #6b7280; font-size: 0.85rem;">Added on {{ candidate.created_at|date:"F d, Y" }}</p>
            </div>
        </div>
    </div>

    <div>
        <div class="card">
            <div class="card-header">
                <span><i class="fas fa-file-alt" style="margin-right: 0.5rem; color: #667eea;"></i> Applications ({{ applications.count }})</span>
                <a href="{% url 'application_create' %}" class="btn btn-sm btn-primary">+ New Application</a>
            </div>
            {% if applications %}
            <table class="table">
                <thead>
                    <tr>
                        <th>Job</th>
                        <th>Status</th>
                        <th>Applied</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {% for app in applications %}
                    <tr>
                        <td><a href="{% url 'job_detail' app.job.pk %}">{{ app.job.title }}</a></td>
                        <td>
                            {% if app.status == 'NEW' %}
                                <span class="badge badge-info">New</span>
                            {% elif app.status == 'HIRED' %}
                                <span class="badge badge-success">Hired</span>
                            {% elif app.status == 'REJECTED' %}
                                <span class="badge badge-danger">Rejected</span>
                            {% else %}
                                <span class="badge badge-warning">{{ app.status }}</span>
                            {% endif %}
                        </td>
                        <td>{{ app.applied_at|date:"M d, Y" }}</td>
                        <td><a href="{% url 'application_detail' app.pk %}" class="btn btn-sm btn-secondary">View</a></td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
            {% else %}
            <div class="empty-state" style="padding: 2rem;">
                <p>No applications yet</p>
            </div>
            {% endif %}
        </div>

        <div class="card">
            <div class="card-header">
                <span><i class="fas fa-file-pdf" style="margin-right: 0.5rem; color: #667eea;"></i> Resumes ({{ resumes.count }})</span>
                <a href="{% url 'resume_upload' %}" class="btn btn-sm btn-primary">+ Upload Resume</a>
            </div>
            {% if resumes %}
            <table class="table">
                <thead>
                    <tr>
                        <th>Filename</th>
                        <th>Uploaded</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {% for resume in resumes %}
                    <tr>
                        <td><i class="fas fa-file-pdf" style="color: #ef4444; margin-right: 0.5rem;"></i> {{ resume.original_filename }}</td>
                        <td>{{ resume.uploaded_at|date:"M d, Y" }}</td>
                        <td>
                            <a href="{% url 'resume_download' resume.pk %}" class="btn btn-sm btn-secondary"><i class="fas fa-download"></i></a>
                            <a href="{% url 'resume_delete' resume.pk %}" class="btn btn-sm btn-danger"><i class="fas fa-trash"></i></a>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
            {% else %}
            <div class="empty-state" style="padding: 2rem;">
                <p>No resumes uploaded</p>
            </div>
            {% endif %}
        </div>
    </div>
</div>

<div style="margin-top: 1.5rem;">
    <a href="{% url 'candidate_list' %}" class="btn btn-secondary"><i class="fas fa-arrow-left"></i> Back to Candidates</a>
</div>
{% endblock %}
''',
    'resumes/resume_list.html': '''{% extends 'base.html' %}

{% block title %}Resumes - Smart HR ATS{% endblock %}

{% block content %}
<div class="page-header">
    <h1 class="page-title">Resumes</h1>
    <a href="{% url 'resume_upload' %}" class="btn btn-primary"><i class="fas fa-upload"></i> Upload Resume</a>
</div>

<div class="card">
    {% if resumes %}
    <table class="table">
        <thead>
            <tr>
                <th>Filename</th>
                <th>Candidate</th>
                <th>Uploaded</th>
                <th>Actions</th>
            </tr>
        </thead>
        <tbody>
            {% for resume in resumes %}
            <tr>
                <td><i class="fas fa-file-pdf" style="color: #ef4444; margin-right: 0.5rem;"></i> {{ resume.original_filename }}</td>
                <td><a href="{% url 'candidate_detail' resume.candidate.pk %}">{{ resume.candidate.full_name }}</a></td>
                <td>{{ resume.uploaded_at|date:"M d, Y" }}</td>
                <td>
                    <a href="{% url 'resume_download' resume.pk %}" class="btn btn-sm btn-secondary"><i class="fas fa-download"></i> Download</a>
                    <a href="{% url 'resume_delete' resume.pk %}" class="btn btn-sm btn-danger"><i class="fas fa-trash"></i> Delete</a>
                </td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
    {% else %}
    <div class="empty-state">
        <i class="fas fa-file-pdf"></i>
        <h3>No resumes uploaded yet</h3>
        <p>Upload candidate resumes to keep them organized</p>
        <a href="{% url 'resume_upload' %}" class="btn btn-primary" style="margin-top: 1rem;">Upload Resume</a>
    </div>
    {% endif %}
</div>
{% endblock %}
''',
}

for rel_path, content in templates.items():
    full_path = os.path.join(BASE_DIR, rel_path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f'Fixed: {rel_path}')

print('All templates fixed!')

