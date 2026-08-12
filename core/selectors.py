from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from accounts.models import TeamMember
from projects.models import Project
from workflow.models import AuditLog, Milestone, ProgressUpdate, RiskIssue, TodoItem


def _group_counts(queryset, field):
    return {
        row[field]: row["count"]
        for row in queryset.values(field).annotate(count=Count("id")).order_by(field)
    }


def _filter_projects(filters):
    projects = Project.objects.all()
    filter_fields = {
        "category": "category",
        "status": "status",
        "department": "requirement_department",
        "owner": "owner_id",
    }
    for parameter, field in filter_fields.items():
        raw_value = filters.get(parameter, "")
        if isinstance(raw_value, (list, tuple)):
            values = [str(value).strip() for value in raw_value if str(value).strip()]
        else:
            values = [str(raw_value).strip()] if str(raw_value).strip() else []
        if len(values) == 1:
            projects = projects.filter(**{field: values[0]})
        elif values:
            projects = projects.filter(**{f"{field}__in": values})
    return projects


def get_dashboard_metrics(filters):
    projects = _filter_projects(filters)
    project_ids = projects.values("id")
    today = timezone.localdate()
    thirty_days_later = today + timedelta(days=30)
    seven_days_ago = timezone.now() - timedelta(days=7)
    total = projects.count()
    online = projects.filter(status=Project.Status.ONLINE).count()
    return {
        "total": total,
        "online": online,
        "online_rate": round(online * 100 / total) if total else 0,
        "active": projects.filter(
            status__in=[Project.Status.IN_PROGRESS, Project.Status.DEVELOPMENT]
        ).count(),
        "pending": projects.filter(status=Project.Status.PENDING).count(),
        "high_priority": projects.filter(priority=Project.Priority.HIGH).count(),
        "stale": projects.filter(updated_at__lt=seven_days_ago).count(),
        "overdue": projects.filter(
            planned_completion_date__lt=today
        ).exclude(
            status__in=[Project.Status.ONLINE, Project.Status.CANCELLED]
        ).count(),
        "by_category": _group_counts(projects, "category"),
        "by_status": _group_counts(projects, "status"),
        "by_department": _group_counts(projects, "requirement_department"),
        "open_risks": RiskIssue.objects.filter(
            project_id__in=project_ids, status=RiskIssue.Status.OPEN
        ).count(),
        "upcoming_milestones": Milestone.objects.filter(
            project_id__in=project_ids,
            planned_date__range=(today, thirty_days_later),
            status__in=[Milestone.Status.PENDING, Milestone.Status.IN_PROGRESS],
        ).count(),
    }


def get_member_workload_stats(filters):
    projects = _filter_projects(filters)
    stats = []
    for member in TeamMember.objects.filter(is_active=True):
        participated = projects.filter(
            Q(owner=member) | Q(followers__icontains=member.name)
        ).distinct()
        stats.append(
            {
                "name": member.name,
                "owned_count": projects.filter(owner=member).count(),
                "followed_count": projects.filter(
                    followers__icontains=member.name
                ).count(),
                "completed_count": participated.filter(
                    status=Project.Status.ONLINE
                ).count(),
                "active_count": participated.filter(
                    status__in=[
                        Project.Status.IN_PROGRESS,
                        Project.Status.DEVELOPMENT,
                    ]
                ).count(),
            }
        )
    return stats


def _get_user_names(user):
    return {
        name
        for name in [user.username, user.first_name, user.get_full_name()]
        if name and name.strip()
    }


def _get_user_member(user):
    member = getattr(user, "team_member", None)
    if member:
        return member
    names = _get_user_names(user)
    if not names:
        return None
    return TeamMember.objects.filter(name__in=names, is_active=True).first()


def get_user_workbench(user):
    member = _get_user_member(user)
    names = _get_user_names(user)
    if member:
        names.add(member.name)
    owned = Project.objects.filter(owner=member) if member else Project.objects.none()
    follower_query = Q()
    for name in names:
        follower_query |= Q(followers__icontains=name)
    followed = (
        Project.objects.filter(follower_query).distinct()
        if follower_query
        else Project.objects.none()
    )
    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())
    related_projects = Project.objects.filter(
        Q(pk__in=owned.values("pk")) | Q(pk__in=followed.values("pk"))
    ).distinct()
    today_todos = TodoItem.objects.select_related("related_project").filter(
        assignee=user
    ).exclude(
        status__in=[TodoItem.Status.COMPLETED, TodoItem.Status.CANCELLED]
    )
    pending_todos = TodoItem.objects.filter(assignee=user).exclude(
        status__in=[TodoItem.Status.COMPLETED, TodoItem.Status.CANCELLED]
    )
    completed_todos = TodoItem.objects.filter(
        assignee=user,
        status=TodoItem.Status.COMPLETED,
        updated_at__date__gte=week_start,
    )
    recent_progress = ProgressUpdate.objects.filter(
        project__in=related_projects,
        created_at__date__gte=week_start,
    )
    open_risks = RiskIssue.objects.filter(
        project__in=related_projects,
        status=RiskIssue.Status.OPEN,
    )
    user_todo_ids = [
        str(pk)
        for pk in TodoItem.objects.filter(Q(assignee=user) | Q(created_by=user))
        .values_list("pk", flat=True)
        .distinct()
    ]
    recent_activities = AuditLog.objects.filter(
        Q(actor=user) | Q(object_type="todoitem", object_id__in=user_todo_ids)
    )[:10]
    return {
        "owned_projects": owned,
        "followed_projects": followed,
        "today_todos": today_todos,
        "weekly_summary": {
            "completed_todos": completed_todos.count(),
            "pending_todos": pending_todos.count(),
            "related_projects": related_projects.count(),
            "recent_progress": recent_progress.count(),
            "open_risks": open_risks.count(),
        },
        "recent_activities": recent_activities,
    }
