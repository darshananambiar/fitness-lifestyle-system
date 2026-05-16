from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Avg
from django.utils import timezone
from django.http import JsonResponse
from datetime import date, timedelta
from .models import NutritionProfile, DailyNutrition, UserSupplement, Supplement, NutritionAlert, Meal, MealItem
from .forms import NutritionProfileForm, DailyNutritionForm, UserSupplementForm, SupplementForm, MealForm, MealItemFormSet
from .utils import check_food_allergy, generate_allergy_alerts


@login_required
def nutrition_dashboard(request):
    """Main nutrition dashboard with alerts and recommendations"""
    user = request.user
    
    # Get or create nutrition profile
    try:
        profile = user.nutrition_profile
    except NutritionProfile.DoesNotExist:
        profile = None
    
    # Get today's nutrition data
    today = date.today()
    try:
        daily_nutrition = DailyNutrition.objects.get(user=user, date=today)
    except DailyNutrition.DoesNotExist:
        daily_nutrition = None
    
    # Get recent nutrition alerts
    recent_alerts = NutritionAlert.objects.filter(user=user, is_read=False)[:5]
    
    # Get supplement intake for today
    today_supplements = UserSupplement.objects.filter(user=user, date=today)
    
    # Get today's meals
    today_meals = Meal.objects.filter(user=user, date=today)
    
    # Calculate weekly averages
    week_ago = today - timedelta(days=7)
    weekly_nutrition = DailyNutrition.objects.filter(user=user, date__gte=week_ago)
    
    weekly_stats = {}
    if weekly_nutrition.exists():
        weekly_stats = {
            'avg_calories': weekly_nutrition.aggregate(Avg('calories_consumed'))['calories_consumed__avg'] or 0,
            'avg_protein': weekly_nutrition.aggregate(Avg('protein_consumed'))['protein_consumed__avg'] or 0,
            'avg_water': weekly_nutrition.aggregate(Avg('water_consumed'))['water_consumed__avg'] or 0,
            'total_days': weekly_nutrition.count(),
        }
    
    context = {
        'profile': profile,
        'daily_nutrition': daily_nutrition,
        'recent_alerts': recent_alerts,
        'today_supplements': today_supplements,
        'today_meals': today_meals,
        'weekly_stats': weekly_stats,
    }
    
    return render(request, 'nutrition/dashboard.html', context)


@login_required
def create_nutrition_profile(request):
    """Create or update nutrition profile"""
    try:
        profile = request.user.nutrition_profile
    except NutritionProfile.DoesNotExist:
        profile = None
    
    if request.method == 'POST':
        form = NutritionProfileForm(request.POST, instance=profile)
        if form.is_valid():
            nutrition_profile = form.save(commit=False)
            nutrition_profile.user = request.user
            nutrition_profile.save()
            messages.success(request, 'Nutrition profile updated successfully!')
            return redirect('nutrition:dashboard')
    else:
        form = NutritionProfileForm(instance=profile)
    
    return render(request, 'nutrition/profile_form.html', {'form': form})


@login_required
def log_daily_nutrition(request):
    """Log daily nutrition intake"""
    today = date.today()
    
    try:
        daily_nutrition = DailyNutrition.objects.get(user=request.user, date=today)
    except DailyNutrition.DoesNotExist:
        daily_nutrition = None
    
    if request.method == 'POST':
        form = DailyNutritionForm(request.POST, instance=daily_nutrition)
        if form.is_valid():
            nutrition = form.save(commit=False)
            nutrition.user = request.user
            nutrition.save()
            
            # Generate and save alerts
            generate_nutrition_alerts(nutrition)
            
            messages.success(request, 'Nutrition data logged successfully!')
            return redirect('nutrition:dashboard')
    else:
        form = DailyNutritionForm(instance=daily_nutrition)
        if daily_nutrition:
            form.fields['date'].initial = daily_nutrition.date
    
    return render(request, 'nutrition/daily_form.html', {'form': form})


@login_required
def log_supplement(request):
    """Log supplement intake"""
    if request.method == 'POST':
        form = UserSupplementForm(request.POST)
        if form.is_valid():
            supplement_intake = form.save(commit=False)
            supplement_intake.user = request.user
            supplement_intake.save()
            
            # Generate supplement alerts
            generate_supplement_alerts(supplement_intake)
            
            messages.success(request, 'Supplement intake logged successfully!')
            return redirect('nutrition:dashboard')
    else:
        form = UserSupplementForm()
        form.fields['date'].initial = date.today()
        form.fields['time_taken'].initial = timezone.now().time()
    
    return render(request, 'nutrition/supplement_form.html', {'form': form})


