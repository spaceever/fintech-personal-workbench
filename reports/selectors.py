from dataclasses import dataclass
from datetime import date, timedelta

from django.db.models import Count
from django.utils import timezone

from projects.models import Project
from workflow.models import Milestone, ProgressUpdate, RiskIssue


@dataclass
class ProjectFact:
    code: str
    scenario: str
    category: str
    department: str
    priority: str
    status: str
    stage: str
    objective_deliverables: str


@dataclass
class ReportFacts:
    date_from: date
    date_to: date
    projects: list
    by_status: dict
    by_category: dict
    by_department: dict
    progress_updates: list
    completed_milestones: list
    closed_risks: list
    key_projects: list
    missing_metrics: list
    stale_projects: list


def _counts(queryset, field):
    return {
        item[field]: item["count"]
        for item in queryset.values(field).annotate(count=Count("id")).order_by(field)
    }


def collect_report_facts(date_from, date_to, filters):
    projects = Project.objects.all()
    for parameter, field in {
        "category": "category",
        "status": "status",
        "department": "requirement_department",
    }.items():
        value = filters.get(parameter, "").strip()
        if value:
            projects = projects.filter(**{field: value})
    project_ids = projects.values_list("id", flat=True)
    project_facts = [
        ProjectFact(
            code=item.code,
            scenario=item.scenario,
            category=item.category,
            department=item.requirement_department,
            priority=item.priority,
            status=item.status,
            stage=item.stage,
            objective_deliverables=item.objective_deliverables,
        )
        for item in projects
    ]
    period = (date_from, date_to)
    stale_before = timezone.now() - timedelta(days=7)
    return ReportFacts(
        date_from=date_from,
        date_to=date_to,
        projects=project_facts,
        by_status=_counts(projects, "status"),
        by_category=_counts(projects, "category"),
        by_department=_counts(projects, "requirement_department"),
        progress_updates=list(
            ProgressUpdate.objects.filter(
                project_id__in=project_ids, created_at__date__range=period
            ).select_related("project")
        ),
        completed_milestones=list(
            Milestone.objects.filter(
                project_id__in=project_ids,
                status=Milestone.Status.COMPLETED,
                updated_at__date__range=period,
            ).select_related("project")
        ),
        closed_risks=list(
            RiskIssue.objects.filter(
                project_id__in=project_ids,
                status=RiskIssue.Status.CLOSED,
                updated_at__date__range=period,
            ).select_related("project")
        ),
        key_projects=[item for item in project_facts if item.priority == Project.Priority.HIGH],
        missing_metrics=[
            item for item in project_facts if not item.objective_deliverables.strip()
        ],
        stale_projects=[
            item
            for item, model in zip(project_facts, projects)
            if model.updated_at < stale_before
        ],
    )
