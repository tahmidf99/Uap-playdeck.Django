import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "uap_playdeck.settings")
application = get_wsgi_application()
