from datetime import date

from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date

from accounts.models import User
from .models import ABA_WORKFLOW_STAGES, ABAWorkflowAttachment, ABAWorkflowStep, Client, Doctor
from .forms import ClientForm
from django.db.models import Q
from django.core.paginator import Paginator


def _ensure_workflow_steps(client):
    """Initialize any missing canonical ABA workflow steps for a client."""
    existing_numbers = set(client.workflow_steps.values_list("step_number", flat=True))
    ABAWorkflowStep.objects.bulk_create([
        ABAWorkflowStep(
            client=client,
            step_number=number,
            name=name,
            date_label=date_label,
            pcp_required=pcp_required,
        )
        for number, (name, date_label, pcp_required) in enumerate(ABA_WORKFLOW_STAGES, start=1)
        if number not in existing_numbers
    ])


def _editor_name(request):
    return request.session.get("name") or request.session.get("username", "")


def _save_new_client(form):
    """Create a client and its canonical ABA workflow from one form submission."""
    client = form.save()
    _ensure_workflow_steps(client)
    return client


def _save_workflow_changes(request, client):
    """Persist the single ABA workflow used by both explicit save and autosave."""
    _ensure_workflow_steps(client)
    valid_statuses = {value for value, _label in ABAWorkflowStep.Status.choices}
    applicable_steps = client.applicable_workflow_steps()
    editor_name = _editor_name(request)

    for step in applicable_steps:
        status_key = f"status_{step.id}"
        date_key = f"date_{step.id}"
        notes_key = f"notes_{step.id}"
        completed_by_key = f"completed_by_{step.id}"
        if not any(key in request.POST for key in (status_key, date_key, notes_key, completed_by_key)):
            continue

        status = request.POST.get(status_key, step.status)
        if status not in valid_statuses:
            continue

        completed_date = parse_date(request.POST.get(date_key, ""))
        if status == ABAWorkflowStep.Status.COMPLETED and not completed_date:
            completed_date = date.today()
        elif status == ABAWorkflowStep.Status.NOT_APPLICABLE:
            completed_date = None

        step.status = status
        step.completed_date = completed_date
        step.notes = request.POST.get(notes_key, step.notes)
        if status == ABAWorkflowStep.Status.COMPLETED:
            step.completed_by = request.POST.get(completed_by_key) or step.completed_by or editor_name
        step.last_edited_by = editor_name
        step.last_edited_at = timezone.now()
        step.save()

        for uploaded_file in request.FILES.getlist(f"attachments_{step.id}"):
            ABAWorkflowAttachment.objects.create(
                step=step,
                file=uploaded_file,
                uploaded_by=editor_name,
            )

def client_list(request):

    if "user_id" not in request.session:
        return redirect("/")

    add_form = ClientForm()
    show_add_modal = request.GET.get("add") == "1"
    if request.method == "POST":
        if request.session.get("role") != "Administrator":
            return redirect("/clients/")

        add_form = ClientForm(request.POST)
        if add_form.is_valid():
            _save_new_client(add_form)
            return redirect("/clients/")
        show_add_modal = True

    clients = Client.objects.all().order_by("-priority_score")

    search = request.GET.get("search")

    priority = request.GET.get("priority")

    insurance = request.GET.get("insurance")

    stage = request.GET.get("stage")

    if search:

        clients = clients.filter(
            Q(client_name__icontains=search) |
            Q(location__icontains=search) |
            Q(insurance__icontains=search) |
            Q(priority_level__icontains=search)

        )

    if priority:

        clients = clients.filter(
            priority_level=priority
        )

    if insurance:

        clients = clients.filter(
            insurance=insurance
        )

    if stage:

        clients = clients.filter(
            intake_stage=stage
        )

    paginator = Paginator(clients, 10)

    page = request.GET.get("page")

    clients = paginator.get_page(page)

    return render(

        request,

        "clients/client_list.html",

        {

            "clients": clients,
            "add_form": add_form,
            "show_add_modal": show_add_modal,

        }

    )


def add_client(request):

    if request.session.get("role") != "Administrator":
        return redirect("/clients/")

    form = ClientForm(request.POST or None)

    if form.is_valid():
        _save_new_client(form)
        return redirect("/clients/")

    return render(request, "clients/add_client.html", {
        "form": form
    })


def edit_client(request, pk):

    if request.session.get("role") != "Administrator":
        return redirect("/clients/")

    client = get_object_or_404(Client, id=pk)

    form = ClientForm(request.POST or None, instance=client)

    if form.is_valid():
        client = form.save(commit=False)
        client.profile_last_edited_by = _editor_name(request)
        client.profile_last_edited_at = timezone.now()
        client.save()
        _ensure_workflow_steps(client)
        return redirect("/clients/")

    return render(request, "clients/edit_client.html", {
        "form": form
    })


def delete_client(request, pk):

    if request.session.get("role") != "Administrator":
        return redirect("/clients/")

    client = get_object_or_404(Client, id=pk)

    client.delete()

    return redirect("client_list")


def client_workflow_edit(request, pk):
    if request.session.get("role") != "Administrator":
        return redirect("/clients/")

    client = get_object_or_404(Client, id=pk)
    _ensure_workflow_steps(client)
    if request.method == "POST":
        _save_workflow_changes(request, client)
        return redirect("client_workflow_edit", pk=client.pk)

    return _render_client_detail(request, client, edit_mode=True)


def workflow_autosave(request, pk):
    if request.method != "POST" or request.session.get("role") != "Administrator":
        return JsonResponse({"saved": False}, status=403)

    client = get_object_or_404(Client, id=pk)
    _save_workflow_changes(request, client)
    return JsonResponse({"saved": True, "saved_at": timezone.localtime().strftime("%I:%M %p")})


def _render_client_detail(request, client, *, edit_mode):
    _ensure_workflow_steps(client)
    return render(request, "clients/client_detail.html", {
        "client": client,
        "workflow_steps": client.applicable_workflow_steps(),
        "workflow_statuses": ABAWorkflowStep.Status.choices,
        "can_edit_workflow": edit_mode,
        "edit_mode": edit_mode,
        "editing_admin": _editor_name(request),
        "doctor_names": list(Doctor.objects.filter(is_active=True).values_list("name", flat=True)),
    })


def client_detail(request, pk):

    client = get_object_or_404(Client, id=pk)
    return _render_client_detail(request, client, edit_mode=False)


def doctor_list(request):
    if request.session.get("role") != "Administrator":
        return redirect("/dashboard/")
    return render(request, "clients/doctor_list.html", {"doctors": Doctor.objects.all()})


def add_doctor(request):
    if request.session.get("role") != "Administrator":
        return redirect("/dashboard/")
    name = request.POST.get("name", "").strip()
    if request.method == "POST" and name:
        Doctor.objects.get_or_create(name=name)
    return redirect("doctor_list")


def edit_doctor(request, pk):
    if request.session.get("role") != "Administrator":
        return redirect("/dashboard/")
    doctor = get_object_or_404(Doctor, pk=pk)
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        if name:
            doctor.name = name
            doctor.is_active = request.POST.get("is_active") == "on"
            doctor.save()
        return redirect("doctor_list")
    return render(request, "clients/edit_doctor.html", {"doctor": doctor})


def delete_doctor(request, pk):
    if request.session.get("role") != "Administrator":
        return redirect("/dashboard/")
    if request.method == "POST":
        get_object_or_404(Doctor, pk=pk).delete()
    return redirect("doctor_list")
