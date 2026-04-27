from django.urls import path

from .views import (
    AddExerciseToSessionView,
    AddFreeBlockToSessionView,
    SessionArchiveToggleView,
    SessionCreateView,
    SessionDetailView,
    SessionItemDeleteView,
    SessionItemMoveView,
    SessionItemUpdateView,
    SessionListView,
    SessionUpdateView,
)

urlpatterns = [
    path('', SessionListView.as_view(), name='session-list'),
    path('neu/', SessionCreateView.as_view(), name='session-create'),
    path('<int:pk>/', SessionDetailView.as_view(), name='session-detail'),
    path('<int:pk>/bearbeiten/', SessionUpdateView.as_view(), name='session-update'),
    path('<int:pk>/archivieren/', SessionArchiveToggleView.as_view(), name='session-archive-toggle'),
    path('<int:session_pk>/items/add-exercise/<int:exercise_pk>/', AddExerciseToSessionView.as_view(), name='session-add-exercise'),
    path('<int:session_pk>/items/add-free-block/', AddFreeBlockToSessionView.as_view(), name='session-add-free-block'),
    path('items/<int:item_pk>/bearbeiten/', SessionItemUpdateView.as_view(), name='session-item-update'),
    path('items/<int:item_pk>/loeschen/', SessionItemDeleteView.as_view(), name='session-item-delete'),
    path('items/<int:item_pk>/move/<str:direction>/', SessionItemMoveView.as_view(), name='session-item-move'),
]
