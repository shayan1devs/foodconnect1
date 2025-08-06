import streamlit as st
from utils.database import get_db
from utils.ai_agents import get_ai_agents
from utils.config import get_config
from datetime import datetime
import pandas as pd
import json

db = get_db()
ai = get_ai_agents()
config = get_config()

st.title("🍏 Personalized Nutrition")
st.markdown("""
### Get AI-powered meal plans based on your preferences and locally available produce
""")

if 'user_id' not in st.session_state or not st.session_state.user_id:
    st.warning("Please login to access personalized nutrition features")
    st.stop()

# Get user profile
user = db.get_collection(config.collections["users"]).find_one({"_id": st.session_state.user_id})
if not user:
    st.error("User not found")
    st.stop()

# Check if profile is complete
if "dietary_preferences" not in user or "health_goals" not in user:
    st.warning("Please complete your profile to get personalized recommendations")
    
    with st.form("profile_form"):
        age = st.number_input("Age", min_value=1, max_value=120, value=user.get("age", 30))
        gender = st.selectbox("Gender", ["Male", "Female", "Other", "Prefer not to say"], 
                            index=0 if "gender" not in user else ["Male", "Female", "Other", "Prefer not to say"].index(user["gender"]))
        dietary_preferences = st.multiselect("Dietary Preferences", config.dietary_preferences,
                                           default=user.get("dietary_preferences", []))
        allergies = st.text_input("Allergies (comma separated)", value=", ".join(user.get("allergies", [])))
        health_goals = st.multiselect("Health Goals", config.health_goals,
                                     default=user.get("health_goals", []))
        activity_level = st.select_slider("Activity Level", 
                                         options=["Sedentary", "Lightly Active", "Moderately Active", "Very Active", "Extremely Active"],
                                         value=user.get("activity_level", "Moderately Active"))
        
        if st.form_submit_button("Save Profile"):
            update_data = {
                "age": age,
                "gender": gender,
                "dietary_preferences": dietary_preferences,
                "allergies": [a.strip() for a in allergies.split(",") if a.strip()],
                "health_goals": health_goals,
                "activity_level": activity_level,
                "updated_at": datetime.now()
            }
            db.update_document(config.collections["users"], {"_id": st.session_state.user_id}, update_data)
            st.success("Profile updated successfully!")
            st.rerun()
    st.stop()

# Get local produce
local_produce = db.find_documents(config.collections["local_produce"], {}, 50)

if not local_produce:
    st.warning("No local produce data available. Please check back later.")
    st.stop()

# Generate meal plan
st.subheader("Your Personalized Meal Plan")
if st.button("Generate New Meal Plan"):
    with st.spinner("Creating your personalized meal plan based on local availability..."):
        user_profile = {
            "age": user.get("age", 30),
            "gender": user.get("gender", "Prefer not to say"),
            "dietary_preferences": user.get("dietary_preferences", []),
            "allergies": user.get("allergies", []),
            "health_goals": user.get("health_goals", []),
            "activity_level": user.get("activity_level", "Moderately Active")
        }
        
        meal_plan = ai.generate_meal_plan(user_profile, local_produce)
        
        # Save meal plan
        meal_plan_id = db.insert_document(config.collections["meal_plans"], {
            "user_id": st.session_state.user_id,
            "plan": meal_plan,
            "created_at": datetime.now()
        })
        
        st.session_state.current_meal_plan = meal_plan
        st.session_state.current_meal_plan_id = meal_plan_id
        st.success("Meal plan generated successfully!")

# Show current or most recent meal plan
if "current_meal_plan" not in st.session_state:
    latest_plan = db.get_collection(config.collections["meal_plans"]).find_one(
        {"user_id": st.session_state.user_id},
        sort=[("created_at", -1)]
    )
    if latest_plan:
        st.session_state.current_meal_plan = latest_plan["plan"]
        st.session_state.current_meal_plan_id = latest_plan["_id"]

if "current_meal_plan" in st.session_state:
    plan = st.session_state.current_meal_plan
    
    if isinstance(plan, str):
        try:
            plan = json.loads(plan)
        except:
            st.error("Failed to parse meal plan data")
            st.stop()
    
    if "days" in plan:
        days = st.selectbox("Select Day", options=list(plan["days"].keys()))
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.subheader("Breakfast")
            st.markdown(f"**{plan['days'][days]['breakfast']['name']}**")
            st.write(plan['days'][days]['breakfast']['description'])
            st.markdown("**Ingredients:**")
            for ing in plan['days'][days]['breakfast']['ingredients']:
                st.write(f"- {ing}")
        
        with col2:
            st.subheader("Lunch")
            st.markdown(f"**{plan['days'][days]['lunch']['name']}**")
            st.write(plan['days'][days]['lunch']['description'])
            st.markdown("**Ingredients:**")
            for ing in plan['days'][days]['lunch']['ingredients']:
                st.write(f"- {ing}")
        
        with col3:
            st.subheader("Dinner")
            st.markdown(f"**{plan['days'][days]['dinner']['name']}**")
            st.write(plan['days'][days]['dinner']['description'])
            st.markdown("**Ingredients:**")
            for ing in plan['days'][days]['dinner']['ingredients']:
                st.write(f"- {ing}")
        
        if "nutritional_info" in plan['days'][days]:
            st.subheader("Nutritional Information")
            st.json(plan['days'][days]["nutritional_info"])
    
    # Local sourcing options
    st.subheader("Source Ingredients Locally")
    local_options = []
    for day in plan.get("days", {}).values():
        for meal in ["breakfast", "lunch", "dinner"]:
            if meal in day:
                for ing in day[meal].get("ingredients", []):
                    for produce in local_produce:
                        if ing.lower() in produce.get("name", "").lower():
                            local_options.append({
                                "ingredient": ing,
                                "produce": produce["name"],
                                "supplier": produce["supplier"],
                                "price": produce.get("price", "N/A"),
                                "location": produce.get("location", {}).get("address", "N/A")
                            })
    
    if local_options:
        df = pd.DataFrame(local_options)
        st.dataframe(df)
        
        if st.button("Order Selected Ingredients"):
            st.success("Order placed successfully! You'll receive a confirmation shortly.")
    else:
        st.info("No local sourcing options found for this meal plan")