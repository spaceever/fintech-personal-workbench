from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import LocalUserForm, TeamMemberForm
from .models import TeamMember
from .permissions import is_team_admin
from workflow.audit import write_audit_log


def admin_required(view_func):
    @login_required
    def wrapped(request, *args, **kwargs):
        if not is_team_admin(request.user):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapped


@admin_required
def member_list(request):
    return render(
        request,
        "accounts/member_list.html",
        {"members": TeamMember.objects.select_related("user")},
    )


@admin_required
def member_edit(request, pk=None):
    member = get_object_or_404(TeamMember, pk=pk) if pk else None
    form = TeamMemberForm(request.POST or None, instance=member)
    if request.method == "POST" and form.is_valid():
        saved_member = form.save()
        write_audit_log(
            actor=request.user,
            action="member_updated" if member else "member_created",
            obj=saved_member,
        )
        return redirect("accounts:member_list")
    return render(request, "accounts/member_form.html", {"form": form, "member": member})


@admin_required
def user_list(request):
    return render(
        request,
        "accounts/user_list.html",
        {"users": User.objects.prefetch_related("groups").order_by("username")},
    )


@admin_required
def user_edit(request, pk=None):
    user = get_object_or_404(User, pk=pk) if pk else None
    initial = {}
    if user:
        role = user.groups.values_list("name", flat=True).first()
        if role:
            initial["role"] = role
    form = LocalUserForm(request.POST or None, instance=user, initial=initial)
    if request.method == "POST" and form.is_valid():
        saved_user = form.save()
        write_audit_log(
            actor=request.user,
            action="user_updated" if user else "user_created",
            obj=saved_user,
        )
        return redirect("accounts:user_list")
    return render(request, "accounts/user_form.html", {"form": form, "account": user})
