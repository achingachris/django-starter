import gc
import runpy

from django.conf import settings
from django.test import TestCase


class GunicornConfTests(TestCase):
    def test_warm_up_opens_no_database_connection(self):
        """Workers are forked after when_ready, so a connection opened there would be shared between them."""
        conf = runpy.run_path(str(settings.BASE_DIR / "gunicorn.conf.py"))
        self.addCleanup(gc.unfreeze)
        self.assertTrue(conf["preload_app"])
        with self.assertNumQueries(0):
            conf["when_ready"](server=None)
