from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import date, timedelta

User = get_user_model()


class NutritionProfile(models.Model):
    """User's nutrition profile for calculating personalized recommendations"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='nutrition_profile')
    activity_level = models.CharField(
        max_length=20,
        choices=[
            ('sedentary', 'Sedentary (little or no exercise)'),
            ('light', 'Lightly active (1-3 days/week)'),
            ('moderate', 'Moderately active (3-5 days/week)'),
            ('active', 'Very active (6-7 days/week)'),
            ('extra_active', 'Extra active (physical job)'),
        ],
        default='moderate'
    )
    dietary_preferences = models.CharField(
        max_length=20,
        choices=[
            ('omnivore', 'Omnivore'),
            ('vegetarian', 'Vegetarian'),
            ('vegan', 'Vegan'),
            ('keto', 'Ketogenic'),
            ('paleo', 'Paleo'),
            ('mediterranean', 'Mediterranean'),
        ],
        default='omnivore'
    )
    allergies = models.TextField(blank=True, help_text="List any food allergies")
    medical_conditions = models.TextField(blank=True, help_text="Any medical conditions affecting diet")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - Nutrition Profile"
    
    @property
    def bmr(self):
        """Calculate Basal Metabolic Rate using Mifflin-St Jeor Equation"""
        user = self.user
        if not user.weight or not user.height or not user.date_of_birth:
            return None
        
        # Calculate age
        today = date.today()
        age = today.year - user.date_of_birth.year - ((today.month, today.day) < (user.date_of_birth.month, user.date_of_birth.day))
        
        # Mifflin-St Jeor Equation
        if user.gender == 'male':
            bmr = (10 * user.weight) + (6.25 * user.height) - (5 * age) + 5
        elif user.gender == 'female':
            bmr = (10 * user.weight) + (6.25 * user.height) - (5 * age) - 161
        else:
            # Use average for other/unknown
            bmr = (10 * user.weight) + (6.25 * user.height) - (5 * age) - 78
        
        return round(bmr, 0)
    
    @property
    def daily_calorie_needs(self):
        """Calculate total daily calorie needs based on activity level"""
        bmr = self.bmr
        if not bmr:
            return None
        
        activity_multipliers = {
            'sedentary': 1.2,
            'light': 1.375,
            'moderate': 1.55,
            'active': 1.725,
            'extra_active': 1.9
        }
        
        multiplier = activity_multipliers.get(self.activity_level, 1.55)
        
        # Adjust based on fitness goal
        user = self.user
        if user.fitness_goal == 'weight_loss':
            return round(bmr * multiplier * 0.85, 0)  # 15% deficit
        elif user.fitness_goal == 'muscle_gain':
            return round(bmr * multiplier * 1.15, 0)  # 15% surplus
        else:
            return round(bmr * multiplier, 0)  # Maintenance
    
    @property
    def macro_recommendations(self):
        """Calculate macronutrient recommendations in grams"""
        calories = self.daily_calorie_needs
        if not calories:
            return None
        
        user = self.user
        
        # Macro ratios based on fitness goal
        if user.fitness_goal == 'muscle_gain':
            protein_ratio = 0.30  # 30%
            carb_ratio = 0.40     # 40%
            fat_ratio = 0.30      # 30%
        elif user.fitness_goal == 'weight_loss':
            protein_ratio = 0.35  # 35%
            carb_ratio = 0.35     # 35%
            fat_ratio = 0.30      # 30%
        else:  # maintenance
            protein_ratio = 0.25  # 25%
            carb_ratio = 0.45     # 45%
            fat_ratio = 0.30      # 30%
        
        protein_calories = calories * protein_ratio
        carb_calories = calories * carb_ratio
        fat_calories = calories * fat_ratio
        
        return {
            'protein': round(protein_calories / 4, 1),  # 4 calories per gram
            'carbs': round(carb_calories / 4, 1),      # 4 calories per gram
            'fat': round(fat_calories / 9, 1),         # 9 calories per gram
            'total_calories': calories
        }
    
    @property
    def water_intake_recommendation(self):
        """Calculate daily water intake recommendation"""
        user = self.user
        if not user.weight:
            return None
        
        # Base recommendation: 30-35ml per kg of body weight
        base_water = user.weight * 33  # ml
        
        # Adjust for activity level
        activity_adjustments = {
            'sedentary': 0.9,
            'light': 1.0,
            'moderate': 1.1,
            'active': 1.2,
            'extra_active': 1.3
        }
        
        multiplier = activity_adjustments.get(self.activity_level, 1.0)
        total_water = base_water * multiplier
        
        # Add 500ml for each hour of intense exercise (simplified)
        # This would ideally be tracked from workout data
        
        return round(total_water, 0)  # in ml


class DailyNutrition(models.Model):
    """Daily nutrition tracking for users"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='daily_nutrition')
    date = models.DateField(default=timezone.now)
    calories_consumed = models.PositiveIntegerField(default=0)
    protein_consumed = models.FloatField(default=0, help_text="Protein in grams")
    carbs_consumed = models.FloatField(default=0, help_text="Carbohydrates in grams")
    fat_consumed = models.FloatField(default=0, help_text="Fat in grams")
    water_consumed = models.FloatField(default=0, help_text="Water in ml")
    fiber_consumed = models.FloatField(default=0, help_text="Fiber in grams")
    sugar_consumed = models.FloatField(default=0, help_text="Sugar in grams")
    sodium_consumed = models.FloatField(default=0, help_text="Sodium in mg")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['user', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.user.username} - {self.date}"
    
    @property
    def nutrition_alerts(self):
        """Generate nutrition alerts based on daily intake"""
        alerts = []
        
        try:
            profile = self.user.nutrition_profile
        except NutritionProfile.DoesNotExist:
            return ['No nutrition profile found. Please complete your nutrition profile.']
        
        # Calorie alerts
        calorie_needs = profile.daily_calorie_needs
        if calorie_needs:
            calorie_percentage = (self.calories_consumed / calorie_needs) * 100
            
            if calorie_percentage > 120:
                alerts.append({
                    'type': 'danger',
                    'message': f'Calorie intake is {calorie_percentage:.0f}% of recommended. Consider reducing intake.',
                    'category': 'calories'
                })
            elif calorie_percentage < 70:
                alerts.append({
                    'type': 'warning',
                    'message': f'Calorie intake is only {calorie_percentage:.0f}% of recommended. You may need more energy.',
                    'category': 'calories'
                })
        
        # Protein alerts
        macros = profile.macro_recommendations
        if macros and macros['protein']:
            protein_percentage = (self.protein_consumed / macros['protein']) * 100
            
            if protein_percentage < 60:
                alerts.append({
                    'type': 'warning',
                    'message': f'Protein intake is only {protein_percentage:.0f}% of recommended. Consider increasing protein.',
                    'category': 'protein'
                })
            elif protein_percentage > 150:
                alerts.append({
                    'type': 'info',
                    'message': f'Protein intake is {protein_percentage:.0f}% of recommended. High protein intake detected.',
                    'category': 'protein'
                })
        
        # Water alerts
        water_needs = profile.water_intake_recommendation
        if water_needs:
            water_percentage = (self.water_consumed / water_needs) * 100
            
            if water_percentage < 60:
                alerts.append({
                    'type': 'warning',
                    'message': f'Water intake is only {water_percentage:.0f}% of recommended. Stay hydrated!',
                    'category': 'hydration'
                })
        
        # Sodium alerts (WHO recommendation: <2000mg per day)
        if self.sodium_consumed > 2300:
            alerts.append({
                'type': 'danger',
                'message': f'Sodium intake ({self.sodium_consumed}mg) exceeds recommended limit (2300mg). Reduce salt intake.',
                'category': 'sodium'
            })
        
        # Sugar alerts (WHO recommendation: <25g per day)
        if self.sugar_consumed > 25:
            alerts.append({
                'type': 'warning',
                'message': f'Sugar intake ({self.sugar_consumed}g) exceeds recommended limit (25g). Reduce sugar consumption.',
                'category': 'sugar'
            })
        
        # Fiber alerts (recommendation: 25-30g per day)
        if self.fiber_consumed < 20:
            alerts.append({
                'type': 'info',
                'message': f'Fiber intake ({self.fiber_consumed}g) is below recommended (25-30g). Add more fruits, vegetables, and whole grains.',
                'category': 'fiber'
            })
        
        return alerts


