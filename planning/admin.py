from django.contrib import admin

from .models import Season, TeamGroup, TrainingSeries, TrainingUnit, TrainingUnitCoach


@admin.register(TeamGroup)
class TeamGroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name',)


@admin.register(Season)
class SeasonAdmin(admin.ModelAdmin):
    list_display = ('name', 'season_type', 'start_date', 'end_date', 'is_active')
    list_filter = ('season_type', 'is_active')


class TrainingUnitCoachInline(admin.TabularInline):
    model = TrainingUnitCoach
    extra = 0


@admin.register(TrainingUnit)
class TrainingUnitAdmin(admin.ModelAdmin):
    list_display = ('date', 'start_time', 'group', 'status', 'season', 'created_by')
    list_filter = ('status', 'group', 'season')
    search_fields = ('title', 'location', 'notes')
    inlines = [TrainingUnitCoachInline]


@admin.register(TrainingSeries)
class TrainingSeriesAdmin(admin.ModelAdmin):
    list_display = ('title', 'group', 'start_date', 'end_date', 'created_by')
    list_filter = ('group',)
    search_fields = ('title', 'location', 'notes')
