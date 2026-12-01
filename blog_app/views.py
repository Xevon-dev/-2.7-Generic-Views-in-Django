from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import Http404, HttpResponseRedirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import CommentForm, PostForm
from .models import Comment, Post


class OwnerRequiredMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(owner=self.request.user)


class PostListView(ListView):
    model = Post
    template_name = "blog_app/post_list.html"
    context_object_name = "posts"
    paginate_by = 5

    def get_queryset(self):
        return Post.published.select_related("owner").prefetch_related("tags")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["post_links"] = [
            {"title": post.title, "url": post.get_absolute_url()}
            for post in context["posts"]
        ]
        return context


class PostSearchView(ListView):
    model = Post
    template_name = "blog_app/post_search.html"
    context_object_name = "posts"
    paginate_by = 5

    def get_queryset(self):
        queryset = Post.published.select_related("owner").prefetch_related("tags")
        query = self.request.GET.get("q", "").strip()
        if not query:
            return queryset.none()

        if query.startswith("#"):
            tag = query[1:].strip()
            if tag:
                return queryset.filter(tags__name__iexact=tag).distinct()
            return queryset.none()

        return queryset.filter(
            Q(title__icontains=query)
            | Q(content__icontains=query)
            | Q(tags__name__icontains=query)
        ).distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        search_posts = list(context["posts"])
        context["search_posts"] = search_posts
        context["post_links"] = [
            {"title": post.title, "url": post.get_absolute_url()}
            for post in search_posts
        ]
        return context


class MyPostsView(LoginRequiredMixin, ListView):
    model = Post
    template_name = "blog_app/my_posts.html"
    context_object_name = "posts"
    paginate_by = 5

    def get_queryset(self):
        return Post.objects.filter(owner=self.request.user).prefetch_related("tags")


class PostDetailView(DetailView):
    model = Post
    template_name = "blog_app/post_detail.html"
    context_object_name = "post"

    def get_queryset(self):
        queryset = Post.objects.select_related("owner").prefetch_related("tags")
        if self.request.user.is_authenticated:
            return queryset.filter(
                Q(status=Post.Status.PUBLISHED) | Q(owner=self.request.user)
            )
        return queryset.filter(status=Post.Status.PUBLISHED)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["comments"] = self.object.comments.filter(active=True)
        context["comment_form"] = context.get("comment_form", CommentForm())
        context["post_links"] = [
            {"title": self.object.title, "url": self.object.get_absolute_url()}
        ]
        context["similar_posts"] = [
            post
            for post in self.object.tags.similar_objects()
            if post.pk != self.object.pk and post.status == Post.Status.PUBLISHED
        ][:5]
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.status != Post.Status.PUBLISHED:
            raise Http404

        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = self.object
            comment.save()
            return HttpResponseRedirect(f"{self.object.get_absolute_url()}#comments")

        context = self.get_context_data(comment_form=form)
        return self.render_to_response(context, status=400)


class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = "blog_app/post_form.html"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class PostUpdateView(OwnerRequiredMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = "blog_app/post_form.html"
    context_object_name = "post"


class PostDeleteView(OwnerRequiredMixin, DeleteView):
    model = Post
    template_name = "blog_app/post_confirm_delete.html"
    context_object_name = "post"
    success_url = reverse_lazy("blog_app:post-list")
