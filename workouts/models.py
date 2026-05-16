from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


class Workout(models.Model):
    WORKOUT_TYPES = [
        ('cardio', 'Cardio'),
        ('strength', 'Strength Training'),
        ('flexibility', 'Flexibility'),
        ('sports', 'Sports'),
        ('other', 'Other'),
    ]
    
    INTENSITY_LEVELS = [
        ('low', 'Low'),
        ('moderate', 'Moderate'),
        ('high', 'High'),
        ('very_high', 'Very High'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='workouts')
    title = models.CharField(max_length=200)
    workout_type = models.CharField(max_length=20, choices=WORKOUT_TYPES, default='other')
    description = models.TextField(blank=True)
    duration_minutes = models.PositiveIntegerField(help_text="Duration in minutes")
    calories_burned = models.PositiveIntegerField(default=0, help_text="Estimated calories burned")
    intensity = models.CharField(max_length=10, choices=INTENSITY_LEVELS, default='moderate')
    date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date', '-created_at']
        verbose_name = 'Workout'
        verbose_name_plural = 'Workouts'
    
    def __str__(self):
        return f"{self.title} - {self.date}"
    
    @property
    def calories_per_minute(self):
        if self.duration_minutes > 0:
            return round(self.calories_burned / self.duration_minutes, 2)
        return 0


class WorkoutStreak(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='workout_streak')
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    last_workout_date = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - Current: {self.current_streak}, Longest: {self.longest_streak}"
    
    def update_streak(self, workout_date):
        """Update workout streak based on new workout date"""
        if self.last_workout_date is None:
            # First workout
            self.current_streak = 1
            self.longest_streak = 1
        elif workout_date == self.last_workout_date + timedelta(days=1):
            # Consecutive day
            self.current_streak += 1
            if self.current_streak > self.longest_streak:
                self.longest_streak = self.current_streak
        elif workout_date > self.last_workout_date + timedelta(days=1):
            # Gap detected, reset streak
            self.current_streak = 1
        
        self.last_workout_date = workout_date
        self.save()


class WorkoutAnalysis(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='workout_analyses')
    analysis_date = models.DateField(default=timezone.now)
    total_workouts = models.PositiveIntegerField(default=0)
    total_duration = models.PositiveIntegerField(default=0)
    total_calories = models.PositiveIntegerField(default=0)
    workout_gap_days = models.PositiveIntegerField(default=0)
    alerts = models.JSONField(default=dict, help_text="Store workout alerts and recommendations")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-analysis_date']
        unique_together = ['user', 'analysis_date']
    
    def __str__(self):
        return f"{self.user.username} - Analysis for {self.analysis_date}"
    
    @classmethod
    def analyze_workout_gaps(cls, user, analysis_date=None):
        """Analyze workout gaps and generate alerts"""
        if analysis_date is None:
            analysis_date = timezone.now().date()
        
        workouts = Workout.objects.filter(user=user, date__lte=analysis_date).order_by('-date')
        
        if not workouts:
            return {
                'total_workouts': 0,
                'total_duration': 0,
                'total_calories': 0,
                'workout_gap_days': 0,
                'alerts': {
                    'no_workouts': 'You haven\'t logged any workouts yet. Start your fitness journey today!',
                    'recommendation': 'Begin with light workouts and gradually increase intensity.'
                }
            }
        
        # Calculate totals
        total_workouts = workouts.count()
        total_duration = sum(w.duration_minutes for w in workouts)
        total_calories = sum(w.calories_burned for w in workouts)
        
        # Find workout gaps
        alerts = {}
        workout_gap_days = 0
        
        # Get most recent workout date
        most_recent_workout = workouts.first()
        if most_recent_workout:
            workout_gap_days = (analysis_date - most_recent_workout.date).days
            
            # Only check for 3-day gap alert
            if workout_gap_days >= 3:
                alerts['three_day_gap'] = "You missed workouts for 3 days! Time to get back on track."
        
        if total_workouts > 1:
            # No other alerts - only 3-day gap alert
            pass
        
        # No performance or frequency alerts - only 3-day gap alert
        
        return {
            'total_workouts': total_workouts,
            'total_duration': total_duration,
            'total_calories': total_calories,
            'workout_gap_days': workout_gap_days,
            'alerts': alerts
        }
