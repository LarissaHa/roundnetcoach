from django.conf import settings
from django.db import models
from django.urls import reverse


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Exercise(models.Model):
    class Category(models.TextChoices):
        DRILL = 'drill', 'Drill'
        WARMUP = 'warmup', 'Warm-up'
        GAME = 'game', 'Spielform'

    class PlayerCount(models.TextChoices):
        ONE = '1', '1'
        TWO = '2', '2'
        THREE = '3', '3'
        FOUR = '4', '4'
        MORE = '5+', 'mehr als 4'

    class FocusTheme(models.TextChoices):
        REACTION_RECEIVE = 'Reaktion/Receive', 'Reaktion/Receive'
        SETTING = 'Setting', 'Setting'
        HITTING = 'Hitting', 'Hitting'
        DEFENCE = 'Defence', 'Defence'
        SERVE = 'Serve', 'Serve'
        ATHLETICS = 'Athletik', 'Athletik'
        BALL_CONTROL = 'Ballkontrolle', 'Ballkontrolle'

    title = models.CharField(max_length=200)
    material = models.TextField(blank=True)
    setup = models.TextField('Aufbau', blank=True)
    short_description = models.TextField('Kurzbeschreibung', blank=True)
    procedure = models.TextField('Ablauf', blank=True)
    duration_minutes = models.PositiveIntegerField('Dauer (Minuten)', default=10)
    category = models.CharField(max_length=20, choices=Category.choices)
    focus_theme = models.CharField('Fokus / Thema', max_length=32, choices=FocusTheme.choices)
    difficulty = models.PositiveSmallIntegerField(choices=[(i, str(i)) for i in range(1, 5)], default=1)
    player_count = models.CharField('Spieleranzahl', max_length=10, choices=PlayerCount.choices)
    source = models.CharField('Quelle', max_length=255, blank=True)
    video_url = models.URLField('Video / Link', blank=True)
    image = models.ImageField(upload_to='exercise_images/', blank=True, null=True)
    notes = models.TextField('Notizen', blank=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name='exercises')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='created_exercises', on_delete=models.SET_NULL, null=True, blank=True
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='updated_exercises', on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    archived = models.BooleanField(default=False)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('exercise-detail', args=[self.pk])


class ExerciseChangeLog(models.Model):
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name='change_logs')
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)
    changes = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-changed_at']

    def __str__(self):
        return f'Änderung an {self.exercise} um {self.changed_at:%d.%m.%Y %H:%M}'
