from django.contrib import admin
from .models import Workout, WorkoutStreak, WorkoutAnalysis


@admin.register(Workout)
class WorkoutAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'date', 'workout_type', 'duration_minutes', 'calories_burned', 'intensity')
    list_filter = ('workout_type', 'intensity', 'date', 'user')
    search_fields = ('title', 'description', 'user__username')
    date_hierarchy = 'date'
    ordering = ('-date', '-created_at')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'title', 'workout_type', 'description')
        }),
        ('Workout Details', {
            'fields': ('duration_minutes', 'calories_burned', 'intensity', 'date')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ('created_at', 'updated_at')


@admin.register(WorkoutStreak)
class WorkoutStreakAdmin(admin.ModelAdmin):
    list_display = ('user', 'current_streak', 'longest_streak', 'last_workout_date', 'updated_at')
    list_filter = ('current_streak', 'updated_at')
    search_fields = ('user__username',)
    readonly_fields = ('updated_at',)


@admin.register(WorkoutAnalysis)
class WorkoutAnalysisAdmin(admin.ModelAdmin):
    list_display = ('user', 'analysis_date', 'total_workouts', 'total_duration', 'total_calories', 'workout_gap_days')
    list_filter = ('analysis_date', 'total_workouts', 'workout_gap_days')
    search_fields = ('user__username',)
    date_hierarchy = 'analysis_date'
    ordering = ('-analysis_date',)
    
    fieldsets = (
        ('User & Date', {
            'fields': ('user', 'analysis_date')
        }),
        ('Statistics', {
            'fields': ('total_workouts', 'total_duration', 'total_calories', 'workout_gap_days')
        }),
        ('Alerts', {
            'fields': ('alerts',),
            'classes': ('collapse',)
        }),
    )
