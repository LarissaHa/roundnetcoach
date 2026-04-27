from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .forms import ExerciseFilterForm, ExerciseForm
from .models import Exercise, ExerciseChangeLog


TRACKED_FIELDS = [
    'title',
    'material',
    'setup',
    'short_description',
    'procedure',
    'duration_minutes',
    'category',
    'focus_theme',
    'difficulty',
    'player_count',
    'source',
    'video_url',
    'notes',
    'archived',
]


def _serialize_value(value):
    if value is None:
        return ''
    if hasattr(value, 'url'):
        return str(value)
    return str(value)


def build_change_set(old_obj, new_obj):
    changes = {}
    if old_obj is None:
        return {'created': {'before': '', 'after': 'Datensatz angelegt'}}
    for field_name in TRACKED_FIELDS:
        old_value = _serialize_value(getattr(old_obj, field_name))
        new_value = _serialize_value(getattr(new_obj, field_name))
        if old_value != new_value:
            field = new_obj._meta.get_field(field_name)
            changes[field.verbose_name.title()] = {'before': old_value, 'after': new_value}
    old_tags = ', '.join(old_obj.tags.values_list('name', flat=True))
    new_tags = ', '.join(new_obj.tags.values_list('name', flat=True))
    if old_tags != new_tags:
        changes['Tags'] = {'before': old_tags, 'after': new_tags}
    return changes


class ExerciseListView(LoginRequiredMixin, ListView):
    model = Exercise
    template_name = 'exercises/exercise_list.html'
    context_object_name = 'exercises'
    paginate_by = 20

    def get_queryset(self):
        queryset = Exercise.objects.prefetch_related('tags').select_related('created_by', 'updated_by')
        self.filter_form = ExerciseFilterForm(self.request.GET or None)
        if self.filter_form.is_valid():
            queryset = self.filter_form.filter_queryset(queryset)
        else:
            queryset = queryset.filter(archived=False)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = getattr(self, 'filter_form', ExerciseFilterForm())
        return context


class ExerciseDetailView(LoginRequiredMixin, DetailView):
    model = Exercise
    template_name = 'exercises/exercise_detail.html'
    context_object_name = 'exercise'


class ExerciseCreateView(LoginRequiredMixin, CreateView):
    model = Exercise
    form_class = ExerciseForm
    template_name = 'exercises/exercise_form.html'

    def form_valid(self, form):
        self.object = form.save(self.request.user)
        ExerciseChangeLog.objects.create(exercise=self.object, changed_by=self.request.user, changes=build_change_set(None, self.object))
        messages.success(self.request, 'Übung wurde angelegt.')
        return redirect(self.object.get_absolute_url())


class ExerciseUpdateView(LoginRequiredMixin, UpdateView):
    model = Exercise
    form_class = ExerciseForm
    template_name = 'exercises/exercise_form.html'

    def form_valid(self, form):
        old_obj = Exercise.objects.prefetch_related('tags').get(pk=self.object.pk)
        self.object = form.save(self.request.user)
        self.object.refresh_from_db()
        changes = build_change_set(old_obj, self.object)
        if changes:
            ExerciseChangeLog.objects.create(exercise=self.object, changed_by=self.request.user, changes=changes)
        messages.success(self.request, 'Übung wurde aktualisiert.')
        return redirect(self.object.get_absolute_url())


class ExerciseArchiveToggleView(LoginRequiredMixin, View):
    def post(self, request, pk):
        exercise = get_object_or_404(Exercise, pk=pk)
        old_obj = Exercise.objects.prefetch_related('tags').get(pk=pk)
        exercise.archived = not exercise.archived
        exercise.updated_by = request.user
        exercise.save(update_fields=['archived', 'updated_by', 'updated_at'])
        changes = build_change_set(old_obj, exercise)
        ExerciseChangeLog.objects.create(exercise=exercise, changed_by=request.user, changes=changes)
        messages.success(request, 'Archivstatus wurde geändert.')
        return redirect(exercise.get_absolute_url())
