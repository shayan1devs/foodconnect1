import streamlit as st
from utils.database import get_db
from utils.ai_agents import get_ai_agents
from utils.config import get_config
from utils.langgraph_flows import get_langgraph_flows
import pandas as pd
import plotly.express as px

db = get_db()
ai = get_ai_agents()
config = get_config()
flows = get_langgraph_flows()

st.title("📊 Nutritional Impact Tracking")
st.markdown("""
### Track the nutritional value of redistributed food
""")

if 'user_id' not in st.session_state or not st.session_state.user_id:
    st.warning("Please login to access nutritional impact features")
    st.stop()

user = db.get_collection(config.collections["users"]).find_one({"_id": st.session_state.user_id})
if not user:
    st.error("User not found")
    st.stop()

# Calculate impact for donations
if user["role"] in ["donor", "recipient"]:
    st.subheader("Your Nutritional Impact")
    
    # Get relevant food items
    if user["role"] == "donor":
        food_items = db.find_documents(config.collections["food_donations"],
                                     {"donor_id": st.session_state.user_id}, 100)
    else:
        food_items = db.find_documents(config.collections["food_donations"],
                                     {"recipient_id": st.session_state.user_id}, 100)
    
    if food_items:
        # Use LangGraph workflow to calculate impact
        result = flows.run_workflow("impact_calculation", {
            "food_items": food_items
        })
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### Nutritional Impact")
            if "nutritional_impact" in result:
                st.json(result["nutritional_impact"])
            else:
                st.info("No nutritional data available")
        
        with col2:
            st.markdown("#### Environmental Impact")
            if "environmental_impact" in result:
                co2 = result["environmental_impact"].get("co2_saved", 0)
                waste = result["environmental_impact"].get("waste_reduced", 0)
                
                st.metric("CO₂ Saved (kg)", f"{co2:.1f}")
                st.metric("Waste Reduced (kg)", f"{waste:.1f}")
            else:
                st.info("No environmental data available")
        
        # Visualization
        st.subheader("Impact Over Time")
        impact_data = db.aggregate(config.collections["food_donations"], [
            {"$match": {"donor_id" if user["role"] == "donor" else "recipient_id": st.session_state.user_id}},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m", "date": "$created_at"}},
                "count": {"$sum": 1},
                "total_quantity": {"$sum": {"$toDouble": {"$arrayElemAt": [{"$split": ["$quantity", " "]}, 0]}}}
            }},
            {"$sort": {"_id": 1}}
        ])
        
        if impact_data:
            df = pd.DataFrame(impact_data)
            fig = px.line(df, x="_id", y=["count", "total_quantity"],
                         title="Your Food Redistribution Activity",
                         labels={"_id": "Month", "value": "Count/Quantity", "variable": "Metric"},
                         markers=True)
            st.plotly_chart(fig)
        else:
            st.info("No historical data available for visualization")
    else:
        st.info(f"You haven't {'donated' if user['role'] == 'donor' else 'received'} any food items yet")
else:
    st.info("Nutritional impact tracking is available for donors and recipients only")