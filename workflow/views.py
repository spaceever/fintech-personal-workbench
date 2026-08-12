from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from projects.models import Project

from .forms import (
    MilestoneForm,
    ProgressUpdateForm,
    RiskIssueForm,
    RiskManagementForm,
    PersonalCalendarItemForm,
    PersonalNoteForm,
    TodoItemForm,
)
from .permissions import can_maintain_workflow
from .models import (
    PersonalCalendarItem,
    PersonalNote,
    ProjectChangeRequest,
    RiskIssue,
    TodoItem,
)
from .services import (
    ProjectChangeConflict,
    approve_project_change,
    reject_project_change,
)
from .audit import write_audit_log
from accounts.permissions import is_team_admin


def _can_manage_todo(user, todo):
    return (
        is_team_admin(user)
        or todo.assignee_id == user.id
        or todo.created_by_id == user.id
    )


def _create_process_record(request, project, form_class, title):
    if not can_maintain_workflow(request.user, project):
        raise PermissionDenied
    form = form_class(request.POST or None)
    if request.method == "POST" and form.is_valid():
        record = form.save(commit=False)
        record.project = project
        record.created_by = request.user
        record.save()
        action = {
            "ProgressUpdate": "progress_added",
            "Milestone": "milestone_updated",
            "RiskIssue": "risk_updated",
        }[record.__class__.__name__]
        write_audit_log(actor=request.user, action=action, obj=record)
        return redirect("projects:detail", pk=project.pk)
    return render(
        request,
        "workflow/process_form.html",
        {"form": form, "project": project, "title": title},
    )


