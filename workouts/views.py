from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count, Avg
from django.utils import timezone
from django.http import JsonResponse
from datetime import timedelta, date
from .models import Workout, WorkoutStreak, WorkoutAnalysis
from .forms import WorkoutForm, WorkoutFilterForm


@login_required
def workout_dashboard(request):
    """Main workout dashboard with statistics and analysis"""
    user = request.user
    
    # Get recent workouts
    recent_workouts = Workout.objects.filter(user=user)[:5]
    
    # Get workout statistics
    workouts = Workout.objects.filter(user=user)
    total_workouts = workouts.count()
    total_duration = workouts.aggregate(Sum('duration_minutes'))['duration_minutes__sum'] or 0
    total_calories = workouts.aggregate(Sum('calories_burned'))['calories_burned__sum'] or 0
    
    # Get or create workout streak
    streak, created = WorkoutStreak.objects.get_or_create(user=user)
    
    # Get workout analysis
    analysis_data = WorkoutAnalysis.analyze_workout_gaps(user)
    alerts = analysis_data.get('alerts', {})
    
    # Get workout streak info
    streak_info = {
        'current_streak': streak.current_streak,
        'longest_streak': streak.longest_streak,
        'last_workout_date': streak.last_workout_date
    }
    
    # Get BMI and protein warnings
    bmi_warning = user.bmi_warning
    protein_warning = user.protein_per_day_warning
    weight_warnings = user.weight_change_warning
    
    # Get nutrition alerts
    try:
        from nutrition.models import NutritionAlert
        nutrition_alerts = NutritionAlert.objects.filter(user=user, is_read=False)[:3]
    except:
        nutrition_alerts = []
    
    context = {
        'recent_workouts': recent_workouts,
        'total_workouts': total_workouts,
        'total_duration': total_duration,
        'total_calories': total_calories,
        'streak_info': streak_info,
        'alerts': alerts,
        'workout_gap_days': analysis_data.get('workout_gap_days', 0),
        'bmi_warning': bmi_warning,
        'protein_warning': protein_warning,
        'weight_warnings': weight_warnings,
        'nutrition_alerts': nutrition_alerts,
        'user_bmi': user.bmi,
    }
    
    return render(request, 'workouts/dashboard.html', context)


@login_required
def add_workout(request):
    """Add a new workout"""
    if request.method == 'POST':
        form = WorkoutForm(request.POST)
        if form.is_valid():
            workout = form.save(commit=False)
            workout.user = request.user
            workout.save()
            
            # Update workout streak
            streak, created = WorkoutStreak.objects.get_or_create(user=request.user)
            streak.update_streak(workout.date)
            
            # Update workout analysis
            analysis_data = WorkoutAnalysis.analyze_workout_gaps(request.user)
            WorkoutAnalysis.objects.update_or_create(
                user=request.user,
                analysis_date=timezone.now().date(),
                defaults=analysis_data
            )
            
            messages.success(request, f'Workout "{workout.title}" added successfully!')
            return redirect('workouts:dashboard')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = WorkoutForm()
    
    return render(request, 'workouts/add_workout.html', {'form': form})


@login_required
def edit_workout(request, workout_id):
    """Edit an existing workout - admin only"""
    # Check if user is admin (superuser or staff)
    if not request.user.is_superuser and not request.user.is_staff:
        messages.error(request, 'You do not have permission to edit workouts. Only administrators can edit workouts.')
        return redirect('workouts:history')
    
    workout = get_object_or_404(Workout, id=workout_id)
    
    if request.method == 'POST':
        form = WorkoutForm(request.POST, instance=workout)
        if form.is_valid():
            form.save()
            
            # Recalculate streak and analysis for the workout owner
            workout_owner = workout.user
            streak, created = WorkoutStreak.objects.get_or_create(user=workout_owner)
            # Recalculate streak from scratch
            workouts = Workout.objects.filter(user=workout_owner).order_by('date')
            streak.current_streak = 0
            streak.longest_streak = 0
            streak.last_workout_date = None
            
            for w in workouts:
                streak.update_streak(w.date)
            
            messages.success(request, f'Workout "{workout.title}" updated successfully!')
            return redirect('workouts:history')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = WorkoutForm(instance=workout)
    
    return render(request, 'workouts/edit_workout.html', {'form': form, 'workout': workout})


@login_required
def delete_workout(request, workout_id):
    """Delete a workout - admin only"""
    # Check if user is admin (superuser or staff)
    if not request.user.is_superuser and not request.user.is_staff:
        messages.error(request, 'You do not have permission to delete workouts. Only administrators can delete workouts.')
        return redirect('workouts:history')
    
    workout = get_object_or_404(Workout, id=workout_id)
    
    if request.method == 'POST':
        workout_title = workout.title
        workout.delete()
        
        # Recalculate streak and analysis for the workout owner
        workout_owner = workout.user
        streak, created = WorkoutStreak.objects.get_or_create(user=workout_owner)
        workouts = Workout.objects.filter(user=workout_owner).order_by('date')
        
        if workouts.exists():
            streak.current_streak = 0
            streak.longest_streak = 0
            streak.last_workout_date = None
            
            for w in workouts:
                streak.update_streak(w.date)
        else:
            streak.current_streak = 0
            streak.longest_streak = 0
            streak.last_workout_date = None
            streak.save()
        
        messages.success(request, f'Workout "{workout_title}" deleted successfully!')
        return redirect('workouts:history')
    
    return render(request, 'workouts/delete_workout.html', {'workout': workout})


