ROLE_LEADER = "团队负责人"
ROLE_ADMIN = "团队管理员"
ROLE_HANDLER = "项目经办人"
ROLE_NAMES = (ROLE_LEADER, ROLE_ADMIN, ROLE_HANDLER)


def is_team_admin(user):
    return bool(
        user.is_authenticated
        and (user.is_superuser or user.groups.filter(name=ROLE_ADMIN).exists())
    )
