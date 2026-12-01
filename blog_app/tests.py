from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import translation

from .models import Comment, Post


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
            status=Post.Status.PUBLISHED,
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
                status=Post.Status.PUBLISHED,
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

    def test_published_manager_and_public_list_exclude_drafts(self):
        draft = Post.objects.create(
            title="Приватна чернетка",
            content="Не публікувати.",
            owner=self.owner,
        )

        self.assertNotIn(draft, Post.published.all())
        response = self.client.get(reverse("blog_app:post-list"))
        self.assertContains(response, self.post.title)
        self.assertNotContains(response, draft.title)
        self.assertEqual(list(Post.published.all()), [self.post])

    def test_published_at_tracks_draft_publication_transitions(self):
        post = Post.objects.create(
            title="Чернетка",
            content="Текст.",
            owner=self.owner,
        )
        self.assertEqual(post.published_at, None)

        post.status = Post.Status.PUBLISHED
        post.save()
        first_published_at = post.published_at
        self.assertIsNotNone(first_published_at)

        post.title = "Оновлений заголовок"
        post.save(update_fields=["title"])
        post.refresh_from_db()
        self.assertEqual(post.published_at, first_published_at)

        post.status = Post.Status.DRAFT
        post.save()
        self.assertEqual(post.published_at, first_published_at)
        post.status = Post.Status.PUBLISHED
        post.save()
        self.assertGreater(post.published_at, first_published_at)

    def test_my_posts_includes_only_current_users_published_and_draft_posts(self):
        draft = Post.objects.create(
            title="Моя чернетка",
            content="Ще не опубліковано.",
            owner=self.owner,
        )
        other_user = get_user_model().objects.create_user(
            username="another-blogger",
            password="password",
        )
        Post.objects.create(
            title="Чужий допис",
            content="Інший автор.",
            owner=other_user,
            status=Post.Status.PUBLISHED,
        )

        response = self.client.get(reverse("blog_app:my-posts"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            set(response.context["posts"]),
            {self.post, draft},
        )
        self.assertContains(response, self.post.title)
        self.assertContains(response, draft.title)
        self.assertNotContains(response, "Чужий допис")

    def test_my_posts_requires_login(self):
        self.client.logout()

        response = self.client.get(reverse("blog_app:my-posts"))

        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/?next=", response["Location"])

    def test_unrelated_users_cannot_view_a_draft_detail(self):
        draft = Post.objects.create(
            title="Чужа чернетка",
            content="Приватний вміст.",
            owner=self.owner,
        )
        self.client.logout()

        response = self.client.get(draft.get_absolute_url())

        self.assertEqual(response.status_code, 404)

    def test_comments_are_hidden_until_moderated(self):
        comment_response = self.client.post(
            self.post.get_absolute_url(),
            {"name": "Читач", "email": "reader@example.com", "body": "Гарний допис."},
        )
        comment = Comment.objects.get(name="Читач")

        self.assertRedirects(
            comment_response,
            f"{self.post.get_absolute_url()}#comments",
        )
        self.assertFalse(comment.active)
        self.assertNotContains(self.client.get(self.post.get_absolute_url()), "Гарний допис.")

        comment.active = True
        comment.save()
        self.assertContains(
            self.client.get(self.post.get_absolute_url()),
            "Гарний допис.",
        )

    def test_tags_and_similar_posts_show_published_matches_only(self):
        self.post.tags.add("django", "generic-views")
        similar = Post.objects.create(
            title="Схожий допис",
            content="Спільні теги.",
            owner=self.owner,
            status=Post.Status.PUBLISHED,
        )
        similar.tags.add("django")
        draft = Post.objects.create(
            title="Схожа чернетка",
            content="Цей запис не має витекти.",
            owner=self.owner,
        )
        draft.tags.add("django")

        response = self.client.get(self.post.get_absolute_url())
        rendered_similar_posts = response.context["similar_posts"]

        self.assertContains(response, "generic-views")
        self.assertIn(similar, rendered_similar_posts)
        self.assertNotIn(draft, rendered_similar_posts)
        self.assertNotContains(response, draft.title)

    def test_admin_post_form_prepopulates_slug(self):
        staff_user = get_user_model().objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="password",
        )
        self.client.force_login(staff_user)

        response = self.client.get(reverse("admin:blog_app_post_add"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            admin.site._registry[Post].prepopulated_fields,
            {"slug": ("title",)},
        )
        self.assertContains(response, "prepopulate.js")
        self.assertContains(response, 'id="id_slug"')

    def test_search_finds_published_posts_by_content_and_hash_tag(self):
        self.post.tags.add("django")
        draft = Post.objects.create(
            title="Чернетка про Django",
            content="django secret",
            owner=self.owner,
        )
        draft.tags.add("django")

        content_response = self.client.get(
            reverse("blog_app:post-search"),
            {"q": "Текст"},
        )
        tag_response = self.client.get(
            reverse("blog_app:post-search"),
            {"q": "#django"},
        )

        self.assertEqual(content_response.status_code, 200)
        self.assertContains(content_response, self.post.title)
        self.assertEqual(tag_response.status_code, 200)
        self.assertContains(tag_response, self.post.title)
        self.assertNotContains(tag_response, draft.title)
        self.assertNotContains(content_response, draft.title)

        no_results_response = self.client.get(
            reverse("blog_app:post-search"),
            {"q": "неможливий-запит-xyz"},
        )
        self.assertContains(no_results_response, "Нічого не знайдено.")

    def test_language_switcher_sets_language_cookie(self):
        response = self.client.post(
            reverse("set_language"),
            {"language": "en", "next": reverse("blog_app:post-list")},
        )

        self.assertRedirects(response, reverse("blog_app:post-list"))
        self.assertEqual(response.cookies["django_language"].value, "en")

        with translation.override("en"):
            response = self.client.get(reverse("blog_app:post-list"))
            self.assertContains(response, "<html lang=\"en\">")
            self.assertContains(response, "Search")
            self.assertContains(response, "Create post")

    def test_blog_templates_render_part_three_template_tools(self):
        self.post.tags.add("django")
        detail_response = self.client.get(self.post.get_absolute_url())
        search_response = self.client.get(
            reverse("blog_app:post-search"),
            {"q": "#django"},
        )

        self.assertContains(detail_response, 'id="post-detail-data"')
        self.assertContains(detail_response, "<p>")
        self.assertContains(search_response, 'id="blog-search-results"')
        self.assertContains(search_response, "останній у результатах")
