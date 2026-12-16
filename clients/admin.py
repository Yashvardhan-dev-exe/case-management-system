from django.contrib import admin
from .models import ABAWorkflowAttachment, ABAWorkflowStep, Client, Doctor

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):

    list_display = (
        "client_name",
        "age",
        "insurance",
        "client_urgency",
        "priority_level",
        "priority_score",
    )

    search_fields = (
        "client_name",
        "insurance",
        "location",
    )

    list_filter = (
        "priority_level",
        "insurance",
    )


@admin.register(ABAWorkflowStep)
class ABAWorkflowStepAdmin(admin.ModelAdmin):
    list_display = ("client", "step_number", "name", "status", "completed_date", "completed_by")
    list_filter = ("status", "pcp_required")
    search_fields = ("client__client_name", "name", "completed_by")


@admin.register(ABAWorkflowAttachment)
class ABAWorkflowAttachmentAdmin(admin.ModelAdmin):
    list_display = ("step", "file", "uploaded_by", "uploaded_at")
    search_fields = ("step__client__client_name", "uploaded_by")


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name",)
