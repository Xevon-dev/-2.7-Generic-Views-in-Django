from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
from django.utils.text import slugify


def populate_book_slugs(apps, schema_editor):
    Book = apps.get_model("library", "Book")
    for book in Book.objects.order_by("pk"):
        base_slug = slugify(book.title, allow_unicode=True) or "book"
        slug = base_slug
        suffix = 2
        while Book.objects.filter(slug=slug).exclude(pk=book.pk).exists():
            slug = f"{base_slug}-{suffix}"
            suffix += 1
        Book.objects.filter(pk=book.pk).update(slug=slug)


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("library", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="author",
            name="owner",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="library_authors",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="book",
            name="owner",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="library_books",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="book",
            name="slug",
            field=models.SlugField(blank=True, max_length=220, null=True),
        ),
        migrations.RunPython(populate_book_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="book",
            name="slug",
            field=models.SlugField(blank=True, max_length=220, unique=True),
        ),
    ]
