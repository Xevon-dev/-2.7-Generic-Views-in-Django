from django.urls import path

from .views import (
    PostCreateView,
    PostDeleteView,
    PostDetailView,
    PostListView,
    PostUpdateView,
)


app_name = "blog_app"

urlpatterns = [
    path("posts/", PostListView.as_view(), name="post-list"),
    path("posts/add/", PostCreateView.as_view(), name="post-create"),
    path("posts/<str:slug>/", PostDetailView.as_view(), name="post-detail"),
    path("posts/<str:slug>/edit/", PostUpdateView.as_view(), name="post-update"),
    path("posts/<str:slug>/delete/", PostDeleteView.as_view(), name="post-delete"),
]
