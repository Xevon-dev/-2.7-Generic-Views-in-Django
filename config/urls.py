from django.urls import include, path
from django.views.generic import RedirectView


urlpatterns = [
    path("", RedirectView.as_view(pattern_name="book-list", permanent=False)),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("library.urls")),
]
