def write_audit_log(*, actor, action, obj, changes=None):
    from .models import AuditLog

    return AuditLog.objects.create(
        actor=actor,
        action=action,
        object_type=obj._meta.model_name,
        object_id=str(obj.pk),
        changes=changes or {},
    )
