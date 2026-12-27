from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import TestCase, override_settings

from apps.users.models import CustomUser

IN_MEMORY_STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}


@override_settings(STORAGES=IN_MEMORY_STORAGES)
class RemoveOldProfilePictureTests(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create(username="user@example.com", email="user@example.com")
        self.user.avatar.save("old.png", ContentFile(b"old"))
        self.old_name = self.user.avatar.name

    def test_partial_save_without_avatar_skips_the_lookup(self):
        with self.assertNumQueries(1):
            self.user.save(update_fields=["last_login"])
        self.assertTrue(default_storage.exists(self.old_name))

    def test_replacing_the_avatar_deletes_the_old_file(self):
        for update_fields in (None, ["avatar"]):
            with self.subTest(update_fields=update_fields):
                old_name = self.user.avatar.name
                self.user.avatar = ContentFile(b"new", name="new.png")
                self.user.save(update_fields=update_fields)
                self.assertFalse(default_storage.exists(old_name))
                self.assertTrue(default_storage.exists(self.user.avatar.name))
