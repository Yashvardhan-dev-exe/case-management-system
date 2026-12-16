from django.contrib import admin
from .models import PerformanceWorkbook


@admin.register(PerformanceWorkbook)
class PerformanceWorkbookAdmin(admin.ModelAdmin):
    list_display = ("original_name", "uploaded_by", "uploaded_at")
    readonly_fields = ("uploaded_at",)
