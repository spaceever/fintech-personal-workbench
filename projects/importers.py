from dataclasses import asdict, dataclass
from uuid import uuid4

from django.db import transaction
from openpyxl import load_workbook

from workflow.audit import write_audit_log

from .models import ImportBatch, ImportRow, Project, ProjectCategory


COLUMN_MAP = {
    "项目编号": "code",
    "AI需求类别": "category",
    "使用场景": "scenario",
    "具体需求": "requirement_detail",
    "需求部门": "requirement_department",
    "优先级": "priority",
    "跟进人": "followers",
    "状态": "status",
}
REQUIRED_FIELDS = {
    "category": "AI需求类别",
    "scenario": "使用场景",
    "requirement_department": "需求部门",
    "priority": "优先级",
    "status": "状态",
}


@dataclass
class ImportPreviewRow:
    row_number: int
    data: dict
    errors: list[str]


@dataclass
class ImportPreview:
    rows: list[ImportPreviewRow]

    def to_dict(self):
        return {"rows": [asdict(row) for row in self.rows]}

    @classmethod
    def from_dict(cls, value):
        return cls(rows=[ImportPreviewRow(**row) for row in value["rows"]])


def _text(value):
    return "" if value is None else str(value).strip()


def parse_project_workbook(file):
    workbook = load_workbook(file, read_only=True, data_only=True)
    sheet = workbook.active
    headers = [_text(cell.value) for cell in next(sheet.iter_rows())]
    indexes = {
        index: COLUMN_MAP[header]
        for index, header in enumerate(headers)
        if header in COLUMN_MAP
    }
    rows = []
    seen_keys = set()
    valid_categories = set(
        ProjectCategory.objects.filter(is_active=True).values_list("name", flat=True)
    )
    valid_priorities = set(Project.Priority.values)
    valid_statuses = set(Project.Status.values)
    for row_number, cells in enumerate(sheet.iter_rows(min_row=2), start=2):
        data = {
            field: _text(cells[index].value)
            for index, field in indexes.items()
        }
        if not any(data.values()):
            continue
        errors = []
        for field, label in REQUIRED_FIELDS.items():
            if not data.get(field):
                errors.append(f"{label}不能为空")
        dictionary_checks = (
            ("category", "AI需求类别", valid_categories),
            ("priority", "优先级", valid_priorities),
            ("status", "状态", valid_statuses),
        )
        for field, label, valid_values in dictionary_checks:
            value = data.get(field)
            if value and value not in valid_values:
                errors.append(f"{label}值无效：{value}")
        duplicate_key = data.get("code") or (
            data.get("scenario"),
            data.get("requirement_department"),
        )
        if duplicate_key in seen_keys:
            errors.append("工作簿内存在重复项目")
        seen_keys.add(duplicate_key)
        rows.append(ImportPreviewRow(row_number, data, errors))
    return ImportPreview(rows)


@transaction.atomic
def commit_import(preview, actor):
    batch = ImportBatch.objects.create(created_by=actor)
    counts = {"created": 0, "updated": 0, "skipped": 0, "error": 0}
    for preview_row in preview.rows:
        data = preview_row.data.copy()
        if preview_row.errors:
            result = ImportRow.Result.ERROR
            message = "；".join(preview_row.errors)
        else:
            code = data.pop("code", "")
            project = Project.objects.filter(code=code).first() if code else None
            if project is None:
                project = Project.objects.filter(
                    scenario=data["scenario"],
                    requirement_department=data["requirement_department"],
                ).first()
            if project:
                changed = False
                for field, value in data.items():
                    if getattr(project, field) != value:
                        setattr(project, field, value)
                        changed = True
                if changed:
                    project.version += 1
                    project.save()
                    result = ImportRow.Result.UPDATED
                    message = "已更新现有项目"
                else:
                    result = ImportRow.Result.SKIPPED
                    message = "数据无变化"
            else:
                project = Project.objects.create(
                    code=code or f"IMP-{uuid4().hex[:12].upper()}",
                    created_by=actor,
                    **data,
                )
                result = ImportRow.Result.CREATED
                message = "已新增项目"
        counts[result] += 1
        ImportRow.objects.create(
            batch=batch,
            row_number=preview_row.row_number,
            result=result,
            data=preview_row.data,
            message=message,
        )
    batch.created_count = counts["created"]
    batch.updated_count = counts["updated"]
    batch.skipped_count = counts["skipped"]
    batch.error_count = counts["error"]
    batch.save(
        update_fields=[
            "created_count",
            "updated_count",
            "skipped_count",
            "error_count",
        ]
    )
    write_audit_log(actor=actor, action="import_completed", obj=batch, changes=counts)
    return batch
