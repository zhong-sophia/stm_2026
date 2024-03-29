from django.apps import AppConfig
from django.conf import settings


class SharesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'shares'

"""     def ready(self):
        from . import background_scheduler
        if settings.SCHEDULER_AUTOSTART:
        	background_scheduler.start() """

