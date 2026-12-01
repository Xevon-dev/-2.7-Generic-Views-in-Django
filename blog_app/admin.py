from django.contrib import admin

from .models import Post


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "slug", "created_at")
    list_filter = ("created_at",)
    search_fields = ("title", "content", "owner__username")
    readonly_fields = ("slug", "created_at")
