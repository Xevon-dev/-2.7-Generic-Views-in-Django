from django.db import models
from django.urls import reverse


class Author(models.Model):
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("author-detail", kwargs={"pk": self.pk})


class Book(models.Model):
    title = models.CharField(max_length=200)
    author = models.ForeignKey(
        Author,
        on_delete=models.CASCADE,
        related_name="books",
    )

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} - {self.author.name}"

    def get_absolute_url(self):
        return reverse("book-detail", kwargs={"pk": self.pk})
