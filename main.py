import streamlit as st
from utils.database import get_db
from utils.ai_agents import get_ai_agents
from utils.notifications import get_notifications
from utils.config import get_config
from datetime import datetime
import pandas as pd
import plotly.express as px

# Initialize utilities
db = get_db()
ai = get_ai_agents()
notify = get_notifications()
config = get_config()

# Page configuration

# Custom CSS
st.markdown("""
    <style>
    .main {
        background-color: #f5f5f5;
    }
    .stButton>button {
        background-color: #4CAF50;
        color: white;
        border-radius: 5px;
        padding: 0.5rem 1rem;
        border: none;
    }
    .stButton>button:hover {
        background-color: #45a049;
    }
    .stTextInput>div>div>input, .stNumberInput>div>div>input, .stTextArea>div>div>textarea {
        border-radius: 5px;
        border: 1px solid #ddd;
    }
    .stSelectbox>div>div>select {
        border-radius: 5px;
        border: 1px solid #ddd;
    }
    .stDateInput>div>div>input {
        border-radius: 5px;
        border: 1px solid #ddd;
    }
    </style>
    """, unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.image("static/logo.png", width=200)
    st.title("Food Sustainability Platform")
    st.markdown("""
    ### 🌱 Connecting Communities Through Sustainable Food Practices
    """)
    
    if 'user_id' not in st.session_state:
        st.session_state.user_id = None
    
    if st.session_state.user_id:
        user = db.get_collection(config.collections["users"]).find_one({"_id": st.session_state.user_id})
        if user:
            st.markdown(f"### 👋 Welcome, {user.get('name', 'User')}!")
            st.markdown(f"**Role:** {user.get('role', 'User').title()}")
            
            # Calculate impact score
            impact = db.get_collection(config.collections["social_impact"]).find_one({"user_id": st.session_state.user_id})
            if impact:
                st.markdown(f"**Impact Score:** {impact.get('score', 0)}")
            
            if st.button("Logout"):
                st.session_state.user_id = None
                st.rerun()
        else:
            st.session_state.user_id = None
    else:
        st.markdown("### Login / Register")
        login_tab, register_tab = st.tabs(["Login", "Register"])
        
        with login_tab:
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            if st.button("Login"):
                user = db.get_collection(config.collections["users"]).find_one({
                    "email": email,
                    "password": password  # In production, use hashed passwords
                })
                if user:
                    st.session_state.user_id = user["_id"]
                    st.success("Logged in successfully!")
                    st.rerun()
                else:
                    st.error("Invalid credentials")
        
        with register_tab:
            name = st.text_input("Full Name", key="reg_name")
            email = st.text_input("Email", key="reg_email")
            phone = st.text_input("Phone Number", key="reg_phone")
            password = st.text_input("Password", type="password", key="reg_password")
            role = st.selectbox("Role", ["donor", "recipient", "supplier", "consumer"], key="reg_role")
            
            if st.button("Register"):
                existing_user = db.get_collection(config.collections["users"]).find_one({"email": email})
                if existing_user:
                    st.error("Email already registered")
                else:
                    user_id = db.insert_document(config.collections["users"], {
                        "name": name,
                        "email": email,
                        "phone": phone,
                        "password": password,  # In production, hash this
                        "role": role,
                        "created_at": datetime.now()
                    })
                    
                    # Initialize social impact profile
                    db.insert_document(config.collections["social_impact"], {
                        "user_id": user_id,
                        "meals_provided": 0,
                        "co2_saved": 0,
                        "waste_reduced": 0,
                        "score": 0
                    })
                    
                    st.session_state.user_id = user_id
                    st.success("Registration successful! You are now logged in.")
                    st.rerun()

# Main content
if st.session_state.user_id:
    user = db.get_collection(config.collections["users"]).find_one({"_id": st.session_state.user_id})
    if not user:
        st.session_state.user_id = None
        st.rerun()
    
    st.title(f"Welcome to the Food Sustainability Platform, {user.get('name', 'User')}!")
    st.markdown("""
    ### 🌍 Your one-stop solution for sustainable food practices
    Navigate through the pages in the sidebar to access different features:
    
    - 🍏 **Personalized Nutrition**: Get meal plans based on your preferences and local produce
    - 🔄 **Surplus Redistribution**: Donate or receive surplus food to reduce waste
    - ♻️ **Waste Exchange**: Connect with businesses to repurpose food waste
    - 📊 **Nutritional Impact**: Track the nutritional value of redistributed food
    - 🏆 **Social Impact**: See how your actions contribute to sustainability
    - 🌍 **Hunger Hotspots**: Identify areas in need of food assistance
    - 💰 **Micro Donations**: Support food redistribution efforts
    - 🌟 **Local Champions**: Become a leader in your community's food sustainability efforts
    """)
    
    # Show quick stats based on user role
    if user["role"] == "donor":
        donations = db.find_documents(config.collections["food_donations"], {"donor_id": st.session_state.user_id})
        st.subheader("Your Recent Donations")
        if donations:
            df = pd.DataFrame(donations)
            st.dataframe(df[["type", "quantity", "status", "created_at"]])
        else:
            st.info("You haven't made any donations yet. Visit the Surplus Redistribution page to get started!")
    
    elif user["role"] == "recipient":
        received = db.find_documents(config.collections["food_donations"], {"recipient_id": st.session_state.user_id})
        st.subheader("Your Recent Receipts")
        if received:
            df = pd.DataFrame(received)
            st.dataframe(df[["type", "quantity", "donor_id", "created_at"]])
        else:
            st.info("You haven't received any donations yet. Visit the Surplus Redistribution page to see available donations!")
    
    # Show impact dashboard
    impact = db.get_collection(config.collections["social_impact"]).find_one({"user_id": st.session_state.user_id})
    if impact:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Meals Provided", impact["meals_provided"])
        with col2:
            st.metric("CO₂ Saved (kg)", impact["co2_saved"])
        with col3:
            st.metric("Waste Reduced (kg)", impact["waste_reduced"])
        
        # Simple chart showing impact over time (simplified for demo)
        st.subheader("Your Impact Over Time")
        data = {
            "Date": ["2023-01", "2023-02", "2023-03", "2023-04"],
            "Impact Score": [10, 25, 45, 70]
        }
        fig = px.line(data, x="Date", y="Impact Score", title="Your Sustainability Journey")
        st.plotly_chart(fig)
    
else:
    st.title("Welcome to the Food Sustainability Platform")
    st.markdown("""
    ## 🌱 Connecting Communities Through Sustainable Food Practices
    
    Our platform bridges the gap between food surplus and food insecurity while promoting sustainable practices:
    
    1. **Personalized Nutrition**: Get AI-powered meal plans based on locally available produce
    2. **Surplus Redistribution**: Connect food donors with organizations that can use their surplus
    3. **Waste Exchange**: Transform food waste into valuable resources for other businesses
    4. **Impact Tracking**: Measure the nutritional and environmental impact of your actions
    
    ### How it works:
    - For **individuals**: Get healthy meal plans while supporting local producers
    - For **businesses**: Reduce waste and contribute to your community
    - For **organizations**: Access surplus food to support those in need
    
    Please login or register to get started!
    """)
    
    st.image("static/placeholder.jpg", caption="Building a sustainable food ecosystem together")