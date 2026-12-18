from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    ROLE_RESIDENT = 'resident'
    ROLE_MANAGER = 'manager'
    ROLE_TECHNICIAN = 'technician'
    ROLE_ADMIN = 'admin'
    ROLE_CHOICES = [
        (ROLE_RESIDENT, 'Community Resident'),
        (ROLE_MANAGER, 'Water-Point Manager'),
        (ROLE_TECHNICIAN, 'Maintenance Technician'),
        (ROLE_ADMIN, 'System Administrator'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_RESIDENT)
    phone = models.CharField(max_length=20, blank=True)
    community = models.ForeignKey('Community', null=True, blank=True, on_delete=models.SET_NULL, related_name='members')

    @property
    def is_admin(self): return self.role == self.ROLE_ADMIN
    @property
    def is_manager(self): return self.role == self.ROLE_MANAGER
    @property
    def is_technician(self): return self.role == self.ROLE_TECHNICIAN
    @property
    def is_resident(self): return self.role == self.ROLE_RESIDENT

    def __str__(self): return f"{self.get_full_name() or self.username} ({self.get_role_display()})"


class Community(models.Model):
    name = models.CharField(max_length=200)
    county = models.CharField(max_length=100)
    sub_county = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta: verbose_name_plural = 'Communities'

    def __str__(self): return self.name


class WaterPoint(models.Model):
    TYPE_BOREHOLE = 'borehole'
    TYPE_WELL = 'well'
    TYPE_TAP = 'public_tap'
    TYPE_KIOSK = 'water_kiosk'
    TYPE_OTHER = 'other'
    TYPE_CHOICES = [
        (TYPE_BOREHOLE, 'Borehole'),
        (TYPE_WELL, 'Well'),
        (TYPE_TAP, 'Public Tap'),
        (TYPE_KIOSK, 'Water Kiosk'),
        (TYPE_OTHER, 'Other'),
    ]
    STATUS_OPERATIONAL = 'operational'
    STATUS_NEEDS_ATTENTION = 'needs_attention'
    STATUS_OUT_OF_SERVICE = 'out_of_service'
    STATUS_UNDER_REPAIR = 'under_repair'
    STATUS_CHOICES = [
        (STATUS_OPERATIONAL, 'Operational'),
        (STATUS_NEEDS_ATTENTION, 'Needs Attention'),
        (STATUS_OUT_OF_SERVICE, 'Out of Service'),
        (STATUS_UNDER_REPAIR, 'Under Repair'),
    ]
    name = models.CharField(max_length=200)
    water_point_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    community = models.ForeignKey(Community, on_delete=models.CASCADE, related_name='water_points')
    location_description = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPERATIONAL)
    manager = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='managed_water_points')
    date_registered = models.DateField(auto_now_add=True)
    last_inspection_date = models.DateField(null=True, blank=True)
    is_demo = models.BooleanField(default=False)

    def __str__(self): return f"{self.name} ({self.community})"


class MaintenanceReport(models.Model):
    CATEGORY_EQUIPMENT = 'equipment_breakdown'
    CATEGORY_SHORTAGE = 'water_shortage'
    CATEGORY_LEAKAGE = 'leakage'
    CATEGORY_ACCESS = 'accessibility'
    CATEGORY_QUALITY = 'water_quality'
    CATEGORY_OTHER = 'other'
    CATEGORY_CHOICES = [
        (CATEGORY_EQUIPMENT, 'Equipment Breakdown'),
        (CATEGORY_SHORTAGE, 'Water Shortage'),
        (CATEGORY_LEAKAGE, 'Leakage'),
        (CATEGORY_ACCESS, 'Accessibility Problem'),
        (CATEGORY_QUALITY, 'Water Quality Concern'),
        (CATEGORY_OTHER, 'Other Infrastructure Problem'),
    ]
    STATUS_SUBMITTED = 'submitted'
    STATUS_REVIEW = 'under_review'
    STATUS_VERIFIED = 'verified'
    STATUS_ASSIGNED = 'assigned'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_RESOLVED = 'resolved'
    STATUS_CLOSED = 'closed'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES = [
        (STATUS_SUBMITTED, 'Submitted'),
        (STATUS_REVIEW, 'Under Review'),
        (STATUS_VERIFIED, 'Verified'),
        (STATUS_ASSIGNED, 'Assigned'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_RESOLVED, 'Resolved'),
        (STATUS_CLOSED, 'Closed'),
        (STATUS_REJECTED, 'Rejected'),
    ]
    reference = models.CharField(max_length=20, unique=True, editable=False)
    water_point = models.ForeignKey(WaterPoint, on_delete=models.CASCADE, related_name='reports')
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='submitted_reports')
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    description = models.TextField()
    photo = models.ImageField(upload_to='reports/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_SUBMITTED)
    manager_notes = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.reference:
            import random, string
            self.reference = 'RPT-' + ''.join(random.choices(string.digits, k=6))
        super().save(*args, **kwargs)

    def __str__(self): return f"{self.reference} — {self.water_point}"


class MaintenanceTask(models.Model):
    PRIORITY_LOW = 'low'
    PRIORITY_MEDIUM = 'medium'
    PRIORITY_HIGH = 'high'
    PRIORITY_CRITICAL = 'critical'
    PRIORITY_CHOICES = [
        (PRIORITY_LOW, 'Low'),
        (PRIORITY_MEDIUM, 'Medium'),
        (PRIORITY_HIGH, 'High'),
        (PRIORITY_CRITICAL, 'Critical'),
    ]
    STATUS_PENDING = 'pending'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_AWAITING = 'awaiting_verification'
    STATUS_VERIFIED = 'verified'
    STATUS_CLOSED = 'closed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_AWAITING, 'Awaiting Verification'),
        (STATUS_VERIFIED, 'Verified'),
        (STATUS_CLOSED, 'Closed'),
    ]
    report = models.OneToOneField(MaintenanceReport, on_delete=models.CASCADE, related_name='task')
    assigned_to = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_tasks')
    assigned_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_tasks')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default=PRIORITY_MEDIUM)
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default=STATUS_PENDING)
    instructions = models.TextField(blank=True)
    resolution_notes = models.TextField(blank=True)
    completion_photo = models.ImageField(upload_to='tasks/', blank=True, null=True)
    assigned_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self): return f"Task for {self.report.reference}"


