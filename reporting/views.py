from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from django.utils import timezone
from django.views.generic import TemplateView

from planning.forms import SeasonReportFilterForm
from planning.models import Season, TrainingUnit

User = get_user_model()


class SeasonReportView(LoginRequiredMixin, TemplateView):
    template_name = 'reporting/season_report.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        active_season = Season.objects.filter(start_date__lte=today, end_date__gte=today, is_active=True).first()
        filter_form = SeasonReportFilterForm(self.request.GET or None)
        season = active_season
        group = None
        if filter_form.is_valid():
            season = filter_form.cleaned_data.get('season') or active_season
            group = filter_form.cleaned_data.get('group')
        units = TrainingUnit.objects.filter(status=TrainingUnit.Status.COMPLETED).select_related('group', 'season')
        if season:
            units = units.filter(season=season)
        if group:
            units = units.filter(group=group)
        rows = (
            units.values('coaches__id', 'coaches__first_name', 'coaches__last_name', 'coaches__username')
            .annotate(total_units=Count('id'))
            .order_by('-total_units', 'coaches__last_name', 'coaches__first_name')
        )
        context.update(
            {
                'filter_form': filter_form,
                'selected_season': season,
                'selected_group': group,
                'rows': rows,
                'completed_units': units.prefetch_related('coaches').order_by('-date', '-start_time')[:50],
            }
        )
        return context
