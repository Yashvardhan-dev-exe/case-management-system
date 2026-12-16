# Generated manually for the ABA workflow feature.

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("clients", "0003_client_updated_at"),
    ]

    operations = [
        migrations.AlterField(
            model_name="client",
            name="insurance",
            field=models.CharField(
                choices=[
                    ("Cigna", "Cigna"),
                    ("Aetna", "Aetna"),
                    ("BlueCross", "BlueCross"),
                    ("WellPoint", "WellPoint"),
                    ("CHP/Superior Health", "CHP/Superior Health"),
                ],
                max_length=30,
            ),
        ),
        migrations.CreateModel(
            name="ABAWorkflowStep",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("step_number", models.PositiveSmallIntegerField()),
                ("name", models.CharField(max_length=255)),
                ("date_label", models.CharField(max_length=50)),
                ("pcp_required", models.BooleanField(default=False)),
                ("status", models.CharField(choices=[("not_started", "Not Started"), ("in_progress", "In Progress"), ("completed", "Completed"), ("not_applicable", "N/A")], default="not_started", max_length=20)),
                ("completed_date", models.DateField(blank=True, null=True)),
                ("completed_by", models.CharField(blank=True, max_length=150)),
                ("notes", models.TextField(blank=True)),
                ("client", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="workflow_steps", to="clients.client")),
            ],
            options={"ordering": ("step_number",)},
        ),
        migrations.AddConstraint(
            model_name="abaworkflowstep",
            constraint=models.UniqueConstraint(fields=("client", "step_number"), name="unique_client_aba_workflow_step"),
        ),
    ]
