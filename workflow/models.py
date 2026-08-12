from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models

from projects.models import Project


class ProcessRecord(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class ProgressUpdate(ProcessRecord):
    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="progress_updates"
    )
    summary = models.TextField("进展内容")
    progress_percent = models.PositiveSmallIntegerField("完成比例", null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "进展记录"
        verbose_name_plural = "进展记录"


class Milestone(ProcessRecord):
    class Status(models.TextChoices):
        PENDING = "待开始", "待开始"
        IN_PROGRESS = "进行中", "进行中"
        COMPLETED = "已完成", "已完成"

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="milestones"
    )
    name = models.CharField("里程碑", max_length=200)
    planned_date = models.DateField("计划日期", null=True, blank=True)
    status = models.CharField(
        "状态", max_length=20, choices=Status.choices, default=Status.PENDING
    )
    sort_order = models.PositiveIntegerField("排序号", default=0)

    class Meta:
        ordering = ["sort_order", "planned_date", "id"]
        verbose_name = "里程碑"
        verbose_name_plural = "里程碑"


class RiskIssue(ProcessRecord):
    class Level(models.IntegerChoices):
        HIGH = 3, "高"
        MEDIUM = 2, "中"
        LOW = 1, "低"

    class Status(models.TextChoices):
        OPEN = "开放", "开放"
        CLOSED = "已关闭", "已关闭"

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="risk_issues"
    )
    title = models.CharField("风险问题", max_length=200)
    description = models.TextField("情况说明", blank=True)
    level = models.PositiveSmallIntegerField("等级", choices=Level.choices)
    mitigation = models.TextField("应对措施", blank=True)
    planned_resolution_date = models.DateField("计划解决日期", null=True, blank=True)
    status = models.CharField(
        "状态", max_length=20, choices=Status.choices, default=Status.OPEN
    )

    class Meta:
        ordering = ["-level", "planned_resolution_date", "id"]
        verbose_name = "风险问题"
        verbose_name_plural = "风险问题"


class TodoItem(models.Model):
    class Priority(models.TextChoices):
        HIGH = "高", "高"
        MEDIUM = "中", "中"
        LOW = "低", "低"

    class Status(models.TextChoices):
        PENDING = "待处理", "待处理"
        IN_PROGRESS = "处理中", "处理中"
        COMPLETED = "已完成", "已完成"
        CANCELLED = "已取消", "已取消"

    title = models.CharField("待办标题", max_length=200)
    description = models.TextField("待办说明", blank=True)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="负责人",
        on_delete=models.CASCADE,
        related_name="assigned_todos",
    )
    related_project = models.ForeignKey(
        Project,
        verbose_name="关联项目",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="todo_items",
    )
    due_date = models.DateField("截止日期", null=True, blank=True)
    priority = models.CharField(
        "优先级", max_length=10, choices=Priority.choices, default=Priority.MEDIUM
    )
    status = models.CharField(
        "状态", max_length=20, choices=Status.choices, default=Status.PENDING
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="创建人",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_todos",
    )
    completed_at = models.DateTimeField("完成时间", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["status", "due_date", "-priority", "-created_at"]
        verbose_name = "待办事项"
        verbose_name_plural = "待办事项"

    def __str__(self):
        return self.title


class PersonalNote(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="笔记所有者",
        on_delete=models.CASCADE,
        related_name="personal_notes",
    )
    content = models.TextField("笔记内容")
    is_pinned = models.BooleanField("置顶", default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_pinned", "-updated_at", "-pk"]
        verbose_name = "个人笔记"
        verbose_name_plural = "个人笔记"

    @property
    def display_title(self):
        first_line = self.content.strip().splitlines()[0] if self.content.strip() else ""
        return first_line.strip()[:20]

    def __str__(self):
        return self.display_title


class PersonalCalendarItem(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="事项所有者",
        on_delete=models.CASCADE,
        related_name="personal_calendar_items",
    )
    title = models.CharField("事项名称", max_length=120)
    scheduled_date = models.DateField("事项日期")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scheduled_date", "created_at", "pk"]
        verbose_name = "个人日历事项"
        verbose_name_plural = "个人日历事项"

    def __str__(self):
        return self.title


class ProjectChangeRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "待审核"
        APPROVED = "approved", "已通过"
        REJECTED = "rejected", "已拒绝"

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="change_requests"
    )
    proposed_changes = models.JSONField("拟变更内容", encoder=DjangoJSONEncoder)
    reason = models.TextField("变更原因")
    base_version = models.PositiveIntegerField("项目原版本")
    status = models.CharField(
        "审核状态", max_length=20, choices=Status.choices, default=Status.PENDING
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="project_change_requests",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="reviewed_project_changes",
    )
    review_comment = models.TextField("审核意见", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "项目变更申请"
        verbose_name_plural = "项目变更申请"


class AuditLog(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
    )
    action = models.CharField("操作", max_length=50)
    object_type = models.CharField("对象类型", max_length=50)
    object_id = models.CharField("对象标识", max_length=100)
    changes = models.JSONField(
        "变更快照", default=dict, blank=True, encoder=DjangoJSONEncoder
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "操作日志"
        verbose_name_plural = "操作日志"
