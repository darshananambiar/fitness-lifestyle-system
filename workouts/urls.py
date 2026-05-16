from django.urls import path
from . import views

app_name = 'workouts'

urlpatterns = [
    path('', views.workout_dashboard, name='dashboard'),
    path('add/', views.add_workout, name='add_workout'),
    path('history/', views.workout_history, name='history'),
    path('workout/<int:workout_id>/', views.workout_detail, name='detail'),
    path('workout/<int:workout_id>/edit/', views.edit_workout, name='edit'),
    path('workout/<int:workout_id>/delete/', views.delete_workout, name='delete'),
    path('analytics/', views.workout_analytics, name='analytics'),
]
