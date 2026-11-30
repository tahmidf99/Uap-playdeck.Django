import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "uap_playdeck.settings")
application = get_asgi_application()
