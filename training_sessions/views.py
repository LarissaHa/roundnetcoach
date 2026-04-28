from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Max, Q
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from exercises.models import Exercise
from .forms import FreeBlockForm, SessionExerciseFilterForm, TrainingSessionForm, TrainingSessionItemUpdateForm
from .models import TrainingSession, TrainingSessionItem


class SessionListView(LoginRequiredMixin, ListView):
    model = TrainingSession
    template_name = 'training_sessions/session_list.html'
    context_object_name = 'sessions'
    paginate_by = 12

    def get_queryset(self):
        queryset = TrainingSession.objects.prefetch_related('items').select_related('created_by', 'updated_by')
        q = self.request.GET.get('q', '').strip()
        show_archived = self.request.GET.get('show_archived')
        if not show_archived:
            queryset = queryset.filter(archived=False)
        if q:
            queryset = queryset.filter(Q(title__icontains=q) | Q(goal__icontains=q) | Q(notes__icontains=q))
        return queryset


class SessionDetailView(LoginRequiredMixin, DetailView):
    model = TrainingSession
    template_name = 'training_sessions/session_detail.html'
    context_object_name = 'session'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        exercise_qs = Exercise.objects.filter(archived=False).prefetch_related('tags')
        filter_form = SessionExerciseFilterForm(self.request.GET or None)
        exercise_qs = filter_form.filter_queryset(exercise_qs)
        paginator = Paginator(exercise_qs, 10)
        page_number = self.request.GET.get('exercise_page') or 1
        exercises_page = paginator.get_page(page_number)
        context['exercise_filter_form'] = filter_form
        context['available_exercises'] = exercises_page.object_list
        context['available_exercises_page'] = exercises_page
        context['free_block_form'] = FreeBlockForm()
        return context


class SessionCreateView(LoginRequiredMixin, CreateView):
    model = TrainingSession
    form_class = TrainingSessionForm
    template_name = 'training_sessions/session_form.html'

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.updated_by = self.request.user
        messages.success(self.request, 'Session angelegt. Füge jetzt Übungen und freie Programmpunkte hinzu.')
        return super().form_valid(form)


class SessionUpdateView(LoginRequiredMixin, UpdateView):
    model = TrainingSession
    form_class = TrainingSessionForm
    template_name = 'training_sessions/session_form.html'

    def form_valid(self, form):
        form.instance.updated_by = self.request.user
        messages.success(self.request, 'Session aktualisiert.')
        return super().form_valid(form)


class SessionArchiveToggleView(LoginRequiredMixin, View):
    def post(self, request, pk):
        session = get_object_or_404(TrainingSession, pk=pk)
        session.archived = not session.archived
        session.updated_by = request.user
        session.save(update_fields=['archived', 'updated_by', 'updated_at'])
        messages.success(request, 'Archivstatus der Session wurde geändert.')
        return redirect(session.get_absolute_url())


class AddExerciseToSessionView(LoginRequiredMixin, View):
    def post(self, request, session_pk, exercise_pk):
        session = get_object_or_404(TrainingSession, pk=session_pk)
        exercise = get_object_or_404(Exercise, pk=exercise_pk, archived=False)
        next_order = (session.items.aggregate(max_order=Max('order')).get('max_order') or 0) + 1
        TrainingSessionItem.objects.create(
            training_session=session,
            order=next_order,
            item_type=TrainingSessionItem.ItemType.EXERCISE,
            exercise=exercise,
            planned_duration_minutes=exercise.duration_minutes,
        )
        session.updated_by = request.user
        session.save(update_fields=['updated_by', 'updated_at'])
        messages.success(request, f'„{exercise.title}“ wurde zur Session hinzugefügt.')
        return redirect(request.META.get('HTTP_REFERER') or session.get_absolute_url())


class AddFreeBlockToSessionView(LoginRequiredMixin, View):
    def post(self, request, session_pk):
        session = get_object_or_404(TrainingSession, pk=session_pk)
        form = FreeBlockForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            item.training_session = session
            item.item_type = TrainingSessionItem.ItemType.FREE_BLOCK
            item.order = (session.items.aggregate(max_order=Max('order')).get('max_order') or 0) + 1
            item.save()
            session.updated_by = request.user
            session.save(update_fields=['updated_by', 'updated_at'])
            messages.success(request, 'Freier Programmpunkt hinzugefügt.')
        else:
            messages.error(request, 'Der freie Programmpunkt konnte nicht gespeichert werden.')
        return redirect('session-detail', pk=session.pk)


class SessionItemUpdateView(LoginRequiredMixin, UpdateView):
    model = TrainingSessionItem
    form_class = TrainingSessionItemUpdateForm
    template_name = 'training_sessions/session_item_form.html'
    pk_url_kwarg = 'item_pk'

    def get_success_url(self):
        return self.object.training_session.get_absolute_url()

    def form_valid(self, form):
        messages.success(self.request, 'Baustein aktualisiert.')
        return super().form_valid(form)


class SessionItemDeleteView(LoginRequiredMixin, View):
    def post(self, request, item_pk):
        item = get_object_or_404(TrainingSessionItem, pk=item_pk)
        session = item.training_session
        item.delete()
        session.updated_by = request.user
        session.save(update_fields=['updated_by', 'updated_at'])
        messages.success(request, 'Baustein entfernt.')
        return redirect('session-detail', pk=session.pk)


class SessionItemMoveView(LoginRequiredMixin, View):
    def post(self, request, item_pk, direction):
        item = get_object_or_404(TrainingSessionItem, pk=item_pk)
        session = item.training_session
        items = list(session.items.all())
        index = items.index(item)
        if direction == 'up' and index > 0:
            other = items[index - 1]
        elif direction == 'down' and index < len(items) - 1:
            other = items[index + 1]
        else:
            return redirect('session-detail', pk=session.pk)
        item.order, other.order = other.order, item.order
        item.save(update_fields=['order'])
        other.save(update_fields=['order'])
        return redirect('session-detail', pk=session.pk)
