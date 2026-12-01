from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Author, Book


class LibraryViewsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="owner", password="password")
        self.client.force_login(self.user)
        self.author = Author.objects.create(name="Марія Коваль", owner=self.user)
        self.book = Book.objects.create(
            title="Місто",
            author=self.author,
            owner=self.user,
        )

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

    def test_book_list_is_paginated(self):
        for index in range(11):
            Book.objects.create(
                title=f"Book {index:02}",
                author=self.author,
                owner=self.user,
            )

        first_page = self.client.get(reverse("book-list"))
        second_page = self.client.get(reverse("book-list"), {"page": 2})

        self.assertEqual(len(first_page.context["object_list"]), 10)
        self.assertContains(first_page, "Book 00")
        self.assertNotContains(first_page, "Book 10")
        self.assertContains(first_page, "?page=2")
        self.assertContains(second_page, "Book 10")
        self.assertContains(second_page, "?page=1")

    def test_book_slugs_are_unicode_unique_and_used_for_detail_urls(self):
        duplicate = Book.objects.create(
            title="Місто",
            author=self.author,
            owner=self.user,
        )

        self.assertEqual(self.book.slug, "місто")
        self.assertEqual(duplicate.slug, "місто-2")
        self.assertEqual(
            self.book.get_absolute_url(),
            reverse("book-detail", kwargs={"slug": self.book.slug}),
        )
        self.assertContains(
            self.client.get(reverse("book-list")),
            self.book.get_absolute_url(),
        )

    def test_create_views_assign_current_user_as_owner(self):
        self.client.post(reverse("author-create"), {"name": "Іван Франко"})
        self.client.post(
            reverse("book-create"),
            {"title": "Захар Беркут", "author": self.author.pk},
        )

        self.assertEqual(Author.objects.get(name="Іван Франко").owner, self.user)
        created_book = Book.objects.get(title="Захар Беркут")
        self.assertEqual(created_book.owner, self.user)
        self.assertEqual(created_book.slug, "захар-беркут")

    def test_editing_views_require_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("login")).status_code, 200)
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
                response = self.client.get(route)
                self.assertEqual(response.status_code, 302)
                self.assertIn("/accounts/login/?next=", response["Location"])

    def test_users_cannot_update_or_delete_other_users_records(self):
        other_user = get_user_model().objects.create_user(
            username="other",
            password="password",
        )
        self.client.force_login(other_user)

        author_update = self.client.post(
            reverse("author-update", kwargs={"pk": self.author.pk}),
            {"name": "Змінене ім'я"},
        )
        author_delete = self.client.post(
            reverse("author-delete", kwargs={"pk": self.author.pk}),
        )
        book_update = self.client.post(
            reverse("book-update", kwargs={"pk": self.book.pk}),
            {"title": "Змінена книжка", "author": self.author.pk},
        )
        book_delete = self.client.post(
            reverse("book-delete", kwargs={"pk": self.book.pk}),
        )

        self.assertEqual(author_update.status_code, 404)
        self.assertEqual(author_delete.status_code, 404)
        self.assertEqual(book_update.status_code, 404)
        self.assertEqual(book_delete.status_code, 404)
        self.author.refresh_from_db()
        self.book.refresh_from_db()
        self.assertEqual(self.author.name, "Марія Коваль")
        self.assertEqual(self.book.title, "Місто")
        self.assertTrue(Book.objects.filter(pk=self.book.pk).exists())

    def test_author_can_be_created_updated_and_deleted(self):
        create_response = self.client.post(
            reverse("author-create"),
            {"name": "Іван Франко"},
        )
        author = Author.objects.get(name="Іван Франко")
        self.assertEqual(author.owner, self.user)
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
        self.assertEqual(book.owner, self.user)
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
