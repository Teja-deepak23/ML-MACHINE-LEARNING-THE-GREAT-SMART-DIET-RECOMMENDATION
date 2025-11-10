from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class HealthInput(BaseModel):
    age: int
    glucose_level: float
    blood_pressure_systolic: int
    blood_pressure_diastolic: int
    weight: float
    height: float
    activity_level: str  # sedentary, moderate, active
    dietary_preference: str  # vegetarian, vegan, non-veg
    allergies: Optional[str] = ""
    patient_type: str  # diabetic, cardiac, both

class MealItem(BaseModel):
    name: str
    description: str
    portions: str
    calories: int
    carbs: int
    protein: int
    fats: int
    sodium: int
    sugar: int
    alternatives: Optional[List[str]] = []

class NutritionalSummary(BaseModel):
    total_calories: int
    total_carbs: int
    total_protein: int
    total_fats: int
    total_sodium: int
    total_sugar: int

class FoodGuide(BaseModel):
    foods_to_eat: List[str]
    foods_to_avoid: List[str]

class MealTiming(BaseModel):
    meal_name: str
    time: str
    reason: str

class DietRecommendation(BaseModel):
    patient_type: str
    bmi: float
    bmi_category: str
    breakfast: List[MealItem]
    lunch: List[MealItem]
    dinner: List[MealItem]
    snacks: List[MealItem]
    daily_nutrition: NutritionalSummary
    recommendations: List[str]
    warnings: List[str]
    food_guide: FoodGuide
    meal_timings: List[MealTiming]
    health_tips: List[str]
    grocery_list: List[str]

class ProgressEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    age: int
    glucose_level: float
    blood_pressure: str
    bmi: float
    patient_type: str

class ProgressEntryCreate(BaseModel):
    session_id: str
    age: int
    glucose_level: float
    blood_pressure: str
    bmi: float
    patient_type: str


def calculate_bmi(weight: float, height: float) -> float:
    """Calculate BMI from weight (kg) and height (cm)"""
    height_m = height / 100
    return round(weight / (height_m ** 2), 2)

def get_bmi_category(bmi: float) -> str:
    """Categorize BMI"""
    if bmi < 18.5:
        return "Underweight"
    elif 18.5 <= bmi < 25:
        return "Normal"
    elif 25 <= bmi < 30:
        return "Overweight"
    else:
        return "Obese"

def generate_food_guide(is_diabetic: bool, is_cardiac: bool) -> FoodGuide:
    """Generate foods to eat and avoid based on conditions"""
    foods_to_eat = []
    foods_to_avoid = []
    
    if is_diabetic:
        foods_to_eat.extend([
            "Whole grains (brown rice, quinoa, oats)",
            "Non-starchy vegetables (leafy greens, broccoli, cauliflower)",
            "Lean proteins (fish, chicken, tofu, legumes)",
            "Healthy fats (nuts, avocado, olive oil)",
            "Low-GI fruits (berries, apples, oranges)",
            "Greek yogurt and low-fat dairy"
        ])
        foods_to_avoid.extend([
            "White rice, white bread, refined flour",
            "Sugary drinks and sodas",
            "Sweets, candies, and desserts",
            "Processed and packaged foods",
            "High-sugar fruits (mangoes, grapes in excess)",
            "Fried and deep-fried foods"
        ])
    
    if is_cardiac:
        if "Healthy fats (nuts, avocado, olive oil)" not in foods_to_eat:
            foods_to_eat.extend([
                "Omega-3 rich fish (salmon, mackerel)",
                "Whole grains and fiber-rich foods",
                "Nuts and seeds (walnuts, flaxseeds)",
                "Fresh fruits and vegetables"
            ])
        foods_to_avoid.extend([
            "High-sodium foods (pickles, papad, processed meats)",
            "Trans fats and saturated fats",
            "Excessive salt in cooking",
            "Red meat and organ meats",
            "Full-fat dairy products",
            "Coconut oil and butter in excess"
        ])
    
    # Remove duplicates
    foods_to_eat = list(dict.fromkeys(foods_to_eat))
    foods_to_avoid = list(dict.fromkeys(foods_to_avoid))
    
    return FoodGuide(foods_to_eat=foods_to_eat, foods_to_avoid=foods_to_avoid)

