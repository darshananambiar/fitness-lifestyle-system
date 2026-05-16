from django import forms
from django.contrib.auth import get_user_model
from .models import NutritionProfile, DailyNutrition, UserSupplement, Supplement, Meal, MealItem

User = get_user_model()


class NutritionProfileForm(forms.ModelForm):
    class Meta:
        model = NutritionProfile
        fields = ['activity_level', 'dietary_preferences', 'allergies', 'medical_conditions']
        widgets = {
            'activity_level': forms.Select(attrs={'class': 'form-control'}),
            'dietary_preferences': forms.Select(attrs={'class': 'form-control'}),
            'allergies': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'List any food allergies (e.g., nuts, dairy, gluten)'}),
            'medical_conditions': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Any medical conditions affecting diet (e.g., diabetes, hypertension)'}),
        }


class DailyNutritionForm(forms.ModelForm):
    class Meta:
        model = DailyNutrition
        fields = ['date', 'calories_consumed', 'protein_consumed', 'carbs_consumed', 
                 'fat_consumed', 'water_consumed', 'fiber_consumed', 'sugar_consumed', 'sodium_consumed']
        widgets = {
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'calories_consumed': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Total calories'}),
            'protein_consumed': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'Protein (g)'}),
            'carbs_consumed': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'Carbohydrates (g)'}),
            'fat_consumed': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'Fat (g)'}),
            'water_consumed': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'placeholder': 'Water (ml)'}),
            'fiber_consumed': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'Fiber (g)'}),
            'sugar_consumed': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'Sugar (g)'}),
            'sodium_consumed': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'placeholder': 'Sodium (mg)'}),
        }


class UserSupplementForm(forms.ModelForm):
    class Meta:
        model = UserSupplement
        fields = ['supplement', 'dosage_taken', 'date', 'time_taken', 'notes']
        widgets = {
            'supplement': forms.Select(attrs={'class': 'form-control'}),
            'dosage_taken': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'Dosage taken'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'time_taken': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Notes (optional)'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['supplement'].queryset = Supplement.objects.all()


class SupplementForm(forms.ModelForm):
    class Meta:
        model = Supplement
        fields = ['name', 'description', 'recommended_dosage_min', 'recommended_dosage_max', 
                 'dosage_unit', 'max_daily_limit', 'warnings', 'common_side_effects']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'recommended_dosage_min': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'recommended_dosage_max': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'dosage_unit': forms.Select(attrs={'class': 'form-control'}),
            'max_daily_limit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'warnings': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'common_side_effects': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class MealForm(forms.ModelForm):
    class Meta:
        model = Meal
        fields = ['name', 'meal_type', 'date', 'notes']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Meal name (e.g., "Chicken Salad")'}),
            'meal_type': forms.Select(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional notes about this meal'}),
        }


class MealItemForm(forms.ModelForm):
    class Meta:
        model = MealItem
        fields = ['food_name', 'quantity', 'unit', 'calories', 'protein', 'carbs', 'fat']
        widgets = {
            'food_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Food item name (e.g., "Chicken breast")'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'Quantity'}),
            'unit': forms.Select(attrs={'class': 'form-control'}),
            'calories': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Calories'}),
            'protein': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'Protein (g)'}),
            'carbs': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'Carbs (g)'}),
            'fat': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'Fat (g)'}),
        }


MealItemFormSet = forms.inlineformset_factory(
    Meal, 
    MealItem, 
    form=MealItemForm, 
    extra=3,  # Show 3 empty forms by default
    can_delete=True,
    min_num=1,
    validate_min=True
)
