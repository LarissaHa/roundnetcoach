from django import forms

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
