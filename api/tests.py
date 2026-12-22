"""Role-based API tests for the Smart Case Management application.

These tests intentionally use only fictional records. Django's test runner
creates a separate test database, so running this module never reads or
modifies the development/production client records.

Authentication is exercised through the real ``POST /api/auth/login/``
endpoint (rather than ``force_authenticate``) because the application has a
unified session identity: legacy employee accounts from ``accounts.User`` and
Django staff/superuser accounts. ``APIClient`` does not enforce CSRF checks by
default; the browser flow obtains a CSRF cookie from ``/api/auth/csrf/`` and
sends ``X-CSRFToken`` on writes.
"""

from datetime import date

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from accounts.models import User as EmployeeUser
from clients.models import ABAWorkflowStep, Client, Doctor


ADMIN_PASSWORD = "AdminTestPass123!"
VIEWER_PASSWORD = "ViewerTestPass123!"
SUPERUSER_PASSWORD = "SuperTestPass123!"
ADMIN_NOTE = "FICTIONAL-ADMIN-ONLY-NOTE"


def fictional_client_payload(**overrides):
    """Return a complete, fictional client payload accepted by the API."""
    payload = {
        "client_name": "Fictional Test Client",
        "date_of_birth": "2020-01-15",
        "guardian_name": "Fictional Guardian",
        "primary_phone": "555-0100",
        "email": "guardian@example.test",
        "age": 6,
        "gender": "Female",
        "location": "Princeton, TX",
        "diagnosis": True,
        "insurance": "Aetna",
        "secondary_insurance": "",
        "insurance_plan": "Fictional Plan",
        "member_id": "FICTIONAL-MEMBER-001",
        "authorization_required": True,
        "insurance_response": 3,
        "communication_rating": 3,
        "client_urgency": 4,
        "intake_stage": 1,
        "waiting_days": 0,
        "therapy_expected_hours": 10,
        "location_available": True,
        "assigned_bcba": "Fictional BCBA",
        "assigned_intake_coordinator": "Fictional Coordinator",
        "overall_status": "Intake",
        "expected_start_date": "2027-01-15",
        "client_notes": "Fictional client note.",
        "admin_notes": ADMIN_NOTE,
    }
    payload.update(overrides)
    return payload


def fictional_client_model_kwargs(**overrides):
    """Payload variant for direct ORM creation (real date objects)."""
    payload = fictional_client_payload(**overrides)
    payload["date_of_birth"] = date.fromisoformat(payload["date_of_birth"])
    if payload.get("expected_start_date"):
        payload["expected_start_date"] = date.fromisoformat(payload["expected_start_date"])
    return payload


