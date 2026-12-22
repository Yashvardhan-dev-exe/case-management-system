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


def _current_employee(request):
    """Logged-in employee from DB (role/name never trusted from session)."""
    employee_id = request.session.get("user_id")
    if not employee_id:
        return None
    return User.objects.filter(id=employee_id, is_active=True).first()


def _is_logged_in(request):
    return _current_employee(request) is not None or (
        getattr(request, "user", None) is not None
        and request.user.is_authenticated
    )


def _is_admin(request):
    employee = _current_employee(request)
    if employee is not None:
        return employee.role == "Administrator"
    user = getattr(request, "user", None)
    return bool(
        user is not None
        and user.is_authenticated
        and (user.is_staff or user.is_superuser)
    )


def _editor_name(request):
    """Actual logged-in person (name + username), not the generic role."""
    employee = _current_employee(request)
    if employee is not None:
        name = (employee.full_name or "").strip()
        username = (employee.username or "").strip()
        if name and username and name.lower() != username.lower():
            return f"{name} ({username})"
        return name or username
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        name = (user.get_full_name() or "").strip()
        if name and name.lower() != user.username.lower():
            return f"{name} ({user.username})"
        return name or user.username
    return request.session.get("name") or request.session.get("username", "")


def _save_new_client(form):
    """Create a client and its canonical ABA workflow from one form submission."""
    client = form.save()
    _ensure_workflow_steps(client)
    return client


def _save_workflow_changes(request, client):
    """Persist workflow for explicit save and autosave.

    Returns (updated_steps, warnings). Only steps whose values actually
    change get a new last_edited_by/at; autosave posts every step, so
    untouched steps keep their original audit record.
    """
    _ensure_workflow_steps(client)
    valid_statuses = {value for value, _label in ABAWorkflowStep.Status.choices}
    applicable_steps = client.applicable_workflow_steps()
    editor_name = _editor_name(request)
    today = timezone.localdate()
    active_bcba_names = set(
        Doctor.objects.filter(is_active=True).values_list("name", flat=True)
    )
    assigned_bcba = (client.assigned_bcba or "").strip()
    updated_steps = []
    warnings = []

    for step in applicable_steps:
        status_key = f"status_{step.id}"
        date_key = f"date_{step.id}"
        notes_key = f"notes_{step.id}"
        completed_by_key = f"completed_by_{step.id}"
        if not any(key in request.POST for key in (status_key, date_key, notes_key, completed_by_key)):
            continue

        status = request.POST.get(status_key, step.status)
        if status not in valid_statuses:
            warnings.append(f"Step {step.step_number}: invalid status was not saved.")
            continue
        status_changed = status != step.status

        raw_date = (request.POST.get(date_key) or "").strip()
        completed_date = parse_date(raw_date) if raw_date else None
        if raw_date and completed_date is None:
            warnings.append(f"Step {step.step_number}: invalid date was not saved.")
            completed_date = step.completed_date
        if status in (ABAWorkflowStep.Status.IN_PROGRESS, ABAWorkflowStep.Status.COMPLETED):
            # Choosing In Progress/Completed stamps today's date. A date
            # posted by the UI (auto-filled today, or manually picked
            # afterwards) is respected; only a blank date is filled here.
            if completed_date is None:
                completed_date = step.completed_date if not status_changed else None
            if completed_date is None:
                completed_date = today
        elif status == ABAWorkflowStep.Status.NOT_APPLICABLE:
            completed_date = None

        notes = request.POST.get(notes_key, step.notes)
        if step.requires_bcba_selection:
            # BCBA steps (4, 8, 16, 18, 20): completed_by is the
            # selected BCBA. Preserve an existing value even if that
            # BCBA is no longer active; reject new unknown values.
            selected = (request.POST.get(completed_by_key) or "").strip()
            if selected and (
                selected == step.completed_by or selected in active_bcba_names
            ):
                completed_by = selected
            elif selected:
                completed_by = step.completed_by
                warnings.append(
                    f"Step {step.step_number}: select an active BCBA; "
                    "the previous value was kept."
                )
            elif status in (ABAWorkflowStep.Status.IN_PROGRESS, ABAWorkflowStep.Status.COMPLETED):
                # Never leave the box empty: fall back to the client's
                # assigned BCBA when that BCBA is active, else keep any
                # existing value and warn visibly.
                if assigned_bcba in active_bcba_names:
                    completed_by = assigned_bcba
                else:
                    completed_by = step.completed_by
                    if not completed_by:
                        warnings.append(
                            f"Step {step.step_number}: select a BCBA for this step."
                        )
            else:
                completed_by = step.completed_by
        elif status in (ABAWorkflowStep.Status.IN_PROGRESS, ABAWorkflowStep.Status.COMPLETED):
            # Other steps: completed_by is the logged-in person,
            # server-side only (the posted value is ignored so it
            # cannot be spoofed or left empty by a disabled field).
            completed_by = editor_name if (status_changed or not step.completed_by) else step.completed_by
        else:
            completed_by = step.completed_by

        uploaded_files = request.FILES.getlist(f"attachments_{step.id}")
        changed = (
            status != step.status
            or completed_date != step.completed_date
            or notes != step.notes
            or completed_by != step.completed_by
            or bool(uploaded_files)
        )
        if not changed:
            continue

        step.status = status
        step.completed_date = completed_date
        step.notes = notes
        step.completed_by = completed_by
        step.last_edited_by = editor_name
        step.last_edited_at = timezone.now()
        step.save()
        updated_steps.append(step)

        for uploaded_file in uploaded_files:
            ABAWorkflowAttachment.objects.create(
                step=step,
                file=uploaded_file,
                uploaded_by=editor_name,
            )

    return updated_steps, warnings

