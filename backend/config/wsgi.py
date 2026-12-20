import os
import sys
from pathlib import Path

# Vercel imports this file from the project root, so make the backend folder importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
app = application  # Vercel looks for a variable called "app"