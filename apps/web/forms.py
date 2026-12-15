from django import forms
from django.forms import BaseForm

from apps.users.models import UserRole


def set_form_fields_disabled(form: BaseForm, disabled: bool = True) -> None:
    """
    For a given form, disable (or enable) all fields.
    """
    for field in form.fields:
        form.fields[field].disabled = disabled


class RoleChangeForm(forms.Form):
    """One row's role buttons on the admin dashboard: which user, and the role to give them."""

    user_id = forms.IntegerField()
    role = forms.ChoiceField(choices=UserRole.choices)
