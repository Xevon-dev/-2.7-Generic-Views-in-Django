from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Post


class BlogPostViewsTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(
            username="blogger",
            password="password",
        )
        self.client.force_login(self.owner)
        self.post = Post.objects.create(
            title="Перший допис",
            content="Текст публікації.",
            owner=self.owner,
        )

    def test_post_list_and_slug_detail_routes_render_real_posts(self):
        list_response = self.client.get(reverse("blog_app:post-list"))
        detail_response = self.client.get(self.post.get_absolute_url())

        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, self.post.get_absolute_url())
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, self.post.content)
        self.assertEqual(
            self.post.get_absolute_url(),
            reverse("blog_app:post-detail", kwargs={"slug": "перший-допис"}),
        )

    def test_create_view_saves_owner_and_generates_unique_slug(self):
        create_url = reverse("blog_app:post-create")
        form_response = self.client.get(create_url)
        response = self.client.post(
            create_url,
            {"title": "Новий допис", "content": "Вміст нового допису."},
        )
        post = Post.objects.get(title="Новий допис")

        self.assertContains(form_response, 'name="title"')
        self.assertContains(form_response, 'name="content"')
        self.assertEqual(post.owner, self.owner)
        self.assertEqual(post.slug, "новий-допис")
        self.assertRedirects(response, post.get_absolute_url())
        self.assertContains(
            self.client.get(post.get_absolute_url()),
            "Вміст нового допису.",
        )

        duplicate_response = self.client.post(
            create_url,
            {"title": "Новий допис", "content": "Інший текст."},
        )
        duplicate = Post.objects.get(content="Інший текст.")
        self.assertEqual(duplicate.slug, "новий-допис-2")
        self.assertRedirects(duplicate_response, duplicate.get_absolute_url())

    def test_post_list_is_paginated(self):
        for index in range(5):
            Post.objects.create(
                title=f"Допис {index}",
                content=f"Текст {index}",
                owner=self.owner,
            )

        first_page = self.client.get(reverse("blog_app:post-list"))
        second_page = self.client.get(reverse("blog_app:post-list"), {"page": 2})

        self.assertEqual(len(first_page.context["posts"]), 5)
        self.assertContains(first_page, "?page=2")
        self.assertEqual(len(second_page.context["posts"]), 1)
        self.assertContains(second_page, "?page=1")

    def test_editing_routes_require_authentication(self):
        self.client.logout()
        routes = [
            reverse("blog_app:post-create"),
            reverse("blog_app:post-update", kwargs={"slug": self.post.slug}),
            reverse("blog_app:post-delete", kwargs={"slug": self.post.slug}),
        ]

        for route in routes:
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 302)
                self.assertIn("/accounts/login/?next=", response["Location"])

    def test_other_users_cannot_update_or_delete_a_post(self):
        other_user = get_user_model().objects.create_user(
            username="another",
            password="password",
        )
        self.client.force_login(other_user)

        update_response = self.client.post(
            reverse("blog_app:post-update", kwargs={"slug": self.post.slug}),
            {"title": "Змінений заголовок", "content": "Змінений текст."},
        )
        delete_response = self.client.post(
            reverse("blog_app:post-delete", kwargs={"slug": self.post.slug}),
        )

        self.assertEqual(update_response.status_code, 404)
        self.assertEqual(delete_response.status_code, 404)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Перший допис")
        self.assertEqual(self.post.content, "Текст публікації.")
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_owner_can_update_and_delete_a_post(self):
        update_response = self.client.post(
            reverse("blog_app:post-update", kwargs={"slug": self.post.slug}),
            {"title": "Оновлений заголовок", "content": "Оновлений текст."},
        )
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Оновлений заголовок")
        self.assertEqual(self.post.slug, "перший-допис")
        self.assertRedirects(update_response, self.post.get_absolute_url())

        delete_response = self.client.post(
            reverse("blog_app:post-delete", kwargs={"slug": self.post.slug}),
        )
        self.assertRedirects(delete_response, reverse("blog_app:post-list"))
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())
