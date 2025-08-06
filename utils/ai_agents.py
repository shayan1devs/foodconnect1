import streamlit as st
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import Dict, Any, List, Optional
import json
from datetime import datetime
from langgraph.graph import StateGraph
from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda
import os
from dotenv import load_dotenv

from bson import ObjectId
import json

# Add this custom encoder class
class JSONEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, ObjectId):
            return str(o)
        return json.JSONEncoder.default(self, o)

# Load environment variables
load_dotenv()

class AIAgents:
    def __init__(self):
        try:
            # Get Google API key from environment variables
            google_api_key = os.getenv("GOOGLE_API_KEY")
            if not google_api_key:
                raise ValueError("Google API key not found in environment variables")
            
            self.llm = ChatGoogleGenerativeAI(
                model="gemini-1.5-flash",
                google_api_key=google_api_key,
                temperature=0.7
            )
        except Exception as e:
            st.error(f"Failed to initialize AI Agents: {e}")
            raise
        
    def generate_meal_plan(self, user_profile: Dict[str, Any], local_produce: List[Dict[str, Any]]) -> Dict[str, Any]:
        system_prompt = """You are a nutritionist AI that creates personalized meal plans based on user preferences, 
        dietary restrictions, and locally available produce. Generate a 7-day meal plan with breakfast, lunch, 
        and dinner options that are nutritious, delicious, and use ingredients that are currently in season and 
        available from local suppliers."""
        
        user_prompt = f"""
        User Profile:
        - Age: {user_profile.get('age', 'N/A')}
        - Gender: {user_profile.get('gender', 'N/A')}
        - Dietary Preferences: {', '.join(user_profile.get('dietary_preferences', []))}
        - Allergies: {', '.join(user_profile.get('allergies', []))}
        - Health Goals: {', '.join(user_profile.get('health_goals', []))}
        - Activity Level: {user_profile.get('activity_level', 'moderate')}
        
        Available Local Produce:
        {json.dumps(local_produce, indent=2)}
        
        Please generate a detailed meal plan with recipes and nutritional information.
        """
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = self.llm.invoke(messages)
        return json.loads(response.content)
    
    def match_surplus_food(self, food_donation: Dict[str, Any], recipients: List[Dict[str, Any]]) -> Dict[str, Any]:
        system_prompt = """You are an AI that matches surplus food donations with organizations that can use them. 
        Analyze the food donation details and match it with the most suitable recipient based on their needs, 
        capacity, and location proximity."""
        
        user_prompt = f"""
        Food Donation Details:
        - Type: {food_donation.get('type', 'N/A')}
        - Quantity: {food_donation.get('quantity', 'N/A')}
        - Expiry Date: {food_donation.get('expiry_date', 'N/A')}
        - Location: {food_donation.get('location', {}).get('address', 'N/A')}
        - Special Requirements: {food_donation.get('special_requirements', 'None')}
        
        Potential Recipients:
        {json.dumps(recipients, indent=2)}
        
        Please select the best match and provide a justification for your choice.
        """
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = self.llm.invoke(messages)
        return json.loads(response.content)
    
    def create_waste_exchange(self, waste_material: Dict[str, Any], potential_users: List[Dict[str, Any]]) -> Dict[str, Any]:
        system_prompt = """You are an AI that facilitates waste exchange between businesses. Analyze the waste material 
        and match it with businesses that can repurpose it. Provide details on how the waste can be transformed 
        and used by the receiving business."""
        
        user_prompt = f"""
        Waste Material Details:
        - Type: {waste_material.get('type', 'N/A')}
        - Quantity: {waste_material.get('quantity', 'N/A')}
        - Composition: {waste_material.get('composition', 'N/A')}
        - Location: {waste_material.get('location', {}).get('address', 'N/A')}
        
        Potential Users:
        {json.dumps(potential_users, indent=2)}
        
        Please select the best match and explain how the waste can be repurposed.
        """
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = self.llm.invoke(messages)
        return json.loads(response.content)
    
    def calculate_nutritional_impact(self, food_items: List[Dict[str, Any]]) -> Dict[str, Any]:
     system_prompt = """You are a nutritional analysis AI...""" # keep your existing prompt
        
    # Use the custom encoder
     user_prompt = f"""
     Food Items:
     {json.dumps(food_items, indent=2, cls=JSONEncoder)}
     """
    
     messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt)
    ]
    
     response = self.llm.invoke(messages)
     return json.loads(response.content)
    def predict_hunger_hotspots(self, historical_data: List[Dict[str, Any]], current_data: Dict[str, Any]) -> Dict[str, Any]:
        system_prompt = """You are an AI that predicts areas at risk of food insecurity. Analyze the historical data 
        and current conditions to identify potential hunger hotspots. Consider factors like food supply, demand, 
        economic conditions, and seasonal patterns."""
        
        user_prompt = f"""
        Historical Data:
        {json.dumps(historical_data, indent=2)}
        
        Current Conditions:
        {json.dumps(current_data, indent=2)}
        
        Please identify potential hunger hotspots and predict the severity of food insecurity in each area.
        """
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = self.llm.invoke(messages)
        return json.loads(response.content)

# Initialize AI Agents
@st.cache_resource
def get_ai_agents():
    return AIAgents()