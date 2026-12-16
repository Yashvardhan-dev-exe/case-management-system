from django.db import migrations


WORKFLOW_STAGES = (
    ("Inquiry Received", "Inquiry Date", False),
    ("Admission Packet Sent to Parent (Document Request)", "Sent Date", False),
    ("Diagnostic Report Received", "Received Date", False),
    ("Diagnostic Report Verified by BCBA", "Verification Date", False),
    ("Insurance Benefits Verification Initiated", "Verification Date", False),
    ("Eligibility Discussed with Parent", "Contact Date", False),
    ("Initial Prior Authorization Form Prepared", "Preparation Date", False),
    ("Initial Prior Authorization Signed by BCBA", "Signature Date", False),
    ("Initial Prior Authorization Signed by PCP", "PCP Signature Date", True),
    ("Initial Prior Authorization Submitted to Insurance", "Submission Date", False),
    ("Initial Prior Authorization Approved", "Approval Date", False),
    ("Authorization Shared with Billing & Clinical Team", "Shared Date", False),
    ("Client Created in Hi Rasmus & Documents Uploaded", "Entry Date", False),
    ("Assessment Scheduled", "Scheduled Date", False),
    ("Assessment Completed", "Completion Date", False),
    ("Assessment Report Prepared by BCBA", "Report Date", False),
    ("Assessment Report Signed by Parent", "Parent Signature Date", False),
    ("Assessment Report Signed by BCBA", "BCBA Signature Date", False),
    ("Treatment Plan & Final Prior Authorization Prepared", "Preparation Date", False),
    ("Treatment Plan Signed by BCBA", "Signature Date", False),
    ("Treatment Plan Signed by PCP", "PCP Signature Date", True),
    ("Signed Documents Received from PCP", "Received Date", True),
    ("Final Authorization Package Submitted to Insurance", "Submission Date", False),
    ("Final Insurance Authorization Approved", "Approval Date", False),
    ("Final Authorization Uploaded to Hi Rasmus", "Upload Date", False),
    ("Therapy Start Date Scheduled", "Scheduled Date", False),
    ("Child Started ABA Therapy", "Start Date", False),
)


def create_workflow_steps(apps, schema_editor):
    Client = apps.get_model("clients", "Client")
    ABAWorkflowStep = apps.get_model("clients", "ABAWorkflowStep")
    steps = []
    for client in Client.objects.all():
        existing_numbers = set(
            ABAWorkflowStep.objects.filter(client_id=client.id).values_list("step_number", flat=True)
        )
        for number, (name, date_label, pcp_required) in enumerate(WORKFLOW_STAGES, start=1):
            if number not in existing_numbers:
                steps.append(ABAWorkflowStep(
                    client_id=client.id,
                    step_number=number,
                    name=name,
                    date_label=date_label,
                    pcp_required=pcp_required,
                ))
    ABAWorkflowStep.objects.bulk_create(steps)


class Migration(migrations.Migration):
    dependencies = [("clients", "0005_client_assigned_bcba_and_more")]
    operations = [migrations.RunPython(create_workflow_steps, migrations.RunPython.noop)]
