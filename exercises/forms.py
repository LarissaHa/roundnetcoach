from django import forms
from django.db.models import Q

from .models import Exercise, Tag


class ExerciseForm(forms.ModelForm):
    tags_text = forms.CharField(
        required=False,
        label='Tags',
        help_text='Kommagetrennt eingeben, zum Beispiel: Aufschlag, Defense, Kommunikation',
    )

    class Meta:
        model = Exercise
        fields = [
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
            'image',
            'notes',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields['tags_text'].initial = ', '.join(self.instance.tags.values_list('name', flat=True))

    def save(self, user, commit=True):
        instance = super().save(commit=False)
        if not instance.pk and not instance.created_by:
            instance.created_by = user
        instance.updated_by = user
        if commit:
            instance.save()
            tag_names = [name.strip() for name in self.cleaned_data.get('tags_text', '').split(',') if name.strip()]
            tags = [Tag.objects.get_or_create(name=name)[0] for name in tag_names]
            instance.tags.set(tags)
        return instance


class ExerciseFilterForm(forms.Form):
    q = forms.CharField(required=False, label='Titel / Suchbegriff')
    focus_theme = forms.ChoiceField(
        required=False,
        label='Thema',
        choices=[('', 'Alle Themen')] + list(Exercise.FocusTheme.choices),
    )
    difficulty = forms.ChoiceField(required=False, label='Schwierigkeit', choices=[('', 'Alle')] + [(i, str(i)) for i in range(1, 5)])
    duration_max = forms.IntegerField(required=False, label='Max. Dauer (Minuten)', min_value=1)
    player_count = forms.ChoiceField(
        required=False,
        label='Spieleranzahl',
        choices=[('', 'Alle')] + list(Exercise.PlayerCount.choices),
    )
    tag = forms.ModelChoiceField(
        queryset=Tag.objects.order_by('name'),
        required=False,
        empty_label='Alle Tags',
        label='Tag',
    )
    show_archived = forms.BooleanField(required=False, label='Archivierte anzeigen')

    def filter_queryset(self, queryset):
        data = self.cleaned_data
        if not data.get('show_archived'):
            queryset = queryset.filter(archived=False)
        if data.get('q'):
            q = data['q']
            queryset = queryset.filter(
                Q(title__icontains=q)
                | Q(short_description__icontains=q)
                | Q(procedure__icontains=q)
                | Q(tags__name__icontains=q)
            )
        if data.get('focus_theme'):
            queryset = queryset.filter(focus_theme=data['focus_theme'])
        if data.get('difficulty'):
            queryset = queryset.filter(difficulty=data['difficulty'])
        if data.get('duration_max'):
            queryset = queryset.filter(duration_minutes__lte=data['duration_max'])
        if data.get('player_count'):
            queryset = queryset.filter(player_count=data['player_count'])
        if data.get('tag'):
            queryset = queryset.filter(tags=data['tag'])
        return queryset.distinct()
