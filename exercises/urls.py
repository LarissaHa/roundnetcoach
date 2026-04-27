from django.urls import path

from .views import ExerciseArchiveToggleView, ExerciseCreateView, ExerciseDetailView, ExerciseListView, ExerciseUpdateView

urlpatterns = [
    path('', ExerciseListView.as_view(), name='exercise-list'),
    path('neu/', ExerciseCreateView.as_view(), name='exercise-create'),
    path('<int:pk>/', ExerciseDetailView.as_view(), name='exercise-detail'),
    path('<int:pk>/bearbeiten/', ExerciseUpdateView.as_view(), name='exercise-update'),
    path('<int:pk>/archivieren/', ExerciseArchiveToggleView.as_view(), name='exercise-archive-toggle'),
]
