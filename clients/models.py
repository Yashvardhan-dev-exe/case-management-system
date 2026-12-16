from datetime import date

from django.db import models


ABA_WORKFLOW_STAGES = (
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


class Doctor(models.Model):
    name = models.CharField(max_length=150, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class Client(models.Model):

    INSURANCE_CHOICES = [
        ('Cigna', 'Cigna'),
        ('Aetna', 'Aetna'),
        ('BlueCross', 'BlueCross'),
        ('WellPoint', 'WellPoint'),
        ('CHP/Superior Health', 'CHP/Superior Health'),
    ]

    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]

    STAGE_CHOICES = [
        (1, 'Stage 1'),
        (2, 'Stage 2'),
        (3, 'Stage 3'),
        (4, 'Stage 4'),
        (5, 'Stage 5'),
        (6, 'Stage 6'),
    ]

    PRIORITY_CHOICES = [
        ('Critical', 'Critical'),
        ('High', 'High'),
        ('Medium', 'Medium'),
        ('Low', 'Low'),
    ]

    OVERALL_STATUS_CHOICES = [
        ("Inquiry", "Inquiry"),
        ("Intake", "Intake"),
        ("Pre-Authorization", "Pre-Authorization"),
        ("Assessment", "Assessment"),
        ("Ready to Start", "Ready to Start"),
        ("Active", "Active"),
    ]

    LOCATION_CHOICES = [
        ("Princeton, TX", "Princeton, TX"),
        ("Prosper, TX", "Prosper, TX"),
        ("Celina, TX", "Celina, TX"),
        ("Frisco, TX", "Frisco, TX"),
    ]

    client_name = models.CharField(max_length=100)
    date_of_birth = models.DateField(null=True, blank=True)
    guardian_name = models.CharField(max_length=150, blank=True)
    primary_phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    age = models.PositiveIntegerField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    location = models.CharField("Preferred Service Location", max_length=100, choices=LOCATION_CHOICES)

    diagnosis = models.BooleanField(default=False)

    insurance = models.CharField("Primary insurance", max_length=30, choices=INSURANCE_CHOICES)
    secondary_insurance = models.CharField(max_length=100, blank=True)
    insurance_plan = models.CharField(max_length=100, blank=True)
    member_id = models.CharField(max_length=100, blank=True)
    authorization_required = models.BooleanField("Pre-authorization required", default=True)
    insurance_response = models.IntegerField(default=3)
    communication_rating = models.IntegerField(default=3)
    client_urgency = models.IntegerField(default=3)
    intake_stage = models.IntegerField(choices=STAGE_CHOICES, default=1)
    waiting_days = models.IntegerField(default=0)
    therapy_expected_hours = models.FloatField(default=0)
    location_available = models.BooleanField(default=True)
    assigned_bcba = models.CharField(max_length=150, blank=True)
    assigned_intake_coordinator = models.CharField(max_length=150, blank=True)
    overall_status = models.CharField(max_length=20, choices=OVERALL_STATUS_CHOICES, default="Inquiry")
    expected_start_date = models.DateField(null=True, blank=True)

    client_notes = models.TextField(blank=True)
    admin_notes = models.TextField(blank=True)
    profile_last_edited_by = models.CharField(max_length=150, blank=True)
    profile_last_edited_at = models.DateTimeField(null=True, blank=True)

    priority_score = models.FloatField(default=0)
    priority_level = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='Low'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def calculate_priority(self):
        score = 0

        # Diagnosis (Yes = +15)
        if self.diagnosis:
            score += 15

        # Insurance Ranking
        insurance_rank = {
            "Cigna": 5,
            "Aetna": 4,
            "BlueCross": 4,
            "WellPoint": 3
        }
        score += insurance_rank.get(self.insurance, 0) * 5

        # Insurance Response (5 = Fastest)
        score += self.insurance_response * 4

        # Communication Rating
        # Poor communication = higher priority
        score += (6 - self.communication_rating) * 3

        # Client Urgency (5 = Most Urgent)
        score += self.client_urgency * 10

        # Waiting Days
        score += self.waiting_days * 2

        # Therapy Expected Hours
        score += self.therapy_expected_hours * 2

        # Location Availability
        if not self.location_available:
            score += 10

        # Age
        # Higher age = lower priority
        if self.age >= 60:
            score -= 10
        elif self.age <= 12:
            score += 10

        self.priority_score = round(score, 2)

        if score >= 90:
            self.priority_level = "Critical"
        elif score >= 70:
            self.priority_level = "High"
        elif score >= 45:
            self.priority_level = "Medium"
        else:
            self.priority_level = "Low"

    def save(self, *args, **kwargs):
        if self.date_of_birth:
            today = date.today()
            self.age = today.year - self.date_of_birth.year - (
                (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
            )
        self.calculate_priority()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.client_name

    @property
    def requires_pcp_workflow(self):
        return self.insurance in {"WellPoint", "Wellpoint", "CHP/Superior Health"}

    def applicable_workflow_steps(self):
        return [
            step for step in self.workflow_steps.all()
            if not step.pcp_required or self.requires_pcp_workflow
        ]

    @property
    def workflow_progress(self):
        steps = self.applicable_workflow_steps()
        if not steps:
            return 0
        return round((sum(step.status == ABAWorkflowStep.Status.COMPLETED for step in steps) / len(steps)) * 100)

    @property
    def current_workflow_stage(self):
        steps = self.applicable_workflow_steps()
        if not steps:
            return "Workflow not initialized"
        for step in steps:
            if step.status not in {ABAWorkflowStep.Status.COMPLETED, ABAWorkflowStep.Status.NOT_APPLICABLE}:
                return step.name
        return "Intake workflow completed"


class ABAWorkflowStep(models.Model):
    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not Started"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        NOT_APPLICABLE = "not_applicable", "N/A"

    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="workflow_steps")
    step_number = models.PositiveSmallIntegerField()
    name = models.CharField(max_length=255)
    date_label = models.CharField(max_length=50)
    pcp_required = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_STARTED)
    completed_date = models.DateField(null=True, blank=True)
    completed_by = models.CharField(max_length=150, blank=True)
    notes = models.TextField(blank=True)
    last_edited_by = models.CharField(max_length=150, blank=True)
    last_edited_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("step_number",)
        constraints = [
            models.UniqueConstraint(fields=("client", "step_number"), name="unique_client_aba_workflow_step"),
        ]

    def __str__(self):
        return f"{self.client} - {self.step_number}: {self.name}"

    @property
    def requires_bcba_selection(self):
        return self.step_number in {4, 8, 16, 18, 20}


class ABAWorkflowAttachment(models.Model):
    step = models.ForeignKey(ABAWorkflowStep, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="aba_workflow_attachments/%Y/%m/")
    uploaded_by = models.CharField(max_length=150)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-uploaded_at",)

    def __str__(self):
        return self.file.name
