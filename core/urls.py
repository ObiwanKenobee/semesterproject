from django.urls import path
from . import views

urlpatterns = [
    # Public
    path('', views.landing, name='landing'),
    path('about/', views.about, name='about'),
    path('directory/', views.water_directory, name='water_directory'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Water Points
    path('water-points/', views.waterpoint_list, name='waterpoint_list'),
    path('water-points/new/', views.waterpoint_create, name='waterpoint_create'),
    path('water-points/<int:pk>/', views.waterpoint_detail, name='waterpoint_detail'),
    path('water-points/<int:pk>/edit/', views.waterpoint_edit, name='waterpoint_edit'),
    path('water-points/<int:pk>/delete/', views.waterpoint_delete, name='waterpoint_delete'),

    # Reports
    path('reports/', views.report_list, name='report_list'),
    path('reports/new/', views.report_create, name='report_create'),
    path('reports/<int:pk>/', views.report_detail, name='report_detail'),
    path('reports/<int:pk>/review/', views.report_review, name='report_review'),

    # Tasks
    path('tasks/', views.task_list, name='task_list'),
    path('tasks/<int:pk>/', views.task_detail, name='task_detail'),
    path('tasks/<int:pk>/update/', views.task_update, name='task_update'),
    path('tasks/<int:pk>/verify/', views.task_verify, name='task_verify'),
    path('reports/<int:report_pk>/assign/', views.task_assign, name='task_assign'),

    # Inspections
    path('inspections/', views.inspection_list, name='inspection_list'),
    path('inspections/new/', views.inspection_create, name='inspection_create'),

    # Activity
    path('activity/', views.activity_log, name='activity_log'),

    # Users
    path('users/', views.user_list, name='user_list'),
    path('users/<int:pk>/edit/', views.user_edit, name='user_edit'),
    path('profile/', views.profile, name='profile'),

    # Communities
    path('communities/', views.community_list, name='community_list'),
    path('communities/new/', views.community_create, name='community_create'),
    path('communities/<int:pk>/edit/', views.community_edit, name='community_edit'),
]
