from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Comment, Post


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ["title", "content", "tags", "status"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["status"].required = False
        self.fields["title"].label = _("Title")
        self.fields["content"].label = _("Content")
        self.fields["tags"].label = _("Tags")
        self.fields["status"].label = _("Status")

    def clean_status(self):
        return self.cleaned_data.get("status") or (
            self.instance.status if self.instance.pk else Post.Status.DRAFT
        )


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["name", "email", "body"]
        labels = {
            "name": _("Name"),
            "email": _("Email"),
            "body": _("Comment"),
        }
        widgets = {
            "body": forms.Textarea(attrs={"rows": 4}),
        }
