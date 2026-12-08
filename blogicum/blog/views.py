from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views.generic import (
    CreateView, DeleteView, DetailView, ListView, UpdateView
)

from .forms import CommentForm, PostForm, UserEditForm
from .models import Category, Comment, Post

User = get_user_model()

POSTS_PER_PAGE = 10


def get_posts(posts=None, published_only=True, with_comments=True):
    """Вернуть выборку постов с авторами, категориями и местами.

    published_only — оставить только опубликованные посты из
    опубликованных категорий с датой публикации не позже текущей.
    with_comments — добавить количество комментариев и сортировку.
    """
    if posts is None:
        posts = Post.objects.all()
    posts = posts.select_related('author', 'category', 'location')
    if published_only:
        posts = posts.filter(
            pub_date__lte=timezone.now(),
            is_published=True,
            category__is_published=True,
        )
    if with_comments:
        posts = posts.annotate(
            comment_count=Count('comments')
        ).order_by(*Post._meta.ordering)
    return posts


def get_post_for_user(user, post_id):
    """Вернуть пост: автору — любой свой, остальным — только опубликованный."""
    post = get_object_or_404(
        get_posts(with_comments=False, published_only=False), pk=post_id
    )
    if post.author == user:
        return post
    return get_object_or_404(get_posts(with_comments=False), pk=post_id)


class OnlyAuthorMixin:
    """Пускает к объекту только автора, остальных — на страницу поста."""

    def dispatch(self, request, *args, **kwargs):
        if self.get_object().author != request.user:
            return redirect('blog:post_detail', post_id=self.kwargs['post_id'])
        return super().dispatch(request, *args, **kwargs)


class IndexView(ListView):
    """Главная страница: лента опубликованных записей."""

    template_name = 'blog/index.html'
    paginate_by = POSTS_PER_PAGE

    def get_queryset(self):
        return get_posts()


class CategoryPostsView(ListView):
    """Публикации выбранной категории."""

    template_name = 'blog/category.html'
    paginate_by = POSTS_PER_PAGE

    def get_category(self):
        return get_object_or_404(
            Category, slug=self.kwargs['category_slug'], is_published=True
        )

    def get_queryset(self):
        return get_posts(self.get_category().posts.all())

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            category=self.get_category(), **kwargs
        )


class ProfileView(ListView):
    """Страница пользователя с его публикациями."""

    template_name = 'blog/profile.html'
    paginate_by = POSTS_PER_PAGE

    def get_profile(self):
        return get_object_or_404(User, username=self.kwargs['username'])

    def get_queryset(self):
        author = self.get_profile()
        return get_posts(
            author.posts.all(),
            published_only=self.request.user != author,
        )

    def get_context_data(self, **kwargs):
        return super().get_context_data(profile=self.get_profile(), **kwargs)


class ProfileEditView(LoginRequiredMixin, UpdateView):
    """Редактирование собственного профиля."""

    form_class = UserEditForm
    template_name = 'blog/user.html'

    def get_object(self, queryset=None):
        return self.request.user

    def get_success_url(self):
        return reverse('blog:profile', args=[self.request.user.username])


class PostDetailView(DetailView):
    """Страница отдельной публикации с комментариями."""

    template_name = 'blog/detail.html'
    pk_url_kwarg = 'post_id'

    def get_object(self, queryset=None):
        return get_post_for_user(
            self.request.user, self.kwargs[self.pk_url_kwarg]
        )

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            form=CommentForm(),
            comments=self.object.comments.select_related('author'),
            **kwargs,
        )


class PostCreateView(LoginRequiredMixin, CreateView):
    """Создание публикации."""

    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('blog:profile', args=[self.request.user.username])


class PostUpdateView(OnlyAuthorMixin, UpdateView):
    """Редактирование публикации — только автором."""

    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.object.pk])


class PostDeleteView(OnlyAuthorMixin, DeleteView):
    """Удаление публикации — только автором."""

    model = Post
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            form=PostForm(instance=self.object), **kwargs
        )

    def get_success_url(self):
        return reverse('blog:profile', args=[self.request.user.username])


class CommentCreateView(LoginRequiredMixin, CreateView):
    """Добавление комментария к доступной публикации."""

    model = Comment
    form_class = CommentForm
    template_name = 'blog/comment.html'

    def dispatch(self, request, *args, **kwargs):
        self.post_obj = get_post_for_user(request.user, kwargs['post_id'])
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        return redirect('blog:post_detail', post_id=self.kwargs['post_id'])

    def form_valid(self, form):
        form.instance.author = self.request.user
        form.instance.post = self.post_obj
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.kwargs['post_id']])


class CommentMixin(LoginRequiredMixin):
    """Общие настройки редактирования и удаления комментария."""

    model = Comment
    template_name = 'blog/comment.html'
    pk_url_kwarg = 'comment_id'

    def get_object(self, queryset=None):
        comment = get_object_or_404(
            Comment,
            pk=self.kwargs['comment_id'],
            post_id=self.kwargs['post_id'],
        )
        if comment.author != self.request.user:
            raise Http404
        return comment

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.kwargs['post_id']])


class CommentUpdateView(CommentMixin, UpdateView):
    """Редактирование комментария — только автором."""

    form_class = CommentForm


class CommentDeleteView(CommentMixin, DeleteView):
    """Удаление комментария — только автором."""
