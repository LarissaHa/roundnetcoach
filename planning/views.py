import calendar as pycalendar
from collections import defaultdict
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from core.mixins import CreatorOrAdminRequiredMixin

from .forms import CalendarFilterForm, TrainingSeriesForm, TrainingUnitForm
from .models import TeamGroup, TrainingSeries, TrainingUnit, TrainingUnitCoach
from .services import generate_units_for_series


class MonthCalendarView(LoginRequiredMixin, TemplateView):
    template_name = 'planning/calendar_month.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        month = int(self.request.GET.get('month', today.month))
        year = int(self.request.GET.get('year', today.year))
        cal = pycalendar.Calendar(firstweekday=0)
        weeks = cal.monthdatescalendar(year, month)
        filter_form = CalendarFilterForm(self.request.GET or None)
        queryset = TrainingUnit.objects.filter(date__gte=weeks[0][0], date__lte=weeks[-1][-1]).select_related('group', 'session')
        if filter_form.is_valid() and filter_form.cleaned_data.get('group'):
            queryset = queryset.filter(group=filter_form.cleaned_data['group'])
        units_by_day = defaultdict(list)
        for unit in queryset.prefetch_related('coaches'):
            units_by_day[unit.date].append(unit)
        prev_month_date = (date(year, month, 15).replace(day=1) - timedelta(days=1))
        next_month_date = (date(year, month, 28) + timedelta(days=4)).replace(day=1)
        calendar_rows = []
        for week in weeks:
            row = []
            for day in week:
                row.append({'date': day, 'units': units_by_day.get(day, []), 'is_current_month': day.month == month})
            calendar_rows.append(row)
        context.update(
            {
                'calendar_rows': calendar_rows,
                'month_name': pycalendar.month_name[month],
                'month': month,
                'year': year,
                'prev_month': prev_month_date.month,
                'prev_year': prev_month_date.year,
                'next_month': next_month_date.month,
                'next_year': next_month_date.year,
                'filter_form': filter_form,
            }
        )
        return context


class TrainingUnitListView(LoginRequiredMixin, ListView):
    model = TrainingUnit
    template_name = 'planning/training_unit_list.html'
    context_object_name = 'training_units'
    paginate_by = 25

    def get_queryset(self):
        queryset = TrainingUnit.objects.select_related('group', 'season', 'session', 'created_by').prefetch_related('coaches')
        status = self.request.GET.get('status', '').strip()
        group_id = self.request.GET.get('group')
        if status:
            queryset = queryset.filter(status=status)
        if group_id:
            queryset = queryset.filter(group_id=group_id)
        return queryset.order_by('-date', '-start_time')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['groups'] = TeamGroup.objects.order_by('name')
        context['statuses'] = TrainingUnit.Status.choices
        return context


class TrainingUnitDetailView(LoginRequiredMixin, DetailView):
    model = TrainingUnit
    template_name = 'planning/training_unit_detail.html'
    context_object_name = 'training_unit'


class TrainingUnitCreateView(LoginRequiredMixin, CreateView):
    model = TrainingUnit
    form_class = TrainingUnitForm
    template_name = 'planning/training_unit_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        self.object = form.save(self.request.user)
        messages.success(self.request, 'Trainingseinheit angelegt.')
        return redirect(self.object.get_absolute_url())


class TrainingUnitUpdateView(CreatorOrAdminRequiredMixin, UpdateView):
    model = TrainingUnit
    form_class = TrainingUnitForm
    template_name = 'planning/training_unit_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        self.object = form.save(self.request.user)
        messages.success(self.request, 'Trainingseinheit aktualisiert.')
        return redirect(self.object.get_absolute_url())


class JoinTrainingUnitView(LoginRequiredMixin, View):
    def post(self, request, pk):
        training_unit = get_object_or_404(TrainingUnit, pk=pk)
        TrainingUnitCoach.objects.get_or_create(training_unit=training_unit, coach=request.user, defaults={'added_by': request.user})
        messages.success(request, 'Du bist jetzt als Coach eingetragen.')
        return redirect(training_unit.get_absolute_url())


class LeaveTrainingUnitView(LoginRequiredMixin, View):
    def post(self, request, pk):
        training_unit = get_object_or_404(TrainingUnit, pk=pk)
        TrainingUnitCoach.objects.filter(training_unit=training_unit, coach=request.user).delete()
        messages.success(request, 'Du wurdest aus der Einheit ausgetragen.')
        return redirect(training_unit.get_absolute_url())


class TrainingSeriesListView(LoginRequiredMixin, ListView):
    model = TrainingSeries
    template_name = 'planning/training_series_list.html'
    context_object_name = 'training_series'

    def get_queryset(self):
        return TrainingSeries.objects.select_related('group', 'default_session', 'created_by').prefetch_related('default_coaches')


class TrainingSeriesDetailView(LoginRequiredMixin, DetailView):
    model = TrainingSeries
    template_name = 'planning/training_series_detail.html'
    context_object_name = 'series'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['generated_units'] = self.object.training_units.order_by('-date', 'start_time')
        return context


class TrainingSeriesCreateView(LoginRequiredMixin, CreateView):
    model = TrainingSeries
    form_class = TrainingSeriesForm
    template_name = 'planning/training_series_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        self.object = form.save(self.request.user)
        created_count = generate_units_for_series(self.object, self.request.user)
        messages.success(self.request, f'Serie angelegt und {created_count} Trainingseinheiten wurden erzeugt.')
        return redirect(self.object.get_absolute_url())


class TrainingSeriesUpdateView(CreatorOrAdminRequiredMixin, UpdateView):
    model = TrainingSeries
    form_class = TrainingSeriesForm
    template_name = 'planning/training_series_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        self.object = form.save(self.request.user)
        messages.success(self.request, 'Serie aktualisiert. Bereits erzeugte Einheiten bleiben unverändert.')
        return redirect(self.object.get_absolute_url())


class TrainingSeriesGenerateView(LoginRequiredMixin, View):
    def post(self, request, pk):
        series = get_object_or_404(TrainingSeries, pk=pk)
        if not (request.user.is_admin or request.user == series.created_by):
            messages.error(request, 'Nur Ersteller:in oder Admin dürfen die Serie erweitern.')
            return redirect(series.get_absolute_url())
        created_count = generate_units_for_series(series, request.user)
        messages.success(request, f'{created_count} zusätzliche Einheiten aus der Serie erzeugt.')
        return redirect(series.get_absolute_url())
