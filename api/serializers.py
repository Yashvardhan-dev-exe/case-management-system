from rest_framework import serializers

from accounts.models import User as EmployeeUser
from clients.models import ABAWorkflowStep, Client, Doctor


class ClientListSerializer(serializers.ModelSerializer):
    """Safe summary fields only — no phone, email, member ID or notes."""

    workflow_progress = serializers.IntegerField(read_only=True)
    current_workflow_stage = serializers.CharField(read_only=True)

    class Meta:
        model = Client
        fields = [
            "id",
            "client_name",
            "age",
            "gender",
            "location",
            "insurance",
            "overall_status",
            "intake_stage",
            "priority_score",
            "priority_level",
            "assigned_bcba",
            "assigned_intake_coordinator",
            "waiting_days",
            "expected_start_date",
            "workflow_progress",
            "current_workflow_stage",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class ClientDetailSerializer(serializers.ModelSerializer):
    """Full client record. Only ever served to authenticated users."""

    workflow_progress = serializers.IntegerField(read_only=True)
    current_workflow_stage = serializers.CharField(read_only=True)
    age = serializers.IntegerField(required=False, min_value=0)

    class Meta:
        model = Client
        fields = [
            "id",
            "client_name",
            "date_of_birth",
            "guardian_name",
            "primary_phone",
            "email",
            "age",
            "gender",
            "location",
            "diagnosis",
            "insurance",
            "secondary_insurance",
            "insurance_plan",
            "member_id",
            "authorization_required",
            "insurance_response",
            "communication_rating",
            "client_urgency",
            "intake_stage",
            "waiting_days",
            "therapy_expected_hours",
            "location_available",
            "assigned_bcba",
            "assigned_intake_coordinator",
            "overall_status",
            "expected_start_date",
            "client_notes",
            "admin_notes",
            "profile_last_edited_by",
            "profile_last_edited_at",
            "priority_score",
            "priority_level",
            "workflow_progress",
            "current_workflow_stage",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "profile_last_edited_by",
            "profile_last_edited_at",
            "priority_score",
            "priority_level",
            "workflow_progress",
            "current_workflow_stage",
            "created_at",
            "updated_at",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Admin notes are Administrator-only. Omit the key entirely for
        # Viewer responses so it never reaches their browser.
        if not self.context.get("is_admin"):
            data.pop("admin_notes", None)
        return data

    def validate(self, attrs):
        date_of_birth = attrs.get(
            "date_of_birth", getattr(self.instance, "date_of_birth", None)
        )
        age = attrs.get("age", getattr(self.instance, "age", None))
        if not date_of_birth and age is None:
            raise serializers.ValidationError(
                {"date_of_birth": "Date of birth is required."}
            )
        for field in ("insurance_response", "communication_rating", "client_urgency"):
            value = attrs.get(field, getattr(self.instance, field, 3))
            if value is not None and not 1 <= value <= 5:
                raise serializers.ValidationError(
                    {field: "Enter a value between 1 and 5."}
                )
        return attrs


class WorkflowStepSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    applicable = serializers.SerializerMethodField()
    requires_bcba_selection = serializers.BooleanField(read_only=True)

    class Meta:
        model = ABAWorkflowStep
        fields = [
            "id",
            "client",
            "step_number",
            "name",
            "date_label",
            "pcp_required",
            "applicable",
            "requires_bcba_selection",
            "status",
            "status_label",
            "completed_date",
            "completed_by",
            "notes",
            "last_edited_by",
            "last_edited_at",
        ]
        read_only_fields = [
            "id",
            "client",
            "step_number",
            "name",
            "date_label",
            "pcp_required",
            "applicable",
            "requires_bcba_selection",
            "status_label",
            "last_edited_by",
            "last_edited_at",
        ]

    def get_applicable(self, step):
        return not step.pcp_required or step.client.requires_pcp_workflow


class DoctorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Doctor
        fields = ["id", "name", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class EmployeeSerializer(serializers.ModelSerializer):
    """Employee account. The password hash is never returned."""

    password = serializers.CharField(
        write_only=True, required=False, allow_blank=True, trim_whitespace=False
    )

    class Meta:
        model = EmployeeUser
        fields = [
            "id",
            "full_name",
            "username",
            "email",
            "password",
            "role",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs):
        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError(
                {"password": "Password is required for a new employee."}
            )
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        employee = EmployeeUser(**validated_data)
        employee.set_password(password)
        employee.save()
        return employee

    def update(self, instance, validated_data):
        password = validated_data.pop("password", "")
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance
