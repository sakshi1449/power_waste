from django.urls import path
from . import views

urlpatterns = [
    # Public pages
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('stats/', views.stats, name='stats'),
    path('tips/', views.tips, name='tips'),
    path('suggest/', views.suggest, name='suggest'),
    path('contact/', views.contact, name='contact'),
    
    # Dashboard and main features
    path('dashboard/', views.dashboard, name='dashboard'),
    path('analytics/', views.analytics, name='analytics'),
    
    # Data management
    path('add-consumption/', views.add_consumption, name='add_consumption'),
    path('upload-csv/', views.upload_csv, name='upload_csv'),
    path('consumption-list/', views.consumption_list, name='consumption_list'),
    
    # Waste detection and goals
    path('waste-detection/', views.waste_detection, name='waste_detection'),
    path('goals/', views.goals, name='goals'),
    
    # Gamification
    path('challenges/', views.challenges, name='challenges'),
    path('achievements/', views.achievements, name='achievements'),
    
    # Reports
    path('reports/', views.reports, name='reports'),

    # APIs and utilities
    path('api/dashboard-metrics/', views.api_dashboard_metrics, name='api_dashboard_metrics'),
    path('api/waste-alerts/', views.api_waste_alerts, name='api_waste_alerts'),
    path('api/impact/', views.api_impact, name='api_impact'),
    path('api/iot/ingest/', views.api_iot_ingest, name='api_iot_ingest'),
    path('api/chat/', views.api_chat, name='api_chat'),
    path('report/pdf/<int:report_id>/', views.report_pdf, name='report_pdf'),
    path('report/share-link/<int:report_id>/', views.report_share_link, name='report_share_link'),
    path('scorecard/', views.scorecard, name='scorecard'),
]
