from django.db.models import Q
from mcp_server import MCPToolset
from pydantic import Field
from typing import Annotated, Literal

from core.mcp_security import require_coach
from .models import Exercise

Category = Literal['drill', 'warmup', 'game']
Focus = Literal['Reaktion/Receive', 'Setting', 'Hitting', 'Defence', 'Serve', 'Athletik', 'Ballkontrolle']
PlayerCount = Literal['1', '2', '3', '4', '5+']


def exercise_summary(exercise):
    return {
        'id': exercise.pk,
        'title': exercise.title,
        'short_description': exercise.short_description,
        'category': exercise.category,
        'focus_theme': exercise.focus_theme,
        'difficulty': exercise.difficulty,
        'player_count': exercise.player_count,
        'duration_minutes': exercise.duration_minutes,
        'tags': [tag.name for tag in exercise.tags.all()],
    }


class ExerciseTools(MCPToolset):
    def search_exercises(
        self,
        query: str = '',
        focus_theme: Focus | None = None,
        category: Category | None = None,
        difficulty: Annotated[int, Field(ge=1, le=4)] | None = None,
        player_count: PlayerCount | None = None,
        max_duration: Annotated[int, Field(ge=1)] | None = None,
        tag: str = '',
        limit: Annotated[int, Field(ge=1, le=50)] = 20,
        offset: Annotated[int, Field(ge=0)] = 0,
    ) -> dict:
        '''Search the shared active Roundnet exercise catalog. player_count is the number per drill group, not the total training attendance. Use get_exercise for detailed instructions. Paginate using next_offset.'''
        require_coach(self.request)
        qs = Exercise.objects.filter(archived=False).prefetch_related('tags')
        if query.strip():
            q = query.strip()
            qs = qs.filter(Q(title__icontains=q) | Q(short_description__icontains=q)
                           | Q(procedure__icontains=q) | Q(tags__name__icontains=q))
        for field, value in [('focus_theme', focus_theme), ('category', category),
                             ('difficulty', difficulty), ('player_count', player_count)]:
            if value is not None:
                qs = qs.filter(**{field: value})
        if max_duration is not None:
            qs = qs.filter(duration_minutes__lte=max_duration)
        if tag.strip():
            qs = qs.filter(tags__name__iexact=tag.strip())
        qs = qs.distinct().order_by('title', 'pk')
        limit = max(1, min(limit, 50))
        offset = max(0, offset)
        page = list(qs[offset:offset + limit + 1])
        return {
            'exercises': [exercise_summary(e) for e in page[:limit]],
            'next_offset': offset + limit if len(page) > limit else None,
        }

    def get_exercise(self, exercise_id: int) -> dict:
        '''Read the full setup, material, procedure and notes of an active exercise by its real catalog ID.'''
        require_coach(self.request)
        exercise = Exercise.objects.filter(pk=exercise_id, archived=False).prefetch_related('tags').first()
        if exercise is None:
            raise ValueError('Active exercise not found.')
        return {
            **exercise_summary(exercise),
            'material': exercise.material,
            'setup': exercise.setup,
            'procedure': exercise.procedure,
            'notes': exercise.notes,
            'source': exercise.source,
            'video_url': exercise.video_url,
            'url': self.request.build_absolute_uri(exercise.get_absolute_url()),
        }
