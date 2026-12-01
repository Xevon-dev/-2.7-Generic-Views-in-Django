from django.contrib import admin

from .models import Comment, Post


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "status", "slug", "created_at", "published_at")
    list_filter = ("status", "created_at", "published_at")
    search_fields = ("title", "content", "owner__username")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "published_at")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("name", "post", "created_at", "active")
    list_filter = ("active", "created_at")
    search_fields = ("name", "email", "body", "post__title")
    list_editable = ("active",)
