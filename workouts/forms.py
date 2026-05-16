from django import forms
from django.utils import timezone
from .models import Workout


class WorkoutForm(forms.ModelForm):
    class Meta:
        model = Workout
        fields = ['title', 'workout_type', 'description', 'duration_minutes', 
                 'calories_burned', 'intensity', 'date']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter workout title'
            }),
            'workout_type': forms.Select(attrs={
                'class': 'form-control'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Describe your workout (optional)'
            }),
            'duration_minutes': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Duration in minutes',
                'min': '1',
                'max': '300'
            }),
            'calories_burned': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Estimated calories burned',
                'min': '0',
                'max': '2000'
            }),
            'intensity': forms.Select(attrs={
                'class': 'form-control'
            }),
            'date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set default date to today
        if not self.initial.get('date'):
            self.initial['date'] = timezone.now().date()
        
        # Add help text
        self.fields['title'].help_text = "Give your workout a descriptive name"
        self.fields['workout_type'].help_text = "Select the type of workout"
        self.fields['duration_minutes'].help_text = "How long did you work out?"
        self.fields['calories_burned'].help_text = "Estimated calories burned (optional)"
        self.fields['intensity'].help_text = "How intense was your workout?"
        self.fields['date'].help_text = "When did you do this workout?"
    
    def clean_duration_minutes(self):
        duration = self.cleaned_data.get('duration_minutes')
        if duration and duration < 1:
            raise forms.ValidationError("Duration must be at least 1 minute.")
        if duration and duration > 300:
            raise forms.ValidationError("Duration cannot exceed 300 minutes (5 hours).")
        return duration
    
    def clean_calories_burned(self):
        calories = self.cleaned_data.get('calories_burned')
        if calories and calories < 0:
            raise forms.ValidationError("Calories cannot be negative.")
        if calories and calories > 2000:
            raise forms.ValidationError("Calories burned seems too high. Please verify.")
        return calories
    
    def clean_date(self):
        date = self.cleaned_data.get('date')
        if date and date > timezone.now().date():
            raise forms.ValidationError("Workout date cannot be in the future.")
        return date


class WorkoutFilterForm(forms.Form):
    """Form for filtering workout history"""
    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        help_text="Filter workouts from this date"
    )
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        help_text="Filter workouts until this date"
    )
    workout_type = forms.ChoiceField(
        choices=[('', 'All Types')] + Workout.WORKOUT_TYPES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    intensity = forms.ChoiceField(
        choices=[('', 'All Intensities')] + Workout.INTENSITY_LEVELS,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set default date range (last 30 days)
        if not self.initial.get('start_date'):
            self.initial['start_date'] = timezone.now().date() - timezone.timedelta(days=30)
        if not self.initial.get('end_date'):
            self.initial['end_date'] = timezone.now().date()
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError("Start date cannot be after end date.")
        
        return cleaned_data
