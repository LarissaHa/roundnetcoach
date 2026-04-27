from django.urls import path

from .views import (
    JoinTrainingUnitView,
    LeaveTrainingUnitView,
    MonthCalendarView,
    TrainingSeriesCreateView,
    TrainingSeriesDetailView,
    TrainingSeriesGenerateView,
    TrainingSeriesListView,
    TrainingSeriesUpdateView,
    TrainingUnitCreateView,
    TrainingUnitDetailView,
    TrainingUnitListView,
    TrainingUnitUpdateView,
)

urlpatterns = [
    path('kalender/', MonthCalendarView.as_view(), name='calendar-month'),
    path('einheiten/', TrainingUnitListView.as_view(), name='training-unit-list'),
    path('einheiten/neu/', TrainingUnitCreateView.as_view(), name='training-unit-create'),
    path('einheiten/<int:pk>/', TrainingUnitDetailView.as_view(), name='training-unit-detail'),
    path('einheiten/<int:pk>/bearbeiten/', TrainingUnitUpdateView.as_view(), name='training-unit-update'),
    path('einheiten/<int:pk>/join/', JoinTrainingUnitView.as_view(), name='training-unit-join'),
    path('einheiten/<int:pk>/leave/', LeaveTrainingUnitView.as_view(), name='training-unit-leave'),
    path('serien/', TrainingSeriesListView.as_view(), name='training-series-list'),
    path('serien/neu/', TrainingSeriesCreateView.as_view(), name='training-series-create'),
    path('serien/<int:pk>/', TrainingSeriesDetailView.as_view(), name='training-series-detail'),
    path('serien/<int:pk>/bearbeiten/', TrainingSeriesUpdateView.as_view(), name='training-series-update'),
    path('serien/<int:pk>/generieren/', TrainingSeriesGenerateView.as_view(), name='training-series-generate'),
]
