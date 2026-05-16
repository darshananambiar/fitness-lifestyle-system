from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    FITNESS_GOALS = [
        ('weight_loss', 'Weight Loss'),
        ('muscle_gain', 'Muscle Gain'),
        ('maintenance', 'Maintenance'),
        ('endurance', 'Endurance'),
        ('strength', 'Strength'),
    ]
    
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
        ('prefer_not_to_say', 'Prefer not to say'),
    ]
    
    email = models.EmailField(unique=True)
    gender = models.CharField(max_length=20, choices=GENDER_CHOICES, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    height = models.FloatField(null=True, blank=True, help_text="Height in cm")
    weight = models.FloatField(null=True, blank=True, help_text="Weight in kg")
    fitness_goal = models.CharField(max_length=20, choices=FITNESS_GOALS, default='maintenance')
    bio = models.TextField(max_length=500, blank=True)
    profile_picture_url = models.URLField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']
    
    def __str__(self):
        return self.username
    
    @property
    def bmi(self):
        if self.height and self.weight:
            height_m = self.height / 100
            return round(self.weight / (height_m ** 2), 2)
        return None
    
    @property
    def bmi_warning(self):
        bmi = self.bmi
        if bmi is None:
            return None
        if bmi < 18.5:
            return "Underweight"
        elif 18.5 <= bmi < 24.9:
            return "Normal"
        elif 25 <= bmi < 29.9:
            return "Overweight - Please control diet"
        else:
            return "Obese - High health risk"
    
    @property
    def protein_per_day_warning(self):
        """Calculate recommended protein intake based on body weight and fitness goal"""
        if not self.weight:
            return None
        
        # Protein requirements in grams per kg of body weight
        protein_requirements = {
            'weight_loss': 2.2,  # Higher protein for weight loss to preserve muscle
            'muscle_gain': 2.5,   # Higher protein for muscle building
            'maintenance': 1.6,   # Standard maintenance
            'endurance': 1.8,     # Higher for endurance athletes
            'strength': 2.2,      # Higher for strength training
        }
        
        multiplier = protein_requirements.get(self.fitness_goal, 1.6)
        recommended_protein = round(self.weight * multiplier, 1)
        
        return {
            'recommended_grams': recommended_protein,
            'goal': self.get_fitness_goal_display(),
            'weight_kg': self.weight
        }
    
    @property
    def weight_change_warning(self):
        """Generate weight change warnings based on fitness goal"""
        if not self.weight or not self.fitness_goal:
            return None
        
        # This would ideally compare with previous weight records
        # For now, we'll provide goal-based weight guidance
        warnings = []
        
        if self.fitness_goal == 'weight_loss':
            warnings.append({
                'type': 'info',
                'message': f'Current weight: {self.weight}kg. Aim for 0.5-1kg loss per week for healthy weight loss.'
            })
        elif self.fitness_goal == 'muscle_gain':
            warnings.append({
                'type': 'success',
                'message': f'Current weight: {self.weight}kg. Focus on progressive training and adequate protein for muscle gain.'
            })
        elif self.fitness_goal == 'maintenance':
            warnings.append({
                'type': 'info',
                'message': f'Current weight: {self.weight}kg. Maintain consistent exercise and balanced nutrition.'
            })
        
        return warnings
