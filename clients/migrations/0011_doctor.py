from django.db import migrations, models


def seed_doctors(apps, schema_editor):
    Doctor = apps.get_model("clients", "Doctor")
    for name in ("Doctor 1", "Doctor 2", "Doctor 3", "Doctor 4"):
        Doctor.objects.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("clients", "0010_alter_client_location")]

    operations = [
        migrations.CreateModel(
            name="Doctor",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=150, unique=True)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ("name",)},
        ),
        migrations.RunPython(seed_doctors, migrations.RunPython.noop),
    ]
