import json
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory, TestCase, TransactionTestCase, override_settings
from rest_framework.authtoken.models import Token

from exercises.mcp import ExerciseTools
from exercises.models import Exercise, Tag
from training_sessions.mcp import SessionTools
from training_sessions.models import TrainingSession, TrainingSessionItem


def create_exercise(**overrides):
    values = dict(title='Defence drill', category='drill', focus_theme='Defence',
                  difficulty=3, player_count='4', duration_minutes=15)
    return Exercise.objects.create(**(values | overrides))


@override_settings(ALLOWED_HOSTS=['testserver'])
class ToolTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='coach')
        self.request = RequestFactory().get('/mcp')
        self.request.user = self.user
        self.exercise = create_exercise()
        self.exercise.tags.add(Tag.objects.create(name='Defence'))
        self.archived = create_exercise(title='Old drill', archived=True)
        self.exercises = ExerciseTools(request=self.request)
        self.sessions = SessionTools(request=self.request)

    def test_search_excludes_archived_and_filters_tags(self):
        result = self.exercises.search_exercises(focus_theme='Defence', tag='defence')
        self.assertEqual([x['id'] for x in result['exercises']], [self.exercise.pk])
        self.assertEqual(result['exercises'][0]['tags'], ['Defence'])
        with self.assertRaises(ValueError):
            self.exercises.get_exercise(self.archived.pk)

    def test_pagination(self):
        other = create_exercise(title='Second drill')
        first = self.exercises.search_exercises(limit=1)
        self.assertEqual(first['next_offset'], 1)
        second = self.exercises.search_exercises(limit=1, offset=1)
        self.assertEqual(second['exercises'][0]['id'], other.pk)
        self.assertIsNone(second['next_offset'])

    def test_create_session(self):
        result = self.sessions.create_session('Training', [
            {'item_type': 'free_block', 'title': 'Warm-up', 'planned_duration_minutes': 10},
            {'item_type': 'exercise', 'exercise_id': self.exercise.pk},
        ])
        session = TrainingSession.objects.get(pk=result['id'])
        self.assertEqual(session.created_by, self.user)
        self.assertEqual(session.updated_by, self.user)
        self.assertEqual(result['total_duration_minutes'], 25)
        self.assertEqual([i['order'] for i in result['items']], [1, 2])
        self.assertEqual(self.sessions.get_session(session.pk), result)

    def test_invalid_exercise_creates_nothing(self):
        with self.assertRaises(ValueError):
            self.sessions.create_session('Bad session', [
                {'item_type': 'exercise', 'exercise_id': self.archived.pk},
            ])
        self.assertFalse(TrainingSession.objects.exists())

    def test_invalid_duration_rolls_back_session_and_preceding_item(self):
        zero = create_exercise(title='Invalid catalog duration', duration_minutes=0)
        with self.assertRaises(ValueError):
            self.sessions.create_session('Bad session', [
                {'item_type': 'exercise', 'exercise_id': self.exercise.pk},
                {'item_type': 'exercise', 'exercise_id': zero.pk},
            ])
        self.assertFalse(TrainingSession.objects.exists())
        self.assertFalse(TrainingSessionItem.objects.exists())

    def test_anonymous_denied_inside_tool(self):
        self.request.user = SimpleNamespace(is_authenticated=False)
        with self.assertRaises(PermissionDenied):
            self.exercises.search_exercises()


@override_settings(ALLOWED_HOSTS=['testserver'])
class EndpointTests(TransactionTestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='coach')
        self.token = Token.objects.create(user=self.user).key

    def rpc(self, method, params=None, authenticated=True, **extra):
        headers = {'HTTP_ACCEPT': 'application/json, text/event-stream'}
        if authenticated:
            headers['HTTP_AUTHORIZATION'] = f'Token {self.token}'
        headers.update(extra)
        return self.client.post('/mcp', data=json.dumps({
            'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params or {},
        }), content_type='application/json', **headers)

    def test_anonymous_denied(self):
        self.assertIn(self.rpc('tools/list', authenticated=False).status_code, (401, 403))

    def test_untrusted_origin_denied(self):
        self.assertEqual(self.rpc('tools/list', HTTP_ORIGIN='https://untrusted.example').status_code, 403)

    def test_discovery(self):
        response = self.rpc('tools/list')
        self.assertEqual(response.status_code, 200, response.content)
        tools = response.json()['result']['tools']
        self.assertEqual({t['name'] for t in tools}, {
            'search_exercises', 'get_exercise', 'create_session', 'get_session',
        })
        self.assertEqual({t["name"] for t in tools}, {
            "search_exercises",
            "get_exercise",
            "create_exercise",
            "create_session",
            "get_session",
        })

    def test_create_over_mcp(self):
        exercise = create_exercise()
        response = self.rpc('tools/call', {'name': 'create_session', 'arguments': {
            'title': 'MCP test', 'items': [{'item_type': 'exercise', 'exercise_id': exercise.pk}],
        }})
        self.assertEqual(response.status_code, 200, response.content)
        result = response.json()['result']
        self.assertFalse(result.get('isError', False), result)
        session = TrainingSession.objects.get(title='MCP test')
        self.assertEqual(session.created_by, self.user)
        self.assertEqual(session.total_duration, 15)

    def test_create_exercise_over_mcp(self):
        response = self.rpc("tools/call", {
            "name": "create_exercise",
            "arguments": {
                "title": "New Defence Drill",
                "category": "drill",
                "focus_theme": "Defence",
                "player_count": "3",
                "difficulty": 3,
                "duration_minutes": 15,
                "tags": ["Defence", "Footwork"],
            },
        })

        self.assertEqual(
            response.status_code, 200, response.content
        )

        result = response.json()["result"]
        self.assertFalse(result.get("isError", False), result)

        exercise = Exercise.objects.get(
            title="New Defence Drill"
        )

        self.assertEqual(exercise.created_by, self.user)
        self.assertEqual(exercise.updated_by, self.user)
        self.assertEqual(exercise.duration_minutes, 15)
        self.assertEqual(exercise.tags.count(), 2)
        self.assertEqual(exercise.change_logs.count(), 1)
        self.assertFalse(exercise.archived)
