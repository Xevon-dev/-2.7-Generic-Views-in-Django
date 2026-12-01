from django.urls import path

from .views import (
    MyPostsView,
    PostCreateView,
    PostDeleteView,
    PostDetailView,
    PostListView,
    PostSearchView,
    PostUpdateView,
)


app_name = "blog_app"

urlpatterns = [
    path("posts/", PostListView.as_view(), name="post-list"),
    path("search/", PostSearchView.as_view(), name="post-search"),
    path("posts/add/", PostCreateView.as_view(), name="post-create"),
    path("my-posts/", MyPostsView.as_view(), name="my-posts"),
    path("posts/<str:slug>/", PostDetailView.as_view(), name="post-detail"),
    path("posts/<str:slug>/edit/", PostUpdateView.as_view(), name="post-update"),
    path("posts/<str:slug>/delete/", PostDeleteView.as_view(), name="post-delete"),
]
