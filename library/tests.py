from django.test import TestCase
from django.urls import reverse

from .models import Author, Book


class LibraryViewsTests(TestCase):
    def setUp(self):
        self.author = Author.objects.create(name="Марія Коваль")
        self.book = Book.objects.create(title="Місто", author=self.author)

    def test_root_redirects_to_book_list(self):
        response = self.client.get("/")

        self.assertRedirects(response, reverse("book-list"))

    def test_author_and_book_lists_show_records(self):
        author_response = self.client.get(reverse("author-list"))
        book_response = self.client.get(reverse("book-list"))

        self.assertContains(author_response, self.author.name)
        self.assertContains(book_response, self.book.title)
        self.assertContains(book_response, self.author.name)

    def test_detail_pages_link_related_author_and_books(self):
        author_response = self.client.get(self.author.get_absolute_url())
        book_response = self.client.get(self.book.get_absolute_url())

        self.assertContains(author_response, self.book.title)
        self.assertContains(book_response, self.author.name)

    def test_create_update_and_delete_pages_render_for_both_models(self):
        routes = [
            reverse("author-create"),
            reverse("author-update", kwargs={"pk": self.author.pk}),
            reverse("author-delete", kwargs={"pk": self.author.pk}),
            reverse("book-create"),
            reverse("book-update", kwargs={"pk": self.book.pk}),
            reverse("book-delete", kwargs={"pk": self.book.pk}),
        ]

        for route in routes:
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 200)

    def test_author_can_be_created_updated_and_deleted(self):
        create_response = self.client.post(
            reverse("author-create"),
            {"name": "Іван Франко"},
        )
        author = Author.objects.get(name="Іван Франко")
        self.assertRedirects(create_response, author.get_absolute_url())

        update_response = self.client.post(
            reverse("author-update", kwargs={"pk": author.pk}),
            {"name": "Іван Якович Франко"},
        )
        author.refresh_from_db()
        self.assertEqual(author.name, "Іван Якович Франко")
        self.assertRedirects(update_response, author.get_absolute_url())

        delete_response = self.client.post(
            reverse("author-delete", kwargs={"pk": author.pk})
        )
        self.assertRedirects(delete_response, reverse("author-list"))
        self.assertFalse(Author.objects.filter(pk=author.pk).exists())

    def test_book_can_be_created_updated_and_deleted(self):
        create_response = self.client.post(
            reverse("book-create"),
            {"title": "Захар Беркут", "author": self.author.pk},
        )
        book = Book.objects.get(title="Захар Беркут")
        self.assertEqual(book.author, self.author)
        self.assertRedirects(create_response, book.get_absolute_url())

        update_response = self.client.post(
            reverse("book-update", kwargs={"pk": book.pk}),
            {"title": "Захар Беркут: нове видання", "author": self.author.pk},
        )
        book.refresh_from_db()
        self.assertEqual(book.title, "Захар Беркут: нове видання")
        self.assertRedirects(update_response, book.get_absolute_url())

        delete_response = self.client.post(
            reverse("book-delete", kwargs={"pk": book.pk})
        )
        self.assertRedirects(delete_response, reverse("book-list"))
        self.assertFalse(Book.objects.filter(pk=book.pk).exists())
