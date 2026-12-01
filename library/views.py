from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .models import Author, Book


class OwnedEditingMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(owner=self.request.user)


class OwnedCreateMixin(LoginRequiredMixin):
    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class LibraryContextMixin:
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            model_name=self.model._meta.model_name,
            model_label=self.model._meta.verbose_name,
            model_label_plural=self.model._meta.verbose_name_plural,
            list_url_name=f"{self.model._meta.model_name}-list",
            create_url_name=f"{self.model._meta.model_name}-create",
            update_url_name=f"{self.model._meta.model_name}-update",
            delete_url_name=f"{self.model._meta.model_name}-delete",
        )
        return context


class ReturnToDetailMixin:
    def get_success_url(self):
        return self.object.get_absolute_url()


class AuthorListView(LibraryContextMixin, ListView):
    model = Author
    template_name = "library/object_list.html"


class AuthorDetailView(LibraryContextMixin, DetailView):
    model = Author
    template_name = "library/object_detail.html"


class AuthorCreateView(OwnedCreateMixin, LibraryContextMixin, CreateView):
    model = Author
    fields = ["name"]
    template_name = "library/object_form.html"


class AuthorUpdateView(OwnedEditingMixin, LibraryContextMixin, ReturnToDetailMixin, UpdateView):
    model = Author
    fields = ["name"]
    template_name = "library/object_form.html"


class AuthorDeleteView(OwnedEditingMixin, LibraryContextMixin, DeleteView):
    model = Author
    template_name = "library/object_confirm_delete.html"
    success_url = reverse_lazy("author-list")


class BookListView(LibraryContextMixin, ListView):
    model = Book
    template_name = "library/object_list.html"
    paginate_by = 10


class BookDetailView(LibraryContextMixin, DetailView):
    model = Book
    template_name = "library/object_detail.html"


class BookCreateView(OwnedCreateMixin, LibraryContextMixin, CreateView):
    model = Book
    fields = ["title", "author"]
    template_name = "library/object_form.html"


class BookUpdateView(OwnedEditingMixin, LibraryContextMixin, ReturnToDetailMixin, UpdateView):
    model = Book
    fields = ["title", "author"]
    template_name = "library/object_form.html"


class BookDeleteView(OwnedEditingMixin, LibraryContextMixin, DeleteView):
    model = Book
    template_name = "library/object_confirm_delete.html"
    success_url = reverse_lazy("book-list")
