from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.users.helpers import admin_role_required
from apps.users.models import CustomUser, UserRole

from .forms import RoleChangeForm

ADMIN_DASHBOARD_PAGE_SIZE = 50


def offline(request):
    """Fallback page shown by the service worker when there is no network connection."""
    return render(request, "web/offline.html")


def service_worker(request):
    """
    Serve the service worker from the site root so its scope covers the whole app
    (a service worker's scope is limited to the directory it's served from).
    """
    with (settings.BASE_DIR / "static" / "javascript" / "service-worker.js").open() as f:
        content = f.read()
    return HttpResponse(content, content_type="application/javascript")


def home(request):
    if request.user.is_authenticated:
        return render(
            request,
            "web/app_home.html",
            context={
                "active_tab": "dashboard",
                "page_title": gettext_lazy("Dashboard"),
            },
        )
    else:
        return render(request, "web/landing_page.html")


@admin_role_required
def admin_dashboard(request):
    """A dashboard only visible to users with the 'Admin' role (or superusers), where they set other users' roles."""
    if request.method == "POST":
        _change_role(request)
        # Post/redirect/get, back to the page the change was made on.
        return redirect(request.get_full_path())

    users = CustomUser.objects.order_by("-date_joined", "-pk")
    page_obj = Paginator(users, ADMIN_DASHBOARD_PAGE_SIZE).get_page(request.GET.get("page"))
    return render(
        request,
        "web/admin_dashboard.html",
        context={
            "active_tab": "admin_dashboard",
            "page_title": gettext_lazy("Admin Dashboard"),
            "users": page_obj.object_list,
            "page_obj": page_obj,
            "is_paginated": page_obj.has_other_pages(),
            "elided_page_range": page_obj.paginator.get_elided_page_range(page_obj.number),
            "member_count": users.filter(role=UserRole.MEMBER).count(),
            "admin_count": users.filter(role=UserRole.ADMIN).count(),
        },
    )


def _change_role(request) -> None:
    """Apply one role change from the admin dashboard, reporting the outcome as a message."""
    form = RoleChangeForm(request.POST)
    if not form.is_valid():
        messages.error(request, _("That role change was not valid."))
        return
    user = get_object_or_404(CustomUser, pk=form.cleaned_data["user_id"])
    if user.pk == request.user.pk:
        # Enforced here, not only by hiding the buttons: an admin who demotes themselves loses access.
        messages.error(request, _("You can't change your own role."))
        return
    user.role = form.cleaned_data["role"]
    user.save(update_fields=["role"])
    messages.success(
        request,
        _("%(user)s is now %(role)s.") % {"user": user.get_display_name(), "role": user.get_role_display()},
    )


@user_passes_test(lambda u: u.is_superuser)
def simulate_error(request):
    raise Exception("This is a simulated error.")
