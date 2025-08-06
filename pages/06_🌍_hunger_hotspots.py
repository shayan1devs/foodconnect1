import datetime
import streamlit as st
from utils.database import get_db
from utils.ai_agents import get_ai_agents
from utils.config import get_config
import pandas as pd
import plotly.express as px
from datetime import datetime 
import pydeck as pdk

db = get_db()
ai = get_ai_agents()
config = get_config()

def display_hunger_hotspots():
    st.title("🌍 Hunger Hotspot Predictive Analytics")
    st.markdown("""
    ### Identify areas at risk of food insecurity
    """)

    if 'user_id' not in st.session_state or not st.session_state.user_id:
        st.warning("Please login to access hunger hotspot features")
        return

    user = db.get_collection(config.collections["users"]).find_one({"_id": st.session_state.user_id})
    if not user:
        st.error("User not found")
        return

    # Get historical data
    try:
        historical_data = list(db.find_documents(config.collections["hunger_hotspots"], {}, 100))
    except Exception as e:
        st.error(f"Failed to load historical data: {str(e)}")
        historical_data = []

    # Get current data
    current_data = {
        "time_period": datetime.now().strftime("%Y-%m"),
        "donation_trends": list(db.aggregate(config.collections["food_donations"], [
            {"$group": {
                "_id": "$location.address",
                "count": {"$sum": 1}
            }}
        ])),
        "request_trends": list(db.aggregate(config.collections["food_requests"], [
            {"$match": {"status": "requested"}},
            {"$group": {
                "_id": "$location.address",
                "count": {"$sum": 1}
            }}
        ]))
    }

    # Predict hotspots
    try:
        with st.spinner("Analyzing food security trends..."):
            hotspots = ai.predict_hunger_hotspots(historical_data, current_data)
            
            if not hotspots or not isinstance(hotspots, dict):
                st.error("Invalid response from AI model")
                return
                
            if "hotspots" not in hotspots:
                hotspots["hotspots"] = []
                
    except Exception as e:
        st.error(f"Failed to analyze hunger hotspots: {str(e)}")
        hotspots = {"hotspots": []}

    # Display results
    if hotspots["hotspots"]:
        st.subheader("Current Hunger Hotspots")
        
        # Convert to DataFrame for display
        hotspots_df = pd.DataFrame(hotspots["hotspots"])
        
        # Add default values if missing
        if "latitude" not in hotspots_df.columns:
            hotspots_df["latitude"] = 0
        if "longitude" not in hotspots_df.columns:
            hotspots_df["longitude"] = 0
        if "severity" not in hotspots_df.columns:
            hotspots_df["severity"] = 1
        
        # Map visualization
        try:
            st.pydeck_chart(pdk.Deck(
                map_style="mapbox://styles/mapbox/light-v9",
                initial_view_state=pdk.ViewState(
                    latitude=hotspots_df["latitude"].mean() or 0,
                    longitude=hotspots_df["longitude"].mean() or 0,
                    zoom=10,
                    pitch=50,
                ),
                layers=[
                    pdk.Layer(
                        "HeatmapLayer",
                        data=hotspots_df,
                        get_position=["longitude", "latitude"],
                        get_weight="severity",
                        radius=500,
                        intensity=1,
                        threshold=0.1,
                        pickable=True,
                        extruded=True,
                    ),
                ],
                tooltip={
                    "html": "<b>Area:</b> {name}<br><b>Severity:</b> {severity}",
                    "style": {
                        "backgroundColor": "steelblue",
                        "color": "white"
                    }
                }
            ))
        except Exception as e:
            st.error(f"Failed to render map: {str(e)}")
        
        # Table view
        display_cols = ["name", "severity", "population_affected", "trend"]
        display_cols = [col for col in display_cols if col in hotspots_df.columns]
        st.dataframe(hotspots_df[display_cols])
        
        # Time series analysis
        st.subheader("Historical Trends")
        if historical_data:
            try:
                hist_df = pd.DataFrame(historical_data)
                if "time_period" in hist_df.columns and "severity_index" in hist_df.columns:
                    fig = px.line(hist_df, x="time_period", y="severity_index",
                                 title="Hunger Severity Over Time",
                                 labels={"time_period": "Time Period", "severity_index": "Severity Index"})
                    st.plotly_chart(fig)
                else:
                    st.warning("Historical data missing required fields")
            except Exception as e:
                st.error(f"Failed to plot historical trends: {str(e)}")
        else:
            st.info("No historical data available")
    else:
        st.warning("No hunger hotspots identified in current analysis")

if __name__ == "__main__":
    display_hunger_hotspots()