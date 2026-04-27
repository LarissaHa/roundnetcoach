from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from core.views import DashboardView, HomeRedirectView, ProtectedMediaView

urlpatterns = [
    path('', HomeRedirectView.as_view(), name='home'),
    path('dashboard/', DashboardView.as_view(), name='dashboard'),
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('accounts/', include('accounts.urls')),
    path('uebungen/', include('exercises.urls')),
    path('sessions/', include('training_sessions.urls')),
    path('planung/', include('planning.urls')),
    path('reports/', include('reporting.urls')),
    path('protected-media/<path:path>/', ProtectedMediaView.as_view(), name='protected-media'),
]
