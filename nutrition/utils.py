from django.utils import timezone
from .models import NutritionAlert


def check_food_allergy(user_allergies, meal_items):
    """
    Check if meal items contain any of the user's allergies.
    
    Args:
        user_allergies (str): Comma-separated list of user allergies
        meal_items (list): List of food item names to check
    
    Returns:
        str: Alert message if allergens found, "Safe to consume" if none
    """
    print(f"DEBUG: check_food_allergy called with allergies='{user_allergies}', items={meal_items}")
    
    if not user_allergies or not meal_items:
        print("DEBUG: No allergies or no meal items - returning safe")
        return "Safe to consume"
    
    # Parse and normalize allergies list
    allergy_list = [allergy.strip().lower() for allergy in user_allergies.split(',') if allergy.strip()]
    print(f"DEBUG: Parsed allergy list: {allergy_list}")
    
    if not allergy_list:
        print("DEBUG: Empty allergy list after parsing")
        return "Safe to consume"
    
    # Normalize meal items for comparison
    normalized_meal_items = [item.lower() for item in meal_items]
    print(f"DEBUG: Normalized meal items: {normalized_meal_items}")
    
    # Check for direct matches and partial matches
    found_allergens = []
    
    for allergy in allergy_list:
        for item in normalized_meal_items:
            # Direct match
            if allergy == item:
                print(f"DEBUG: Direct match found: '{allergy}' == '{item}'")
                found_allergens.append(allergy)
            # Partial match (e.g., "milk" in "milk chocolate")
            elif allergy in item or item in allergy:
                print(f"DEBUG: Partial match found: '{allergy}' in '{item}'")
                found_allergens.append(allergy)
            # Handle common ingredient variations
            elif _is_ingredient_match(allergy, item):
                print(f"DEBUG: Ingredient match found: '{allergy}' matches '{item}'")
                found_allergens.append(allergy)
    
    print(f"DEBUG: Found allergens: {found_allergens}")
    
    if found_allergens:
        unique_allergens = list(set(found_allergens))
        print(f"DEBUG: Unique allergens: {unique_allergens}")
        
        if len(unique_allergens) == 1:
            result = f"⚠ Allergy Alert! This meal contains {unique_allergens[0]}."
        else:
            allergen_str = ", ".join(unique_allergens)
            result = f"⚠ Allergy Alert! This meal contains: {allergen_str}."
        
        print(f"DEBUG: Returning result: '{result}'")
        return result
    
    print("DEBUG: No allergens found - returning safe")
    return "Safe to consume"


def _is_ingredient_match(allergy, ingredient):
    """
    Check for common ingredient variations and related foods.
    
    Args:
        allergy (str): Normalized allergy name
        ingredient (str): Normalized ingredient name
    
    Returns:
        bool: True if there's a match, False otherwise
    """
    # Common ingredient mappings
    ingredient_mappings = {
        'dairy': ['milk', 'cheese', 'yogurt', 'butter', 'cream', 'ice cream', 'lactose'],
        'nuts': ['almond', 'walnut', 'pecan', 'cashew', 'pistachio', 'hazelnut', 'macadamia'],
        'peanut': ['peanut butter', 'groundnut', 'arachis'],
        'gluten': ['wheat', 'barley', 'rye', 'oats', 'spelt', 'kamut'],
        'soy': ['soybean', 'tofu', 'tempeh', 'edamame', 'soy sauce'],
        'egg': ['egg white', 'egg yolk', 'albumin'],
        'fish': ['salmon', 'tuna', 'cod', 'haddock', 'mackerel', 'sardines'],
        'shellfish': ['shrimp', 'crab', 'lobster', 'clam', 'mussel', 'oyster', 'scallop'],
    }
    
    # Check if allergy is a category and ingredient is in that category
    if allergy in ingredient_mappings:
        return any(mapped_item in ingredient for mapped_item in ingredient_mappings[allergy])
    
    # Check if ingredient is a category and allergy is in that category
    for category, items in ingredient_mappings.items():
        if allergy in items and category in ingredient:
            return True
    
    return False


def generate_allergy_alerts(user, meal):
    """
    Generate allergy alerts for a meal and save them to the database.
    
    Args:
        user: User object
        meal: Meal object with meal items
    
    Returns:
        list: List of generated alert messages
    """
    alerts = []
    
    try:
        nutrition_profile = user.nutrition_profile
        print(f"DEBUG: Nutrition profile: {nutrition_profile}")
        print(f"DEBUG: Allergies in profile: '{nutrition_profile.allergies}'")
        
        if not nutrition_profile.allergies:
            print("DEBUG: No allergies found in profile")
            return alerts
    except Exception as e:
        print(f"DEBUG: Exception getting nutrition profile: {e}")
        return alerts
    
    meal_items = meal.meal_items_list
    print(f"DEBUG: Meal items list: {meal_items}")
    
    allergy_check = check_food_allergy(nutrition_profile.allergies, meal_items)
    print(f"DEBUG: Allergy check result: '{allergy_check}'")
    
    if "Allergy Alert!" in allergy_check:
        # Create allergy alert in database
        alert = NutritionAlert.objects.create(
            user=user,
            alert_type='danger',
            category='allergy',
            message=allergy_check,
            date=meal.date
        )
        print(f"DEBUG: Created alert: {alert.message}")
        alerts.append(allergy_check)
    else:
        print("DEBUG: No allergy alerts needed")
    
    return alerts


def get_user_allergy_list(user):
    """
    Get a clean list of user's allergies.
    
    Args:
        user: User object
    
    Returns:
        list: List of allergy names
    """
    try:
        nutrition_profile = user.nutrition_profile
        if not nutrition_profile.allergies:
            return []
        
        return [allergy.strip() for allergy in nutrition_profile.allergies.split(',') if allergy.strip()]
    except:
        return []