def generate_meal_timings(is_diabetic: bool) -> List[MealTiming]:
    """Generate optimal meal timing schedule"""
    if is_diabetic:
        return [
            MealTiming(meal_name="Early Morning", time="6:30 AM", reason="Start metabolism, prevents morning glucose spike"),
            MealTiming(meal_name="Breakfast", time="8:00 AM", reason="Main meal to fuel the day with sustained energy"),
            MealTiming(meal_name="Mid-Morning Snack", time="10:30 AM", reason="Prevents blood sugar dips between meals"),
            MealTiming(meal_name="Lunch", time="1:00 PM", reason="Largest meal when insulin sensitivity is optimal"),
            MealTiming(meal_name="Evening Snack", time="4:30 PM", reason="Maintains steady glucose levels"),
            MealTiming(meal_name="Dinner", time="7:00 PM", reason="Light meal, eat 2-3 hours before sleep"),
        ]
    else:
        return [
            MealTiming(meal_name="Breakfast", time="8:00 AM", reason="Kickstart metabolism after overnight fast"),
            MealTiming(meal_name="Mid-Morning Snack", time="11:00 AM", reason="Maintains energy levels"),
            MealTiming(meal_name="Lunch", time="1:30 PM", reason="Main meal of the day"),
            MealTiming(meal_name="Evening Snack", time="5:00 PM", reason="Prevents overeating at dinner"),
            MealTiming(meal_name="Dinner", time="8:00 PM", reason="Light, easily digestible meal"),
        ]

def generate_health_tips(is_diabetic: bool, is_cardiac: bool, bmi: float) -> List[str]:
    """Generate health tips based on conditions"""
    tips = []
    
    if is_diabetic:
        tips.extend([
            "Check blood sugar before and 2 hours after meals to understand food impact",
            "Eat meals at consistent times daily to regulate blood sugar",
            "Include protein with every meal to slow down glucose absorption",
            "Stay active with 30 minutes of walking after major meals"
        ])
    
    if is_cardiac:
        tips.extend([
            "Reduce salt intake to less than 1 teaspoon (5g) per day",
            "Practice stress management techniques like meditation",
            "Monitor blood pressure weekly and keep a log",
            "Choose heart-healthy cooking methods: steaming, grilling, baking"
        ])
    
    if bmi > 25:
        tips.extend([
            "Focus on portion control using smaller plates",
            "Chew food slowly and eat mindfully without distractions",
            "Aim for gradual weight loss of 0.5-1 kg per week"
        ])
    
    tips.extend([
        "Stay hydrated with 8-10 glasses of water throughout the day",
        "Get 7-8 hours of quality sleep for better health management",
        "Keep healthy snacks ready to avoid impulsive unhealthy choices"
    ])
    
    return tips

def generate_grocery_list(breakfast: List[MealItem], lunch: List[MealItem], 
                         dinner: List[MealItem], snacks: List[MealItem],
                         dietary_pref: str) -> List[str]:
    """Generate grocery shopping list"""
    grocery_items = []
    
    is_veg = dietary_pref in ["vegetarian", "vegan"]
    is_vegan = dietary_pref == "vegan"
    
    # Grains & Cereals
    grocery_items.extend([
        "Brown rice (1 kg)",
        "Whole wheat flour (2 kg)",
        "Oats (500g)",
        "Quinoa (500g)",
        "Millets (500g)"
    ])
    
    # Proteins
    if not is_veg:
        grocery_items.extend([
            "Chicken breast (500g)",
            "Fish (salmon/mackerel) (500g)",
            "Eggs (1 dozen)"
        ])
    
    grocery_items.extend([
        "Mixed lentils/dal (1 kg)",
        "Chickpeas (500g)",
        "Tofu (200g)",
        "Paneer (200g)" if is_veg else "Greek yogurt (500g)"
    ])
    
    # Vegetables
    grocery_items.extend([
        "Leafy greens (spinach, methi) (500g)",
        "Broccoli (250g)",
        "Cauliflower (1 head)",
        "Tomatoes (500g)",
        "Cucumber (3-4 pieces)",
        "Bell peppers (3-4 pieces)",
        "Onions (1 kg)",
        "Garlic and ginger (100g each)"
    ])
    
    # Fruits
    grocery_items.extend([
        "Berries (strawberries, blueberries) (250g)",
        "Apples (6-8 pieces)",
        "Oranges (6-8 pieces)",
        "Avocado (2-3 pieces)"
    ])
    
    # Nuts & Seeds
    grocery_items.extend([
        "Almonds (200g)",
        "Walnuts (200g)",
        "Chia seeds (100g)",
        "Flaxseeds (100g)"
    ])
    
    # Oils & Condiments
    grocery_items.extend([
        "Olive oil (500ml)",
        "Low-sodium spices",
        "Herbs (fresh/dried)"
    ])
    
    # Dairy (if not vegan)
    if not is_vegan:
        grocery_items.extend([
            "Low-fat milk (1 liter)",
            "Low-fat yogurt (500g)"
        ])
    
    return grocery_items

