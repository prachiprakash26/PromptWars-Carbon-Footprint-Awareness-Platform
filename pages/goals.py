import streamlit as st
from datetime import datetime, date

st.title("🎯 Goals Tracker")

# Check if user is logged in
if "current_user" not in st.session_state or st.session_state.current_user is None:
    st.warning("Please sign in or enter a username in the sidebar to track your goals.")
    st.stop()

user = st.session_state.current_user
db = st.session_state.db
calculator = st.session_state.calculator

# Fetch latest assessment
latest = db.get_latest_assessment(user["id"])
goals = db.get_goals(user["id"])

st.subheader("Create a New Carbon Reduction Goal")
st.write("Commit to specific reduction goals. We will monitor your progress based on your calculator logs.")

if not latest:
    st.warning("⚠️ **No baseline emissions found.** We recommend logging your emissions using the **Carbon Calculator** first so that you can set measurable reduction targets from a realistic baseline.")

# Goal setup form
with st.form("new_goal_form"):
    category = st.selectbox(
        "Goal Category",
        ["overall", "transportation", "electricity", "food", "shopping"],
        help="Select which carbon emission category you want to target with this goal."
    )
    
    target_reduction_pct = st.slider(
        "Target Carbon Reduction (%)", 
        5.0, 50.0, 15.0, step=1.0,
        help="Select the percentage of carbon emissions you plan to reduce."
    )
    
    # Target date
    target_date_val = st.date_input(
        "Target Date", 
        value=date(2027, 6, 17),
        help="Choose the deadline date to achieve this carbon reduction."
    )
    
    description = st.text_input(
        "Goal Description", 
        placeholder="e.g., Use metro thrice weekly and replace incandescent bulbs with LEDs.",
        help="Describe the specific action steps you will take to meet this goal."
    )
    
    submit_goal = st.form_submit_button(
        "🎯 Set Reduction Goal", 
        type="primary",
        help="Save this carbon reduction target goal to your profile tracker."
    )
    
    if submit_goal:
        # Determine current value based on latest assessment
        if latest:
            if category == "overall":
                current_value = latest["total_emissions"]
            else:
                current_value = latest[f"{category}_emissions"]
        else:
            # Fallback default baseline
            baselines = {
                "overall": 4400.0,
                "transportation": 2100.0,
                "electricity": 1100.0,
                "food": 900.0,
                "shopping": 300.0
            }
            current_value = baselines[category]
            
        target_value = current_value * (1 - (target_reduction_pct / 100.0))
        
        if not description:
            description = f"Reduce {category} carbon footprint by {target_reduction_pct}%"
            
        db.save_goal(
            user_id=user["id"],
            category=category,
            description=description,
            target_reduction_pct=target_reduction_pct,
            current_value=current_value,
            target_value=target_value,
            target_date=target_date_val.isoformat()
        )
        st.success(f"Goal set! Target: reduce {category} emissions from {current_value:,.1f} to {target_value:,.1f} kg CO2.")
        st.rerun()

# List active goals
st.markdown("---")
st.subheader("Your Carbon Reduction Goals")

if goals:
    active_goals = [g for g in goals if g["status"] == "active"]
    completed_goals = [g for g in goals if g["status"] != "active"]
    
    if active_goals:
        st.markdown("### 🏃 Active Goals")
        for g in active_goals:
            # Check progress if latest assessment is available
            if latest:
                if g["category"] == "overall":
                    current_actual = latest["total_emissions"]
                else:
                    current_actual = latest[f"{g['category']}_emissions"]
            else:
                current_actual = g["current_value"]
                
            # Progress calculation: how close is current_actual to target_value compared to current_value?
            total_needed = g["current_value"] - g["target_value"]
            total_achieved = g["current_value"] - current_actual
            
            if total_needed <= 0:
                progress_pct = 100.0 if current_actual <= g["target_value"] else 0.0
            else:
                progress_pct = max(0.0, min(100.0, (total_achieved / total_needed) * 100.0))
                
            col_g1, col_g2 = st.columns([3, 1])
            with col_g1:
                st.markdown(f"""
                    <div class="card" style="margin-bottom: 5px;">
                        <h4>🎯 {g['category'].upper()} REDUCTION ({g['target_reduction_pct']:.0f}%)</h4>
                        <p style="margin:4px 0;">{g['description']}</p>
                        <p style="font-size:0.85rem;color:#aaa;margin-bottom:10px;">
                            Baseline: {g['current_value']:,.1f} kg | 
                            Target: {g['target_value']:,.1f} kg | 
                            Current Actual: {current_actual:,.1f} kg
                        </p>
                    </div>
                """, unsafe_allow_html=True)
                st.progress(progress_pct / 100.0)
                st.write(f"Progress: {progress_pct:.1f}%")
                
            with col_g2:
                st.write("")
                st.write("")
                if st.button("Mark Completed", key=f"comp_{g['id']}"):
                    db.update_goal_status(g["id"], "completed")
                    st.success("Goal marked as completed! Let's save the planet! 🌎")
                    st.rerun()
            st.markdown("<br>", unsafe_allow_html=True)
            
    if completed_goals:
        st.markdown("### 🎉 Achieved Goals")
        for g in completed_goals:
            st.markdown(f"""
                <div class="card" style="border: 1px solid #11998e; background-color: rgba(17,153,142,0.05); margin-bottom: 10px;">
                    <h4 style="color: #11998e; margin: 0;">✅ {g['category'].upper()} REDUCTION - COMPLETED</h4>
                    <p style="margin: 4px 0;">{g['description']}</p>
                    <span style="font-size: 0.8rem; color: var(--text-color); opacity: 0.75;">Target Date: {g['target_date']}</span>
                </div>
            """, unsafe_allow_html=True)
else:
    st.write("You don't have any carbon reduction goals yet. Define one above!")
