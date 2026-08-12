from calendar import Calendar
from datetime import datetime, timedelta

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from accounts.models import TeamMember
from projects.models import Project, ProjectCategory
from workflow.models import (
    Milestone,
    PersonalCalendarItem,
    PersonalNote,
    RiskIssue,
    TodoItem,
)

from .selectors import (
    get_dashboard_metrics,
    get_member_workload_stats,
    get_user_workbench,
)


@login_required
def home(request):
    today = timezone.localdate()
    filters = {
        "category": request.GET.get("category", ""),
        "status": request.GET.getlist("status"),
        "owner": request.GET.get("owner", ""),
    }
    dashboard_projects = Project.objects.select_related("owner")
    if filters["category"]:
        dashboard_projects = dashboard_projects.filter(category=filters["category"])
    if filters["status"]:
        dashboard_projects = dashboard_projects.filter(status__in=filters["status"])
    if filters["owner"]:
        dashboard_projects = dashboard_projects.filter(owner_id=filters["owner"])
    key_projects = dashboard_projects
    if not filters["status"]:
        key_projects = key_projects.filter(
            status__in=[
                Project.Status.IN_PROGRESS,
                Project.Status.DEVELOPMENT,
                Project.Status.PENDING,
            ]
        )
    key_projects = list(
        key_projects.order_by("-is_key_project", "planned_completion_date", "code")[:6]
    )
    for project in key_projects:
        latest_progress = project.progress_updates.order_by("-created_at").first()
        project.dashboard_progress = (
            latest_progress.progress_percent
            if latest_progress and latest_progress.progress_percent is not None
            else 0
        )
    dashboard_project_ids = dashboard_projects.values("id")
    risks = RiskIssue.objects.select_related("project").filter(
        project_id__in=dashboard_project_ids,
        status=RiskIssue.Status.OPEN,
    )[:6]
    metrics = get_dashboard_metrics(filters)
    category_max = max(metrics["by_category"].values(), default=1)
    category_distribution = [
        {
            "name": name,
            "count": count,
            "percent": round(count * 100 / category_max),
        }
        for name, count in metrics["by_category"].items()
    ]
    upcoming_milestones = Milestone.objects.select_related(
        "project", "project__owner"
    ).filter(
        project_id__in=dashboard_project_ids,
        planned_date__gte=today,
        planned_date__lte=today + timedelta(days=30),
        status__in=[Milestone.Status.PENDING, Milestone.Status.IN_PROGRESS],
    ).order_by("planned_date")[:5]
    dashboard_panel = request.GET.get("panel")
    if dashboard_panel not in {"calendar", "notes", "todos"}:
        dashboard_panel = "todos"
    unfinished_todo_notes = TodoItem.objects.filter(
        assignee=request.user
    ).exclude(
        status__in=[TodoItem.Status.COMPLETED, TodoItem.Status.CANCELLED]
    )
    visible_todo_notes = unfinished_todo_notes.order_by("-updated_at")[:6]
    remaining_todo_count = max(unfinished_todo_notes.count() - len(visible_todo_notes), 0)
    completed_todo_count = TodoItem.objects.filter(
        assignee=request.user,
        status=TodoItem.Status.COMPLETED,
    ).count()
    completed_todo_notes = TodoItem.objects.filter(
        assignee=request.user,
        status=TodoItem.Status.COMPLETED,
    ).order_by("-updated_at")[:6]
    personal_notes = PersonalNote.objects.filter(owner=request.user)
    calendar_month_value = request.GET.get("calendar_month", "")
    try:
        calendar_month = (
            datetime.strptime(calendar_month_value, "%Y-%m").date().replace(day=1)
            if calendar_month_value
            else today.replace(day=1)
        )
    except ValueError:
        calendar_month = today.replace(day=1)
    calendar_items = list(
        PersonalCalendarItem.objects.filter(
            owner=request.user,
            scheduled_date__year=calendar_month.year,
            scheduled_date__month=calendar_month.month,
        )
    )
    items_by_date = {}
    for item in calendar_items:
        items_by_date.setdefault(item.scheduled_date, []).append(item)
    calendar_weeks = []
    for week in Calendar(firstweekday=0).monthdatescalendar(
        calendar_month.year, calendar_month.month
    ):
        calendar_weeks.append(
            [
                {
                    "date": day,
                    "is_current_month": day.month == calendar_month.month,
                    "is_today": day == today,
                    "items": items_by_date.get(day, []),
                }
                for day in week
            ]
        )
    previous_calendar_month = (calendar_month - timedelta(days=1)).replace(day=1)
    next_calendar_month = (calendar_month + timedelta(days=32)).replace(day=1)
    return render(
        request,
        "core/dashboard.html",
        {
            "metrics": metrics,
            "filters": request.GET,
            "selected_statuses": filters["status"],
            "categories": ProjectCategory.objects.filter(is_active=True).values_list(
                "name", "name"
            ),
            "statuses": Project.Status.choices,
            "owners": TeamMember.objects.filter(is_active=True),
            "key_projects": key_projects,
            "risks": risks,
            "category_distribution": category_distribution,
            "upcoming_milestones": upcoming_milestones,
            "visible_todo_notes": visible_todo_notes,
            "remaining_todo_count": remaining_todo_count,
            "completed_todo_count": completed_todo_count,
            "completed_todo_notes": completed_todo_notes,
            "dashboard_panel": dashboard_panel,
            "visible_personal_notes": personal_notes[:2],
            "personal_note_count": personal_notes.count(),
            "calendar_month_value": calendar_month.strftime("%Y-%m"),
            "calendar_month_label": calendar_month.strftime("%Y年%m月"),
            "calendar_previous_month": previous_calendar_month.strftime("%Y-%m"),
            "calendar_next_month": next_calendar_month.strftime("%Y-%m"),
            "calendar_default_date": today if today.month == calendar_month.month and today.year == calendar_month.year else calendar_month,
            "calendar_weeks": calendar_weeks,
            "calendar_items": calendar_items,
            "calendar_selected_items": items_by_date.get(
                today if today.month == calendar_month.month and today.year == calendar_month.year else calendar_month,
                [],
            ),
            "member_workload_stats": get_member_workload_stats(filters),
        },
    )


@login_required
def workbench(request):
    return render(
        request,
        "core/workbench.html",
        get_user_workbench(request.user),
    )