class RoleBasedApiTests(APITestCase):
    """Administrator/Viewer behaviour enforced by the Django backend."""

    @classmethod
    def setUpTestData(cls):
        cls.admin_employee = EmployeeUser.objects.create(
            full_name="Fictional Administrator",
            username="test_admin_employee",
            email="admin.employee@example.test",
            password=ADMIN_PASSWORD,
            role="Administrator",
            is_active=True,
        )
        cls.viewer_employee = EmployeeUser.objects.create(
            full_name="Fictional Viewer",
            username="test_viewer_employee",
            email="viewer.employee@example.test",
            password=VIEWER_PASSWORD,
            role="Viewer",
            is_active=True,
        )
        cls.inactive_employee = EmployeeUser.objects.create(
            full_name="Fictional Inactive Viewer",
            username="test_inactive_employee",
            email="inactive.employee@example.test",
            password=VIEWER_PASSWORD,
            role="Viewer",
            is_active=False,
        )
        cls.django_superuser = get_user_model().objects.create_superuser(
            username="test_django_superuser",
            email="superuser@example.test",
            password=SUPERUSER_PASSWORD,
        )
        cls.client_record = Client.objects.create(
            **fictional_client_model_kwargs(client_name="Fictional Existing Client")
        )
        cls.doctor = Doctor.objects.create(name="Fictional Doctor")

    def login(self, username, password):
        """Log in through the public endpoint using a fresh API client."""
        client = APIClient()
        response = client.post(
            "/api/auth/login/",
            {"username": username, "password": password},
            format="json",
        )
        return client, response

    def login_admin(self):
        client, response = self.login(
            self.admin_employee.username, ADMIN_PASSWORD
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return client

    def login_viewer(self):
        client, response = self.login(
            self.viewer_employee.username, VIEWER_PASSWORD
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return client

    def login_superuser(self):
        client, response = self.login(
            self.django_superuser.username, SUPERUSER_PASSWORD
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return client

    def ensure_workflow_step(self):
        """Create workflow rows the same way opening the detail page does."""
        admin = self.login_admin()
        response = admin.get(f"/api/clients/{self.client_record.pk}/workflow/")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["count"], 27)
        return ABAWorkflowStep.objects.get(
            client=self.client_record, step_number=1
        )

    # ------------------------------------------------------------------
    # Public / unauthenticated behaviour
    # ------------------------------------------------------------------

    def test_health_endpoint_is_public(self):
        response = APIClient().get("/api/health/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "success")

    def test_unauthenticated_users_cannot_access_protected_endpoints(self):
        protected_urls = [
            "/api/auth/me/",
            "/api/dashboard/",
            "/api/clients/",
            f"/api/clients/{self.client_record.pk}/",
            f"/api/clients/{self.client_record.pk}/workflow/",
            "/api/doctors/",
            "/api/employees/",
            "/api/reports/",
            "/api/reports/csv/",
        ]
        for url in protected_urls:
            with self.subTest(url=url):
                response = APIClient().get(url)
                self.assertIn(
                    response.status_code,
                    (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
                )

    def test_unauthenticated_users_cannot_write_clients(self):
        response = APIClient().post(
            "/api/clients/", fictional_client_payload(), format="json"
        )
        self.assertIn(
            response.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )
        self.assertFalse(
            Client.objects.filter(client_name="Fictional Test Client").exists()
        )

    def test_invalid_login_is_rejected(self):
        _client, response = self.login(
            self.viewer_employee.username, "WrongPassword123!"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_requires_username_and_password(self):
        response = APIClient().post(
            "/api/auth/login/", {"username": "", "password": ""}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_employee_cannot_login(self):
        _client, response = self.login(
            self.inactive_employee.username, VIEWER_PASSWORD
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # ------------------------------------------------------------------
    # Login identities
    # ------------------------------------------------------------------

    def test_administrator_employee_can_login(self):
        _client, response = self.login(
            self.admin_employee.username, ADMIN_PASSWORD
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user"]["role"], "Administrator")
        self.assertTrue(response.data["user"]["is_admin"])
        self.assertEqual(response.data["user"]["source"], "employee")

    def test_django_superuser_can_login_as_administrator(self):
        _client, response = self.login(
            self.django_superuser.username, SUPERUSER_PASSWORD
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user"]["role"], "Administrator")
        self.assertTrue(response.data["user"]["is_admin"])
        self.assertTrue(response.data["user"]["is_superuser"])
        self.assertEqual(response.data["user"]["source"], "django")

    def test_viewer_employee_can_login(self):
        _client, response = self.login(
            self.viewer_employee.username, VIEWER_PASSWORD
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user"]["role"], "Viewer")
        self.assertFalse(response.data["user"]["is_admin"])

    # ------------------------------------------------------------------
    # Administrator client/workflow operations
    # ------------------------------------------------------------------

    def test_administrator_can_add_client_and_workflow_is_created(self):
        admin = self.login_admin()
        response = admin.post(
            "/api/clients/",
            fictional_client_payload(client_name="Fictional Created Client"),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["client_name"], "Fictional Created Client")
        self.assertEqual(response.data["admin_notes"], ADMIN_NOTE)
        self.assertEqual(len(response.data["workflow_steps"]), 27)
        created = Client.objects.get(pk=response.data["id"])
        self.assertEqual(created.workflow_steps.count(), 27)

    def test_administrator_can_edit_client(self):
        admin = self.login_admin()
        response = admin.patch(
            f"/api/clients/{self.client_record.pk}/",
            {
                "client_name": "Fictional Updated Client",
                "overall_status": "Assessment",
                "admin_notes": "Updated fictional admin note.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["client_name"], "Fictional Updated Client")
        self.assertEqual(response.data["overall_status"], "Assessment")
        self.client_record.refresh_from_db()
        self.assertEqual(self.client_record.client_name, "Fictional Updated Client")

    def test_administrator_can_delete_client(self):
        disposable = Client.objects.create(
            **fictional_client_model_kwargs(client_name="Fictional Disposable Client")
        )
        admin = self.login_admin()
        response = admin.delete(f"/api/clients/{disposable.pk}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Client.objects.filter(pk=disposable.pk).exists())

    def test_administrator_can_update_workflow_step(self):
        step = self.ensure_workflow_step()
        admin = self.login_admin()
        response = admin.patch(
            f"/api/clients/{self.client_record.pk}/workflow/{step.pk}/",
            {"status": "completed", "notes": "Fictional completion note."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["status"], "completed")
        self.assertTrue(response.data["completed_date"])
        self.assertTrue(response.data["completed_by"])
        step.refresh_from_db()
        self.assertEqual(step.status, ABAWorkflowStep.Status.COMPLETED)

    def test_django_superuser_can_add_client(self):
        superuser = self.login_superuser()
        response = superuser.post(
            "/api/clients/",
            fictional_client_payload(client_name="Fictional Superuser Client"),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(
            Client.objects.filter(client_name="Fictional Superuser Client").exists()
        )

    def test_administrator_can_access_admin_only_sections(self):
        admin = self.login_admin()
        for url in (
            "/api/doctors/",
            f"/api/doctors/{self.doctor.pk}/",
            "/api/employees/",
            f"/api/employees/{self.viewer_employee.pk}/",
            "/api/reports/",
            "/api/reports/csv/",
        ):
            with self.subTest(url=url):
                response = admin.get(url)
                self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_employee_api_never_returns_password_hash(self):
        admin = self.login_admin()
        response = admin.get("/api/employees/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("password", response.data["results"][0])
        self.assertNotContains(response, "pbkdf2_")

    # ------------------------------------------------------------------
    # Viewer read-only behaviour
    # ------------------------------------------------------------------

    def test_viewer_can_read_dashboard_clients_cases_and_workflow(self):
        self.ensure_workflow_step()
        viewer = self.login_viewer()
        urls = [
            "/api/dashboard/",
            "/api/clients/",
            f"/api/clients/{self.client_record.pk}/",
            f"/api/clients/{self.client_record.pk}/workflow/",
        ]
        for url in urls:
            with self.subTest(url=url):
                response = viewer.get(url)
                self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)

        detail = viewer.get(f"/api/clients/{self.client_record.pk}/")
        self.assertEqual(detail.data["client_name"], "Fictional Existing Client")
        self.assertEqual(len(detail.data["workflow_steps"]), 27)

    def test_viewer_cannot_create_client(self):
        viewer = self.login_viewer()
        response = viewer.post(
            "/api/clients/",
            fictional_client_payload(client_name="Fictional Viewer Created"),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(
            Client.objects.filter(client_name="Fictional Viewer Created").exists()
        )

    def test_viewer_cannot_edit_client(self):
        viewer = self.login_viewer()
        response = viewer.patch(
            f"/api/clients/{self.client_record.pk}/",
            {"client_name": "Viewer Changed Name"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.client_record.refresh_from_db()
        self.assertEqual(self.client_record.client_name, "Fictional Existing Client")

    def test_viewer_cannot_delete_client(self):
        viewer = self.login_viewer()
        response = viewer.delete(f"/api/clients/{self.client_record.pk}/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Client.objects.filter(pk=self.client_record.pk).exists())

    def test_viewer_cannot_update_workflow_step(self):
        step = self.ensure_workflow_step()
        viewer = self.login_viewer()
        response = viewer.patch(
            f"/api/clients/{self.client_record.pk}/workflow/{step.pk}/",
            {"status": "completed"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        step.refresh_from_db()
        self.assertEqual(step.status, ABAWorkflowStep.Status.NOT_STARTED)

    def test_viewer_cannot_access_admin_only_sections(self):
        viewer = self.login_viewer()
        urls = [
            "/api/doctors/",
            f"/api/doctors/{self.doctor.pk}/",
            "/api/employees/",
            f"/api/employees/{self.viewer_employee.pk}/",
            "/api/reports/",
            "/api/reports/csv/",
        ]
        for url in urls:
            with self.subTest(url=url):
                response = viewer.get(url)
                self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_viewer_cannot_write_admin_only_sections(self):
        viewer = self.login_viewer()
        checks = [
            viewer.post("/api/doctors/", {"name": "Viewer Doctor"}, format="json"),
            viewer.patch(
                f"/api/doctors/{self.doctor.pk}/",
                {"name": "Viewer Changed Doctor"},
                format="json",
            ),
            viewer.delete(f"/api/doctors/{self.doctor.pk}/"),
            viewer.post(
                "/api/employees/",
                {
                    "full_name": "Viewer Created Employee",
                    "username": "viewer_created_employee",
                    "email": "viewer.created@example.test",
                    "password": "CreatedPass123!",
                    "role": "Viewer",
                    "is_active": True,
                },
                format="json",
            ),
            viewer.patch(
                f"/api/employees/{self.viewer_employee.pk}/",
                {"role": "Administrator"},
                format="json",
            ),
            viewer.delete(f"/api/employees/{self.viewer_employee.pk}/"),
        ]
        for response in checks:
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.viewer_employee.refresh_from_db()
        self.assertEqual(self.viewer_employee.role, "Viewer")
        self.assertTrue(Doctor.objects.filter(pk=self.doctor.pk).exists())

    # ------------------------------------------------------------------
    # Sensitive Admin Notes
    # ------------------------------------------------------------------

    def test_admin_detail_includes_admin_notes(self):
        admin = self.login_admin()
        response = admin.get(f"/api/clients/{self.client_record.pk}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("admin_notes", response.data)
        self.assertEqual(response.data["admin_notes"], ADMIN_NOTE)

    def test_viewer_detail_omits_admin_notes_key_and_value(self):
        viewer = self.login_viewer()
        response = viewer.get(f"/api/clients/{self.client_record.pk}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("admin_notes", response.data)
        self.assertNotContains(response, ADMIN_NOTE)

    def test_client_list_does_not_expose_sensitive_fields(self):
        viewer = self.login_viewer()
        response = viewer.get("/api/clients/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        result = response.data["results"][0]
        for field in (
            "admin_notes",
            "client_notes",
            "guardian_name",
            "primary_phone",
            "email",
            "member_id",
            "date_of_birth",
        ):
            with self.subTest(field=field):
                self.assertNotIn(field, result)
        self.assertNotContains(response, ADMIN_NOTE)

    # ------------------------------------------------------------------
    # Refresh/session persistence and logout
    # ------------------------------------------------------------------

    def test_session_persists_across_repeated_requests_like_page_refresh(self):
        viewer = self.login_viewer()
        for _ in range(3):
            me = viewer.get("/api/auth/me/")
            clients = viewer.get("/api/clients/")
            dashboard = viewer.get("/api/dashboard/")
            self.assertEqual(me.status_code, status.HTTP_200_OK)
            self.assertEqual(me.data["user"]["username"], self.viewer_employee.username)
            self.assertEqual(clients.status_code, status.HTTP_200_OK)
            self.assertEqual(dashboard.status_code, status.HTTP_200_OK)

    def test_logout_blocks_protected_endpoints_for_viewer(self):
        viewer = self.login_viewer()
        self.assertEqual(viewer.get("/api/auth/me/").status_code, status.HTTP_200_OK)
        logout_response = viewer.post("/api/auth/logout/", {}, format="json")
        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)
        for url in (
            "/api/auth/me/",
            "/api/clients/",
            "/api/dashboard/",
            "/api/reports/",
        ):
            with self.subTest(url=url):
                response = viewer.get(url)
                self.assertIn(
                    response.status_code,
                    (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
                )

    def test_logout_blocks_protected_endpoints_for_administrator(self):
        admin = self.login_admin()
        self.assertEqual(admin.get("/api/reports/").status_code, status.HTTP_200_OK)
        logout_response = admin.post("/api/auth/logout/", {}, format="json")
        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)
        for url in (
            "/api/auth/me/",
            "/api/clients/",
            "/api/dashboard/",
            "/api/reports/",
            "/api/employees/",
        ):
            with self.subTest(url=url):
                response = admin.get(url)
                self.assertIn(
                    response.status_code,
                    (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
                )

    # ------------------------------------------------------------------
    # Change password
    # ------------------------------------------------------------------

    def test_employee_change_password_rejects_wrong_current_password(self):
        viewer = self.login_viewer()
        response = viewer.post(
            "/api/auth/change-password/",
            {
                "current_password": "WrongPassword123!",
                "new_password": "NewViewerPass123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.viewer_employee.refresh_from_db()
        self.assertTrue(self.viewer_employee.check_password(VIEWER_PASSWORD))

    def test_employee_can_change_own_password_and_login_with_new_password(self):
        viewer = self.login_viewer()
        response = viewer.post(
            "/api/auth/change-password/",
            {
                "current_password": VIEWER_PASSWORD,
                "new_password": "NewViewerPass123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)

        _old_client, old_response = self.login(
            self.viewer_employee.username, VIEWER_PASSWORD
        )
        self.assertEqual(old_response.status_code, status.HTTP_401_UNAUTHORIZED)

        _new_client, new_response = self.login(
            self.viewer_employee.username, "NewViewerPass123!"
        )
        self.assertEqual(new_response.status_code, status.HTTP_200_OK)

    def test_superuser_change_password_rejects_wrong_and_accepts_correct(self):
        superuser = self.login_superuser()
        wrong = superuser.post(
            "/api/auth/change-password/",
            {
                "current_password": "WrongPassword123!",
                "new_password": "NewSuperPass123!",
            },
            format="json",
        )
        self.assertEqual(wrong.status_code, status.HTTP_400_BAD_REQUEST)

        correct = superuser.post(
            "/api/auth/change-password/",
            {
                "current_password": SUPERUSER_PASSWORD,
                "new_password": "NewSuperPass123!",
            },
            format="json",
        )
        self.assertEqual(correct.status_code, status.HTTP_200_OK, correct.data)
        # Session remains usable after Django updates the session auth hash.
        self.assertEqual(
            superuser.get("/api/auth/me/").status_code, status.HTTP_200_OK
        )

    # ------------------------------------------------------------------
    # BCBA dropdown + editor identity
    # ------------------------------------------------------------------

    def _workflow_step(self, number):
        self.ensure_workflow_step()
        return ABAWorkflowStep.objects.get(
            client=self.client_record, step_number=number
        )

    def test_non_bcba_step_completed_by_is_logged_in_person_not_spoofed(self):
        step = self._workflow_step(1)
        self.assertFalse(step.requires_bcba_selection)
        admin = self.login_admin()
        response = admin.patch(
            f"/api/clients/{self.client_record.pk}/workflow/{step.pk}/",
            {
                "status": "completed",
                "completed_by": "Spoofed Person",
                "last_edited_by": "Spoofed Editor",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        expected = (
            f"{self.admin_employee.full_name} ({self.admin_employee.username})"
        )
        self.assertEqual(response.data["completed_by"], expected)
        self.assertEqual(response.data["last_edited_by"], expected)
        self.assertNotEqual(response.data["last_edited_by"], "Administrator")
        self.assertTrue(response.data["last_edited_at"])

    def test_bcba_step_completed_by_is_selected_bcba(self):
        step = self._workflow_step(4)
        self.assertTrue(step.requires_bcba_selection)
        admin = self.login_admin()
        response = admin.patch(
            f"/api/clients/{self.client_record.pk}/workflow/{step.pk}/",
            {"status": "completed", "completed_by": self.doctor.name},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["completed_by"], self.doctor.name)
        # Last editor is still the logged-in person, not the BCBA.
        self.assertIn(self.admin_employee.username, response.data["last_edited_by"])

    def test_bcba_step_rejects_unknown_bcba_and_missing_selection(self):
        step = self._workflow_step(8)
        admin = self.login_admin()
        unknown = admin.patch(
            f"/api/clients/{self.client_record.pk}/workflow/{step.pk}/",
            {"status": "completed", "completed_by": "Not A Real BCBA"},
            format="json",
        )
        self.assertEqual(unknown.status_code, status.HTTP_400_BAD_REQUEST)
        missing = admin.patch(
            f"/api/clients/{self.client_record.pk}/workflow/{step.pk}/",
            {"status": "completed", "completed_by": ""},
            format="json",
        )
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)
        step.refresh_from_db()
        self.assertEqual(step.status, ABAWorkflowStep.Status.NOT_STARTED)

    def test_bcba_step_preserves_existing_value_not_in_active_list(self):
        step = self._workflow_step(16)
        step.completed_by = "Former BCBA"
        step.save(update_fields=["completed_by"])
        admin = self.login_admin()
        response = admin.patch(
            f"/api/clients/{self.client_record.pk}/workflow/{step.pk}/",
            {"status": "completed", "completed_by": "Former BCBA"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["completed_by"], "Former BCBA")

    def test_client_list_choices_include_active_bcba_names(self):
        viewer = self.login_viewer()
        response = viewer.get("/api/clients/")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertIn(self.doctor.name, response.data["choices"]["bcba_names"])

    # ------------------------------------------------------------------
    # Autosave: auto date + completed_by on In Progress / Completed
    # ------------------------------------------------------------------

    def test_in_progress_auto_sets_today_date_and_completed_by(self):
        step = self._workflow_step(2)
        admin = self.login_admin()
        response = admin.patch(
            f"/api/clients/{self.client_record.pk}/workflow/{step.pk}/",
            {"status": "in_progress", "completed_date": None},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["completed_date"], timezone.localdate().isoformat())
        self.assertIn(self.admin_employee.username, response.data["completed_by"])

    def test_manual_date_is_respected_on_completed(self):
        step = self._workflow_step(3)
        admin = self.login_admin()
        response = admin.patch(
            f"/api/clients/{self.client_record.pk}/workflow/{step.pk}/",
            {"status": "completed", "completed_date": "2026-01-10"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["completed_date"], "2026-01-10")
        self.assertIn(self.admin_employee.username, response.data["completed_by"])

    def test_bcba_step_defaults_to_assigned_active_bcba(self):
        self.client_record.assigned_bcba = self.doctor.name
        self.client_record.save(update_fields=["assigned_bcba"])
        step = self._workflow_step(20)
        admin = self.login_admin()
        response = admin.patch(
            f"/api/clients/{self.client_record.pk}/workflow/{step.pk}/",
            {"status": "in_progress", "completed_by": ""},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["completed_by"], self.doctor.name)
        self.assertEqual(response.data["completed_date"], timezone.localdate().isoformat())

    def test_django_autosave_in_progress_saves_date_and_completed_by(self):
        step = self._workflow_step(1)
        other = ABAWorkflowStep.objects.get(
            client=self.client_record, step_number=2
        )
        admin = self.login_admin()
        response = admin.post(
            f"/clients/view/{self.client_record.pk}/autosave/",
            {
                f"status_{step.pk}": "in_progress",
                f"date_{step.pk}": "",
                f"notes_{step.pk}": "Autosave check",
                f"completed_by_{step.pk}": "",
                f"status_{other.pk}": other.status,
                f"date_{other.pk}": "",
                f"notes_{other.pk}": other.notes,
                f"completed_by_{other.pk}": "",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payload = response.json()
        self.assertTrue(payload["saved"])
        self.assertEqual(payload["warnings"], [])
        step.refresh_from_db()
        self.assertEqual(step.status, ABAWorkflowStep.Status.IN_PROGRESS)
        self.assertEqual(step.completed_date, timezone.localdate())
        self.assertIn(self.admin_employee.username, step.completed_by)
        self.assertIn(self.admin_employee.username, step.last_edited_by)
        # Untouched step keeps its original (empty) audit record.
        other.refresh_from_db()
        self.assertEqual(other.last_edited_by, "")
        saved_step = next(s for s in payload["steps"] if s["id"] == step.pk)
        self.assertEqual(saved_step["completed_date"], timezone.localdate().isoformat())
        self.assertIn(self.admin_employee.username, saved_step["completed_by"])

    def test_django_autosave_bcba_step_saves_selected_bcba(self):
        step = self._workflow_step(4)
        admin = self.login_admin()
        response = admin.post(
            f"/clients/view/{self.client_record.pk}/autosave/",
            {
                f"status_{step.pk}": "in_progress",
                f"date_{step.pk}": "",
                f"notes_{step.pk}": "",
                f"completed_by_{step.pk}": self.doctor.name,
            },
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.json()["saved"])
        step.refresh_from_db()
        self.assertEqual(step.completed_by, self.doctor.name)
        self.assertEqual(step.completed_date, timezone.localdate())

    def test_django_autosave_rejects_viewer_with_visible_error(self):
        step = self._workflow_step(1)
        viewer = self.login_viewer()
        response = viewer.post(
            f"/clients/view/{self.client_record.pk}/autosave/",
            {f"status_{step.pk}": "completed"},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(response.json()["saved"])
        self.assertTrue(response.json()["error"])
