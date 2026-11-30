from django.contrib import admin

from .models import Favourite, UserActivity, ViewingHistory

admin.site.register(Favourite)
admin.site.register(ViewingHistory)
admin.site.register(UserActivity)
