import csv
from collections import Counter
from datetime import date, timedelta

from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from accounts.models import User as EmployeeUser
from clients.models import ABA_WORKFLOW_STAGES, ABAWorkflowStep, Client, Doctor

from .permissions import IsAppAdministrator, IsAppAuthenticated, current_identity, editor_name
from .serializers import (
    ClientDetailSerializer,
    ClientListSerializer,
    DoctorSerializer,
    EmployeeSerializer,
    WorkflowStepSerializer,
)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def ensure_workflow_steps(client):
    """Create any missing canonical ABA workflow steps (27 in total)."""
    existing = set(client.workflow_steps.values_list("step_number", flat=True))
    ABAWorkflowStep.objects.bulk_create(
        [
            ABAWorkflowStep(
                client=client,
                step_number=number,
                name=name,
                date_label=date_label,
                pcp_required=pcp_required,
            )
            for number, (name, date_label, pcp_required) in enumerate(
                ABA_WORKFLOW_STAGES, start=1
            )
            if number not in existing
        ]
    )


def client_payload(client, request=None):
    identity = current_identity(request) if request is not None else None
    data = ClientDetailSerializer(
        client, context={"is_admin": bool(identity and identity["is_admin"])}
    ).data
    steps = list(client.workflow_steps.all().order_by("step_number"))
    data["workflow_steps"] = WorkflowStepSerializer(steps, many=True).data
    return data


def filtered_clients(request, *, report=False):
    clients = Client.objects.prefetch_related("workflow_steps").order_by(
        "client_name" if report else "-priority_score", "-created_at"
    )
    search = request.query_params.get("search", "").strip()
    priority = request.query_params.get("priority", "").strip()
    insurance = request.query_params.get("insurance", "").strip()
    overall_status = (
        request.query_params.get("overall_status", "")
        or request.query_params.get("status", "")
    ).strip()
    stage = request.query_params.get("stage", "").strip()

    if search:
        clients = clients.filter(
            Q(client_name__icontains=search)
            | Q(location__icontains=search)
            | Q(insurance__icontains=search)
            | Q(priority_level__icontains=search)
            | Q(assigned_bcba__icontains=search)
            | Q(assigned_intake_coordinator__icontains=search)
        )
    if priority:
        clients = clients.filter(priority_level=priority)
    if insurance:
        clients = clients.filter(insurance=insurance)
    if overall_status:
        clients = clients.filter(overall_status=overall_status)
    if stage:
        try:
            clients = clients.filter(intake_stage=int(stage))
        except ValueError:
            clients = clients.none()
    # Optional report date filters (created date / expected start date).
    for param, field, lookup in (
        ("created_from", "created_at__date", "gte"),
        ("created_to", "created_at__date", "lte"),
        ("start_from", "expected_start_date", "gte"),
        ("start_to", "expected_start_date", "lte"),
    ):
        raw = request.query_params.get(param, "").strip()
        if raw:
            parsed = parse_date(raw)
            if parsed:
                clients = clients.filter(**{f"{field}__{lookup}": parsed})
            else:
                clients = clients.none()
    return clients


# --------------------------------------------------------------------------
# Health + unified auth (employee accounts.User OR Django staff/superuser)
# --------------------------------------------------------------------------

@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return Response(
        {
            "status": "success",
            "message": "Smart Case Management API is running!",
            "version": "1.0",
        }
    )


@ensure_csrf_cookie
@api_view(["GET"])
@permission_classes([AllowAny])
def csrf_token(request):
    return Response({"detail": "CSRF cookie set."})


