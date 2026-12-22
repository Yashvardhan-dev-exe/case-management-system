from rest_framework.permissions import BasePermission

from accounts.models import User as EmployeeUser


def current_identity(request):
    """Return the unified API identity for a Django user or an employee.

    The legacy application stores employee logins in the session
    (``user_id``/``role``/``name``), while the React login also accepts a
    Django staff/superuser account. Both are normalised here so every API
    view and permission class uses exactly the same rules.
    """
    django_user = getattr(request, "user", None)
    if django_user is not None and django_user.is_authenticated:
        is_admin = bool(django_user.is_staff or django_user.is_superuser)
        return {
            "id": django_user.id,
            "username": django_user.username,
            "name": django_user.get_full_name() or django_user.username,
            "role": "Administrator" if is_admin else "Viewer",
            "is_admin": is_admin,
            "is_staff": bool(django_user.is_staff),
            "is_superuser": bool(django_user.is_superuser),
            "source": "django",
            "employee_id": None,
        }

    employee_id = request.session.get("user_id")
    if employee_id:
        employee = EmployeeUser.objects.filter(id=employee_id, is_active=True).first()
        if employee is not None:
            role = employee.role  # DB is source of truth, not stale session
            return {
                "id": employee.id,
                "username": employee.username,
                "name": employee.full_name,
                "role": role,
                "is_admin": role == "Administrator",
                "is_staff": role == "Administrator",
                "is_superuser": False,
                "source": "employee",
                "employee_id": employee.id,
            }
    return None


def editor_name(request):
    """Actual logged-in person, never the generic role label.

    Includes the username when it differs from the display name so two
    people (or an account literally named 'Administrator') stay
    distinguishable in completed_by / last_edited_by audit fields.
    """
    identity = current_identity(request)
    if not identity:
        return ""
    name = (identity.get("name") or "").strip()
    username = (identity.get("username") or "").strip()
    if name and username and name.lower() != username.lower():
        return f"{name} ({username})"
    return name or username


class IsAppAuthenticated(BasePermission):
    message = "Authentication credentials were not provided."

    def has_permission(self, request, view):
        return current_identity(request) is not None


class IsAppAdministrator(BasePermission):
    message = "Administrator access is required."

    def has_permission(self, request, view):
        identity = current_identity(request)
        return bool(identity and identity["is_admin"])