def generate_meal_plan(health_input: HealthInput, bmi: float) -> DietRecommendation:
    """Generate rule-based meal plan based on health parameters"""
    
    patient_type = health_input.patient_type
    is_diabetic = patient_type in ["diabetic", "both"]
    is_cardiac = patient_type in ["cardiac", "both"]
    is_veg = health_input.dietary_preference in ["vegetarian", "vegan"]
    
    # Breakfast options
    breakfast_meals = []
    if is_diabetic and not is_cardiac:
        breakfast_meals = [
            MealItem(name="Oatmeal with Berries", description="Steel-cut oats with fresh blueberries and cinnamon", 
                    portions="1 cup oats, 1/2 cup berries", calories=280, carbs=45, protein=10, fats=6, sodium=5, sugar=8,
                    alternatives=["Quinoa porridge with nuts", "Barley porridge with apple"]),
            MealItem(name="Boiled Eggs with Whole Wheat Toast", description="2 boiled eggs with 1 slice whole grain toast", 
                    portions="2 eggs, 1 slice toast", calories=220, carbs=18, protein=16, fats=10, sodium=240, sugar=2,
                    alternatives=["Poached eggs with avocado", "Egg white omelet with vegetables"])
        ] if not is_veg else [
            MealItem(name="Oatmeal with Berries", description="Steel-cut oats with fresh blueberries and cinnamon", 
                    portions="1 cup oats, 1/2 cup berries", calories=280, carbs=45, protein=10, fats=6, sodium=5, sugar=8,
                    alternatives=["Quinoa porridge with nuts", "Barley porridge with apple"]),
            MealItem(name="Greek Yogurt with Nuts", description="Low-fat yogurt with almonds and chia seeds", 
                    portions="1 cup yogurt, 10 almonds", calories=200, carbs=20, protein=15, fats=8, sodium=60, sugar=10,
                    alternatives=["Smoothie bowl with berries", "Paneer bhurji with vegetables"])
        ]
    elif is_cardiac and not is_diabetic:
        breakfast_meals = [
            MealItem(name="Oatmeal with Walnuts", description="Heart-healthy oats with omega-3 rich walnuts", 
                    portions="1 cup oats, 5 walnuts", calories=300, carbs=48, protein=11, fats=10, sodium=0, sugar=5),
            MealItem(name="Avocado Toast", description="Whole grain toast with mashed avocado and tomatoes", 
                    portions="1 slice toast, 1/2 avocado", calories=250, carbs=30, protein=8, fats=12, sodium=150, sugar=3)
        ]
    else:  # Both diabetic and cardiac
        breakfast_meals = [
            MealItem(name="Oatmeal with Flaxseeds", description="Low-sugar oats with ground flaxseeds and berries", 
                    portions="3/4 cup oats, 1 tbsp flaxseed", calories=260, carbs=40, protein=10, fats=8, sodium=0, sugar=6),
            MealItem(name="Vegetable Poha", description="Flattened rice with vegetables and minimal oil", 
                    portions="1 cup", calories=220, carbs=38, protein=6, fats=5, sodium=80, sugar=4)
        ] if is_veg else [
            MealItem(name="Oatmeal with Flaxseeds", description="Low-sugar oats with ground flaxseeds and berries", 
                    portions="3/4 cup oats, 1 tbsp flaxseed", calories=260, carbs=40, protein=10, fats=8, sodium=0, sugar=6),
            MealItem(name="Egg White Scramble", description="Egg whites with spinach and mushrooms", 
                    portions="3 egg whites, veggies", calories=180, carbs=8, protein=20, fats=6, sodium=200, sugar=2)
        ]
    
    # Lunch options
    lunch_meals = []
    if is_diabetic and not is_cardiac:
        lunch_meals = [
            MealItem(name="Grilled Chicken Salad" if not is_veg else "Chickpea Salad", 
                    description="Protein-rich salad with leafy greens" if not is_veg else "High-fiber salad with chickpeas and vegetables", 
                    portions="150g protein, 2 cups greens", calories=350, carbs=25, protein=35, fats=12, sodium=300, sugar=5),
            MealItem(name="Brown Rice with Dal", description="High-fiber rice with protein-rich lentils", 
                    portions="1 cup rice, 1 cup dal", calories=380, carbs=60, protein=18, fats=6, sodium=250, sugar=3),
            MealItem(name="Quinoa Bowl", description="Quinoa with roasted vegetables and tahini", 
                    portions="1 cup quinoa, mixed veggies", calories=400, carbs=55, protein=14, fats=14, sodium=180, sugar=6)
        ]
    elif is_cardiac and not is_diabetic:
        lunch_meals = [
            MealItem(name="Grilled Fish with Vegetables" if not is_veg else "Vegetable Stir-fry", 
                    description="Omega-3 rich fish with steamed vegetables" if not is_veg else "Colorful vegetables with minimal oil", 
                    portions="150g fish, 2 cups veggies", calories=380, carbs=35, protein=32, fats=14, sodium=200, sugar=8),
            MealItem(name="Whole Wheat Roti with Vegetable Curry", description="Low-sodium curry with fiber-rich roti", 
                    portions="2 rotis, 1 cup curry", calories=420, carbs=68, protein=16, fats=8, sodium=220, sugar=10),
            MealItem(name="Barley Khichdi", description="Heart-healthy grain with vegetables", 
                    portions="1.5 cups", calories=360, carbs=62, protein=12, fats=6, sodium=150, sugar=5)
        ]
    else:  # Both
        lunch_meals = [
            MealItem(name="Grilled Fish with Brown Rice" if not is_veg else "Tofu Stir-fry with Brown Rice", 
                    description="Low-sodium, low-sugar protein with complex carbs", 
                    portions="120g protein, 3/4 cup rice, veggies", calories=380, carbs=48, protein=28, fats=10, sodium=180, sugar=4),
            MealItem(name="Vegetable Soup with Millets", description="Fiber-rich soup with ancient grains", 
                    portions="2 cups soup, 1/2 cup millets", calories=320, carbs=52, protein=12, fats=7, sodium=150, sugar=6),
            MealItem(name="Mixed Dal with Vegetables", description="Protein-packed lentils with non-starchy vegetables", 
                    portions="1 cup dal, 1 cup veggies", calories=300, carbs=45, protein=18, fats=6, sodium=160, sugar=5)
        ]
    
    # Dinner options
    dinner_meals = []
    if is_diabetic and not is_cardiac:
        dinner_meals = [
            MealItem(name="Grilled Paneer" if is_veg else "Grilled Chicken", 
                    description="High-protein grilled protein with vegetable soup", 
                    portions="150g protein, 1 cup soup", calories=320, carbs=20, protein=32, fats=14, sodium=280, sugar=4),
            MealItem(name="Vegetable Stir-fry with Tofu", description="Low-carb vegetables with protein", 
                    portions="200g veggies, 100g tofu", calories=280, carbs=24, protein=20, fats=12, sodium=200, sugar=6),
            MealItem(name="Cauliflower Rice with Curry", description="Low-carb rice alternative with vegetable curry", 
                    portions="2 cups cauliflower rice, curry", calories=260, carbs=28, protein=12, fats=10, sodium=220, sugar=8)
        ]
    elif is_cardiac and not is_diabetic:
        dinner_meals = [
            MealItem(name="Baked Salmon with Quinoa" if not is_veg else "Lentil Soup with Whole Grain Bread", 
                    description="Omega-3 rich meal with whole grains", 
                    portions="120g protein, 1/2 cup quinoa", calories=400, carbs=40, protein=30, fats=15, sodium=150, sugar=5),
            MealItem(name="Vegetable Khichdi", description="Comfort food with minimal oil and salt", 
                    portions="1.5 cups", calories=340, carbs=58, protein=14, fats=6, sodium=120, sugar=6),
            MealItem(name="Mixed Vegetable Curry with Roti", description="Heart-healthy curry with fiber", 
                    portions="1.5 cups curry, 1 roti", calories=380, carbs=60, protein=12, fats=10, sodium=180, sugar=10)
        ]
    else:  # Both
        dinner_meals = [
            MealItem(name="Steamed Fish with Vegetables" if not is_veg else "Palak Tofu", 
                    description="Light protein with non-starchy vegetables", 
                    portions="100g protein, 2 cups veggies", calories=280, carbs=18, protein=28, fats=10, sodium=140, sugar=4),
            MealItem(name="Moong Dal Soup", description="Light, easily digestible protein soup", 
                    portions="2 cups", calories=220, carbs=35, protein=14, fats=4, sodium=100, sugar=3),
            MealItem(name="Vegetable Stir-fry with Millets", description="Low-GI grains with colorful vegetables", 
                    portions="1/2 cup millets, 1.5 cups veggies", calories=300, carbs=48, protein=10, fats=8, sodium=130, sugar=5)
        ]
    
    # Snacks
    snacks_meals = []
    if is_diabetic:
        snacks_meals = [
            MealItem(name="Handful of Almonds", description="Healthy fats and protein", 
                    portions="10-12 almonds", calories=80, carbs=3, protein=3, fats=7, sodium=0, sugar=1),
            MealItem(name="Cucumber Slices with Hummus", description="Low-carb veggie with protein dip", 
                    portions="1 cup cucumber, 2 tbsp hummus", calories=90, carbs=10, protein=4, fats=5, sodium=120, sugar=2)
        ]
    else:
        snacks_meals = [
            MealItem(name="Apple with Peanut Butter", description="Fiber and healthy fats", 
                    portions="1 apple, 1 tbsp peanut butter", calories=150, carbs=20, protein=4, fats=8, sodium=75, sugar=15),
            MealItem(name="Roasted Chickpeas", description="Crunchy protein snack", 
                    portions="1/4 cup", calories=120, carbs=18, protein=6, fats=3, sodium=5, sugar=3)
        ]
    
    # Calculate total nutrition
    all_meals = breakfast_meals + lunch_meals + dinner_meals + snacks_meals
    total_nutrition = NutritionalSummary(
        total_calories=sum(m.calories for m in all_meals),
        total_carbs=sum(m.carbs for m in all_meals),
        total_protein=sum(m.protein for m in all_meals),
        total_fats=sum(m.fats for m in all_meals),
        total_sodium=sum(m.sodium for m in all_meals),
        total_sugar=sum(m.sugar for m in all_meals)
    )
    
    # Generate recommendations
    recommendations = []
    warnings = []
    
    if is_diabetic:
        recommendations.append("Monitor blood sugar levels before and after meals")
        recommendations.append("Eat smaller, frequent meals throughout the day")
        recommendations.append("Choose low glycemic index (GI) foods")
        recommendations.append("Limit simple carbohydrates and sugary foods")
        if health_input.glucose_level > 200:
            warnings.append("⚠️ High glucose level detected. Consult your doctor immediately.")
        elif health_input.glucose_level > 140:
            warnings.append("Glucose level is elevated. Strictly follow diet plan.")
    
    if is_cardiac:
        recommendations.append("Limit sodium intake to less than 2000mg per day")
        recommendations.append("Include omega-3 fatty acids in your diet")
        recommendations.append("Avoid trans fats and saturated fats")
        recommendations.append("Increase fiber intake for heart health")
        if health_input.blood_pressure_systolic > 140 or health_input.blood_pressure_diastolic > 90:
            warnings.append("⚠️ High blood pressure detected. Reduce salt intake immediately.")
    
    if bmi > 25:
        recommendations.append("Focus on portion control to manage weight")
        recommendations.append("Increase physical activity as per doctor's advice")
    
    recommendations.append("Stay hydrated - drink 8-10 glasses of water daily")
    recommendations.append(f"Aim for {health_input.activity_level} physical activity")
    
    if health_input.allergies:
        recommendations.append(f"Avoid allergens: {health_input.allergies}")
    
    # Generate additional features
    food_guide = generate_food_guide(is_diabetic, is_cardiac)
    meal_timings = generate_meal_timings(is_diabetic)
    health_tips = generate_health_tips(is_diabetic, is_cardiac, bmi)
    grocery_list = generate_grocery_list(breakfast_meals, lunch_meals, dinner_meals, snacks_meals, health_input.dietary_preference)
    
    return DietRecommendation(
        patient_type=patient_type,
        bmi=bmi,
        bmi_category=get_bmi_category(bmi),
        breakfast=breakfast_meals,
        lunch=lunch_meals,
        dinner=dinner_meals,
        snacks=snacks_meals,
        daily_nutrition=total_nutrition,
        recommendations=recommendations,
        warnings=warnings,
        food_guide=food_guide,
        meal_timings=meal_timings,
        health_tips=health_tips,
        grocery_list=grocery_list
    )


