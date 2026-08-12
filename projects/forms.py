from django import forms

from .models import Project, ProjectCategory


class ProjectCategoryForm(forms.ModelForm):
    class Meta:
        model = ProjectCategory
        fields = ["name", "sort_order", "is_active"]


class ProjectImportForm(forms.Form):
    workbook = forms.FileField(
        label="Excel文件",
        help_text="支持.xlsx文件，首行须包含标准字段名称。",
    )

    def clean_workbook(self):
        workbook = self.cleaned_data["workbook"]
        if not workbook.name.lower().endswith(".xlsx"):
            raise forms.ValidationError("仅支持.xlsx格式文件。")
        return workbook


class ProjectForm(forms.ModelForm):
    category = forms.ChoiceField(label="AI需求类别")
    version = forms.IntegerField(widget=forms.HiddenInput(), required=False)
    change_reason = forms.CharField(
        label="变更原因（关键字段变更时必填）",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    class Meta:
        model = Project
        fields = [
            "code",
            "category",
            "scenario",
            "requirement_detail",
            "requirement_department",
            "priority",
            "owner",
            "followers",
            "status",
            "stage",
            "planned_completion_date",
            "objective_deliverables",
            "is_key_project",
        ]
        widgets = {
            "requirement_detail": forms.Textarea(attrs={"rows": 5}),
            "planned_completion_date": forms.DateInput(attrs={"type": "date"}),
            "objective_deliverables": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        categories = list(
            ProjectCategory.objects.filter(is_active=True).values_list(
                "name", "name"
            )
        )
        if self.instance.pk and self.instance.category:
            current = (self.instance.category, self.instance.category)
            if current not in categories:
                categories.append(current)
        self.fields["category"].choices = categories
        if self.instance.pk and not self.is_bound:
            self.fields["version"].initial = self.instance.version