@login_required
def nutrition_history(request):
    """View nutrition history with filtering"""
    user = request.user
    daily_nutrition = DailyNutrition.objects.filter(user=user).order_by('-date')
    
    # Calculate statistics
    if daily_nutrition.exists():
        stats = {
            'total_days': daily_nutrition.count(),
            'avg_calories': daily_nutrition.aggregate(Avg('calories_consumed'))['calories_consumed__avg'] or 0,
            'avg_protein': daily_nutrition.aggregate(Avg('protein_consumed'))['protein_consumed__avg'] or 0,
            'avg_water': daily_nutrition.aggregate(Avg('water_consumed'))['water_consumed__avg'] or 0,
            'total_calories': daily_nutrition.aggregate(Sum('calories_consumed'))['calories_consumed__sum'] or 0,
        }
    else:
        stats = {}
    
    context = {
        'daily_nutrition': daily_nutrition,
        'stats': stats,
    }
    
    return render(request, 'nutrition/history.html', context)


@login_required
def supplement_list(request):
    """View available supplements and user's supplement history"""
    supplements = Supplement.objects.all()
    user_supplements = UserSupplement.objects.filter(user=request.user).order_by('-date', '-time_taken')[:10]
    
    context = {
        'supplements': supplements,
        'user_supplements': user_supplements,
    }
    
    return render(request, 'nutrition/supplements.html', context)


@login_required
def nutrition_alerts(request):
    """View all nutrition alerts"""
    alerts = NutritionAlert.objects.filter(user=request.user).order_by('-date', '-created_at')
    
    # Mark alerts as read
    if request.method == 'POST':
        alert_ids = request.POST.getlist('alert_ids')
        NutritionAlert.objects.filter(id__in=alert_ids, user=request.user).update(is_read=True)
        messages.success(request, f'{len(alert_ids)} alerts marked as read.')
        return redirect('nutrition:alerts')
    
    context = {
        'alerts': alerts,
        'unread_count': alerts.filter(is_read=False).count(),
    }
    
    return render(request, 'nutrition/alerts.html', context)


def generate_nutrition_alerts(daily_nutrition):
    """Generate nutrition alerts based on daily intake"""
    alerts = daily_nutrition.nutrition_alerts
    
    for alert_data in alerts:
        if isinstance(alert_data, str):  # Handle string alerts
            NutritionAlert.objects.create(
                user=daily_nutrition.user,
                alert_type='warning',
                category='general',
                message=alert_data,
                date=daily_nutrition.date
            )
        else:  # Handle dict alerts
            NutritionAlert.objects.create(
                user=daily_nutrition.user,
                alert_type=alert_data['type'],
                category=alert_data['category'],
                message=alert_data['message'],
                date=daily_nutrition.date
            )


def generate_supplement_alerts(supplement_intake):
    """Generate supplement dosage alerts"""
    alerts = supplement_intake.dosage_alerts
    
    for alert_data in alerts:
        NutritionAlert.objects.create(
            user=supplement_intake.user,
            alert_type=alert_data['type'],
            category=alert_data['category'],
            message=alert_data['message'],
            date=supplement_intake.date
        )


@login_required
def nutrition_recommendations(request):
    """View personalized nutrition recommendations"""
    user = request.user
    
    try:
        profile = user.nutrition_profile
        if not profile:
            messages.warning(request, 'Please complete your nutrition profile to see recommendations.')
            return redirect('nutrition:create_profile')
    except NutritionProfile.DoesNotExist:
        messages.warning(request, 'Please complete your nutrition profile to see recommendations.')
        return redirect('nutrition:create_profile')
    
    # Get recommendations
    bmr = profile.bmr
    daily_calories = profile.daily_calorie_needs
    macros = profile.macro_recommendations
    water_needs = profile.water_intake_recommendation
    
    # Calculate macro percentages and calories
    if macros:
        protein_calories = macros['protein'] * 4
        carbs_calories = macros['carbs'] * 4
        fat_calories = macros['fat'] * 9
        
        if macros['total_calories'] and macros['total_calories'] > 0:
            protein_percentage = round((protein_calories / macros['total_calories']) * 100)
            carbs_percentage = round((carbs_calories / macros['total_calories']) * 100)
            fat_percentage = round((fat_calories / macros['total_calories']) * 100)
        else:
            protein_percentage = carbs_percentage = fat_percentage = 0
    else:
        protein_calories = carbs_calories = fat_calories = 0
        protein_percentage = carbs_percentage = fat_percentage = 0
    
    # Add calculated values to macros dictionary
    if macros:
        macros['protein_calories'] = protein_calories
        macros['carbs_calories'] = carbs_calories
        macros['fat_calories'] = fat_calories
        macros['protein_percentage'] = f"{protein_percentage}%"
        macros['carbs_percentage'] = f"{carbs_percentage}%"
        macros['fat_percentage'] = f"{fat_percentage}%"
    
    context = {
        'profile': profile,
        'bmr': bmr,
        'daily_calories': daily_calories,
        'macros': macros,
        'water_needs': water_needs,
    }
    
    return render(request, 'nutrition/recommendations.html', context)


# Admin views for supplement management
@login_required
def supplement_management(request):
    """Manage supplements (admin only)"""
    if not request.user.is_superuser and not request.user.is_staff:
        messages.error(request, 'You do not have permission to manage supplements.')
        return redirect('nutrition:dashboard')
    
    if request.method == 'POST':
        form = SupplementForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Supplement added successfully!')
            return redirect('nutrition:supplement_management')
    else:
        form = SupplementForm()
    
    supplements = Supplement.objects.all()
    
    context = {
        'form': form,
        'supplements': supplements,
    }
    
    return render(request, 'nutrition/supplement_management.html', context)