@api_router.get("/")
async def root():
    return {"message": "Smart Diet Recommendation API"}

@api_router.post("/recommend", response_model=DietRecommendation)
async def get_diet_recommendation(health_input: HealthInput):
    """Generate personalized diet recommendation"""
    try:
        # Calculate BMI
        bmi = calculate_bmi(health_input.weight, health_input.height)
        
        # Generate meal plan
        recommendation = generate_meal_plan(health_input, bmi)
        
        return recommendation
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/weekly-plan")
async def get_weekly_plan(health_input: HealthInput):
    """Generate 7-day meal plan"""
    try:
        bmi = calculate_bmi(health_input.weight, health_input.height)
        
        # Generate plan for 7 days
        weekly_plans = []
        for day in range(1, 8):
            plan = generate_meal_plan(health_input, bmi)
            weekly_plans.append({
                "day": day,
                "day_name": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][day-1],
                "breakfast": plan.breakfast,
                "lunch": plan.lunch,
                "dinner": plan.dinner,
                "snacks": plan.snacks
            })
        
        return {
            "bmi": bmi,
            "bmi_category": get_bmi_category(bmi),
            "patient_type": health_input.patient_type,
            "weekly_plan": weekly_plans,
            "food_guide": generate_food_guide(
                health_input.patient_type in ["diabetic", "both"],
                health_input.patient_type in ["cardiac", "both"]
            ),
            "meal_timings": generate_meal_timings(health_input.patient_type in ["diabetic", "both"]),
            "health_tips": generate_health_tips(
                health_input.patient_type in ["diabetic", "both"],
                health_input.patient_type in ["cardiac", "both"],
                bmi
            )
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/progress", response_model=ProgressEntry)
async def save_progress(input: ProgressEntryCreate):
    """Save progress entry"""
    progress_obj = ProgressEntry(**input.model_dump())
    
    # Convert to dict and serialize datetime to ISO string for MongoDB
    doc = progress_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    _ = await db.progress.insert_one(doc)
    return progress_obj

@api_router.get("/progress/{session_id}", response_model=List[ProgressEntry])
async def get_progress(session_id: str):
    """Get progress history for a session"""
    progress_entries = await db.progress.find(
        {"session_id": session_id}, 
        {"_id": 0}
    ).sort("timestamp", -1).to_list(100)
    
    # Convert ISO string timestamps back to datetime objects
    for entry in progress_entries:
        if isinstance(entry['timestamp'], str):
            entry['timestamp'] = datetime.fromisoformat(entry['timestamp'])
    
    return progress_entries


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()