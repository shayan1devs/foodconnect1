import streamlit as st
from utils.database import get_db
from utils.notifications import get_notifications
from utils.config import get_config
from datetime import datetime
import pandas as pd
import random

def display_micro_donations():
    db = get_db()
    notify = get_notifications()
    config = get_config()

    st.title("💰 Micro-Donation System")
    st.markdown("""
    ### Support food redistribution efforts with small contributions
    """)

    if 'user_id' not in st.session_state or not st.session_state.user_id:
        st.warning("Please login to access micro-donation features")
        return

    user = db.get_collection(config.collections["users"]).find_one({"_id": st.session_state.user_id})
    if not user:
        st.error("User not found")
        return

    # Get user's impact score
    impact = db.get_collection(config.collections["social_impact"]).find_one(
        {"user_id": st.session_state.user_id})

    if not impact:
        st.error("Impact data not found")
        return

    # Display mock data first
    st.subheader("Community Impact")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Meals Funded", "1,248")
    with col2:
        st.metric("CO₂ Emissions Saved", "624 kg")
    with col3:
        st.metric("Food Waste Reduced", "312 kg")

    # Show donation impact visualization
    st.subheader("How Your Donation Helps")
    impact_data = {
        "Category": ["Meals Provided", "CO₂ Saved", "Waste Reduced"],
        "Impact per $1": [2, 1, 0.5]  # Example metrics
    }
    st.bar_chart(pd.DataFrame(impact_data).set_index("Category"))

    # Real donation form
    st.subheader("Make a Donation")
    with st.form("donation_form"):
        amount = st.number_input("Amount ($)", 
                               min_value=1.0, 
                               max_value=100.0, 
                               value=5.0,
                               step=1.0)
        message = st.text_area("Optional Message", "Supporting food sustainability efforts!")
        anonymous = st.checkbox("Donate Anonymously")
        
        if st.form_submit_button("Make Micro-Donation"):
            donation_data = {
                "user_id": st.session_state.user_id,
                "amount": amount,
                "message": message,
                "anonymous": anonymous,
                "status": "completed",
                "created_at": datetime.now()
            }
            
            try:
                # Save to database
                donation_id = db.insert_document(config.collections["micro_donations"], donation_data)
                
                # Update impact scores
                db.get_collection(config.collections["social_impact"]).update_one(
                    {"user_id": st.session_state.user_id},
                    {"$inc": {
                        "meals_provided": int(amount * 2),
                        "co2_saved": amount,
                        "waste_reduced": amount * 0.5,
                        "score": int(amount * 3)
                    }}
                )
                
                # Notify user
                notify_success = notify.send_whatsapp_message(
                    to=user.get("phone", ""),
                    message=f"""
                    💰 Donation Confirmation 💰
                    
                    Thank you for your ${amount:.2f} donation!
                    
                    Your contribution will provide:
                    - {int(amount*2)} meals to those in need
                    - Offset {amount:.1f}kg of CO₂ emissions
                    - Prevent {amount*0.5:.1f}kg of food waste
                    
                    We appreciate your support!
                    """
                )
                
                if notify_success:
                    st.success(f"Thank you for your ${amount:.2f} donation!")
                    st.balloons()
                else:
                    st.success(f"Thank you for your ${amount:.2f} donation! (Notification failed to send)")
            except Exception as e:
                st.error(f"Error processing donation: {str(e)}")

    # Show donation history (combining mock and real data)
    st.subheader("Your Donation History")

    # Generate some mock historical data
    mock_donations = [
        {"amount": 10, "date": "2023-11-15", "message": "First donation"},
        {"amount": 5, "date": "2023-12-01", "message": "Monthly support"}
    ]

    # Get real donations from database
    real_donations = db.find_documents(config.collections["micro_donations"],
                                     {"user_id": st.session_state.user_id}, 10)

    # Combine and display
    all_donations = mock_donations + [
        {"amount": d["amount"], 
         "date": d["created_at"].strftime("%Y-%m-%d"),
         "message": d.get("message", "")}
        for d in real_donations
    ]

    if all_donations:
        df = pd.DataFrame(all_donations)
        st.dataframe(df.sort_values("date", ascending=False))
    else:
        st.info("You haven't made any donations yet")

    # Impact calculator
    st.subheader("Impact Calculator")
    donation_amount = st.slider("Calculate impact of:", 1, 100, 10)
    st.write(f"${donation_amount} could provide:")
    st.write(f"- {donation_amount * 2} meals")
    st.write(f"- Offset {donation_amount}kg of CO₂")
    st.write(f"- Prevent {donation_amount * 0.5}kg of waste")

if __name__ == "__main__":
    display_micro_donations()