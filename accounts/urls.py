from django.urls import path

from .views import ProfileView

urlpatterns = [
    path('profil/', ProfileView.as_view(), name='profile'),
]
