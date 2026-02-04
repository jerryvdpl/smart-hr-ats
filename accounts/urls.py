from django.urls import path
from .views import (
    custom_login, custom_logout, admin_dashboard, hr_dashboard,
    user_list, user_create, user_edit, user_delete, user_profile
)

urlpatterns = [
    path('login/', custom_login, name='login'),
    path('logout/', custom_logout, name='logout'),
    path('dashboard/admin/', admin_dashboard, name='admin_dashboard'),
    path('dashboard/hr/', hr_dashboard, name='hr_dashboard'),
    
    # User Profile
    path('profile/', user_profile, name='user_profile'),
    
    # User Management (Admin only)
    path('users/', user_list, name='user_list'),
    path('users/create/', user_create, name='user_create'),
    path('users/<int:pk>/edit/', user_edit, name='user_edit'),
    path('users/<int:pk>/delete/', user_delete, name='user_delete'),
]
