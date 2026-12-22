from django import forms
from .models import Client, Doctor


class ClientForm(forms.ModelForm):
    diagnosis = forms.TypedChoiceField(
        label="Does the person have a diagnosis?",
        choices=((True, "Yes"), (False, "No")),
        coerce=lambda value: value == "True",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Assigned BCBA is chosen from the active BCBA (Doctor) list,
        # consistent with the BCBA workflow-step dropdowns. An existing
        # value is preserved even if that BCBA was later deactivated.
        bcba_names = list(
            Doctor.objects.filter(is_active=True).values_list("name", flat=True)
        )
        current = (self.instance.assigned_bcba or "").strip() if self.instance else ""
        if current and current not in bcba_names:
            bcba_names.append(current)
        self.fields["assigned_bcba"] = forms.ChoiceField(
            label="Assigned BCBA",
            required=False,
            choices=[("", "Select BCBA")] + [(name, name) for name in bcba_names],
            widget=forms.Select(attrs={"class": "form-select"}),
        )
        self.fields["date_of_birth"].required = True
        self.fields["age"].required = False
        self.fields["age"].widget.attrs["readonly"] = True
        for field_name in ("client_name", "date_of_birth", "age", "gender", "location", "diagnosis", "insurance"):
            self.fields[field_name].label = f"{self.fields[field_name].label} *"

    class Meta:
        model = Client

        exclude = [
            "priority_score",
            "priority_level",
            "created_at",
            "updated_at",
            "intake_stage",
            "waiting_days",
        ]

        widgets = {

            "client_name": forms.TextInput(attrs={
                "class": "form-control"
            }),

            "date_of_birth": forms.DateInput(attrs={"class": "form-control", "type": "date"}),

            "guardian_name": forms.TextInput(attrs={"class": "form-control"}),

            "primary_phone": forms.TextInput(attrs={"class": "form-control"}),

            "email": forms.EmailInput(attrs={"class": "form-control"}),

            "age": forms.NumberInput(attrs={
                "class": "form-control"
            }),

            "gender": forms.Select(attrs={
                "class": "form-select"
            }),

            "location": forms.Select(attrs={
                "class": "form-select"
            }),

            "insurance": forms.Select(attrs={
                "class": "form-select"
            }),

            "secondary_insurance": forms.TextInput(attrs={"class": "form-control", "placeholder": "Type secondary insurance, if applicable"}),

            "insurance_plan": forms.TextInput(attrs={"class": "form-control"}),

            "member_id": forms.TextInput(attrs={"class": "form-control"}),

            "authorization_required": forms.CheckboxInput(attrs={"class": "form-check-input"}),

            "assigned_bcba": forms.TextInput(attrs={"class": "form-control"}),

            "assigned_intake_coordinator": forms.TextInput(attrs={"class": "form-control"}),

            "overall_status": forms.Select(attrs={"class": "form-select"}),

            "expected_start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),

            "insurance_response": forms.Select(
                choices=[
                    (1, "1 - Very Slow"),
                    (2, "2 - Slow"),
                    (3, "3 - Average"),
                    (4, "4 - Fast"),
                    (5, "5 - Very Fast"),
                ],
                attrs={"class": "form-select"},
            ),

            "communication_rating": forms.Select(
                choices=[
                    (1, "1 - Poor"),
                    (2, "2 - Fair"),
                    (3, "3 - Average"),
                    (4, "4 - Good"),
                    (5, "5 - Excellent"),
                ],
                attrs={"class": "form-select"},
            ),

            "client_urgency": forms.Select(
                choices=[
                    (1, "1 - Very Low"),
                    (2, "2 - Low"),
                    (3, "3 - Medium"),
                    (4, "4 - High"),
                    (5, "5 - Critical"),
                ],
                attrs={"class": "form-select"},
            ),

            "therapy_expected_hours": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.5"
            }),

            "diagnosis": forms.CheckboxInput(attrs={
                "class": "form-check-input"
            }),

            "location_available": forms.CheckboxInput(attrs={
                "class": "form-check-input"
            }),

            "client_notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4
            }),

            "admin_notes": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
        }
