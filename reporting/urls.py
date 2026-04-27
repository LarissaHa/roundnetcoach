from django.urls import path

from .views import SeasonReportView

urlpatterns = [
    path('saison/', SeasonReportView.as_view(), name='season-report'),
]
