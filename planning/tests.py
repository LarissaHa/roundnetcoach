from datetime import date, time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from exercises.models import Exercise
from planning.models import Season, TeamGroup, TrainingUnit, TrainingUnitCoach
from training_sessions.models import TrainingSession, TrainingSessionItem

User = get_user_model()


class TrainingUnitTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username='admin', password='secret123', role='admin')
        self.creator = User.objects.create_user(username='creator', password='secret123', role='coach')
        self.other = User.objects.create_user(username='other', password='secret123', role='coach')
        self.group = TeamGroup.objects.create(name='Alle')
        self.season = Season.objects.create(
            name='Indoor Test', season_type=Season.SeasonType.INDOOR, start_date=date(2026, 1, 1), end_date=date(2026, 12, 31)
        )
        self.exercise = Exercise.objects.create(
            title='Serve Warmup',
            material='2 Bälle, 4 Hütchen',
            setup='Zwei Reihen gegenüber vom Netz aufbauen.',
            short_description='Schnelles Anwärmen für Annahme und Reaktion.',
            procedure='Ball einwerfen, nach dem ersten Kontakt direkt rotieren.',
            notes='Auf tiefe Position und aktive Füße achten.',
            category=Exercise.Category.WARMUP,
            focus_theme=Exercise.FocusTheme.SERVE,
            difficulty=1,
            player_count=Exercise.PlayerCount.MORE,
            duration_minutes=10,
            created_by=self.creator,
            updated_by=self.creator,
        )
        self.session = TrainingSession.objects.create(title='Session A', created_by=self.creator, updated_by=self.creator)
        TrainingSessionItem.objects.create(
            training_session=self.session,
            order=1,
            item_type=TrainingSessionItem.ItemType.EXERCISE,
            exercise=self.exercise,
            planned_duration_minutes=10,
            notes='Erst locker, dann wettkampfnah steigern.',
        )
        self.unit = TrainingUnit.objects.create(
            group=self.group,
            focus_theme=Exercise.FocusTheme.SERVE,
            date=date(2026, 4, 10),
            start_time=time(19, 0),
            end_time=time(21, 0),
            location='Sporthalle',
            session=self.session,
            status=TrainingUnit.Status.PLANNED,
            created_by=self.creator,
        )

    def test_all_coaches_can_edit_training_unit(self):
        self.client.login(username='other', password='secret123')
        response = self.client.get(reverse('training-unit-update', args=[self.unit.pk]))
        self.assertEqual(response.status_code, 200)

        self.client.login(username='creator', password='secret123')
        response = self.client.get(reverse('training-unit-update', args=[self.unit.pk]))
        self.assertEqual(response.status_code, 200)

        self.client.login(username='admin', password='secret123')
        response = self.client.get(reverse('training-unit-update', args=[self.unit.pk]))
        self.assertEqual(response.status_code, 200)

    def test_self_join_and_leave_for_coach(self):
        self.client.login(username='other', password='secret123')
        response = self.client.post(reverse('training-unit-join', args=[self.unit.pk]))
        self.assertRedirects(response, reverse('training-unit-detail', args=[self.unit.pk]))
        self.assertTrue(TrainingUnitCoach.objects.filter(training_unit=self.unit, coach=self.other).exists())

        response = self.client.post(reverse('training-unit-leave', args=[self.unit.pk]))
        self.assertRedirects(response, reverse('training-unit-detail', args=[self.unit.pk]))
        self.assertFalse(TrainingUnitCoach.objects.filter(training_unit=self.unit, coach=self.other).exists())

    def test_completed_unit_builds_session_snapshot(self):
        self.unit.status = TrainingUnit.Status.COMPLETED
        self.unit.save()
        self.unit.refresh_from_db()
        self.assertIsNotNone(self.unit.session_snapshot)
        self.assertEqual(self.unit.session_snapshot['title'], 'Session A')
        self.assertEqual(len(self.unit.session_snapshot['items']), 1)
        exercise_snapshot = self.unit.session_snapshot['items'][0]['exercise_snapshot']
        self.assertEqual(exercise_snapshot['material'], '2 Bälle, 4 Hütchen')
        self.assertEqual(exercise_snapshot['procedure'], 'Ball einwerfen, nach dem ersten Kontakt direkt rotieren.')

    def test_training_unit_detail_shows_exercise_details_for_linked_session(self):
        self.client.login(username='creator', password='secret123')
        response = self.client.get(reverse('training-unit-detail', args=[self.unit.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '2 Bälle, 4 Hütchen')
        self.assertContains(response, 'Zwei Reihen gegenüber vom Netz aufbauen.')
        self.assertContains(response, 'Ball einwerfen, nach dem ersten Kontakt direkt rotieren.')
        self.assertContains(response, 'Auf tiefe Position und aktive Füße achten.')
        self.assertContains(response, reverse('exercise-detail', args=[self.exercise.pk]))

    def test_training_unit_detail_uses_snapshot_details_when_completed(self):
        self.unit.status = TrainingUnit.Status.COMPLETED
        self.unit.save()
        self.client.login(username='creator', password='secret123')
        response = self.client.get(reverse('training-unit-detail', args=[self.unit.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Gespeicherter Session-Snapshot')
        self.assertContains(response, '2 Bälle, 4 Hütchen')
        self.assertContains(response, 'Erst locker, dann wettkampfnah steigern.')
