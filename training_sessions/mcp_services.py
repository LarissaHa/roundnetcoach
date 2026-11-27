from django.db import transaction
from exercises.models import Exercise
from .models import TrainingSession, TrainingSessionItem
from .mcp_schemas import SessionItemInput


@transaction.atomic
def create_training_session(*, user, title, items, goal='', notes=''):
    title = title.strip()
    if not title or len(title) > 200:
        raise ValueError('Session title must contain 1-200 characters.')
    if not 1 <= len(items) <= 50:
        raise ValueError('Provide 1-50 session items.')
    # Also accepts dictionaries if an MCP SDK version converts nested models.
    items = [SessionItemInput.model_validate(item) for item in items]
    exercise_ids = {i.exercise_id for i in items if i.item_type == 'exercise'}
    exercises = Exercise.objects.filter(archived=False).in_bulk(exercise_ids)
    missing = exercise_ids - exercises.keys()
    if missing:
        raise ValueError(f'Unknown or archived exercise IDs: {sorted(missing)}')

    session = TrainingSession(title=title, goal=goal, notes=notes,
                              created_by=user, updated_by=user)
    session.full_clean()
    session.save()
    for order, entry in enumerate(items, start=1):
        exercise = exercises.get(entry.exercise_id)
        duration = entry.planned_duration_minutes
        if duration is None:
            duration = exercise.duration_minutes
        if not 1 <= duration <= 1440:
            raise ValueError(f'Invalid duration for item {order}.')
        item = TrainingSessionItem(
            training_session=session,
            order=order,
            item_type=entry.item_type,
            exercise=exercise,
            title=entry.title,
            description=entry.description,
            planned_duration_minutes=duration,
            notes=entry.notes,
        )
        item.full_clean()
        item.save()
    return session


def serialize_session(session, request):
    items = list(session.items.select_related('exercise').order_by('order', 'pk'))
    return {
        'id': session.pk,
        'title': session.title,
        'goal': session.goal,
        'notes': session.notes,
        'total_duration_minutes': sum(i.planned_duration_minutes for i in items),
        'url': request.build_absolute_uri(session.get_absolute_url()),
        'items': [{
            'id': item.pk,
            'order': item.order,
            'item_type': item.item_type,
            'exercise_id': item.exercise_id,
            'title': item.display_title,
            'description': item.description,
            'planned_duration_minutes': item.planned_duration_minutes,
            'notes': item.notes,
        } for item in items],
    }
