from django import forms
from django.db.models import Q

from exercises.models import Exercise, Tag

from .models import TrainingSession, TrainingSessionItem


class TrainingSessionForm(forms.ModelForm):
    class Meta:
        model = TrainingSession
        fields = ['title', 'goal', 'notes', 'archived']


class FreeBlockForm(forms.ModelForm):
    class Meta:
        model = TrainingSessionItem
        fields = ['title', 'description', 'planned_duration_minutes', 'notes']


class TrainingSessionItemUpdateForm(forms.ModelForm):
    class Meta:
        model = TrainingSessionItem
        fields = ['title', 'description', 'planned_duration_minutes', 'notes']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.item_type == TrainingSessionItem.ItemType.EXERCISE:
            self.fields['title'].disabled = True
            self.fields['description'].disabled = True
            self.fields['title'].required = False
            self.fields['description'].required = False


class SessionExerciseFilterForm(forms.Form):
    q = forms.CharField(required=False, label='Titel / Suchbegriff')
    focus_theme = forms.ChoiceField(
        required=False,
        label='Thema',
        choices=[('', 'Alle Themen')] + list(Exercise.FocusTheme.choices),
    )
    tag = forms.ModelChoiceField(
        queryset=Tag.objects.order_by('name'),
        required=False,
        empty_label='Alle Tags',
        label='Tag',
    )

    def filter_queryset(self, queryset):
        if not self.is_valid():
            return queryset
        data = self.cleaned_data
        if data.get('q'):
            q = data['q']
            queryset = queryset.filter(
                Q(title__icontains=q)
                | Q(short_description__icontains=q)
                | Q(procedure__icontains=q)
            )
        if data.get('focus_theme'):
            queryset = queryset.filter(focus_theme=data['focus_theme'])
        if data.get('tag'):
            queryset = queryset.filter(tags=data['tag'])
        return queryset.distinct()
