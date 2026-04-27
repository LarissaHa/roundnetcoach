from django.contrib import admin

from .models import TrainingSession, TrainingSessionItem


class TrainingSessionItemInline(admin.TabularInline):
    model = TrainingSessionItem
    extra = 0


@admin.register(TrainingSession)
class TrainingSessionAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_by', 'updated_by', 'archived', 'updated_at')
    list_filter = ('archived',)
    search_fields = ('title', 'goal', 'notes')
    inlines = [TrainingSessionItemInline]