@login_required
def workout_history(request):
    """View workout history with filtering"""
    user = request.user
    workouts = Workout.objects.filter(user=user)
    
    # Apply filters
    filter_form = WorkoutFilterForm(request.GET)
    if filter_form.is_valid():
        cleaned_data = filter_form.cleaned_data
        
        if cleaned_data.get('start_date'):
            workouts = workouts.filter(date__gte=cleaned_data['start_date'])
        if cleaned_data.get('end_date'):
            workouts = workouts.filter(date__lte=cleaned_data['end_date'])
        if cleaned_data.get('workout_type'):
            workouts = workouts.filter(workout_type=cleaned_data['workout_type'])
        if cleaned_data.get('intensity'):
            workouts = workouts.filter(intensity=cleaned_data['intensity'])
    
    # Order by date (most recent first)
    workouts = workouts.order_by('-date', '-created_at')
    
    # Calculate statistics for filtered workouts
    stats = {
        'total_workouts': workouts.count(),
        'total_duration': workouts.aggregate(Sum('duration_minutes'))['duration_minutes__sum'] or 0,
        'total_calories': workouts.aggregate(Sum('calories_burned'))['calories_burned__sum'] or 0,
        'avg_duration': workouts.aggregate(Avg('duration_minutes'))['duration_minutes__avg'] or 0,
        'avg_calories': workouts.aggregate(Avg('calories_burned'))['calories_burned__avg'] or 0,
    }
    
    context = {
        'workouts': workouts,
        'filter_form': filter_form,
        'stats': stats,
    }
    
    return render(request, 'workouts/history.html', context)


@login_required
def workout_detail(request, workout_id):
    """View detailed information about a specific workout"""
    workout = get_object_or_404(Workout, id=workout_id, user=request.user)
    
    # Get related workouts (same type, within 7 days)
    related_workouts = Workout.objects.filter(
        user=request.user,
        workout_type=workout.workout_type,
        date__range=[workout.date - timedelta(days=7), workout.date + timedelta(days=7)]
    ).exclude(id=workout.id)[:5]
    
    context = {
        'workout': workout,
        'related_workouts': related_workouts,
    }
    
    return render(request, 'workouts/detail.html', context)


@login_required
def workout_analytics(request):
    """Detailed workout analytics and insights"""
    user = request.user
    workouts = Workout.objects.filter(user=user)
    
    if not workouts.exists():
        messages.info(request, 'No workout data available for analysis.')
        return redirect('workouts:add_workout')
    
    # Time-based analysis
    today = timezone.now().date()
    last_7_days = workouts.filter(date__gte=today - timedelta(days=7))
    last_30_days = workouts.filter(date__gte=today - timedelta(days=30))
    last_90_days = workouts.filter(date__gte=today - timedelta(days=90))
    
    # Workout type distribution
    type_stats = {}
    for workout_type, label in Workout.WORKOUT_TYPES:
        count = workouts.filter(workout_type=workout_type).count()
        if count > 0:
            type_stats[label] = {
                'count': count,
                'percentage': round((count / workouts.count()) * 100, 1)
            }
    
    # Intensity distribution
    intensity_stats = {}
    for intensity, label in Workout.INTENSITY_LEVELS:
        count = workouts.filter(intensity=intensity).count()
        if count > 0:
            intensity_stats[label] = {
                'count': count,
                'percentage': round((count / workouts.count()) * 100, 1)
            }
    
    # Monthly progress
    monthly_stats = []
    for i in range(6):
        month_start = (today.replace(day=1) - timedelta(days=i*30)).replace(day=1)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        
        month_workouts = workouts.filter(date__range=[month_start, month_end])
        monthly_stats.append({
            'month': month_start.strftime('%B %Y'),
            'workouts': month_workouts.count(),
            'duration': month_workouts.aggregate(Sum('duration_minutes'))['duration_minutes__sum'] or 0,
            'calories': month_workouts.aggregate(Sum('calories_burned'))['calories_burned__sum'] or 0,
        })
    
    # Get workout analysis
    analysis_data = WorkoutAnalysis.analyze_workout_gaps(user)
    
    # Calculate aggregates in view to avoid template issues
    last_7_days_duration = last_7_days.aggregate(Sum('duration_minutes'))['duration_minutes__sum'] or 0
    last_30_days_duration = last_30_days.aggregate(Sum('duration_minutes'))['duration_minutes__sum'] or 0
    last_90_days_duration = last_90_days.aggregate(Sum('duration_minutes'))['duration_minutes__sum'] or 0
    
    # Overall statistics
    total_duration = workouts.aggregate(Sum('duration_minutes'))['duration_minutes__sum'] or 0
    total_calories = workouts.aggregate(Sum('calories_burned'))['calories_burned__sum'] or 0
    avg_duration = workouts.aggregate(Avg('duration_minutes'))['duration_minutes__avg'] or 0
    
    context = {
        'workouts': workouts,
        'last_7_days': last_7_days,
        'last_30_days': last_30_days,
        'last_90_days': last_90_days,
        'type_stats': type_stats,
        'intensity_stats': intensity_stats,
        'monthly_stats': monthly_stats,
        'analysis_data': analysis_data,
        'last_7_days_duration': last_7_days_duration,
        'last_30_days_duration': last_30_days_duration,
        'last_90_days_duration': last_90_days_duration,
        'total_duration': total_duration,
        'total_calories': total_calories,
        'avg_duration': avg_duration,
    }
    
    return render(request, 'workouts/analytics.html', context)
