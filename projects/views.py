from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from openpyxl import Workbook

from accounts.permissions import is_team_admin

from .forms import ProjectCategoryForm, ProjectForm, ProjectImportForm
from .importers import ImportPreview, commit_import, parse_project_workbook
from .models import ImportBatch, Project, ProjectCategory
from .services import ProjectVersionConflict, update_project
from workflow.permissions import can_maintain_workflow
from workflow.audit import write_audit_log
from workflow.models import ProgressUpdate
from workflow.services import CRITICAL_PROJECT_FIELDS, submit_project_change


def _get_project_filter_values(query_params):
    return {
        "keyword": query_params.get("q", "").strip(),
        "categories": [
            value.strip() for value in query_params.getlist("category") if value.strip()
        ],
        "priorities": [
            value.strip() for value in query_params.getlist("priority") if value.strip()
        ],
        "statuses": [
            value.strip() for value in query_params.getlist("status") if value.strip()
        ],
        "departments": [
            value.strip() for value in query_params.getlist("department") if value.strip()
        ],
        "followers": [
            value.strip() for value in query_params.getlist("follower") if value.strip()
        ],
    }


def _filter_project_queryset(projects, filters):
    keyword = filters["keyword"]
    if keyword:
        projects = projects.filter(
            Q(code__icontains=keyword)
            | Q(scenario__icontains=keyword)
            | Q(requirement_department__icontains=keyword)
            | Q(followers__icontains=keyword)
        )
    selected_categories = filters["categories"]
    selected_priorities = filters["priorities"]
    selected_statuses = filters["statuses"]
    selected_departments = filters["departments"]
    selected_followers = filters["followers"]
    if selected_categories:
        projects = projects.filter(category__in=selected_categories)
    if selected_priorities:
        projects = projects.filter(priority__in=selected_priorities)
    if selected_statuses == ["推进中"]:
        projects = projects.filter(
            status__in=[Project.Status.IN_PROGRESS, Project.Status.DEVELOPMENT]
        )
    elif selected_statuses:
        projects = projects.filter(status__in=selected_statuses)
    if selected_departments:
        projects = projects.filter(requirement_department__in=selected_departments)
    if selected_followers:
        follower_query = Q()
        for follower in selected_followers:
            follower_query |= Q(followers__icontains=follower)
        projects = projects.filter(follower_query)
    return projects


@login_required
def project_list(request):
    all_projects = Project.objects.select_related("owner")
    filter_values = _get_project_filter_values(request.GET)
    projects = _filter_project_queryset(all_projects, filter_values)
    selected_categories = filter_values["categories"]
    selected_priorities = filter_values["priorities"]
    selected_statuses = filter_values["statuses"]
    selected_departments = filter_values["departments"]
    selected_followers = filter_values["followers"]
    for project in projects:
        project.can_maintain_workflow = can_maintain_workflow(request.user, project)
        latest_progress = project.progress_updates.order_by("-created_at").first()
        project.latest_progress_percent = (
            latest_progress.progress_percent
            if latest_progress and latest_progress.progress_percent is not None
            else 0
        )
    follower_names = set()
    for value in Project.objects.exclude(followers="").values_list(
        "followers", flat=True
    ):
        follower_names.update(
            name.strip() for name in value.replace("，", "、").split("、") if name.strip()
        )
    return render(
        request,
        "projects/project_list.html",
        {
            "projects": projects,
            "filters": request.GET,
            "selected_categories": selected_categories,
            "selected_priorities": selected_priorities,
            "selected_statuses": selected_statuses,
            "selected_departments": selected_departments,
            "selected_followers": selected_followers,
            "categories": ProjectCategory.objects.filter(is_active=True),
            "departments": Project.objects.order_by()
            .values_list("requirement_department", flat=True)
            .distinct(),
            "followers": sorted(follower_names),
            "counts": {
                "all": all_projects.count(),
                "online": all_projects.filter(status=Project.Status.ONLINE).count(),
                "active": all_projects.filter(
                    status__in=[
                        Project.Status.IN_PROGRESS,
                        Project.Status.DEVELOPMENT,
                    ]
                ).count(),
                "pending": all_projects.filter(status=Project.Status.PENDING).count(),
            },
            "selected_status": selected_statuses[0] if len(selected_statuses) == 1 else "",
        },
    )


