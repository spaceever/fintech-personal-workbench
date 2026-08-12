from django import forms


class ReportBuilderForm(forms.Form):
    date_from = forms.DateField(
        label="开始日期",
        widget=forms.DateInput(attrs={"type": "date"}),
        initial="2026-01-01",
    )
    date_to = forms.DateField(
        label="结束日期",
        widget=forms.DateInput(attrs={"type": "date"}),
        initial="2026-06-30",
    )
    department = forms.CharField(label="需求部门", required=False)
    progress_notes = forms.CharField(
        label="本周重点工作补充",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "可补充系统未记录但需要写入周报的重点工作"}),
    )
    reflection_notes = forms.CharField(
        label="问题与反思补充",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "可补充推进中的问题、原因分析和改进反思"}),
    )
    next_plan_notes = forms.CharField(
        label="下周重点安排补充",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "可补充下周重点推进事项和管理要求"}),
    )
