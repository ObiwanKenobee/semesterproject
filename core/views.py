from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.db.models import Q, Count
from django.utils import timezone
from django.http import HttpResponseForbidden
from functools import wraps

from .models import (User, Community, WaterPoint, MaintenanceReport,
                     MaintenanceTask, Inspection, ActivityLog)
from .forms import (RegistrationForm, ProfileForm, AdminUserForm, CommunityForm,
                    WaterPointForm, MaintenanceReportForm, ReportReviewForm,
                    MaintenanceTaskForm, TaskUpdateForm, InspectionForm)


# ── Decorators ────────────────────────────────────────────────────────────────

def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                return HttpResponseForbidden(render(request, 'core/403.html', status=403))
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def log_activity(action, actor, description, water_point=None, report=None):
    ActivityLog.objects.create(
        action=action, actor=actor, description=description,
        water_point=water_point, report=report
    )


# ── Public Views ──────────────────────────────────────────────────────────────

def landing(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    stats = {
        'communities': Community.objects.count(),
        'water_points': WaterPoint.objects.count(),
        'resolved': MaintenanceReport.objects.filter(status__in=['resolved', 'closed']).count(),
    }
    return render(request, 'core/landing.html', {'stats': stats})


def about(request):
    return render(request, 'core/about.html')


def water_directory(request):
    qs = WaterPoint.objects.select_related('community', 'manager').all()
    q = request.GET.get('q', '')
    wp_type = request.GET.get('type', '')
    status = request.GET.get('status', '')
    community_id = request.GET.get('community', '')
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(location_description__icontains=q))
    if wp_type:
        qs = qs.filter(water_point_type=wp_type)
    if status:
        qs = qs.filter(status=status)
    if community_id:
        qs = qs.filter(community_id=community_id)
    return render(request, 'core/directory.html', {
        'water_points': qs,
        'communities': Community.objects.all(),
        'type_choices': WaterPoint.TYPE_CHOICES,
        'status_choices': WaterPoint.STATUS_CHOICES,
        'filters': {'q': q, 'type': wp_type, 'status': status, 'community': community_id},
    })


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        log_activity(ActivityLog.ACTION_REGISTER_USER, user, f"New user registered: {user.get_full_name()}")
        login(request, user)
        messages.success(request, f"Welcome to MAJI, {user.first_name}!")
        return redirect('dashboard')
    return render(request, 'registration/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        return redirect(request.GET.get('next', 'dashboard'))
    return render(request, 'registration/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('landing')


# ── Dashboard ─────────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    wp_qs = WaterPoint.objects.all()
    report_qs = MaintenanceReport.objects.all()
    task_qs = MaintenanceTask.objects.all()

    if request.user.is_manager:
        wp_qs = wp_qs.filter(manager=request.user)
        report_qs = report_qs.filter(water_point__manager=request.user)
        task_qs = task_qs.filter(assigned_by=request.user)
    elif request.user.is_technician:
        task_qs = task_qs.filter(assigned_to=request.user)
        report_qs = report_qs.filter(task__assigned_to=request.user)
    elif request.user.is_resident:
        report_qs = report_qs.filter(reporter=request.user)

    stats = {
        'total_wp': wp_qs.count(),
        'operational': wp_qs.filter(status='operational').count(),
        'needs_attention': wp_qs.filter(status='needs_attention').count(),
        'out_of_service': wp_qs.filter(status__in=['out_of_service', 'under_repair']).count(),
        'open_reports': report_qs.exclude(status__in=['closed', 'rejected']).count(),
        'active_tasks': task_qs.filter(status__in=['pending', 'in_progress']).count(),
        'resolved': report_qs.filter(status__in=['resolved', 'closed']).count(),
    }

    # Chart data: reports by status
    report_by_status = list(report_qs.values('status').annotate(count=Count('id')))
    # Chart data: water points by type
    wp_by_type = list(wp_qs.values('water_point_type').annotate(count=Count('id')))

    recent_activity = ActivityLog.objects.select_related('actor', 'water_point', 'report')[:10]

    return render(request, 'core/dashboard.html', {
        'stats': stats,
        'report_by_status': report_by_status,
        'wp_by_type': wp_by_type,
        'recent_activity': recent_activity,
    })


# ── Water Points ──────────────────────────────────────────────────────────────

@login_required
def waterpoint_list(request):
    qs = WaterPoint.objects.select_related('community', 'manager').all()
    if request.user.is_manager:
        qs = qs.filter(manager=request.user)
    q = request.GET.get('q', '')
    wp_type = request.GET.get('type', '')
    status = request.GET.get('status', '')
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(location_description__icontains=q))
    if wp_type:
        qs = qs.filter(water_point_type=wp_type)
    if status:
        qs = qs.filter(status=status)
    return render(request, 'core/waterpoint_list.html', {
        'water_points': qs,
        'type_choices': WaterPoint.TYPE_CHOICES,
        'status_choices': WaterPoint.STATUS_CHOICES,
        'filters': {'q': q, 'type': wp_type, 'status': status},
    })


@login_required
def waterpoint_detail(request, pk):
    wp = get_object_or_404(WaterPoint, pk=pk)
    reports = wp.reports.select_related('reporter').order_by('-submitted_at')[:10]
    inspections = wp.inspections.select_related('inspector').order_by('-inspection_date')[:5]
    return render(request, 'core/waterpoint_detail.html', {
        'wp': wp, 'reports': reports, 'inspections': inspections
    })


@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def waterpoint_create(request):
    form = WaterPointForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        wp = form.save()
        log_activity(ActivityLog.ACTION_REGISTER_WP, request.user,
                     f"Water point registered: {wp.name}", water_point=wp)
        messages.success(request, f"Water point '{wp.name}' registered successfully.")
        return redirect('waterpoint_detail', pk=wp.pk)
    return render(request, 'core/waterpoint_form.html', {'form': form, 'title': 'Register Water Point'})


@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def waterpoint_edit(request, pk):
    wp = get_object_or_404(WaterPoint, pk=pk)
    if request.user.is_manager and wp.manager != request.user:
        return HttpResponseForbidden()
    form = WaterPointForm(request.POST or None, instance=wp, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Water point updated.")
        return redirect('waterpoint_detail', pk=wp.pk)
    return render(request, 'core/waterpoint_form.html', {'form': form, 'title': 'Edit Water Point', 'wp': wp})


@role_required(User.ROLE_ADMIN)
def waterpoint_delete(request, pk):
    wp = get_object_or_404(WaterPoint, pk=pk)
    if request.method == 'POST':
        wp.delete()
        messages.success(request, "Water point deleted.")
        return redirect('waterpoint_list')
    return render(request, 'core/confirm_delete.html', {'object': wp, 'type': 'Water Point'})


# ── Reports ───────────────────────────────────────────────────────────────────

@login_required
def report_list(request):
    qs = MaintenanceReport.objects.select_related('water_point', 'reporter').order_by('-submitted_at')
    if request.user.is_resident:
        qs = qs.filter(reporter=request.user)
    elif request.user.is_manager:
        qs = qs.filter(water_point__manager=request.user)
    elif request.user.is_technician:
        qs = qs.filter(task__assigned_to=request.user)

    status = request.GET.get('status', '')
    category = request.GET.get('category', '')
    q = request.GET.get('q', '')
    if status:
        qs = qs.filter(status=status)
    if category:
        qs = qs.filter(category=category)
    if q:
        qs = qs.filter(Q(reference__icontains=q) | Q(description__icontains=q))
    return render(request, 'core/report_list.html', {
        'reports': qs,
        'status_choices': MaintenanceReport.STATUS_CHOICES,
        'category_choices': MaintenanceReport.CATEGORY_CHOICES,
        'filters': {'status': status, 'category': category, 'q': q},
    })


@login_required
def report_detail(request, pk):
    report = get_object_or_404(MaintenanceReport.objects.select_related('water_point', 'reporter'), pk=pk)
    # Access control
    if request.user.is_resident and report.reporter != request.user:
        return HttpResponseForbidden()
    if request.user.is_technician:
        if not hasattr(report, 'task') or report.task.assigned_to != request.user:
            return HttpResponseForbidden()
    task = getattr(report, 'task', None)
    return render(request, 'core/report_detail.html', {'report': report, 'task': task})


@login_required
def report_create(request):
    form = MaintenanceReportForm(request.POST or None, request.FILES or None)
    if request.user.is_manager or request.user.is_admin:
        form.fields['water_point'].queryset = WaterPoint.objects.all()
    elif request.user.is_manager:
        form.fields['water_point'].queryset = WaterPoint.objects.filter(manager=request.user)
    if request.method == 'POST' and form.is_valid():
        report = form.save(commit=False)
        report.reporter = request.user
        report.save()
        log_activity(ActivityLog.ACTION_SUBMIT_REPORT, request.user,
                     f"Report {report.reference} submitted for {report.water_point.name}",
                     water_point=report.water_point, report=report)
        messages.success(request, f"Report {report.reference} submitted successfully.")
        return redirect('report_detail', pk=report.pk)
    return render(request, 'core/report_form.html', {'form': form})


@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def report_review(request, pk):
    report = get_object_or_404(MaintenanceReport, pk=pk)
    if request.user.is_manager and report.water_point.manager != request.user:
        return HttpResponseForbidden()
    form = ReportReviewForm(request.POST or None, instance=report)
    if request.method == 'POST' and form.is_valid():
        old_status = report.status
        report = form.save()
        if report.status != old_status:
            log_activity(ActivityLog.ACTION_VERIFY_REPORT, request.user,
                         f"Report {report.reference} status changed to {report.get_status_display()}",
                         water_point=report.water_point, report=report)
        messages.success(request, "Report updated.")
        return redirect('report_detail', pk=report.pk)
    return render(request, 'core/report_review.html', {'form': form, 'report': report})


# ── Tasks ─────────────────────────────────────────────────────────────────────

@login_required
def task_list(request):
    if request.user.is_technician:
        tasks = MaintenanceTask.objects.filter(assigned_to=request.user).select_related('report__water_point')
    elif request.user.is_manager:
        tasks = MaintenanceTask.objects.filter(assigned_by=request.user).select_related('report__water_point', 'assigned_to')
    else:
        tasks = MaintenanceTask.objects.select_related('report__water_point', 'assigned_to', 'assigned_by').all()
    status = request.GET.get('status', '')
    if status:
        tasks = tasks.filter(status=status)
    return render(request, 'core/task_list.html', {
        'tasks': tasks,
        'status_choices': MaintenanceTask.STATUS_CHOICES,
        'filters': {'status': status},
    })


@login_required
def task_detail(request, pk):
    task = get_object_or_404(MaintenanceTask.objects.select_related('report__water_point', 'assigned_to', 'assigned_by'), pk=pk)
    if request.user.is_technician and task.assigned_to != request.user:
        return HttpResponseForbidden()
    return render(request, 'core/task_detail.html', {'task': task})


@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def task_assign(request, report_pk):
    report = get_object_or_404(MaintenanceReport, pk=report_pk)
    if request.user.is_manager and report.water_point.manager != request.user:
        return HttpResponseForbidden()
    if hasattr(report, 'task'):
        messages.warning(request, "This report already has an assigned task.")
        return redirect('report_detail', pk=report.pk)
    form = MaintenanceTaskForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        task = form.save(commit=False)
        task.report = report
        task.assigned_by = request.user
        task.save()
        report.status = MaintenanceReport.STATUS_ASSIGNED
        report.save()
        log_activity(ActivityLog.ACTION_ASSIGN_TASK, request.user,
                     f"Task assigned to {task.assigned_to.get_full_name()} for {report.reference}",
                     water_point=report.water_point, report=report)
        messages.success(request, f"Task assigned to {task.assigned_to.get_full_name()}.")
        return redirect('report_detail', pk=report.pk)
    return render(request, 'core/task_assign.html', {'form': form, 'report': report})


@role_required(User.ROLE_TECHNICIAN)
def task_update(request, pk):
    task = get_object_or_404(MaintenanceTask, pk=pk, assigned_to=request.user)
    form = TaskUpdateForm(request.POST or None, request.FILES or None, instance=task)
    if request.method == 'POST' and form.is_valid():
        task = form.save(commit=False)
        if task.status == MaintenanceTask.STATUS_AWAITING:
            task.completed_at = timezone.now()
            task.report.status = MaintenanceReport.STATUS_RESOLVED
            task.report.save()
            log_activity(ActivityLog.ACTION_COMPLETE_TASK, request.user,
                         f"Repair completed for {task.report.reference}",
                         water_point=task.report.water_point, report=task.report)
        else:
            task.report.status = MaintenanceReport.STATUS_IN_PROGRESS
            task.report.save()
            log_activity(ActivityLog.ACTION_UPDATE_TASK, request.user,
                         f"Task updated for {task.report.reference}",
                         water_point=task.report.water_point, report=task.report)
        task.save()
        messages.success(request, "Task updated.")
        return redirect('task_detail', pk=task.pk)
    return render(request, 'core/task_update.html', {'form': form, 'task': task})


@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def task_verify(request, pk):
    task = get_object_or_404(MaintenanceTask, pk=pk)
    if request.user.is_manager and task.report.water_point.manager != request.user:
        return HttpResponseForbidden()
    if request.method == 'POST':
        task.status = MaintenanceTask.STATUS_VERIFIED
        task.save()
        task.report.status = MaintenanceReport.STATUS_CLOSED
        task.report.save()
        task.report.water_point.status = WaterPoint.STATUS_OPERATIONAL
        task.report.water_point.save()
        log_activity(ActivityLog.ACTION_VERIFY_REPAIR, request.user,
                     f"Repair verified and water point restored: {task.report.water_point.name}",
                     water_point=task.report.water_point, report=task.report)
        messages.success(request, "Repair verified. Water point marked as operational.")
        return redirect('task_detail', pk=task.pk)
    return render(request, 'core/task_verify.html', {'task': task})


# ── Inspections ───────────────────────────────────────────────────────────────

@login_required
def inspection_list(request):
    qs = Inspection.objects.select_related('water_point', 'inspector').order_by('-inspection_date')
    if request.user.is_manager:
        qs = qs.filter(water_point__manager=request.user)
    return render(request, 'core/inspection_list.html', {'inspections': qs})


@role_required(User.ROLE_ADMIN, User.ROLE_MANAGER)
def inspection_create(request):
    form = InspectionForm(request.POST or None, request.FILES or None)
    if request.user.is_manager:
        form.fields['water_point'].queryset = WaterPoint.objects.filter(manager=request.user)
    if request.method == 'POST' and form.is_valid():
        inspection = form.save(commit=False)
        inspection.inspector = request.user
        inspection.save()
        # Update water point last inspection date and status
        wp = inspection.water_point
        wp.last_inspection_date = inspection.inspection_date
        wp.status = inspection.operational_status
        wp.save()
        log_activity(ActivityLog.ACTION_ADD_INSPECTION, request.user,
                     f"Inspection recorded for {wp.name}", water_point=wp)
        messages.success(request, "Inspection recorded.")
        return redirect('inspection_list')
    return render(request, 'core/inspection_form.html', {'form': form})


# ── Activity Log ──────────────────────────────────────────────────────────────

@login_required
def activity_log(request):
    logs = ActivityLog.objects.select_related('actor', 'water_point', 'report').all()
    if request.user.is_resident:
        logs = logs.filter(actor=request.user)
    return render(request, 'core/activity_log.html', {'logs': logs})


# ── User Management ───────────────────────────────────────────────────────────

@role_required(User.ROLE_ADMIN)
def user_list(request):
    users = User.objects.select_related('community').all()
    role = request.GET.get('role', '')
    if role:
        users = users.filter(role=role)
    return render(request, 'core/user_list.html', {
        'users': users,
        'role_choices': User.ROLE_CHOICES,
        'filters': {'role': role},
    })


@role_required(User.ROLE_ADMIN)
def user_edit(request, pk):
    user = get_object_or_404(User, pk=pk)
    form = AdminUserForm(request.POST or None, instance=user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "User updated.")
        return redirect('user_list')
    return render(request, 'core/user_form.html', {'form': form, 'edited_user': user})


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect('profile')
    return render(request, 'core/profile.html', {'form': form})


# ── Admin: Communities ────────────────────────────────────────────────────────

@role_required(User.ROLE_ADMIN)
def community_list(request):
    communities = Community.objects.annotate(wp_count=Count('water_points')).all()
    return render(request, 'core/community_list.html', {'communities': communities})


@role_required(User.ROLE_ADMIN)
def community_create(request):
    form = CommunityForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Community added.")
        return redirect('community_list')
    return render(request, 'core/community_form.html', {'form': form, 'title': 'Add Community'})


@role_required(User.ROLE_ADMIN)
def community_edit(request, pk):
    community = get_object_or_404(Community, pk=pk)
    form = CommunityForm(request.POST or None, instance=community)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Community updated.")
        return redirect('community_list')
    return render(request, 'core/community_form.html', {'form': form, 'title': 'Edit Community', 'community': community})
