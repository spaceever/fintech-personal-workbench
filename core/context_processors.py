from accounts.permissions import is_team_admin


def permissions(request):
    return {"is_team_admin": is_team_admin(request.user)}
