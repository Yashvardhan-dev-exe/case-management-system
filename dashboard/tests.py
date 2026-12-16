from io import BytesIO
from datetime import date
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from openpyxl import Workbook

from .models import PerformanceWorkbook
from .performance import read_performance_workbook


def performance_workbook_file():
    workbook = Workbook()
    monthly = workbook.active
    monthly.title = "MoM Performance"
    monthly.append(["Service By", "# of Clients", "BCBA", "RBT", "Total"])
    monthly.append([date(2026, 8, 1), 19, 310.87, 2078.57, 2389.44])
    weekly = workbook.create_sheet("Weekly Performance")
    weekly.append(["Week Range", "# of Clients", "RBT", "BCBA"])
    weekly.append(["Aug 23 - Aug 29", 17, 522.74, 85.12])
    content = BytesIO()
    workbook.save(content)
    return SimpleUploadedFile(
        "daily-performance.xlsx",
        content.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


class PerformanceWorkbookTests(TestCase):
    def setUp(self):
        self.temporary_media = TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.temporary_media.name)
        self.media_override.enable()
        session = self.client.session
        session.update({"user_id": 1, "role": "Administrator", "name": "Test Administrator"})
        session.save()

    def tearDown(self):
        self.media_override.disable()
        self.temporary_media.cleanup()

    def test_importer_returns_monthly_and_weekly_dashboard_values(self):
        uploaded_file = performance_workbook_file()

        data = read_performance_workbook(uploaded_file)

        self.assertEqual(data["monthly"][0]["label"], "Aug 2026")
        self.assertEqual(data["monthly"][0]["hours_per_client"], 125.76)
        self.assertEqual(data["weekly"][0]["rbt"], 522.74)

    def test_administrator_upload_uses_the_latest_workbook(self):
        response = self.client.post(
            reverse("upload_performance_workbook"),
            {"performance_workbook": performance_workbook_file()},
        )

        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(PerformanceWorkbook.objects.count(), 1)
        dashboard_response = self.client.get(reverse("dashboard"))
        self.assertContains(dashboard_response, "Monthly Billable Session Hours")
        self.assertContains(dashboard_response, "2389.4")
