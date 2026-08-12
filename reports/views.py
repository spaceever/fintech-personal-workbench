from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render

from workflow.models import AuditLog

from .docx_export import export_outline_docx
from .forms import ReportBuilderForm
from .generator import generate_outline
from .selectors import collect_report_facts


def _build_report(form):
    facts = collect_report_facts(
        form.cleaned_data["date_from"],
        form.cleaned_data["date_to"],
        {"department": form.cleaned_data["department"]},
    )
    supplements = {
        "progress_notes": form.cleaned_data.get("progress_notes", ""),
        "reflection_notes": form.cleaned_data.get("reflection_notes", ""),
        "next_plan_notes": form.cleaned_data.get("next_plan_notes", ""),
    }
    return facts, generate_outline("half_year", facts, supplements)


@login_required
def report_builder(request):
    form = ReportBuilderForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        facts, outline = _build_report(form)
        return render(
            request,
            "reports/report_preview.html",
            {"form": form, "facts": facts, "outline": outline},
        )
    return render(request, "reports/report_builder.html", {"form": form})


@login_required
def report_export(request):
    if request.method != "POST":
        return HttpResponse(status=405)
    form = ReportBuilderForm(request.POST)
    if not form.is_valid():
        return render(
            request,
            "reports/report_builder.html",
            {"form": form},
            status=400,
        )
    facts, outline = _build_report(form)
    if outline.has_missing_data:
        return render(
            request,
            "reports/report_preview.html",
            {"form": form, "facts": facts, "outline": outline},
            status=409,
        )
    content = export_outline_docx(outline)
    AuditLog.objects.create(
        actor=request.user,
        action="report_generated",
        object_type="report",
        object_id=f"{facts.date_from}_{facts.date_to}",
        changes={"title": outline.title},
    )
    response = HttpResponse(
        content,
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    response["Content-Disposition"] = (
        'attachment; filename="2026-half-year-report.docx"'
    )
    return response
