import os
import time
import streamlit as st
from agno.agent import Agent
from agno.models.google import Gemini
from agno.exceptions import ModelProviderError

# ---------------------------
# CONFIG: Replace with your API key
# ---------------------------
GOOGLE_API_KEY = "AIzaSyCr35hxFrpVsbNWgqOwU6PwmkpwLmO2dJA"
os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY

# ---------------------------
# SINGLE AGENT (used if available)
# ---------------------------
health_agent = Agent(
    model=Gemini(id="gemini-1.5-mini"),
    description="Creates a diet + workout + lifestyle plan.",
    instructions=[
        "Generate a full-day diet plan and a weekly workout schedule.",
        "Provide macros and calories.",
        "Use markdown."
    ],
    markdown=True
)

# ---------------------------
# FALLBACK: rule-based plan generator (used when rate-limited)
# ---------------------------
def fallback_generate_plan(name, age, weight, height, activity_level, dietary_preference, fitness_goal):
    """
    Deterministic fallback generator. Returns a markdown string with
    a full-day meal plan, hydration, macros estimate and a weekly workout.
    This avoids LLM calls when rate-limited.
    """
    # Basic calorie estimate (Mifflin-St Jeor approximation, male baseline)
    # Note: we don't know sex — we will use a neutral adjustment.
    bmr = 10 * weight + 6.25 * height - 5 * age + 5  # approximate (male)
    # adjust for activity level
    activity_multiplier = {"Low": 1.2, "Moderate": 1.55, "High": 1.725}.get(activity_level, 1.4)
    maintenance_cal = int(bmr * activity_multiplier)

    # adjust towards goal
    if fitness_goal == "Weight Loss":
        target_cal = max(1200, int(maintenance_cal - 500))  # safe deficit
    elif fitness_goal == "Muscle Gain":
        target_cal = int(maintenance_cal + 300)
    else:  # Endurance / Flexibility / Balanced
        target_cal = maintenance_cal

    # Macronutrient split defaults
    # Protein 1.6g/kg for active people, fat 25% calories, rest carbs
    protein_g = int(1.6 * weight)
    protein_cal = protein_g * 4
    fat_cal = int(0.25 * target_cal)
    fat_g = int(fat_cal / 9)
    carbs_cal = target_cal - (protein_cal + fat_cal)
    carbs_g = int(max(0, carbs_cal / 4))

    # Simple full-day meal plan (examples)
    if dietary_preference == "Keto":
        meal_plan = f"""
| Meal | Food suggestions |
|---|---|
| Breakfast | Omelette (3 eggs) with spinach and cheese |
| Snack | Handful of almonds |
| Lunch | Grilled chicken salad with olive oil dressing |
| Snack | Celery sticks with peanut butter |
| Dinner | Salmon with steamed broccoli and butter |
"""
    elif dietary_preference == "Vegetarian":
        meal_plan = f"""
| Meal | Food suggestions |
|---|---|
| Breakfast | Greek yogurt bowl with oats and berries |
| Snack | Fruit + handful of walnuts |
| Lunch | Lentil curry with brown rice and salad |
| Snack | Roasted chickpeas |
| Dinner | Paneer stir-fry with mixed vegetables |
"""
    elif dietary_preference == "Low Carb":
        meal_plan = f"""
| Meal | Food suggestions |
|---|---|
| Breakfast | Scrambled eggs with avocado |
| Snack | Cottage cheese |
| Lunch | Grilled fish with salad |
| Snack | Cucumber slices with hummus |
| Dinner | Stir-fried chicken and veggies |
"""
    else:  # Balanced
        meal_plan = f"""
| Meal | Food suggestions |
|---|---|
| Breakfast | Oats with milk, fruit, and nuts |
| Snack | Banana or apple with peanut butter |
| Lunch | Brown rice, lean protein (chicken/fish/tofu) and vegetables |
| Snack | Yogurt or mixed nuts |
| Dinner | Quinoa or whole wheat pasta with vegetables and protein |
"""

    # Hydration suggestion
    hydration = "Drink at least 2.5-3 liters of water per day (more if activity level is High). Sip water throughout the day."

    # Workout templates by goal
    if fitness_goal == "Weight Loss":
        workout = """
**Weekly Workout (4 days):**
- Day 1: 30 min cardio (jog/elliptical) + full-body circuit (bodyweight squats, push-ups, plank)
- Day 2: Active recovery (light walk + mobility)
- Day 3: HIIT 20 min + core (leg raises, russian twists)
- Day 4: Strength (dumbbell lunges, bent-over rows, overhead press) + 15 min cardio
- Rest days: mobility & stretching
"""
    elif fitness_goal == "Muscle Gain":
        workout = """
**Weekly Workout (5 days - split):**
- Day 1: Chest + triceps (bench press, push-ups, tricep dips)
- Day 2: Back + biceps (rows, pull-ups, curls)
- Day 3: Legs (squats, lunges, deadlifts)
- Day 4: Shoulders + core (overhead press, lateral raises, planks)
- Day 5: Full-body hypertrophy (compound lifts moderate reps)
- Rest: active recovery/stretching
"""
    elif fitness_goal == "Endurance":
        workout = """
**Weekly Workout (5-6 days):**
- 3x moderate runs (30-45 min) or cycling sessions
- 2x strength maintenance sessions (light weights, high reps)
- 1x long slow distance endurance session
- Mobility daily
"""
    else:  # Flexibility or general
        workout = """
**Weekly Workout (4-5 days):**
- 2x mobility & flexibility sessions (yoga, Pilates)
- 2x moderate strength sessions (full-body)
- 1x cardio session (20-30 min)
"""

    # Compose markdown response
    md = f"# Personalized Health Plan for {name}\n\n"
    md += f"**Age:** {age}  •  **Weight:** {weight} kg  •  **Height:** {height} cm  •  **Activity:** {activity_level}\n\n"
    md += f"**Estimated maintenance calories:** {maintenance_cal} kcal/day  \n"
    md += f"**Target calories for goal ({fitness_goal}):** {target_cal} kcal/day\n\n"
    md += "## Macronutrients (approximate)\n\n"
    md += f"- Protein: {protein_g} g/day (~{protein_cal} kcal)\n"
    md += f"- Fat: {fat_g} g/day (~{fat_cal} kcal)\n"
    md += f"- Carbohydrates: {carbs_g} g/day (~{carbs_cal} kcal)\n\n"
    md += "## Full-Day Meal Plan (examples)\n\n"
    md += meal_plan + "\n"
    md += "## Hydration\n\n"
    md += hydration + "\n\n"
    md += "## Workout Plan\n\n"
    md += workout + "\n\n"
    md += "## Injury Prevention & Tips\n\n"
    md += "- Warm up for 5-10 minutes before workouts.  \n- Start with lighter weights and progress slowly.  \n- Focus on form, rest, and sleep.  \n\n"
    md += "## Motivation\n\n"
    md += "Consistency beats intensity. Track small wins, and reassess every 2-4 weeks.\n"

    md += "\n\n*Note: This plan was generated by a deterministic fallback because the AI model was temporarily rate-limited. It is a practical, evidence-based starting point but not a medical diagnosis.*"

    return md

