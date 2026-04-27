from django.contrib import admin

from .models import Exercise, ExerciseChangeLog, Tag


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ('name',)


@admin.register(Exercise)
class ExerciseAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'focus_theme', 'difficulty', 'player_count', 'archived')
    list_filter = ('category', 'difficulty', 'player_count', 'archived')
    search_fields = ('title', 'focus_theme', 'short_description', 'procedure')
    filter_horizontal = ('tags',)


@admin.register(ExerciseChangeLog)
class ExerciseChangeLogAdmin(admin.ModelAdmin):
    list_display = ('exercise', 'changed_by', 'changed_at')
    readonly_fields = ('exercise', 'changed_by', 'changed_at', 'changes')
