from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Exercise, ExerciseChangeLog

User = get_user_model()


class ExerciseViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='coach1', password='secret123', role='coach')
        self.exercise = Exercise.objects.create(
            title='Defense-Sprint',
            category=Exercise.Category.DRILL,
            focus_theme=Exercise.FocusTheme.DEFENCE,
            difficulty=2,
            player_count=Exercise.PlayerCount.MORE,
            duration_minutes=12,
            created_by=self.user,
            updated_by=self.user,
        )

    def test_exercise_list_requires_login(self):
        response = self.client.get(reverse('exercise-list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_updating_exercise_creates_change_log(self):
        self.client.login(username='coach1', password='secret123')
        response = self.client.post(
            reverse('exercise-update', args=[self.exercise.pk]),
            {
                'title': 'Defense-Sprint Plus',
                'material': '',
                'setup': '',
                'short_description': '',
                'procedure': '',
                'duration_minutes': 15,
                'category': Exercise.Category.DRILL,
                'focus_theme': Exercise.FocusTheme.DEFENCE,
                'difficulty': 2,
                'player_count': Exercise.PlayerCount.MORE,
                'source': '',
                'video_url': '',
                'notes': '',
                'tags_text': 'Defense, Sprint',
            },
        )
        self.assertRedirects(response, reverse('exercise-detail', args=[self.exercise.pk]))
        self.exercise.refresh_from_db()
        self.assertEqual(self.exercise.title, 'Defense-Sprint Plus')
        self.assertEqual(ExerciseChangeLog.objects.filter(exercise=self.exercise).count(), 1)
