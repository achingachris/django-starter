from django.test import TestCase
from django.urls import reverse

from apps.users.models import CustomUser, UserRole
from apps.web import views


class AdminDashboardTests(TestCase):
    def setUp(self):
        self.member = CustomUser.objects.create_user(
            username="member@example.com", email="member@example.com", password="testpass123", role=UserRole.MEMBER
        )
        self.admin = CustomUser.objects.create_user(
            username="admin@example.com", email="admin@example.com", password="testpass123", role=UserRole.ADMIN
        )

    def test_member_cannot_access_admin_dashboard(self):
        self.client.force_login(self.member)
        response = self.client.get(reverse("web:admin_dashboard"), follow=True)
        self.assertRedirects(response, reverse("web:home"))

    def test_admin_role_can_access_admin_dashboard(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("web:admin_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Admin Dashboard")

    def test_anonymous_user_redirected_to_login(self):
        response = self.client.get(reverse("web:admin_dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("account_login"), response.url)

    def test_default_role_is_member(self):
        user = CustomUser.objects.create_user(username="new@example.com", email="new@example.com", password="x")
        self.assertEqual(user.role, UserRole.MEMBER)
        self.assertFalse(user.is_admin_role)


class AdminDashboardRoleChangeTests(TestCase):
    def setUp(self):
        self.admin = CustomUser.objects.create_user(
            username="admin@example.com", email="admin@example.com", password="x", role=UserRole.ADMIN
        )
        self.member = CustomUser.objects.create_user(
            username="member@example.com", email="member@example.com", password="x", role=UserRole.MEMBER
        )
        self.url = reverse("web:admin_dashboard")

    def _post(self, user_id, role):
        return self.client.post(self.url, {"user_id": user_id, "role": role})

    def test_admin_promotes_a_member(self):
        self.client.force_login(self.admin)
        response = self._post(self.member.pk, UserRole.ADMIN)
        self.assertRedirects(response, self.url)
        self.member.refresh_from_db()
        self.assertEqual(self.member.role, UserRole.ADMIN)

    def test_admin_demotes_another_admin(self):
        other = CustomUser.objects.create_user(
            username="other@example.com", email="other@example.com", password="x", role=UserRole.ADMIN
        )
        self.client.force_login(self.admin)
        self._post(other.pk, UserRole.MEMBER)
        other.refresh_from_db()
        self.assertEqual(other.role, UserRole.MEMBER)

    def test_success_message_is_shown(self):
        self.client.force_login(self.admin)
        response = self.client.post(self.url, {"user_id": self.member.pk, "role": UserRole.ADMIN}, follow=True)
        self.assertContains(response, "is now Admin")

    def test_admin_cannot_change_own_role(self):
        self.client.force_login(self.admin)
        response = self.client.post(self.url, {"user_id": self.admin.pk, "role": UserRole.MEMBER}, follow=True)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, UserRole.ADMIN)
        self.assertContains(response, "change your own role")

    def test_member_cannot_change_roles(self):
        self.client.force_login(self.member)
        response = self._post(self.member.pk, UserRole.ADMIN)
        self.assertRedirects(response, reverse("web:home"))
        self.member.refresh_from_db()
        self.assertEqual(self.member.role, UserRole.MEMBER)

    def test_invalid_role_changes_nothing(self):
        self.client.force_login(self.admin)
        self._post(self.member.pk, "owner")
        self.member.refresh_from_db()
        self.assertEqual(self.member.role, UserRole.MEMBER)

    def test_unknown_user_is_404(self):
        self.client.force_login(self.admin)
        response = self._post(99999, UserRole.ADMIN)
        self.assertEqual(response.status_code, 404)

    def test_user_list_is_paginated(self):
        CustomUser.objects.bulk_create(
            CustomUser(username=f"user{i}@example.com", email=f"user{i}@example.com")
            for i in range(views.ADMIN_DASHBOARD_PAGE_SIZE)
        )
        self.client.force_login(self.admin)
        first = self.client.get(self.url)
        self.assertEqual(len(first.context["users"]), views.ADMIN_DASHBOARD_PAGE_SIZE)
        self.assertContains(first, 'href="?page=2"')
        second = self.client.get(self.url, {"page": 2})
        self.assertEqual(len(second.context["users"]), 2)
        # The counts cover every user, not just the page shown.
        self.assertEqual(second.context["member_count"], views.ADMIN_DASHBOARD_PAGE_SIZE + 1)
