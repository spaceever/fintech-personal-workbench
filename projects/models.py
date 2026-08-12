from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models

from accounts.models import TeamMember


class ProjectCategory(models.Model):
    name = models.CharField("类别名称", max_length=50, unique=True)
    sort_order = models.PositiveIntegerField("排序号", default=0)
    is_active = models.BooleanField("启用", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "项目类别"
        verbose_name_plural = "项目类别"

    def __str__(self):
        return self.name


class Project(models.Model):
    class Category(models.TextChoices):
        REPORT = "AI报告", "AI报告"
        MULTIMODAL = "AI多模态", "AI多模态"
        KNOWLEDGE = "AI知识库", "AI知识库"
        DATA_QUERY = "AI问数", "AI问数"
        REVIEW = "AI审核", "AI审核"
        OTHER = "其他类", "其他类"

    class Priority(models.TextChoices):
        HIGH = "高", "高"
        MEDIUM = "中", "中"
        LOW = "低", "低"

    class Status(models.TextChoices):
        ONLINE = "已上线", "已上线"
        IN_PROGRESS = "进行中", "进行中"
        DEVELOPMENT = "开发中", "开发中"
        PENDING = "待跟进", "待跟进"
        PENDING_CANCEL = "待取消", "待取消"
        CANCELLED = "已取消", "已取消"

    code = models.CharField("项目编号", max_length=30, unique=True)
    category = models.CharField("AI需求类别", max_length=50)
    scenario = models.CharField("使用场景", max_length=200)
    requirement_detail = models.TextField("具体需求")
    requirement_department = models.CharField("需求部门", max_length=100)
    priority = models.CharField("优先级", max_length=10, choices=Priority.choices)
    owner = models.ForeignKey(
        TeamMember,
        verbose_name="负责人",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="owned_projects",
    )
    followers = models.CharField("跟进人", max_length=200, blank=True)
    status = models.CharField("状态", max_length=20, choices=Status.choices)
    stage = models.CharField("当前阶段", max_length=100, blank=True)
    planned_completion_date = models.DateField("计划完成日期", null=True, blank=True)
    objective_deliverables = models.TextField("目标及交付物", blank=True)
    is_key_project = models.BooleanField("重点项目", default=False)
    version = models.PositiveIntegerField("数据版本", default=1)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="创建人",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_projects",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["code"]
        verbose_name = "项目"
        verbose_name_plural = "项目"

    def __str__(self):
        return f"{self.code} {self.scenario}"


class ImportBatch(models.Model):
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="project_import_batches",
    )
    created_count = models.PositiveIntegerField(default=0)
    updated_count = models.PositiveIntegerField(default=0)
    skipped_count = models.PositiveIntegerField(default=0)
    error_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "项目导入批次"
        verbose_name_plural = "项目导入批次"


class ImportRow(models.Model):
    class Result(models.TextChoices):
        CREATED = "created", "新增"
        UPDATED = "updated", "更新"
        SKIPPED = "skipped", "跳过"
        ERROR = "error", "错误"

    batch = models.ForeignKey(
        ImportBatch, on_delete=models.CASCADE, related_name="rows"
    )
    row_number = models.PositiveIntegerField()
    result = models.CharField(max_length=20, choices=Result.choices)
    data = models.JSONField(default=dict, encoder=DjangoJSONEncoder)
    message = models.TextField(blank=True)

    class Meta:
        ordering = ["row_number"]
        verbose_name = "项目导入明细"
        verbose_name_plural = "项目导入明细"