@login_required
def create_meal(request):
    """Create a new meal with multiple food items"""
    if request.method == 'POST':
        form = MealForm(request.POST)
        formset = MealItemFormSet(request.POST)
        
        print(f"DEBUG: Form valid: {form.is_valid()}")
        print(f"DEBUG: Formset valid: {formset.is_valid()}")
        
        if form.is_valid() and formset.is_valid():
            # Save the meal
            meal = form.save(commit=False)
            meal.user = request.user
            meal.save()
            
            # Save meal items
            meal_items = formset.save(commit=False)
            print(f"DEBUG: Meal items to save: {len(meal_items)}")
            
            for item in meal_items:
                item.meal = meal
                item.save()
                print(f"DEBUG: Saved item: {item.food_name}")
            
            # Check for allergies and generate alerts
            allergy_alerts = generate_allergy_alerts(request.user, meal)
            print(f"DEBUG: Allergy alerts: {allergy_alerts}")
            
            if allergy_alerts:
                for alert in allergy_alerts:
                    messages.error(request, alert)
                # Stay on the same page to show alerts
                return redirect('nutrition:create_meal')
            else:
                messages.success(request, 'Meal logged successfully!')
                return redirect('nutrition:dashboard')
        else:
            # Print form errors for debugging
            print(f"DEBUG: Form errors: {form.errors}")
            print(f"DEBUG: Formset errors: {formset.errors}")
    else:
        form = MealForm()
        formset = MealItemFormSet()
        form.fields['date'].initial = date.today()
    
    context = {
        'form': form,
        'formset': formset,
        'title': 'Create Meal'
    }
    
    return render(request, 'nutrition/meal_form.html', context)


@login_required
def edit_meal(request, meal_id):
    """Edit an existing meal"""
    meal = get_object_or_404(Meal, id=meal_id, user=request.user)
    
    if request.method == 'POST':
        form = MealForm(request.POST, instance=meal)
        formset = MealItemFormSet(request.POST, instance=meal)
        
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            
            # Re-check for allergies after editing
            # Clear existing allergy alerts for this meal/date
            NutritionAlert.objects.filter(
                user=request.user, 
                category='allergy', 
                date=meal.date
            ).delete()
            
            # Generate new alerts
            allergy_alerts = generate_allergy_alerts(request.user, meal)
            
            if allergy_alerts:
                for alert in allergy_alerts:
                    messages.error(request, alert)
                # Stay on the same page to show alerts
                return redirect('nutrition:edit_meal', meal_id=meal_id)
            else:
                messages.success(request, 'Meal updated successfully!')
                return redirect('nutrition:meal_history')
    else:
        form = MealForm(instance=meal)
        formset = MealItemFormSet(instance=meal)
    
    context = {
        'form': form,
        'formset': formset,
        'meal': meal,
        'title': 'Edit Meal'
    }
    
    return render(request, 'nutrition/meal_form.html', context)


@login_required
def delete_meal(request, meal_id):
    """Delete a meal"""
    meal = get_object_or_404(Meal, id=meal_id, user=request.user)
    
    if request.method == 'POST':
        meal_date = meal.date
        meal.delete()
        
        # Clear allergy alerts for this meal/date
        NutritionAlert.objects.filter(
            user=request.user, 
            category='allergy', 
            date=meal_date
        ).delete()
        
        messages.success(request, 'Meal deleted successfully!')
        return redirect('nutrition:meal_history')
    
    context = {'meal': meal}
    return render(request, 'nutrition/meal_confirm_delete.html', context)


@login_required
def meal_history(request):
    """View meal history with filtering"""
    user = request.user
    meals = Meal.objects.filter(user=user).order_by('-date', '-created_at')
    
    # Calculate statistics
    if meals.exists():
        total_meals = meals.count()
        total_calories = sum(meal.total_calories for meal in meals)
        
        # Get meals from last 7 days
        week_ago = date.today() - timedelta(days=7)
        recent_meals = meals.filter(date__gte=week_ago)
        recent_calories = sum(meal.total_calories for meal in recent_meals)
        
        stats = {
            'total_meals': total_meals,
            'total_calories': total_calories,
            'recent_meals': recent_meals.count(),
            'recent_calories': recent_calories,
            'avg_calories_per_meal': total_calories / total_meals if total_meals > 0 else 0,
        }
    else:
        stats = {}
    
    context = {
        'meals': meals,
        'stats': stats,
    }
    
    return render(request, 'nutrition/meal_history.html', context)


@login_required
def check_allergies_ajax(request):
    """AJAX endpoint to check allergies for meal items"""
    if request.method == 'POST':
        meal_items = request.POST.getlist('meal_items[]')
        
        try:
            nutrition_profile = request.user.nutrition_profile
            allergies = nutrition_profile.allergies
        except:
            allergies = ''
        
        result = check_food_allergy(allergies, meal_items)
        
        return JsonResponse({'status': result})
    
    return JsonResponse({'error': 'Invalid request'}, status=400)