@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    username = str(request.data.get("username", "")).strip()
    password = str(request.data.get("password", ""))
    if not username or not password:
        return Response(
            {"detail": "Username and password are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 1) Django staff/superuser account (e.g. the admin superuser).
    django_user = authenticate(request, username=username, password=password)
    if django_user is not None and django_user.is_active:
        login(request, django_user)
        is_admin = bool(django_user.is_staff or django_user.is_superuser)
        request.session.pop("user_id", None)
        request.session["django_user_id"] = django_user.id
        request.session["username"] = django_user.username
        request.session["name"] = django_user.get_full_name() or django_user.username
        request.session["role"] = "Administrator" if is_admin else "Viewer"
        request.session["auth_source"] = "django"
        return Response({"user": current_identity(request)})

    # 2) Existing employee account from the legacy application.
    employee = EmployeeUser.objects.filter(username=username, is_active=True).first()
    if employee is not None and employee.check_password(password):
        # Clear any previous Django auth in this session first.
        if request.user.is_authenticated:
            logout(request)
        request.session.pop("django_user_id", None)
        request.session["user_id"] = employee.id
        request.session["username"] = employee.username
        request.session["name"] = employee.full_name
        request.session["role"] = employee.role
        request.session["auth_source"] = "employee"
        request.session.cycle_key()
        return Response({"user": current_identity(request)})

    return Response(
        {"detail": "Invalid username or password."},
        status=status.HTTP_401_UNAUTHORIZED,
    )


@api_view(["GET"])
@permission_classes([IsAppAuthenticated])
def me_view(request):
    return Response({"user": current_identity(request)})


@api_view(["POST"])
@permission_classes([IsAppAuthenticated])
def logout_view(request):
    if request.user.is_authenticated:
        logout(request)
    request.session.flush()
    return Response({"detail": "Logged out successfully."})


@api_view(["POST"])
@permission_classes([IsAppAuthenticated])
def change_password_view(request):
    """Change the signed-in account's own password (employee or Django)."""
    current = str(request.data.get("current_password", ""))
    new = str(request.data.get("new_password", ""))
    if not current or not new:
        return Response(
            {"detail": "Current and new password are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if len(new) < 8:
        return Response(
            {"detail": "New password must be at least 8 characters."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    identity = current_identity(request)
    if identity and identity.get("source") == "django" and request.user.is_authenticated:
        if not request.user.check_password(current):
            return Response(
                {"detail": "Current password is incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        request.user.set_password(new)
        request.user.save(update_fields=["password"])
        update_session_auth_hash(request, request.user)
        return Response({"detail": "Password changed successfully."})
    employee = None
    if identity and identity.get("employee_id"):
        employee = EmployeeUser.objects.filter(
            id=identity["employee_id"], is_active=True
        ).first()
    if employee is None:
        return Response(
            {"detail": "Account not found."}, status=status.HTTP_400_BAD_REQUEST
        )
    if not employee.check_password(current):
        return Response(
            {"detail": "Current password is incorrect."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    employee.set_password(new)
    employee.save(update_fields=["password"])
    return Response({"detail": "Password changed successfully."})


# --------------------------------------------------------------------------
# Dashboard
# --------------------------------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAppAuthenticated])
def dashboard_view(request):
    today = timezone.localdate()
    clients = list(Client.objects.prefetch_related("workflow_steps"))
    status_counts = Counter(client.overall_status for client in clients)
    insurance_counts = (
        Client.objects.values("insurance").annotate(count=Count("id")).order_by("insurance")
    )
    active_clients = sorted(
        (c for c in clients if c.overall_status == "Active"),
        key=lambda c: (-c.priority_score, c.client_name),
    )
    upcoming = sorted(
        (c for c in clients if c.expected_start_date and c.expected_start_date >= today),
        key=lambda c: (c.expected_start_date, c.client_name),
    )
    assessment_scheduled = sum(
        client.current_workflow_stage == "Assessment Scheduled" for client in clients
    )
    therapy_started = sum(
        any(
            step.step_number == 27 and step.status == ABAWorkflowStep.Status.COMPLETED
            for step in client.workflow_steps.all()
        )
        for client in clients
    )

    attention_items = []
    for client in clients:
        current_stage = client.current_workflow_stage
        if client.waiting_days > 5:
            attention_items.append(
                {
                    "severity": 1,
                    "client_id": client.id,
                    "client_name": client.client_name,
                    "title": "Workflow follow-up overdue",
                    "detail": f"Waiting {client.waiting_days} days at {current_stage}.",
                }
            )
        missing = []
        if not client.guardian_name:
            missing.append("guardian")
        if not client.primary_phone:
            missing.append("phone")
        if not client.email:
            missing.append("email")
        if not client.member_id:
            missing.append("member ID")
        if missing:
            attention_items.append(
                {
                    "severity": 2,
                    "client_id": client.id,
                    "client_name": client.client_name,
                    "title": "Profile information missing",
                    "detail": "Missing " + ", ".join(missing) + ".",
                }
            )
        if (
            client.expected_start_date
            and today <= client.expected_start_date <= today + timedelta(days=14)
        ):
            attention_items.append(
                {
                    "severity": 2,
                    "client_id": client.id,
                    "client_name": client.client_name,
                    "title": "Expected start approaching",
                    "detail": f"Expected start date: {client.expected_start_date:%b %d, %Y}.",
                }
            )
    priority_by_id = {client.id: client.priority_score for client in clients}
    attention_items.sort(
        key=lambda item: (
            item["severity"],
            -priority_by_id.get(item["client_id"], 0),
            item["client_name"],
        )
    )

    recent_clients = sorted(
        clients, key=lambda c: c.updated_at, reverse=True
    )[:8]
    activity = []
    for client in clients:
        activity.append(
            {
                "type": "client_updated",
                "title": "Case updated",
                "client_id": client.id,
                "client_name": client.client_name,
                "by": client.profile_last_edited_by or "",
                "at": client.updated_at.isoformat() if client.updated_at else None,
            }
        )
        for step in client.workflow_steps.all():
            if step.last_edited_at:
                activity.append(
                    {
                        "type": "workflow_updated",
                        "title": f"Workflow step {step.step_number} updated",
                        "client_id": client.id,
                        "client_name": client.client_name,
                        "by": step.last_edited_by or "",
                        "at": step.last_edited_at.isoformat(),
                    }
                )
    activity.sort(key=lambda item: item["at"] or "", reverse=True)

    return Response(
        {
            "stats": {
                "total_cases": len(clients),
                "active_cases": len(active_clients),
                "pending_intake": sum(
                    c.overall_status in ("Inquiry", "Intake") for c in clients
                ),
                "assessment_scheduled": assessment_scheduled,
                "ready_to_start": status_counts["Ready to Start"],
                "therapy_started": therapy_started,
                "upcoming_start_count": len(upcoming),
            },
            "status_chart": [
                {"label": label, "value": status_counts[value]}
                for value, label in Client.OVERALL_STATUS_CHOICES
            ],
            "insurance_chart": [
                {"label": item["insurance"], "value": item["count"]}
                for item in insurance_counts
            ],
            "priority_queue": ClientListSerializer(active_clients[:10], many=True).data,
            "upcoming_starts": ClientListSerializer(upcoming[:10], many=True).data,
            "attention_items": attention_items[:12],
            "recent_clients": ClientListSerializer(recent_clients, many=True).data,
            "recent_activity": activity[:10],
        }
    )


# --------------------------------------------------------------------------
# Clients + workflow
# --------------------------------------------------------------------------

@api_view(["GET", "POST"])
@permission_classes([IsAppAuthenticated])
def client_list(request):
    if request.method == "POST":
        if not IsAppAdministrator().has_permission(request, None):
            return Response(
                {"detail": "Administrator access is required."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = ClientDetailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        client = serializer.save(
            profile_last_edited_by=editor_name(request),
            profile_last_edited_at=timezone.now(),
        )
        ensure_workflow_steps(client)
        client.refresh_from_db()
        return Response(client_payload(client, request), status=status.HTTP_201_CREATED)

    clients = filtered_clients(request)
    return Response(
        {
            "count": clients.count(),
            "results": ClientListSerializer(clients, many=True).data,
            "choices": {
                "priority": [value for value, _ in Client.PRIORITY_CHOICES],
                "insurance": [value for value, _ in Client.INSURANCE_CHOICES],
                "overall_status": [value for value, _ in Client.OVERALL_STATUS_CHOICES],
                "gender": [value for value, _ in Client.GENDER_CHOICES],
                "location": [value for value, _ in Client.LOCATION_CHOICES],
                "stage": [value for value, _ in Client.STAGE_CHOICES],
                # Active BCBA names (Doctor list) for assigned_bcba and
                # BCBA workflow-step dropdowns; served here so Viewers do
                # not need the admin-only doctors endpoint.
                "bcba_names": list(
                    Doctor.objects.filter(is_active=True).values_list("name", flat=True)
                ),
            },
        }
    )


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAppAuthenticated])
def client_detail(request, pk):
    client = get_object_or_404(
        Client.objects.prefetch_related("workflow_steps"), pk=pk
    )
    if request.method == "GET":
        ensure_workflow_steps(client)
        client = Client.objects.prefetch_related("workflow_steps").get(pk=pk)
        return Response(client_payload(client, request))

    if not IsAppAdministrator().has_permission(request, None):
        return Response(
            {"detail": "Administrator access is required."},
            status=status.HTTP_403_FORBIDDEN,
        )
    if request.method == "DELETE":
        client.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = ClientDetailSerializer(
        client, data=request.data, partial=request.method == "PATCH"
    )
    serializer.is_valid(raise_exception=True)
    client = serializer.save(
        profile_last_edited_by=editor_name(request),
        profile_last_edited_at=timezone.now(),
    )
    ensure_workflow_steps(client)
    client = Client.objects.prefetch_related("workflow_steps").get(pk=pk)
    return Response(client_payload(client, request))


@api_view(["GET"])
@permission_classes([IsAppAuthenticated])
def workflow_list(request, pk):
    client = get_object_or_404(Client, pk=pk)
    ensure_workflow_steps(client)
    steps = client.workflow_steps.all().order_by("step_number")
    return Response(
        {
            "client_id": client.id,
            "client_name": client.client_name,
            "count": steps.count(),
            "results": WorkflowStepSerializer(steps, many=True).data,
        }
    )


@api_view(["PATCH", "PUT"])
@permission_classes([IsAppAdministrator])
def workflow_step_update(request, pk, step_id):
    client = get_object_or_404(Client, pk=pk)
    ensure_workflow_steps(client)
    step = get_object_or_404(ABAWorkflowStep, pk=step_id, client=client)
    data = dict(request.data)
    # Audit fields are server-side only; never trust the client for them.
    data.pop("last_edited_by", None)
    data.pop("last_edited_at", None)
    previous_status = step.status
    previous_completed_by = step.completed_by
    previous_completed_date = step.completed_date
    effective_status = data.get("status", step.status)
    active_statuses = (
        ABAWorkflowStep.Status.IN_PROGRESS,
        ABAWorkflowStep.Status.COMPLETED,
    )
    if step.requires_bcba_selection:
        # BCBA steps (4, 8, 16, 18, 20): completed_by is the selected
        # BCBA from the active Doctor/BCBA list. An existing value is
        # preserved even if that BCBA was later deactivated/renamed.
        selected = str(data.get("completed_by", previous_completed_by) or "").strip()
        if not selected and effective_status in active_statuses:
            # Never leave the box empty: default to the client's
            # assigned BCBA when that BCBA is active.
            assigned = (client.assigned_bcba or "").strip()
            if assigned and Doctor.objects.filter(name=assigned, is_active=True).exists():
                selected = assigned
        if selected and selected != previous_completed_by:
            if not Doctor.objects.filter(name=selected, is_active=True).exists():
                return Response(
                    {"completed_by": "Select an active BCBA from the list."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        data["completed_by"] = selected
        if (
            effective_status == ABAWorkflowStep.Status.COMPLETED
            and not selected
        ):
            return Response(
                {"completed_by": "Select a BCBA to complete this step."},
                status=status.HTTP_400_BAD_REQUEST,
            )
    else:
        # Other steps: completed_by is the logged-in person, set below.
        # Ignore any client-sent value so it cannot be spoofed.
        data.pop("completed_by", None)
    serializer = WorkflowStepSerializer(step, data=data, partial=True)
    serializer.is_valid(raise_exception=True)
    step = serializer.save()

    if step.status in active_statuses:
        # Choosing In Progress/Completed stamps today's date and fills
        # completed_by. A manually posted date is respected; only a
        # blank date is auto-filled (today on a status change, the
        # existing date when the status itself did not change).
        if not step.completed_date:
            step.completed_date = (
                previous_completed_date
                if step.status == previous_status and previous_completed_date
                else timezone.localdate()
            )
        if not step.requires_bcba_selection and (
            step.status != previous_status or not step.completed_by
        ):
            step.completed_by = editor_name(request)
    elif step.status == ABAWorkflowStep.Status.NOT_APPLICABLE:
        step.completed_date = None
    step.last_edited_by = editor_name(request)
    step.last_edited_at = timezone.now()
    step.save()
    return Response(WorkflowStepSerializer(step).data)


# --------------------------------------------------------------------------
# Doctors (Administrator only, as in the legacy app)
# --------------------------------------------------------------------------

@api_view(["GET", "POST"])
@permission_classes([IsAppAdministrator])
def doctor_list(request):
    if request.method == "POST":
        serializer = DoctorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    doctors = Doctor.objects.all()
    return Response(
        {"count": doctors.count(), "results": DoctorSerializer(doctors, many=True).data}
    )


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAppAdministrator])
def doctor_detail(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    if request.method == "GET":
        return Response(DoctorSerializer(doctor).data)
    if request.method == "DELETE":
        doctor.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    serializer = DoctorSerializer(
        doctor, data=request.data, partial=request.method == "PATCH"
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


# --------------------------------------------------------------------------
# Employees (Administrator only; password hashes never returned)
# --------------------------------------------------------------------------

@api_view(["GET", "POST"])
@permission_classes([IsAppAdministrator])
def employee_list(request):
    if request.method == "POST":
        serializer = EmployeeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    employees = EmployeeUser.objects.all().order_by("full_name")
    return Response(
        {
            "count": employees.count(),
            "results": EmployeeSerializer(employees, many=True).data,
        }
    )


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAppAdministrator])
def employee_detail(request, pk):
    employee = get_object_or_404(EmployeeUser, pk=pk)
    identity = current_identity(request)
    is_self = bool(identity and identity.get("employee_id") == employee.id)

    if request.method == "GET":
        return Response(EmployeeSerializer(employee).data)
    if request.method == "DELETE":
        if is_self:
            return Response(
                {"detail": "You cannot delete your own employee account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        employee.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    if is_self:
        if request.data.get("is_active") is False:
            return Response(
                {"detail": "You cannot deactivate your own employee account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if request.data.get("role") and request.data.get("role") != "Administrator":
            return Response(
                {"detail": "You cannot remove your own Administrator role."},
                status=status.HTTP_400_BAD_REQUEST,
            )
    serializer = EmployeeSerializer(
        employee, data=request.data, partial=request.method == "PATCH"
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


# --------------------------------------------------------------------------
# Reports (Administrator only)
# --------------------------------------------------------------------------

def report_data(request):
    clients = list(filtered_clients(request, report=True))
    total_steps = sum(len(client.applicable_workflow_steps()) for client in clients)
    completed_steps = sum(
        sum(
            step.status == ABAWorkflowStep.Status.COMPLETED
            for step in client.applicable_workflow_steps()
        )
        for client in clients
    )
    return clients, {
        "total_clients": len(clients),
        "critical_count": sum(c.priority_level == "Critical" for c in clients),
        "active_count": sum(c.overall_status == "Active" for c in clients),
        "workflow_completion": round((completed_steps / total_steps) * 100)
        if total_steps
        else 0,
        "completed_count": sum(c.workflow_progress >= 100 for c in clients),
        "average_progress": round(
            sum(c.workflow_progress for c in clients) / len(clients)
        )
        if clients
        else 0,
    }


def employee_performance(clients):
    """Honest workload summary from assignment fields already on each case."""
    people = {}
    for client in clients:
        for name, role in (
            (client.assigned_bcba, "BCBA"),
            (client.assigned_intake_coordinator, "Intake Coordinator"),
        ):
            name = (name or "").strip()
            if not name:
                continue
            key = (name, role)
            row = people.setdefault(
                key,
                {
                    "name": name,
                    "role": role,
                    "cases": 0,
                    "active": 0,
                    "critical": 0,
                    "completed": 0,
                    "_progress": 0,
                },
            )
            row["cases"] += 1
            row["active"] += client.overall_status == "Active"
            row["critical"] += client.priority_level == "Critical"
            row["completed"] += client.workflow_progress >= 100
            row["_progress"] += client.workflow_progress
    rows = []
    for row in people.values():
        row["average_progress"] = round(row.pop("_progress") / row["cases"])
        rows.append(row)
    return sorted(rows, key=lambda r: (-r["cases"], r["name"]))


@api_view(["GET"])
@permission_classes([IsAppAdministrator])
def reports_view(request):
    clients, summary = report_data(request)
    return Response(
        {
            "summary": summary,
            "employee_performance": employee_performance(clients),
            "count": len(clients),
            "results": ClientListSerializer(clients, many=True).data,
            "choices": {
                "priority": [value for value, _ in Client.PRIORITY_CHOICES],
                "insurance": [value for value, _ in Client.INSURANCE_CHOICES],
                "overall_status": [value for value, _ in Client.OVERALL_STATUS_CHOICES],
            },
        }
    )


@api_view(["GET"])
@permission_classes([IsAppAdministrator])
def reports_csv(request):
    clients, _summary = report_data(request)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="aba_client_report_{timezone.localdate():%Y-%m-%d}.csv"'
    )
    writer = csv.writer(response)
    writer.writerow(
        [
            "Client",
            "Insurance",
            "Overall Status",
            "Current Workflow Step",
            "Workflow Progress (%)",
            "Priority",
            "Priority Score",
            "Assigned BCBA",
            "Intake Coordinator",
            "Waiting Days",
        ]
    )
    for client in clients:
        writer.writerow(
            [
                client.client_name,
                client.insurance,
                client.overall_status,
                client.current_workflow_stage,
                client.workflow_progress,
                client.priority_level,
                client.priority_score,
                client.assigned_bcba,
                client.assigned_intake_coordinator,
                client.waiting_days,
            ]
        )
    return response