# ---------------------------
# RUN WITH RETRIES: if rate-limited, fallback immediately
# ---------------------------
def run_with_retries_or_fallback(agent, prompt, max_attempts=4, initial_wait=1.0, backoff_factor=2.0):
    """
    Try agent.run(prompt) with retries. If we detect a 429 Too Many Requests,
    immediately return the fallback plan instead of continuing retries.
    """
    attempt = 0
    wait = initial_wait

    while attempt < max_attempts:
        try:
            attempt += 1
            response = agent.run(prompt)
            return response, False  # second value: used_fallback=False
        except ModelProviderError as e:
            text = str(e)
            # Detect 429 by message content (robust to different agno versions)
            if "429" in text or "Too Many Requests" in text or "rate limit" in text.lower():
                # immediate fallback
                return fallback_generate_plan_prompt_wrapper(prompt), True
            # otherwise treat as transient and retry
            if attempt >= max_attempts:
                # last attempt failed, raise so caller handles it (or fallback)
                raise
            time.sleep(wait)
            wait *= backoff_factor
        except Exception as e:
            # Non-provider errors (network, etc.)
            if attempt >= max_attempts:
                raise
            time.sleep(wait)
            wait *= backoff_factor

    # If loop exits unexpectedly, fallback
    return fallback_generate_plan_prompt_wrapper(prompt), True

# Helper: parse prompt to extract fields for fallback (since prompt is structured)
def fallback_generate_plan_prompt_wrapper(prompt_text):
    """
    Attempt to parse name, age, weight, height, activity_level, dietary_preference, fitness_goal
    from the prompt text created by this app. If parsing fails, use sensible defaults.
    """
    # defaults
    name = "User"
    age = 30
    weight = 70
    height = 170
    activity_level = "Moderate"
    dietary_preference = "Balanced"
    fitness_goal = "Weight Loss"

    try:
        # very simple parsing: find lines like "Age: 25"
        for line in prompt_text.splitlines():
            if "Age:" in line:
                try:
                    age = int(''.join(ch for ch in line.split("Age:")[1] if ch.isdigit()))
                except:
                    pass
            if "Weight:" in line and "kg" in line:
                try:
                    weight = int(''.join(ch for ch in line.split("Weight:")[1] if ch.isdigit()))
                except:
                    pass
            if "Height:" in line and "cm" in line:
                try:
                    height = int(''.join(ch for ch in line.split("Height:")[1] if ch.isdigit()))
                except:
                    pass
            if "Activity Level:" in line:
                part = line.split("Activity Level:")[1].strip()
                if part:
                    activity_level = part.split()[0]
            if "Dietary Preference:" in line:
                part = line.split("Dietary Preference:")[1].strip()
                if part:
                    dietary_preference = part.split()[0]
            if "Fitness Goal:" in line:
                part = line.split("Fitness Goal:")[1].strip()
                if part:
                    fitness_goal = part.split()[0]
            if "Create a complete" in line and "for" in line:
                # try to extract name: "Create a complete ... for John"
                try:
                    seg = line.split("for")[-1].strip()
                    if seg:
                        name = seg.split('.')[0].strip()
                except:
                    pass
    except Exception:
        # parsing best-effort only
        pass

    return fallback_generate_plan(name, age, weight, height, activity_level, dietary_preference, fitness_goal)

