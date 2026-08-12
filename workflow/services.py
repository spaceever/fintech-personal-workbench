from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from accounts.permissions import is_team_admin
from projects.models import Project

from .audit import write_audit_log
from .models import ProjectChangeRequest


CRITICAL_PROJECT_FIELDS = {"status"}


class ProjectChangeConflict(Exception):
    pass


def submit_project_change(project, proposed_changes, reason, actor):
    invalid_fields = set(proposed_changes) - CRITICAL_PROJECT_FIELDS
    if invalid_fields:
        raise ValueError(f"非关键字段不得提交审核：{', '.join(sorted(invalid_fields))}")
    change = ProjectChangeRequest.objects.create(
        project=project,
        proposed_changes=proposed_changes,
        reason=reason,
        base_version=project.version,
        requested_by=actor,
    )
    write_audit_log(
        actor=actor,
        action="change_submitted",
        obj=project,
        changes=proposed_changes,
    )
    return change


@transaction.atomic
def approve_project_change(change_request, reviewer):
    if not is_team_admin(reviewer):
        raise PermissionDenied
    change = ProjectChangeRequest.objects.select_for_update().get(
        pk=change_request.pk
    )
    project = Project.objects.select_for_update().get(pk=change.project_id)
    if change.status != ProjectChangeRequest.Status.PENDING:
        raise ProjectChangeConflict("该申请已经处理。")
    if project.version != change.base_version:
        raise ProjectChangeConflict("项目数据已变化，请申请人重新提交。")

    audit_changes = {}
    for field, value in change.proposed_changes.items():
        old_value = getattr(project, field)
        audit_changes[field] = {"old": old_value, "new": value}
        setattr(project, field, value)
    project.version += 1
    project.save()
    change.status = ProjectChangeRequest.Status.APPROVED
    change.reviewed_by = reviewer
    change.reviewed_at = timezone.now()
    change.save(update_fields=["status", "reviewed_by", "reviewed_at"])
    write_audit_log(
        actor=reviewer,
        action="change_approved",
        obj=project,
        changes=audit_changes,
    )
    return project


def reject_project_change(change_request, reviewer, comment):
    if not is_team_admin(reviewer):
        raise PermissionDenied
    if change_request.status != ProjectChangeRequest.Status.PENDING:
        raise ProjectChangeConflict("该申请已经处理。")
    change_request.status = ProjectChangeRequest.Status.REJECTED
    change_request.reviewed_by = reviewer
    change_request.review_comment = comment
    change_request.reviewed_at = timezone.now()
    change_request.save(
        update_fields=[
            "status",
            "reviewed_by",
            "review_comment",
            "reviewed_at",
        ]
    )
    write_audit_log(
        actor=reviewer,
        action="change_rejected",
        obj=change_request.project,
        changes={"comment": comment},
    )
    return change_request
