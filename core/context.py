from .permissions import CLERK, REPORT_ROLES, can_register, has_any_role, is_admin


def nav(request):
    u = request.user
    if not u.is_authenticated:
        return {}
    from tracking.models import Notification
    return {
        "is_admin": is_admin(u),
        "can_manage_people": has_any_role(u, CLERK),
        "can_report": has_any_role(u, *REPORT_ROLES),
        "can_register": can_register(u),
        "unread_count": Notification.objects.filter(recipient=u, is_read=False).count(),
    }
