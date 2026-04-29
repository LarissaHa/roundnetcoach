import calendar
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.template.defaultfilters import slugify
from django.urls import reverse

from exercises.models import Exercise
from training_sessions.models import TrainingSession


class TeamGroup(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Gruppe'
        verbose_name_plural = 'Gruppen'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Season(models.Model):
    class SeasonType(models.TextChoices):
        INDOOR = 'indoor', 'Indoor'
        OUTDOOR = 'outdoor', 'Outdoor'

    name = models.CharField(max_length=120)
    season_type = models.CharField(max_length=20, choices=SeasonType.choices)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return self.name

    def clean(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValidationError('Das Startdatum muss vor dem Enddatum liegen.')

    def contains(self, date_value):
        return self.start_date <= date_value <= self.end_date


class TrainingSeries(models.Model):
    WEEKDAY_LABELS = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag', 'Sonntag']
    WEEKDAY_CHOICES = [(str(index), name) for index, name in enumerate(WEEKDAY_LABELS)]

    title = models.CharField(max_length=200)
    group = models.ForeignKey(TeamGroup, on_delete=models.PROTECT, related_name='training_series')
    weekdays = models.JSONField(default=list, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    location = models.CharField(max_length=200)
    default_participant_count = models.PositiveIntegerField(blank=True, null=True)
    default_session = models.ForeignKey(
        TrainingSession, on_delete=models.SET_NULL, null=True, blank=True, related_name='default_for_series'
    )
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='created_training_series', on_delete=models.SET_NULL, null=True, blank=True
    )
    default_coaches = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='default_training_series')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-start_date', 'title']
        verbose_name = 'Trainingsserie'
        verbose_name_plural = 'Trainingsserien'

    def __str__(self):
        return self.title

    def clean(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValidationError('Das Startdatum muss vor dem Enddatum liegen.')
        weekdays = [int(day) for day in self.weekdays or []]
        if not weekdays:
            raise ValidationError('Bitte mindestens einen Wochentag auswählen.')

    def get_absolute_url(self):
        return reverse('training-series-detail', args=[self.pk])

    @property
    def weekday_labels(self):
        return [self.WEEKDAY_LABELS[int(day)] for day in self.weekdays]


class TrainingUnit(models.Model):
    class Status(models.TextChoices):
        PLANNED = 'planned', 'geplant'
        COMPLETED = 'completed', 'durchgeführt'
        CANCELLED = 'cancelled', 'abgesagt'

    title = models.CharField(max_length=200, blank=True)
    group = models.ForeignKey(TeamGroup, on_delete=models.PROTECT, related_name='training_units')
    focus_theme = models.CharField('Thema', max_length=32, choices=Exercise.FocusTheme.choices, blank=True)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    location = models.CharField(max_length=200)
    participant_count = models.PositiveIntegerField('Anzahl Personen', null=True, blank=True)
    session = models.ForeignKey(
        TrainingSession, on_delete=models.SET_NULL, null=True, blank=True, related_name='training_units'
    )
    session_snapshot = models.JSONField(blank=True, null=True)
    coaches = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through='TrainingUnitCoach',
        through_fields=('training_unit', 'coach'),
        related_name='training_units',
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNED)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='created_training_units', on_delete=models.SET_NULL, null=True, blank=True
    )
    season = models.ForeignKey(Season, on_delete=models.SET_NULL, null=True, blank=True, related_name='training_units')
    series = models.ForeignKey(TrainingSeries, on_delete=models.SET_NULL, null=True, blank=True, related_name='training_units')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'start_time', 'group__name']
        verbose_name = 'Trainingseinheit'
        verbose_name_plural = 'Trainingseinheiten'

    def __str__(self):
        return self.title or f'{self.group.name} {self.date:%d.%m.%Y}'

    def clean(self):
        if self.start_time and self.end_time and self.start_time >= self.end_time:
            raise ValidationError('Die Endzeit muss nach der Startzeit liegen.')

    def save(self, *args, **kwargs):
        self.season = Season.objects.filter(start_date__lte=self.date, end_date__gte=self.date, is_active=True).first()
        if self.status == self.Status.COMPLETED and not self.session_snapshot and self.session:
            self.session_snapshot = self.build_session_snapshot()
        super().save(*args, **kwargs)

    @staticmethod
    def serialize_exercise_snapshot(exercise):
        if not exercise:
            return None
        return {
            'title': exercise.title,
            'material': exercise.material,
            'setup': exercise.setup,
            'short_description': exercise.short_description,
            'procedure': exercise.procedure,
            'notes': exercise.notes,
            'image_name': exercise.image.name if exercise.image else '',
            'video_url': exercise.video_url,
            'source': exercise.source,
            'focus_theme': exercise.focus_theme,
            'difficulty': exercise.difficulty,
            'player_count_display': exercise.get_player_count_display(),
            'duration_minutes': exercise.duration_minutes,
            'category_display': exercise.get_category_display(),
        }

    def build_session_snapshot(self):
        if not self.session:
            return None
        return {
            'session_id': self.session_id,
            'title': self.session.title,
            'goal': self.session.goal,
            'notes': self.session.notes,
            'items': [
                {
                    'order': item.order,
                    'item_type': item.item_type,
                    'title': item.display_title,
                    'description': item.description,
                    'planned_duration_minutes': item.planned_duration_minutes,
                    'notes': item.notes,
                    'exercise_id': item.exercise_id,
                    'exercise_snapshot': self.serialize_exercise_snapshot(item.exercise),
                }
                for item in self.session.items.select_related('exercise').all()
            ],
        }

    def sync_coaches(self, coaches, added_by=None):
        selected_ids = {coach.pk for coach in coaches}
        current_links = {link.coach_id: link for link in self.coach_links.select_related('coach')}
        for coach_id, link in list(current_links.items()):
            if coach_id not in selected_ids:
                link.delete()
        for coach in coaches:
            if coach.pk not in current_links:
                TrainingUnitCoach.objects.create(training_unit=self, coach=coach, added_by=added_by)

    @property
    def coach_names(self):
        names = [str(coach) for coach in self.coaches.all()]
        return ', '.join(names) if names else 'Noch keine Coaches eingetragen'

    @property
    def has_assigned_coaches(self):
        prefetched_coaches = getattr(self, '_prefetched_objects_cache', {}).get('coaches')
        if prefetched_coaches is not None:
            return len(prefetched_coaches) > 0
        return self.coaches.exists()

    def get_absolute_url(self):
        return reverse('training-unit-detail', args=[self.pk])


class TrainingUnitCoach(models.Model):
    training_unit = models.ForeignKey(TrainingUnit, on_delete=models.CASCADE, related_name='coach_links')
    coach = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='training_unit_links')
    is_lead = models.BooleanField(default=False)
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='added_training_unit_coach_links',
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('training_unit', 'coach')
        ordering = ['added_at']

    def __str__(self):
        return f'{self.coach} @ {self.training_unit}'