# ---------------------------
# Build prompt helper
# ---------------------------
def build_prompt(name, age, weight, height, activity_level, dietary_preference, fitness_goal):
    return f"""
Create a complete health + diet + fitness plan for {name}.

Age: {age}
Weight: {weight} kg
Height: {height} cm
Activity Level: {activity_level}
Dietary Preference: {dietary_preference}
Fitness Goal: {fitness_goal}

Include the following in your response:

1. Full-day meal plan (use table format)
2. Hydration plan with hourly breakdown
3. Weekly workout schedule (table)
4. Daily exercise routine
5. Macro + calorie breakdown
6. Tips for motivation and consistency
7. Injury prevention tips
8. Final summary and encouragement message

Respond in clean Markdown.
"""

# ---------------------------
# Streamlit UI
# ---------------------------
st.set_page_config(page_title="AI Health & Fitness Plan", page_icon="🏋️‍♂️", layout="wide")

st.markdown("""
<style>
.title {
    text-align: center;
    font-size: 48px;
    font-weight: bold;
    color: #FF6347;
}
.subtitle {
    text-align: center;
    font-size: 24px;
    color: #4CAF50;
}
.goal-card {
    padding: 20px;
    margin: 10px;
    background-color: #FFF;
    border-radius: 10px;
    box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.1);
}
.banner-warning {
    background-color: #fff3cd;
    padding: 12px;
    border-radius: 6px;
    margin-bottom: 10px;
}
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="title">🏋️‍♂️ AI Health & Fitness Plan Generator</h1>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Personalized nutrition and workout plans at your fingertips!</p>', unsafe_allow_html=True)

# Sidebar inputs
st.sidebar.header("⚙️ Health & Fitness Inputs")
st.sidebar.subheader("Personalize Your Plan")

age = st.sidebar.number_input("Age", min_value=10, max_value=100, value=25)
weight = st.sidebar.number_input("Weight (kg)", min_value=30, max_value=200, value=70)
height = st.sidebar.number_input("Height (cm)", min_value=100, max_value=250, value=170)
activity_level = st.sidebar.selectbox("Activity Level", ["Low", "Moderate", "High"])
dietary_preference = st.sidebar.selectbox("Dietary Preference", ["Keto", "Vegetarian", "Low Carb", "Balanced"])
fitness_goal = st.sidebar.selectbox("Fitness Goal", ["Weight Loss", "Muscle Gain", "Endurance", "Flexibility"])

st.markdown("---")
st.markdown("### 🧑‍💻 Your Profile")
name = st.text_input("What's your name?", "John Doe")

# Generate button
if st.sidebar.button("Generate Health Plan"):
    prompt = build_prompt(name, age, weight, height, activity_level, dietary_preference, fitness_goal)
    with st.spinner("Generating your personalized plan..."):
        try:
            response, used_fallback = run_with_retries_or_fallback(health_agent, prompt, max_attempts=4)
        except ModelProviderError as e:
            # If final exception is a provider error that didn't indicate 429, show message and fallback
            st.error("Model provider error. Using fallback generator.")
            response = fallback_generate_plan(name, age, weight, height, activity_level, dietary_preference, fitness_goal)
            used_fallback = True
        except Exception as e:
            st.error(f"Unexpected error: {e}. Using fallback.")
            response = fallback_generate_plan(name, age, weight, height, activity_level, dietary_preference, fitness_goal)
            used_fallback = True

        # Show a banner if fallback was used
        if used_fallback:
            st.markdown('<div class="banner-warning">⚠️ The AI model was temporarily unavailable or rate-limited (429). Showing a deterministic fallback plan instead. If you want full LLM output, try again later or use a higher-quota API key.</div>', unsafe_allow_html=True)

        # response may be an Agno object or plain markdown string
        output_text = getattr(response, "content", None) or str(response)

        st.subheader("📘 Your Personalized Health & Fitness Plan")
        st.markdown(output_text)

        st.info("Includes meals, hydration, workouts, macros, and motivation tips.")

    st.markdown("""
    <div class="goal-card">
        <h4>🏆 Stay Motivated!</h4>
        <p>Your journey begins today. Small consistent steps create big changes.</p>
    </div>
    """, unsafe_allow_html=True)
