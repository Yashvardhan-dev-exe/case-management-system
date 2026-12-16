from collections import Counter
from datetime import timedelta

from django.db.models import Count
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.utils import timezone

from clients.models import ABAWorkflowStep, Client
from .models import PerformanceWorkbook
from .performance import performance_context, read_performance_workbook


def _latest_performance_data():
    workbook = PerformanceWorkbook.objects.first()
    if not workbook:
        return None, None
    try:
        with workbook.file.open("rb") as uploaded_file:
            return workbook, read_performance_workbook(uploaded_file)
    except (OSError, ValueError):
        return workbook, None


def dashboard(request):
    if "user_id" not in request.session:
        return redirect("/")

    today = timezone.localdate()
    upcoming_start_dates = Client.objects.filter(
        expected_start_date__gte=today
    ).order_by("expected_start_date", "client_name")

    # Prefetching keeps the calculated current_workflow_stage property from
    # making an additional query for every case.
    dashboard_clients = list(Client.objects.prefetch_related("workflow_steps"))
    overall_status_counts = Counter(client.overall_status for client in dashboard_clients)

    active_clients = Client.objects.filter(
        overall_status="Active"
    ).prefetch_related("workflow_steps").order_by("-priority_score", "client_name")

    assessment_scheduled = sum(
        client.current_workflow_stage == "Assessment Scheduled"
        for client in dashboard_clients
    )

    attention_items = []
    for client in dashboard_clients:
        current_stage = client.current_workflow_stage

        if client.waiting_days > 5:
            attention_items.append({
                "severity": 1,
                "client": client,
                "title": "Workflow follow-up overdue",
                "detail": f"Waiting {client.waiting_days} days at {current_stage}.",
            })

        missing_fields = []
        if not client.guardian_name:
            missing_fields.append("guardian")
        if not client.primary_phone:
            missing_fields.append("phone")
        if not client.email:
            missing_fields.append("email")
        if not client.member_id:
            missing_fields.append("member ID")
        if missing_fields:
            attention_items.append({
                "severity": 2,
                "client": client,
                "title": "Profile information missing",
                "detail": "Missing " + ", ".join(missing_fields) + ".",
            })

        if client.expected_start_date and today <= client.expected_start_date <= today + timedelta(days=14):
            attention_items.append({
                "severity": 2,
                "client": client,
                "title": "Expected start approaching",
                "detail": f"Expected start date: {client.expected_start_date:%b %d, %Y}.",
            })

    attention_items.sort(
        key=lambda item: (item["severity"], -item["client"].priority_score, item["client"].client_name)
    )

    insurance_counts = Client.objects.values("insurance").annotate(
        count=Count("id")
    ).order_by("insurance")

    performance_workbook, performance_data = _latest_performance_data()
    context = {
        "total_cases": len(dashboard_clients),
        "active_cases": active_clients.count(),
        "pending_intake": Client.objects.filter(overall_status__in=["Inquiry", "Intake"]).count(),
        "assessment_scheduled": assessment_scheduled,
        "ready_to_start": Client.objects.filter(overall_status="Ready to Start").count(),
        "therapy_started": Client.objects.filter(
            workflow_steps__step_number=27,
            workflow_steps__status=ABAWorkflowStep.Status.COMPLETED,
        ).distinct().count(),
        "upcoming_start_count": upcoming_start_dates.count(),
        "intake_chart_labels": [label for _value, label in Client.OVERALL_STATUS_CHOICES],
        "intake_chart_values": [
            overall_status_counts[value]
            for value, _label in Client.OVERALL_STATUS_CHOICES
        ],
        "insurance_chart_labels": [item["insurance"] for item in insurance_counts],
        "insurance_chart_values": [item["count"] for item in insurance_counts],
        "priority_queue": active_clients[:10],
        "upcoming_starts": upcoming_start_dates[:10],
        "attention_items": attention_items[:12],
        "performance_workbook": performance_workbook,
        **performance_context(performance_data),
    }
    return render(request, "dashboard/dashboard.html", context)


def upload_performance_workbook(request):
    if "user_id" not in request.session:
        return redirect("/")
    if request.method != "POST" or request.session.get("role") != "Administrator":
        return redirect("/dashboard/")

    uploaded_file = request.FILES.get("performance_workbook")
    if not uploaded_file:
        messages.error(request, "Choose an Excel workbook before uploading.")
        return redirect("/dashboard/")
    if not uploaded_file.name.lower().endswith(".xlsx"):
        messages.error(request, "Upload an .xlsx performance workbook.")
        return redirect("/dashboard/")
    try:
        read_performance_workbook(uploaded_file)
        uploaded_file.seek(0)
    except (OSError, ValueError) as error:
        messages.error(request, f"Workbook was not uploaded: {error}")
        return redirect("/dashboard/")

    PerformanceWorkbook.objects.create(
        file=uploaded_file,
        original_name=uploaded_file.name,
        uploaded_by=request.session.get("name") or request.session.get("username", ""),
    )
    messages.success(request, "Performance workbook uploaded. The dashboard now uses this latest file.")
    return redirect("/dashboard/")


def performance_version(request):
    if "user_id" not in request.session:
        return JsonResponse({"version": None}, status=401)
    workbook = PerformanceWorkbook.objects.first()
    response = JsonResponse({
        "version": f"{workbook.id}:{workbook.uploaded_at.isoformat()}" if workbook else None,
    })
    response["Cache-Control"] = "no-store"
    return response
