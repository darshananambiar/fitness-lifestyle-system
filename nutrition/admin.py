from django.contrib import admin
from .models import NutritionProfile, DailyNutrition, Supplement, UserSupplement, NutritionAlert, Meal, MealItem


@admin.register(NutritionProfile)
class NutritionProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'activity_level', 'dietary_preferences', 'created_at']
    list_filter = ['activity_level', 'dietary_preferences', 'created_at']
    search_fields = ['user__username', 'allergies']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(DailyNutrition)
class DailyNutritionAdmin(admin.ModelAdmin):
    list_display = ['user', 'date', 'calories_consumed', 'protein_consumed', 'water_consumed']
    list_filter = ['date', 'created_at']
    search_fields = ['user__username']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'date'


@admin.register(Supplement)
class SupplementAdmin(admin.ModelAdmin):
    list_display = ['name', 'recommended_dosage_min', 'recommended_dosage_max', 'dosage_unit', 'max_daily_limit']
    list_filter = ['dosage_unit', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at']


@admin.register(UserSupplement)
class UserSupplementAdmin(admin.ModelAdmin):
    list_display = ['user', 'supplement', 'dosage_taken', 'date', 'time_taken']
    list_filter = ['date', 'supplement', 'created_at']
    search_fields = ['user__username', 'supplement__name']
    readonly_fields = ['created_at']
    date_hierarchy = 'date'


@admin.register(NutritionAlert)
class NutritionAlertAdmin(admin.ModelAdmin):
    list_display = ['user', 'category', 'alert_type', 'message', 'date', 'is_read']
    list_filter = ['category', 'alert_type', 'is_read', 'date']
    search_fields = ['user__username', 'message']
    readonly_fields = ['created_at']
    date_hierarchy = 'date'
    list_editable = ['is_read']


@admin.register(Meal)
class MealAdmin(admin.ModelAdmin):
    list_display = ['user', 'name', 'meal_type', 'date', 'total_calories']
    list_filter = ['meal_type', 'date', 'created_at']
    search_fields = ['user__username', 'name', 'notes']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'date'


@admin.register(MealItem)
class MealItemAdmin(admin.ModelAdmin):
    list_display = ['meal', 'food_name', 'quantity', 'unit', 'calories']
    list_filter = ['unit', 'created_at']
    search_fields = ['food_name', 'meal__name']
    readonly_fields = ['created_at']
