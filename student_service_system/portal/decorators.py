from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from portal.models import User


def roles_required(*allowed_roles):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if request.user.role not in allowed_roles:
                messages.error(request, "You do not have permission to access that page.")
                return redirect("home")
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator


staff_or_admin_required = roles_required(User.Role.STAFF, User.Role.ADMIN)
admin_required = roles_required(User.Role.ADMIN)
