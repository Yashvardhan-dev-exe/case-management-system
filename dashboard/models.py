from django.db import models


class PerformanceWorkbook(models.Model):
    file = models.FileField(upload_to="performance_workbooks/%Y/%m/")
    original_name = models.CharField(max_length=255)
    uploaded_by = models.CharField(max_length=150, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-uploaded_at", "-id")

    def __str__(self):
        return f"{self.original_name} ({self.uploaded_at:%Y-%m-%d %H:%M})"
