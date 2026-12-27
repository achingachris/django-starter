"""Gunicorn settings, loaded automatically from the working directory. Command-line flags override them.

Loads the app once in the master process so the workers share its memory (copy-on-write) instead of each
importing their own copy.
"""

import gc
from importlib import import_module

preload_app = True


def when_ready(server):
    """Runs in the master just before it forks the workers."""
    from django.conf import settings

    # Django imports the URLconf (and with it the views, DRF and allauth) on the first request, which would
    # otherwise happen separately in every worker. Nothing here may open a database connection: forked workers
    # would share its socket.
    import_module(settings.ROOT_URLCONF)
    # Keep the garbage collector from touching, and so un-sharing, the memory allocated so far.
    gc.collect()
    gc.freeze()