class Supplement(models.Model):
    """Supplement information and dosage limits"""
    name = models.CharField(max_length=100)
    description = models.TextField()
    recommended_dosage_min = models.FloatField(help_text="Minimum recommended dosage")
    recommended_dosage_max = models.FloatField(help_text="Maximum recommended dosage")
    dosage_unit = models.CharField(max_length=20, choices=[
        ('mg', 'Milligrams (mg)'),
        ('g', 'Grams (g)'),
        ('mcg', 'Micrograms (mcg)'),
        ('iu', 'International Units (IU)'),
        ('tablet', 'Tablets'),
        ('capsule', 'Capsules'),
        ('scoop', 'Scoops'),
    ])
    max_daily_limit = models.FloatField(help_text="Maximum safe daily limit")
    warnings = models.TextField(blank=True, help_text="Safety warnings and precautions")
    common_side_effects = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.name} ({self.recommended_dosage_min}-{self.recommended_dosage_max} {self.dosage_unit})"
    
    class Meta:
        ordering = ['name']


class UserSupplement(models.Model):
    """User's supplement intake tracking"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='supplement_intake')
    supplement = models.ForeignKey(Supplement, on_delete=models.CASCADE)
    dosage_taken = models.FloatField()
    date = models.DateField(default=timezone.now)
    time_taken = models.TimeField(default=timezone.now)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'supplement', 'date', 'time_taken']
        ordering = ['-date', '-time_taken']
    
    def __str__(self):
        return f"{self.user.username} - {self.supplement.name} - {self.date}"
    
    @property
    def dosage_alerts(self):
        """Generate alerts for supplement dosage"""
        alerts = []
        
        # Check against recommended dosage
        if self.dosage_taken < self.supplement.recommended_dosage_min:
            alerts.append({
                'type': 'info',
                'message': f'Dosage ({self.dosage_taken} {self.supplement.dosage_unit}) is below recommended minimum ({self.supplement.recommended_dosage_min} {self.supplement.dosage_unit}).',
                'category': 'dosage_low'
            })
        
        # Check against maximum safe limit
        if self.dosage_taken > self.supplement.max_daily_limit:
            alerts.append({
                'type': 'danger',
                'message': f'Dosage ({self.dosage_taken} {self.supplement.dosage_unit}) exceeds safe daily limit ({self.supplement.max_daily_limit} {self.supplement.dosage_unit}).',
                'category': 'dosage_exceeded'
            })
        elif self.dosage_taken > self.supplement.recommended_dosage_max:
            alerts.append({
                'type': 'warning',
                'message': f'Dosage ({self.dosage_taken} {self.supplement.dosage_unit}) exceeds recommended maximum ({self.supplement.recommended_dosage_max} {self.supplement.dosage_unit}).',
                'category': 'dosage_high'
            })
        
        return alerts


class NutritionAlert(models.Model):
    """Generated nutrition alerts for users"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='nutrition_alerts')
    alert_type = models.CharField(max_length=20, choices=[
        ('danger', 'Danger'),
        ('warning', 'Warning'),
        ('info', 'Info'),
    ])
    category = models.CharField(max_length=50, choices=[
        ('calories', 'Calories'),
        ('protein', 'Protein'),
        ('hydration', 'Hydration'),
        ('sodium', 'Sodium'),
        ('sugar', 'Sugar'),
        ('fiber', 'Fiber'),
        ('dosage_exceeded', 'Supplement Dosage Exceeded'),
        ('dosage_high', 'High Supplement Dosage'),
        ('dosage_low', 'Low Supplement Dosage'),
        ('allergy', 'Food Allergy'),
    ])
    message = models.TextField()
    date = models.DateField(default=timezone.now)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date', '-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.category} - {self.date}"


