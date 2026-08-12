from django import forms
from django.db.models import Q

from accounts.permissions import is_team_admin
from projects.models import Project
from .models import (
    Milestone,
    PersonalCalendarItem,
    PersonalNote,
    ProgressUpdate,
    RiskIssue,
    TodoItem,
)


class ProgressUpdateForm(forms.ModelForm):
    class Meta:
        model = ProgressUpdate
        fields = ["summary", "progress_percent"]
        widgets = {
            "summary": forms.Textarea(attrs={"rows": 5}),
            "progress_percent": forms.NumberInput(attrs={"min": 0, "max": 100}),
        }

    def clean_progress_percent(self):
        value = self.cleaned_data["progress_percent"]
        if value is not None and not 0 <= value <= 100:
            raise forms.ValidationError("完成比例应为0至100。")
        return value


class MilestoneForm(forms.ModelForm):
    class Meta:
        model = Milestone
        fields = ["name", "planned_date", "status", "sort_order"]
        widgets = {"planned_date": forms.DateInput(attrs={"type": "date"})}


class RiskIssueForm(forms.ModelForm):
    class Meta:
        model = RiskIssue
        fields = [
            "title",
            "description",
            "level",
            "mitigation",
            "planned_resolution_date",
            "status",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "mitigation": forms.Textarea(attrs={"rows": 4}),
            "planned_resolution_date": forms.DateInput(attrs={"type": "date"}),
        }


class RiskManagementForm(forms.ModelForm):
    class Meta:
        model = RiskIssue
        fields = [
            "project",
            "title",
            "description",
            "level",
            "mitigation",
            "planned_resolution_date",
            "status",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "mitigation": forms.Textarea(attrs={"rows": 4}),
            "planned_resolution_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        projects = Project.objects.select_related("owner")
        if user and not is_team_admin(user):
            member = getattr(user, "team_member", None)
            if member:
                projects = projects.filter(
                    Q(owner=member) | Q(followers__icontains=member.name)
                )
            else:
                projects = projects.filter(followers__icontains=user.username)
        self.fields["project"].queryset = projects.distinct()


class TodoItemForm(forms.ModelForm):
    class Meta:
        model = TodoItem
        fields = [
            "title",
            "description",
            "assignee",
            "due_date",
            "priority",
            "status",
            "related_project",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "due_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["related_project"].queryset = Project.objects.select_related(
            "owner"
        )
        if user and not self.instance.pk and not self.is_bound:
            self.fields["assignee"].initial = user.pk


class PersonalNoteForm(forms.ModelForm):
    class Meta:
        model = PersonalNote
        fields = ["content"]
        widgets = {"content": forms.Textarea(attrs={"rows": 5})}

    def clean_content(self):
        content = self.cleaned_data["content"].strip()
        if not content:
            raise forms.ValidationError("笔记内容不能为空。")
        return content


class PersonalCalendarItemForm(forms.ModelForm):
    class Meta:
        model = PersonalCalendarItem
        fields = ["title", "scheduled_date"]
        widgets = {"scheduled_date": forms.DateInput(attrs={"type": "date"})}

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if not title:
            raise forms.ValidationError("事项名称不能为空。")
        return title
