from pathlib import Path

from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from django.http import FileResponse, Http404
from django.shortcuts import redirect
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView

from exercises.models import Exercise
from planning.models import Season, TrainingUnit
from training_sessions.models import TrainingSession


class HomeRedirectView(View):
    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('dashboard')
        return redirect('login')


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'core/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        current_season = Season.objects.filter(start_date__lte=today, end_date__gte=today).first()
        upcoming_units = (
            TrainingUnit.objects.filter(date__gte=today)
            .select_related('group', 'session')
            .prefetch_related('coaches')
            .order_by('date', 'start_time')[:8]
        )
        context.update(
            {
                'current_season': current_season,
                'upcoming_units': upcoming_units,
                'exercise_count': Exercise.objects.filter(archived=False).count(),
                'session_count': TrainingSession.objects.filter(archived=False).count(),
                'planned_units_count': TrainingUnit.objects.filter(status=TrainingUnit.Status.PLANNED).count(),
                'my_completed_units': TrainingUnit.objects.filter(
                    status=TrainingUnit.Status.COMPLETED, coaches=self.request.user
                ).count(),
                'coach_ranking': (
                    TrainingUnit.objects.filter(status=TrainingUnit.Status.COMPLETED)
                    .values('coaches__first_name', 'coaches__last_name', 'coaches__username')
                    .annotate(total=Count('id'))
                    .order_by('-total', 'coaches__last_name')[:5]
                ),
            }
        )
        return context


class ProtectedMediaView(LoginRequiredMixin, View):
    def get(self, request, path, *args, **kwargs):
        file_path = (Path(settings.MEDIA_ROOT) / path).resolve()
        media_root = Path(settings.MEDIA_ROOT).resolve()
        if not str(file_path).startswith(str(media_root)) or not file_path.exists() or not file_path.is_file():
            raise Http404('Datei nicht gefunden.')
        return FileResponse(open(file_path, 'rb'))