class Inspection(models.Model):
    CONDITION_GOOD = 'good'
    CONDITION_FAIR = 'fair'
    CONDITION_POOR = 'poor'
    CONDITION_CRITICAL = 'critical'
    CONDITION_CHOICES = [
        (CONDITION_GOOD, 'Good'),
        (CONDITION_FAIR, 'Fair'),
        (CONDITION_POOR, 'Poor'),
        (CONDITION_CRITICAL, 'Critical'),
    ]
    water_point = models.ForeignKey(WaterPoint, on_delete=models.CASCADE, related_name='inspections')
    inspector = models.ForeignKey(User, on_delete=models.CASCADE, related_name='inspections')
    inspection_date = models.DateField()
    condition = models.CharField(max_length=10, choices=CONDITION_CHOICES)
    operational_status = models.CharField(max_length=20, choices=WaterPoint.STATUS_CHOICES)
    findings = models.TextField()
    recommended_actions = models.TextField(blank=True)
    photo = models.ImageField(upload_to='inspections/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self): return f"Inspection of {self.water_point} on {self.inspection_date}"


class ActivityLog(models.Model):
    ACTION_REGISTER_WP = 'register_waterpoint'
    ACTION_SUBMIT_REPORT = 'submit_report'
    ACTION_VERIFY_REPORT = 'verify_report'
    ACTION_ASSIGN_TASK = 'assign_task'
    ACTION_UPDATE_TASK = 'update_task'
    ACTION_COMPLETE_TASK = 'complete_task'
    ACTION_VERIFY_REPAIR = 'verify_repair'
    ACTION_CLOSE_REPORT = 'close_report'
    ACTION_ADD_INSPECTION = 'add_inspection'
    ACTION_REGISTER_USER = 'register_user'
    ACTION_UPDATE_STATUS = 'update_status'
    ACTION_CHOICES = [
        (ACTION_REGISTER_WP, 'Water Point Registered'),
        (ACTION_SUBMIT_REPORT, 'Report Submitted'),
        (ACTION_VERIFY_REPORT, 'Report Verified'),
        (ACTION_ASSIGN_TASK, 'Task Assigned'),
        (ACTION_UPDATE_TASK, 'Task Updated'),
        (ACTION_COMPLETE_TASK, 'Repair Completed'),
        (ACTION_VERIFY_REPAIR, 'Repair Verified'),
        (ACTION_CLOSE_REPORT, 'Report Closed'),
        (ACTION_ADD_INSPECTION, 'Inspection Recorded'),
        (ACTION_REGISTER_USER, 'User Registered'),
        (ACTION_UPDATE_STATUS, 'Status Updated'),
    ]
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    actor = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name='activities')
    description = models.CharField(max_length=500)
    water_point = models.ForeignKey(WaterPoint, null=True, blank=True, on_delete=models.SET_NULL)
    report = models.ForeignKey(MaintenanceReport, null=True, blank=True, on_delete=models.SET_NULL)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta: ordering = ['-timestamp']

    def __str__(self): return f"{self.get_action_display()} by {self.actor} at {self.timestamp}"
