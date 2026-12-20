"""Vercel entry point: exposes the Django WSGI app to Vercel's Python runtime."""
import os
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

_django_app = get_wsgi_application()


def app(environ, start_response):
    # Vercel passes the original path in the __path query parameter (see vercel.json).
    # Put it back into PATH_INFO so Django's URL patterns match.
    params = parse_qsl(environ.get("QUERY_STRING", ""), keep_blank_values=True)
    original = None
    rest = []
    for key, value in params:
        if key == "__path" and original is None:
            original = value
        else:
            rest.append((key, value))
    if original is not None:
        environ["PATH_INFO"] = "/" + original.lstrip("/")
        environ["QUERY_STRING"] = urlencode(rest)
    return _django_app(environ, start_response)