def client_list(request):

    if not _is_logged_in(request):
        return redirect("/")

    add_form = ClientForm()
    show_add_modal = request.GET.get("add") == "1"
    if request.method == "POST":
        if not _is_admin(request):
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

    if not _is_admin(request):
        return redirect("/clients/")

    form = ClientForm(request.POST or None)

    if form.is_valid():
        _save_new_client(form)
        return redirect("/clients/")

    return render(request, "clients/add_client.html", {
        "form": form
    })


def edit_client(request, pk):

    if not _is_admin(request):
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
        "form": form,
        "client": client,
    })


def delete_client(request, pk):

    if not _is_admin(request):
        return redirect("/clients/")

    client = get_object_or_404(Client, id=pk)

    if request.method != "POST":
        return redirect("client_detail", pk=client.pk)

    client.delete()

    return redirect("client_list")


def client_workflow_edit(request, pk):
    if not _is_admin(request):
        return redirect("/clients/")

    client = get_object_or_404(Client, id=pk)
    _ensure_workflow_steps(client)
    if request.method == "POST":
        _save_workflow_changes(request, client)
        return redirect("client_workflow_edit", pk=client.pk)

    return _render_client_detail(request, client, edit_mode=True)


def workflow_autosave(request, pk):
    if request.method != "POST" or not _is_admin(request):
        return JsonResponse(
            {"saved": False, "error": "You must be logged in as an Administrator to save the workflow."},
            status=403,
        )

    client = get_object_or_404(Client, id=pk)
    _updated, warnings = _save_workflow_changes(request, client)
    client.refresh_from_db()
    steps = client.applicable_workflow_steps()
    return JsonResponse({
        "saved": True,
        "saved_at": timezone.localtime().strftime("%I:%M %p"),
        "warnings": warnings,
        "progress": client.workflow_progress,
        "current_stage": client.current_workflow_stage,
        "steps": [
            {
                "id": step.id,
                "step_number": step.step_number,
                "status": step.status,
                "completed_date": step.completed_date.isoformat() if step.completed_date else "",
                "completed_by": step.completed_by,
                "last_edited_by": step.last_edited_by,
                "last_edited_at": (
                    timezone.localtime(step.last_edited_at).strftime("%b %d, %Y, %I:%M %p")
                    if step.last_edited_at else ""
                ),
            }
            for step in steps
        ],
    })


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
    if not _is_logged_in(request):
        return redirect("/")

    client = get_object_or_404(Client, id=pk)
    return _render_client_detail(request, client, edit_mode=False)


def doctor_list(request):
    if not _is_admin(request):
        return redirect("/dashboard/")
    return render(request, "clients/doctor_list.html", {"doctors": Doctor.objects.all()})


def add_doctor(request):
    if not _is_admin(request):
        return redirect("/dashboard/")
    name = request.POST.get("name", "").strip()
    if request.method == "POST" and name:
        Doctor.objects.get_or_create(name=name)
    return redirect("doctor_list")


def edit_doctor(request, pk):
    if not _is_admin(request):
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
    if not _is_admin(request):
        return redirect("/dashboard/")
    if request.method == "POST":
        get_object_or_404(Doctor, pk=pk).delete()
    return redirect("doctor_list")
