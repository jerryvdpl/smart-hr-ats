from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .api_views import JobViewSet, SkillViewSet

# DRF Router for API endpoints
router = DefaultRouter()
router.register(r'jobs', JobViewSet, basename='api-job')
router.register(r'skills', SkillViewSet, basename='api-skill')

urlpatterns = [
    # Web views
    path('', views.job_list, name='job_list'),
    path('create/', views.job_create, name='job_create'),
    path('<int:pk>/', views.job_detail, name='job_detail'),
    path('<int:pk>/edit/', views.job_update, name='job_update'),
    path('<int:pk>/delete/', views.job_delete, name='job_delete'),
    
    # API endpoints
    path('api/', include(router.urls)),
]
