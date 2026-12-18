from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Community, WaterPoint, MaintenanceReport, MaintenanceTask, Inspection, ActivityLog


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ('MAJI Profile', {'fields': ('role', 'phone', 'community')}),
    )
    list_display = ['username', 'get_full_name', 'email', 'role', 'is_active']
    list_filter = ['role', 'is_active']


@admin.register(Community)
class CommunityAdmin(admin.ModelAdmin):
    list_display = ['name', 'county', 'sub_county']


@admin.register(WaterPoint)
class WaterPointAdmin(admin.ModelAdmin):
    list_display = ['name', 'water_point_type', 'community', 'status', 'manager']
    list_filter = ['water_point_type', 'status', 'community']


@admin.register(MaintenanceReport)
class ReportAdmin(admin.ModelAdmin):
    list_display = ['reference', 'water_point', 'category', 'status', 'reporter', 'submitted_at']
    list_filter = ['status', 'category']


@admin.register(MaintenanceTask)
class TaskAdmin(admin.ModelAdmin):
    list_display = ['report', 'assigned_to', 'priority', 'status', 'assigned_at']
    list_filter = ['status', 'priority']


@admin.register(Inspection)
class InspectionAdmin(admin.ModelAdmin):
    list_display = ['water_point', 'inspector', 'inspection_date', 'condition']


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ['action', 'actor', 'description', 'timestamp']
    list_filter = ['action']
