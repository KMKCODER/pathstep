from django.contrib import admin

from .models import CareerResult, ChatHistory, OCRUpload, UserSession

admin.site.register(UserSession)
admin.site.register(OCRUpload)
admin.site.register(CareerResult)
admin.site.register(ChatHistory)
