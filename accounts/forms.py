from django import forms
from django.contrib.auth.models import Group, User

from .models import TeamMember
from .permissions import ROLE_NAMES


class TeamMemberForm(forms.ModelForm):
    class Meta:
        model = TeamMember
        fields = ["name", "role_label", "user", "is_active"]


class LocalUserForm(forms.ModelForm):
    role = forms.ChoiceField(label="系统角色", choices=[(name, name) for name in ROLE_NAMES])
    password = forms.CharField(
        label="临时密码",
        widget=forms.PasswordInput,
        required=False,
        help_text="新建账号时必填；编辑时留空表示不修改。",
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "is_active"]

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not self.instance.pk and not password:
            raise forms.ValidationError("新建账号必须设置临时密码。")
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        if commit:
            user.save()
            user.groups.clear()
            group, _ = Group.objects.get_or_create(name=self.cleaned_data["role"])
            user.groups.add(group)
        return user
