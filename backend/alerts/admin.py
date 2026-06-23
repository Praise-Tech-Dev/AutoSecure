from django.contrib import admin

from .models import Alert, Camera, DetectionLog, AlertScreenshot

admin.site.register(Camera)
admin.site.register(Alert)
admin.site.register(DetectionLog)
admin.site.register(AlertScreenshot)
