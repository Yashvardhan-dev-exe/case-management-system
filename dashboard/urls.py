from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("upload-performance/", views.upload_performance_workbook, name="upload_performance_workbook"),
    path("performance-version/", views.performance_version, name="performance_version"),
]
