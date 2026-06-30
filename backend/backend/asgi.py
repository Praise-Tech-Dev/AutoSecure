print("========== ASGI FILE LOADED ==========")
import os

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter
from channels.routing import URLRouter

from django.core.asgi import get_asgi_application

import alerts.routing

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "backend.settings",
)

application = ProtocolTypeRouter({

    "http": get_asgi_application(),

    "websocket": AuthMiddlewareStack(

        URLRouter(
            alerts.routing.websocket_urlpatterns
        )

    ),

})