@login_required
def project_detail(request, pk):
    project = get_object_or_404(Project.objects.select_related("owner"), pk=pk)
    return render(
        request,
        "projects/project_detail.html",
        {
            "project": project,
            "can_maintain_workflow": can_maintain_workflow(request.user, project),
            "progress_updates": project.progress_updates.select_related("created_by"),
            "milestones": project.milestones.all(),
            "risk_issues": project.risk_issues.all(),
        },
    )


@login_required
@require_POST
def project_quick_update(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if not can_maintain_workflow(request.user, project):
        raise PermissionDenied

    status = request.POST.get("status", "").strip()
    if status not in Project.Status.values:
        return HttpResponse("状态不合法。", status=400)

    try:
        progress_percent = int(request.POST.get("progress_percent", "0"))
    except ValueError:
        return HttpResponse("进度必须为0到100之间的整数。", status=400)
    if not 0 <= progress_percent <= 100:
        return HttpResponse("进度必须为0到100之间的整数。", status=400)

    ProgressUpdate.objects.create(
        project=project,
        summary=f"列表快捷维护进度：{progress_percent}%",
        progress_percent=progress_percent,
        created_by=request.user,
    )
    changes = {"progress_percent": progress_percent}
    if project.status != status:
        old_status = project.status
        project.status = status
        project.version += 1
        project.save(update_fields=["status", "version", "updated_at"])
        changes["status"] = {"old": old_status, "new": status}
    write_audit_log(
        actor=request.user,
        action="project_quick_updated",
        obj=project,
        changes=changes,
    )
    return redirect("projects:list")


@login_required
@require_POST
def project_delete(request, pk):
    if not is_team_admin(request.user):
        raise PermissionDenied
    project = get_object_or_404(Project, pk=pk)
    has_process_records = (
        project.progress_updates.exists()
        or project.milestones.exists()
        or project.risk_issues.exists()
        or project.change_requests.exists()
    )
    if has_process_records:
        return HttpResponse("项目已有过程记录，不允许删除。", status=409)
    project_id = project.pk
    write_audit_log(
        actor=request.user,
        action="project_deleted",
        obj=project,
        changes={"code": project.code, "scenario": project.scenario},
    )
    project.delete()
    messages.success(request, f"需求 {project_id} 已删除。")
    return redirect("projects:list")


@login_required
def project_create(request):
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.created_by = request.user
        project.save()
        write_audit_log(
            actor=request.user,
            action="project_created",
            obj=project,
        )
        return redirect("projects:detail", pk=project.pk)
    return render(request, "projects/project_form.html", {"form": form, "title": "新增需求"})


@login_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    original_values = {
        field: getattr(project, "owner_id" if field == "owner" else field)
        for field in ProjectForm.Meta.fields
    }
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["version"] != project.version:
            return HttpResponse("项目已被其他用户修改，请刷新后重试。", status=409)
        direct_changes = {}
        critical_changes = {}
        for field in form.Meta.fields:
            value = form.cleaned_data[field]
            model_field = "owner_id" if field == "owner" else field
            comparable_value = value.pk if field == "owner" and value else value
            old_value = original_values[field]
            if old_value == comparable_value:
                continue
            if model_field in CRITICAL_PROJECT_FIELDS:
                critical_changes[model_field] = comparable_value
            else:
                direct_changes[field] = value
        if critical_changes and not form.cleaned_data["change_reason"].strip():
            form.add_error("change_reason", "关键字段发生变化时必须填写变更原因。")
            return render(
                request,
                "projects/project_form.html",
                {
                    "form": form,
                    "title": "编辑需求",
                    "can_maintain_workflow": can_maintain_workflow(request.user, project),
                },
            )
        try:
            updated = project
            if direct_changes:
                updated = update_project(
                    project.pk,
                    form.cleaned_data["version"],
                    direct_changes,
                    request.user,
                )
                write_audit_log(
                    actor=request.user,
                    action="project_updated",
                    obj=updated,
                    changes=direct_changes,
                )
            if critical_changes:
                submit_project_change(
                    updated,
                    critical_changes,
                    form.cleaned_data["change_reason"],
                    request.user,
                )
                messages.success(request, "关键字段变更已提交管理员审核。")
        except ProjectVersionConflict as exc:
            return HttpResponse(str(exc), status=409)
        return redirect("projects:detail", pk=updated.pk)
    return render(
        request,
        "projects/project_form.html",
        {
            "form": form,
            "title": "编辑需求",
            "can_maintain_workflow": can_maintain_workflow(request.user, project),
        },
    )


@login_required
def project_import(request):
    if not is_team_admin(request.user):
        raise PermissionDenied
    form = ProjectImportForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        preview = parse_project_workbook(form.cleaned_data["workbook"])
        request.session["project_import_preview"] = preview.to_dict()
        return render(
            request,
            "projects/import_preview.html",
            {"preview": preview},
        )
    return render(request, "projects/import_upload.html", {"form": form})


@login_required
def project_import_commit(request):
    if not is_team_admin(request.user):
        raise PermissionDenied
    if request.method != "POST":
        return redirect("projects:import")
    preview_data = request.session.get("project_import_preview")
    if not preview_data:
        messages.error(request, "导入预览已失效，请重新上传文件。")
        return redirect("projects:import")
    batch = commit_import(ImportPreview.from_dict(preview_data), request.user)
    request.session.pop("project_import_preview", None)
    return redirect("projects:import_result", pk=batch.pk)


@login_required
def project_import_result(request, pk):
    if not is_team_admin(request.user):
        raise PermissionDenied
    batch = get_object_or_404(ImportBatch.objects.prefetch_related("rows"), pk=pk)
    return render(request, "projects/import_result.html", {"batch": batch})


@login_required
def project_export(request):
    filter_values = _get_project_filter_values(request.GET)
    projects = _filter_project_queryset(
        Project.objects.select_related("owner"), filter_values
    )
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "项目清单"
    sheet.append(
        [
            "项目编号",
            "AI需求类别",
            "使用场景",
            "具体需求",
            "需求部门",
            "优先级",
            "负责人",
            "跟进人",
            "状态",
            "当前阶段",
            "计划完成日期",
            "目标及交付物",
        ]
    )
    for project in projects:
        sheet.append(
            [
                project.code,
                project.category,
                project.scenario,
                project.requirement_detail,
                project.requirement_department,
                project.priority,
                project.owner.name if project.owner else "",
                project.followers,
                project.status,
                project.stage,
                project.planned_completion_date,
                project.objective_deliverables,
            ]
        )
    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return FileResponse(
        stream,
        as_attachment=True,
        filename="项目清单.xlsx",
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@login_required
def category_list(request):
    if not is_team_admin(request.user):
        raise PermissionDenied
    return render(
        request,
        "projects/category_list.html",
        {"categories": ProjectCategory.objects.all()},
    )


@login_required
def category_edit(request, pk=None):
    if not is_team_admin(request.user):
        raise PermissionDenied
    category = get_object_or_404(ProjectCategory, pk=pk) if pk else None
    form = ProjectCategoryForm(request.POST or None, instance=category)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        write_audit_log(
            actor=request.user,
            action="category_updated" if category else "category_created",
            obj=saved,
        )
        messages.success(request, "项目类别已保存。")
        return redirect("projects:category_list")
    return render(
        request,
        "projects/category_form.html",
        {
            "form": form,
            "title": "编辑项目类别" if category else "新增项目类别",
        },
    )
