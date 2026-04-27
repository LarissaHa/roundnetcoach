from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse

from exercises.models import Exercise


class TrainingSession(models.Model):
    title = models.CharField(max_length=200)
    goal = models.TextField('Ziel / Beschreibung', blank=True)
    notes = models.TextField('Notizen', blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='created_sessions', on_delete=models.SET_NULL, null=True, blank=True
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='updated_sessions', on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    archived = models.BooleanField(default=False)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title

    @property
    def total_duration(self):
        return sum(item.planned_duration_minutes or 0 for item in self.items.all())

    def get_absolute_url(self):
        return reverse('session-detail', args=[self.pk])


class TrainingSessionItem(models.Model):
    class ItemType(models.TextChoices):
        EXERCISE = 'exercise', 'Übung'
        FREE_BLOCK = 'free_block', 'Freier Programmpunkt'

    training_session = models.ForeignKey(TrainingSession, on_delete=models.CASCADE, related_name='items')
    order = models.PositiveIntegerField(default=1)
    item_type = models.CharField(max_length=20, choices=ItemType.choices)
    exercise = models.ForeignKey(Exercise, on_delete=models.SET_NULL, null=True, blank=True, related_name='session_items')
    title = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    planned_duration_minutes = models.PositiveIntegerField('Geplante Dauer (Minuten)', default=10)
    notes = models.TextField('Notiz', blank=True)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return self.display_title

    def clean(self):
        if self.item_type == self.ItemType.EXERCISE and not self.exercise:
            raise ValidationError('Für Übungs-Items muss eine Übung gewählt werden.')
        if self.item_type == self.ItemType.FREE_BLOCK and not self.title:
            raise ValidationError('Freie Programmpunkte brauchen einen Titel.')

    @property
    def display_title(self):
        return self.exercise.title if self.item_type == self.ItemType.EXERCISE and self.exercise else self.title
