from accounts.permissions import is_team_admin
from accounts.models import TeamMember


def _get_user_names(user):
    return {
        name
        for name in [user.username, user.first_name, user.get_full_name()]
        if name and name.strip()
    }


def _get_user_member(user):
    member = getattr(user, "team_member", None)
    if member:
        return member
    names = _get_user_names(user)
    if not names:
        return None
    return TeamMember.objects.filter(name__in=names, is_active=True).first()


def can_maintain_workflow(user, project):
    if is_team_admin(user):
        return True
    if not user.is_authenticated:
        return False
    member = _get_user_member(user)
    if project.owner_id and member and project.owner_id == member.id:
        return True
    names = _get_user_names(user)
    if member:
        names.add(member.name)
    return any(name and name in project.followers for name in names)
