from django.db import transaction

from .models import Project


class ProjectVersionConflict(Exception):
    pass


@transaction.atomic
def update_project(project_id, expected_version, changes, actor):
    project = Project.objects.select_for_update().get(pk=project_id)
    if project.version != expected_version:
        raise ProjectVersionConflict("项目已被其他用户修改，请刷新后重试。")

    for field, value in changes.items():
        setattr(project, field, value)
    project.version += 1
    project.save()
    return project
