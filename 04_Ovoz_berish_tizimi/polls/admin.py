from django.contrib import admin

from .models import Choice, Poll


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 2


@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    # Vote modeli ataylab qo'shilmagan: ovoz berish sirli bo'lishi kerak
    list_display = ("title", "owner", "ends_at", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title",)
    inlines = [ChoiceInline]
