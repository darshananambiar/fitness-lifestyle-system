from django.urls import path
from . import views

app_name = 'nutrition'

urlpatterns = [
    path('', views.nutrition_dashboard, name='dashboard'),
    path('profile/', views.create_nutrition_profile, name='create_profile'),
    path('log-daily/', views.log_daily_nutrition, name='log_daily'),
    path('log-supplement/', views.log_supplement, name='log_supplement'),
    path('history/', views.nutrition_history, name='history'),
    path('supplements/', views.supplement_list, name='supplements'),
    path('alerts/', views.nutrition_alerts, name='alerts'),
    path('recommendations/', views.nutrition_recommendations, name='recommendations'),
    path('manage-supplements/', views.supplement_management, name='supplement_management'),
    
    # Meal-related URLs
    path('meal/create/', views.create_meal, name='create_meal'),
    path('meal/<int:meal_id>/edit/', views.edit_meal, name='edit_meal'),
    path('meal/<int:meal_id>/delete/', views.delete_meal, name='delete_meal'),
    path('meals/', views.meal_history, name='meal_history'),
    path('api/check-allergies/', views.check_allergies_ajax, name='check_allergies_ajax'),
]
