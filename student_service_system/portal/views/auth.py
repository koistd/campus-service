from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render

from portal.demo import DEMO_ACCOUNTS, DEMO_PASSWORD
from portal.forms import PortalAuthenticationForm, RegistrationForm
from portal.models import User


class PortalLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = PortalAuthenticationForm
    redirect_authenticated_user = True

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields["username"].widget.attrs.pop("autofocus", None)
        form.fields["username"].widget.attrs["placeholder"] = "Enter your username"
        form.fields["password"].widget.attrs["placeholder"] = "Enter your password"
        return form

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["demo_accounts"] = DEMO_ACCOUNTS if settings.DEBUG else []
        context["demo_password"] = DEMO_PASSWORD if settings.DEBUG else ""
        return context


def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Your student account has been created.")
        return redirect("home")
    return render(request, "registration/register.html", {"form": form})


@login_required
def home(request):
    if request.user.role == User.Role.STUDENT:
        return redirect("my_tickets")
    if request.user.role == User.Role.STAFF:
        return redirect("staff_queue")
    if request.user.role == User.Role.ADMIN:
        return redirect("manager_dashboard")
    messages.error(request, "Your account has no recognized role. Contact an administrator.")
    return redirect("login")
