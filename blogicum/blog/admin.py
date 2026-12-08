from django.contrib import admin

from .models import Category, Comment, Location, Post


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Админка категорий."""

    list_display = ('title', 'slug', 'is_published', 'created_at')
    list_editable = ('is_published',)
    search_fields = ('title',)
    prepopulated_fields = {'slug': ('title',)}


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    """Админка местоположений."""

    list_display = ('name', 'is_published', 'created_at')
    list_editable = ('is_published',)
    search_fields = ('name',)


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    """Админка публикаций."""

    list_display = (
        'title', 'author', 'category', 'location',
        'pub_date', 'is_published', 'image',
    )
    list_editable = ('is_published',)
    list_filter = ('category', 'location', 'is_published')
    search_fields = ('title', 'text')
    date_hierarchy = 'pub_date'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    """Админка комментариев."""

    list_display = ('text', 'post', 'author', 'created_at')
    search_fields = ('text',)


admin.site.site_header = 'Блогикум — панель администратора'
admin.site.site_title = 'Блогикум'
admin.site.index_title = 'Управление категориями, местоположениями и постами'
