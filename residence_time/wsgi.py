"""
WSGI config for residence_time project.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "residence_time.settings")

application = get_wsgi_application()
