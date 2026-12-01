from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .models import Post


class OwnerRequiredMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(owner=self.request.user)


class PostListView(ListView):
    model = Post
    template_name = "blog_app/post_list.html"
    context_object_name = "posts"
    paginate_by = 5


class PostDetailView(DetailView):
    model = Post
    template_name = "blog_app/post_detail.html"
    context_object_name = "post"


class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    fields = ["title", "content"]
    template_name = "blog_app/post_form.html"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class PostUpdateView(OwnerRequiredMixin, UpdateView):
    model = Post
    fields = ["title", "content"]
    template_name = "blog_app/post_form.html"
    context_object_name = "post"


class PostDeleteView(OwnerRequiredMixin, DeleteView):
    model = Post
    template_name = "blog_app/post_confirm_delete.html"
    context_object_name = "post"
    success_url = reverse_lazy("blog_app:post-list")