@login_required
def progress_create(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    return _create_process_record(
        request, project, ProgressUpdateForm, "新增进展记录"
    )


@login_required
def milestone_create(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    return _create_process_record(request, project, MilestoneForm, "新增里程碑")


@login_required
def risk_create(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    return _create_process_record(request, project, RiskIssueForm, "新增风险问题")


@login_required
def risk_list(request):
    risks = RiskIssue.objects.select_related("project", "project__owner")
    status = request.GET.get("status", "").strip()
    level = request.GET.get("level", "").strip()
    if status:
        risks = risks.filter(status=status)
    if level:
        risks = risks.filter(level=level)
    for risk in risks:
        risk.can_edit = can_maintain_workflow(request.user, risk.project)
    return render(
        request,
        "workflow/risk_list.html",
        {
            "risks": risks,
            "selected_status": status,
            "selected_level": level,
            "status_choices": RiskIssue.Status.choices,
            "level_choices": RiskIssue.Level.choices,
        },
    )


@login_required
def risk_manage(request, pk=None):
    risk = (
        get_object_or_404(RiskIssue.objects.select_related("project"), pk=pk)
        if pk
        else None
    )
    if risk and not can_maintain_workflow(request.user, risk.project):
        raise PermissionDenied
    form = RiskManagementForm(
        request.POST or None,
        instance=risk,
        user=request.user,
    )
    if request.method == "POST" and form.is_valid():
        selected_project = form.cleaned_data["project"]
        if not can_maintain_workflow(request.user, selected_project):
            raise PermissionDenied
        saved_risk = form.save(commit=False)
        if not risk:
            saved_risk.created_by = request.user
        saved_risk.save()
        write_audit_log(
            actor=request.user,
            action="risk_updated" if risk else "risk_created",
            obj=saved_risk,
        )
        messages.success(
            request,
            "风险问题已更新。" if risk else "风险问题已新增。",
        )
        return redirect("workflow:risk_list")
    return render(
        request,
        "workflow/risk_manage_form.html",
        {
            "form": form,
            "risk": risk,
            "title": "编辑风险问题" if risk else "新增风险问题",
        },
    )


@login_required
def todo_edit(request, pk=None):
    todo = get_object_or_404(TodoItem, pk=pk) if pk else None
    if todo and not _can_manage_todo(request.user, todo):
        raise PermissionDenied
    form = TodoItemForm(request.POST or None, instance=todo, user=request.user)
    if request.method == "POST" and form.is_valid():
        saved_todo = form.save(commit=False)
        if not todo:
            saved_todo.created_by = request.user
        saved_todo.save()
        write_audit_log(
            actor=request.user,
            action="todo_updated" if todo else "todo_created",
            obj=saved_todo,
            changes={"title": saved_todo.title, "status": saved_todo.status},
        )
        messages.success(request, "待办事项已保存。")
        return redirect("workbench")
    return render(
        request,
        "workflow/todo_form.html",
        {"form": form, "todo": todo, "title": "编辑待办" if todo else "新增待办"},
    )


@login_required
@require_POST
def todo_quick_create(request):
    title = request.POST.get("title", "").strip()
    if title:
        todo = TodoItem.objects.create(
            title=title,
            assignee=request.user,
            created_by=request.user,
            status=TodoItem.Status.PENDING,
        )
        write_audit_log(
            actor=request.user,
            action="todo_created",
            obj=todo,
            changes={"title": todo.title, "status": todo.status},
        )
    return redirect("home")


@login_required
@require_POST
def todo_quick_update(request, pk):
    todo = get_object_or_404(TodoItem, pk=pk)
    if not _can_manage_todo(request.user, todo):
        raise PermissionDenied
    title = request.POST.get("title", "").strip()
    if title and title != todo.title:
        todo.title = title
        todo.save(update_fields=["title", "updated_at"])
        write_audit_log(
            actor=request.user,
            action="todo_updated",
            obj=todo,
            changes={"title": todo.title, "status": todo.status},
        )
    return redirect("home")


@login_required
@require_POST
def todo_complete(request, pk):
    todo = get_object_or_404(TodoItem, pk=pk)
    if not _can_manage_todo(request.user, todo):
        raise PermissionDenied
    todo.status = TodoItem.Status.COMPLETED
    todo.completed_at = timezone.now()
    todo.save(update_fields=["status", "completed_at", "updated_at"])
    write_audit_log(
        actor=request.user,
        action="todo_completed",
        obj=todo,
        changes={"title": todo.title},
    )
    messages.success(request, "待办事项已完成。")
    return redirect("workbench")


@login_required
@require_POST
def todo_toggle(request, pk):
    todo = get_object_or_404(TodoItem, pk=pk)
    if not _can_manage_todo(request.user, todo):
        raise PermissionDenied
    if todo.status == TodoItem.Status.COMPLETED:
        todo.status = TodoItem.Status.PENDING
        todo.completed_at = None
        action = "todo_updated"
    else:
        todo.status = TodoItem.Status.COMPLETED
        todo.completed_at = timezone.now()
        action = "todo_completed"
    todo.save(update_fields=["status", "completed_at", "updated_at"])
    write_audit_log(
        actor=request.user,
        action=action,
        obj=todo,
        changes={"title": todo.title, "status": todo.status},
    )
    return redirect("home")


@login_required
@require_POST
def todo_delete(request, pk):
    todo = get_object_or_404(TodoItem, pk=pk)
    if not _can_manage_todo(request.user, todo):
        raise PermissionDenied
    title = todo.title
    write_audit_log(
        actor=request.user,
        action="todo_deleted",
        obj=todo,
        changes={"title": title},
    )
    todo.delete()
    return redirect("home")


def _personal_note_redirect(request):
    if request.POST.get("source") == "dashboard":
        return redirect(f"{reverse('home')}?panel=notes")
    return redirect("workflow:personal_notes")


@login_required
def personal_note_list(request):
    query = request.GET.get("q", "").strip()
    notes = PersonalNote.objects.filter(owner=request.user)
    if query:
        notes = notes.filter(content__icontains=query)
    notes_page = Paginator(notes, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "workflow/personal_note_list.html",
        {
            "form": PersonalNoteForm(),
            "notes_page": notes_page,
            "query": query,
        },
    )


@login_required
@require_POST
def personal_note_create(request):
    form = PersonalNoteForm(request.POST)
    if form.is_valid():
        note = form.save(commit=False)
        note.owner = request.user
        note.save()
    return _personal_note_redirect(request)


@login_required
@require_POST
def personal_note_update(request, pk):
    note = get_object_or_404(PersonalNote, pk=pk, owner=request.user)
    form = PersonalNoteForm(request.POST, instance=note)
    if form.is_valid():
        form.save()
    return redirect("workflow:personal_notes")


@login_required
@require_POST
def personal_note_toggle_pin(request, pk):
    note = get_object_or_404(PersonalNote, pk=pk, owner=request.user)
    note.is_pinned = not note.is_pinned
    note.save(update_fields=["is_pinned", "updated_at"])
    return redirect("workflow:personal_notes")


@login_required
@require_POST
def personal_note_delete(request, pk):
    note = get_object_or_404(PersonalNote, pk=pk, owner=request.user)
    note.delete()
    return redirect("workflow:personal_notes")


def _personal_calendar_redirect(request):
    calendar_month = request.POST.get("calendar_month", "")
    return redirect(f"{reverse('home')}?panel=calendar&calendar_month={calendar_month}")


@login_required
@require_POST
def personal_calendar_item_create(request):
    form = PersonalCalendarItemForm(request.POST)
    if form.is_valid():
        item = form.save(commit=False)
        item.owner = request.user
        item.save()
    return _personal_calendar_redirect(request)


@login_required
@require_POST
def personal_calendar_item_update(request, pk):
    item = get_object_or_404(PersonalCalendarItem, pk=pk, owner=request.user)
    form = PersonalCalendarItemForm(request.POST, instance=item)
    if form.is_valid():
        form.save()
    return _personal_calendar_redirect(request)


@login_required
@require_POST
def personal_calendar_item_delete(request, pk):
    item = get_object_or_404(PersonalCalendarItem, pk=pk, owner=request.user)
    item.delete()
    return _personal_calendar_redirect(request)


@login_required
def change_request_list(request):
    if not is_team_admin(request.user):
        raise PermissionDenied
    changes = ProjectChangeRequest.objects.select_related(
        "project", "requested_by", "reviewed_by"
    )
    return render(
        request,
        "workflow/change_request_list.html",
        {"changes": changes},
    )


@login_required
def change_request_detail(request, pk):
    if not is_team_admin(request.user):
        raise PermissionDenied
    change = get_object_or_404(
        ProjectChangeRequest.objects.select_related("project", "requested_by"),
        pk=pk,
    )
    if request.method == "POST":
        decision = request.POST.get("decision")
        comment = request.POST.get("review_comment", "").strip()
        try:
            if decision == "approve":
                approve_project_change(change, request.user)
                messages.success(request, "变更申请已通过。")
            elif decision == "reject":
                reject_project_change(change, request.user, comment)
                messages.success(request, "变更申请已拒绝。")
            else:
                messages.error(request, "请选择审核结果。")
                return redirect("workflow:change_detail", pk=change.pk)
        except ProjectChangeConflict as exc:
            messages.error(request, str(exc))
            return render(
                request,
                "workflow/change_request_detail.html",
                {"change": change},
                status=409,
            )
        return redirect("workflow:change_list")
    return render(
        request,
        "workflow/change_request_detail.html",
        {"change": change},
    )
