"""Debug toolbar panels used in local development (loaded only when ENABLE_DEBUG_TOOLBAR is on)."""

from django.template.loader import render_to_string
from django.utils.safestring import mark_safe
from loginout_panel.panel import LoginOutPanel as BaseLoginOutPanel


class LoginOutPanel(BaseLoginOutPanel):
    """django-loginout-panel's panel, fixed for toolbars rebuilt from the history store.

    After an AJAX request the toolbar fetches the panels again (``/__debug__/history_sidebar/``)
    from a stored toolbar that has no request, and the base ``nav_subtitle`` crashes calling
    ``get_token(None)``. There, render the subtitle from the stored stats instead. The CSRF token
    can stay empty: the page keeps the one from its first render, since a ``<script>`` swapped in
    by the toolbar does not run. The class keeps its name because the panel's JS matches it.
    """

    @property
    def nav_subtitle(self):
        """Return the log in / log out links, also when the toolbar has no request."""
        if self.toolbar.request is not None:
            return super().nav_subtitle
        return mark_safe(
            render_to_string(
                "loginout_panel/nav_subtitle.html",
                {"csrf_token": "", "is_authenticated": self.get_stats().get("is_authenticated", False)},
            )
        )
