from django.urls import path
from . import views

urlpatterns = [
    path("", views.reports_dashboard, name="reports_dashboard"),
    path("export/", views.export_report_csv, name="export_report_csv"),
]
