from datetime import date, timedelta

from django import forms
from django.contrib.auth import get_user_model

from training_sessions.models import TrainingSession

from .models import Season, TeamGroup, TrainingSeries, TrainingUnit

User = get_user_model()


class TrainingUnitForm(forms.ModelForm):
    coaches = forms.ModelMultipleChoiceField(
        queryset=User.objects.filter(is_active=True).order_by('first_name', 'last_name', 'username'),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label='Coaches',
    )

    class Meta:
        model = TrainingUnit
        fields = [
            'title',
            'group',
            'date',
            'start_time',
            'end_time',
            'location',
            'participant_count',
            'session',
            'status',
            'notes',
            'coaches',
        ]

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['group'].queryset = TeamGroup.objects.order_by('name')
        self.fields['session'].queryset = TrainingSession.objects.filter(archived=False).order_by('title')
        if self.instance.pk:
            self.fields['coaches'].initial = self.instance.coaches.all()
        elif user:
            self.fields['coaches'].initial = [user]

    def save(self, user, commit=True):
        instance = super().save(commit=False)
        if not instance.pk and not instance.created_by:
            instance.created_by = user
        if commit:
            instance.save()
            instance.sync_coaches(self.cleaned_data.get('coaches', []), added_by=user)
        return instance


class TrainingSeriesForm(forms.ModelForm):
    weekdays = forms.MultipleChoiceField(
        label='Wochentage',
        choices=TrainingSeries.WEEKDAY_CHOICES,
        widget=forms.CheckboxSelectMultiple,
    )
    default_coaches = forms.ModelMultipleChoiceField(
        queryset=User.objects.filter(is_active=True).order_by('first_name', 'last_name', 'username'),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label='Standard-Coaches',
    )

    class Meta:
        model = TrainingSeries
        fields = [
            'title',
            'group',
            'weekdays',
            'start_date',
            'end_date',
            'start_time',
            'end_time',
            'location',
            'default_participant_count',
            'default_session',
            'notes',
            'default_coaches',
        ]

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['group'].queryset = TeamGroup.objects.order_by('name')
        self.fields['default_session'].queryset = TrainingSession.objects.filter(archived=False).order_by('title')
        if self.instance.pk:
            self.fields['weekdays'].initial = [str(day) for day in self.instance.weekdays]
            self.fields['default_coaches'].initial = self.instance.default_coaches.all()
        elif user:
            self.fields['default_coaches'].initial = [user]

    def save(self, user, commit=True):
        instance = super().save(commit=False)
        instance.weekdays = [int(day) for day in self.cleaned_data['weekdays']]
        if not instance.pk and not instance.created_by:
            instance.created_by = user
        if commit:
            instance.save()
            instance.default_coaches.set(self.cleaned_data.get('default_coaches', []))
        return instance


class CalendarFilterForm(forms.Form):
    group = forms.ModelChoiceField(queryset=TeamGroup.objects.order_by('name'), required=False, empty_label='Alle Gruppen')


class SeasonReportFilterForm(forms.Form):
    season = forms.ModelChoiceField(queryset=Season.objects.order_by('-start_date'), required=False, empty_label='Aktuelle Saison')
    group = forms.ModelChoiceField(queryset=TeamGroup.objects.order_by('name'), required=False, empty_label='Alle Gruppen')