class Meal(models.Model):
    """User meals for tracking individual food items"""
    MEAL_TYPES = [
        ('breakfast', 'Breakfast'),
        ('lunch', 'Lunch'),
        ('dinner', 'Dinner'),
        ('snack', 'Snack'),
        ('other', 'Other'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='meals')
    name = models.CharField(max_length=200)
    meal_type = models.CharField(max_length=20, choices=MEAL_TYPES, default='other')
    date = models.DateField(default=timezone.now)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date', '-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.name} ({self.get_meal_type_display()}) - {self.date}"
    
    @property
    def total_calories(self):
        """Calculate total calories for this meal"""
        return sum(item.calories for item in self.meal_items.all())
    
    @property
    def meal_items_list(self):
        """Get list of food item names for allergy checking"""
        return [item.food_name for item in self.meal_items.all()]


class MealItem(models.Model):
    """Individual food items within a meal"""
    meal = models.ForeignKey(Meal, on_delete=models.CASCADE, related_name='meal_items')
    food_name = models.CharField(max_length=100)
    quantity = models.FloatField(help_text="Quantity consumed")
    unit = models.CharField(max_length=20, choices=[
        ('g', 'Grams'),
        ('kg', 'Kilograms'),
        ('ml', 'Milliliters'),
        ('l', 'Liters'),
        ('cup', 'Cups'),
        ('tbsp', 'Tablespoons'),
        ('tsp', 'Teaspoons'),
        ('piece', 'Pieces'),
        ('serving', 'Servings'),
    ], default='serving')
    calories = models.PositiveIntegerField(default=0, help_text="Calories for this quantity")
    protein = models.FloatField(default=0, help_text="Protein in grams")
    carbs = models.FloatField(default=0, help_text="Carbohydrates in grams")
    fat = models.FloatField(default=0, help_text="Fat in grams")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['food_name']
    
    def __str__(self):
        return f"{self.food_name} ({self.quantity} {self.unit})"
