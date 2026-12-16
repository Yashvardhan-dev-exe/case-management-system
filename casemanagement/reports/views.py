import csv

from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from clients.models import Client


def get_filtered_clients(request):
    clients = Client.objects.prefetch_related("workflow_steps").order_by("client_name")
    priority = request.GET.get("priority", "")
    insurance = request.GET.get("insurance", "")
    overall_status = request.GET.get("overall_status", "")

    if priority:
        clients = clients.filter(priority_level=priority)
    if insurance:
        clients = clients.filter(insurance=insurance)
    if overall_status:
        clients = clients.filter(overall_status=overall_status)

    return clients, priority, insurance, overall_status


def reports_dashboard(request):
    if request.session.get("role") != "Administrator":
        return redirect("/dashboard/")

    clients, priority, insurance, overall_status = get_filtered_clients(request)
    clients = list(clients)

    total_steps = sum(len(client.applicable_workflow_steps()) for client in clients)
    completed_steps = sum(
        sum(step.status == "completed" for step in client.applicable_workflow_steps())
        for client in clients
    )
    workflow_completion = round((completed_steps / total_steps) * 100) if total_steps else 0

    context = {
        "clients": clients,
        "total_clients": len(clients),
        "critical_count": sum(client.priority_level == "Critical" for client in clients),
        "active_count": sum(client.overall_status == "Active" for client in clients),
        "workflow_completion": workflow_completion,
        "priority": priority,
        "insurance": insurance,
        "overall_status": overall_status,
        "insurance_choices": Client.INSURANCE_CHOICES,
        "overall_status_choices": Client.OVERALL_STATUS_CHOICES,
        "priority_choices": Client.PRIORITY_CHOICES,
    }
    return render(request, "reports/reports_dashboard.html", context)


def export_report_csv(request):
    if request.session.get("role") != "Administrator":
        return redirect("/dashboard/")

    clients, _, _, _ = get_filtered_clients(request)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="aba_client_report_{timezone.localdate():%Y-%m-%d}.csv"'
    )
    writer = csv.writer(response)
    writer.writerow([
        "Client", "Insurance", "Overall Status", "Current Workflow Step",
        "Workflow Progress (%)", "Priority", "Priority Score", "Assigned BCBA",
        "Intake Coordinator", "Waiting Days",
    ])
    for client in clients:
        writer.writerow([
            client.client_name, client.insurance, client.overall_status,
            client.current_workflow_stage, client.workflow_progress,
            client.priority_level, client.priority_score, client.assigned_bcba,
            client.assigned_intake_coordinator, client.waiting_days,
        ])
    return response
