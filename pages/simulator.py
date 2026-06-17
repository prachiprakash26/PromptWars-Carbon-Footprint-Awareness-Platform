import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

st.title("🔮 Scenario Simulator")

# Check if user is logged in
if "current_user" not in st.session_state or st.session_state.current_user is None:
    st.warning("Please sign in or enter a username in the sidebar to use the simulator.")
    st.stop()

user = st.session_state.current_user
db = st.session_state.db
simulator_agent = st.session_state.simulator_agent
calculator = st.session_state.calculator

# Fetch latest assessment
latest = db.get_latest_assessment(user["id"])

# Baseline setup
if latest:
    calc_data = latest["calculation_data"]
    transport_km = sum(calc_data.get("transport_weekly_km", {}).values())
    elec_kwh = calc_data.get("electricity_monthly_kwh", 200.0)
    solar_pct = calc_data.get("electricity_solar_pct", 0.0)
    diet = calc_data.get("food_diet_type", "vegetarian")
    
    baseline_transport = latest["transport_emissions"]
    baseline_electricity = latest["electricity_emissions"]
    baseline_food = latest["food_emissions"]
    baseline_shopping = latest["shopping_emissions"]
    baseline_total = latest["total_emissions"]
else:
    # Use average national default values
    calc_data = {
        "transport_weekly_km": {"petrol_car": 100.0, "metro": 30.0},
        "flights_annual_km": {"domestic": 1000, "international": 2000},
        "electricity_monthly_kwh": 200,
        "electricity_solar_pct": 0,
        "food_diet_type": "vegetarian",
        "shopping_items_annual": {"clothing": 15, "electronics": 2, "household": 10}
    }
    
    res = calculator.calculate_footprint(calc_data)
    baseline_transport = res["transportation"]
    baseline_electricity = res["electricity"]
    baseline_food = res["food"]
    baseline_shopping = res["shopping"]
    baseline_total = res["total_kg_co2"]
    
    transport_km = 130.0
    elec_kwh = 200.0
    solar_pct = 0.0
    diet = "vegetarian"

st.subheader("Simulate Lifestyle Adjustments")
st.write("Adjust the parameters below to see how modifications in your transportation, energy, and diet affect your annual carbon footprint.")

col_sim1, col_sim2 = st.columns([1, 1])

with col_sim1:
    st.markdown("#### 🛠️ Modify Parameters")
    
    # Sim Sliders
    sim_transport_reduction = st.slider(
        "Reduce vehicle travel distance by (%)", 
        0, 100, 0, step=5,
        help="Simulate reducing your weekly driving or public transit travel distance by this percentage."
    )
    sim_solar_share = st.slider(
        "Increase solar electricity share to (%)", 
        int(solar_pct), 100, int(solar_pct),
        help="Simulate the transition from utility grid power to clean residential solar panels."
    )
    
    diet_options = ["vegan", "vegetarian", "pescatarian", "meat_heavy"]
    sim_diet = st.selectbox(
        "Change diet to:", 
        options=diet_options,
        index=diet_options.index(diet),
        help="Choose a simulated food diet configuration to project its carbon offsets."
    )
    
    # Perform math calculations for the parameters
    simulated_transport = baseline_transport * (1 - (sim_transport_reduction / 100.0))
    
    # Blended solar electricity calculation
    grid_factor = calculator.get_factor("electricity", "grid")
    solar_factor = calculator.get_factor("electricity", "solar")
    solar_pct_dec = sim_solar_share / 100.0
    blended_factor = (solar_pct_dec * solar_factor) + ((1.0 - solar_pct_dec) * grid_factor)
    simulated_electricity = elec_kwh * 12 * blended_factor
    
    # Diet change
    simulated_food = calculator.calculate_food(sim_diet)
    simulated_shopping = baseline_shopping # Keep constant for this simple calculator
    
    simulated_total = round(simulated_transport + simulated_electricity + simulated_food + simulated_shopping, 2)
    diff = baseline_total - simulated_total
    reduction_pct = (diff / baseline_total) * 100 if baseline_total > 0 else 0.0

with col_sim2:
    st.markdown("#### 📊 Current vs Simulated Footprint")
    
    categories = ["Transportation", "Electricity", "Food", "Shopping"]
    baseline_vals = [baseline_transport, baseline_electricity, baseline_food, baseline_shopping]
    sim_vals = [simulated_transport, simulated_electricity, simulated_food, simulated_shopping]
    
    fig = go.Figure(data=[
        go.Bar(name='Current (Baseline)', x=categories, y=baseline_vals, marker_color='#00b4db'),
        go.Bar(name='Simulated', x=categories, y=sim_vals, marker_color='#11998e')
    ])
    
    fig.update_layout(
        barmode='group',
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.1)", title="kg CO2 / Year"),
        font=dict(color="#ffffff" if st.get_option("theme.base") == "dark" else "#000000"),
        margin=dict(t=10, b=10, l=10, r=10)
    )
    st.plotly_chart(fig, use_container_width=True)

# Detailed savings metric cards
col_card1, col_card2 = st.columns(2)
with col_card1:
    st.markdown(f"""
        <div class="card" style="text-align: center;">
            <div style="font-size: 0.95rem; color: var(--text-color); opacity: 0.8;">Annual Carbon Saved</div>
            <div style="font-size: 2.2rem; font-weight: 700; color: #11998e;">{diff:,.1f} kg CO2</div>
            <div style="font-size: 0.85rem; opacity: 0.7; margin-top: 5px;">Equivalent to planting {int(diff/22)} trees!</div>
        </div>
    """, unsafe_allow_html=True)
with col_card2:
    # Estimate financial savings: say ₹10 per kg CO2 saved in fuel/utility costs
    financial_savings = diff * 8.5
    st.markdown(f"""
        <div class="card" style="text-align: center;">
            <div style="font-size: 0.95rem; color: var(--text-color); opacity: 0.8;">Estimated Financial Savings</div>
            <div style="font-size: 2.2rem; font-weight: 700; color: #00b4db;">₹{financial_savings:,.2f} / yr</div>
            <div style="font-size: 0.85rem; opacity: 0.7; margin-top: 5px;">Based on average fuel/electricity tariff offsets</div>
        </div>
    """, unsafe_allow_html=True)

# Save manual simulation run
if st.button("💾 Save Simulation Run", help="Record this specific manual slider simulation to your SQLite logging history."):
    sim_details = {
        "scenario": "Parameter adjustment slider run",
        "transport_reduction_pct": sim_transport_reduction,
        "solar_share_pct": sim_solar_share,
        "diet_selection": sim_diet,
        "financial_impact": f"Saves ₹{financial_savings:,.0f} annually",
        "feasibility": "High"
    }
    db.save_simulation(
        user_id=user["id"],
        current_emissions=baseline_total,
        simulated_emissions=simulated_total,
        details=sim_details
    )
    st.success("Manual simulation scenario cached to your profile!")

# AI What-If Scenario Section
st.markdown("---")
st.subheader("🤖 Ask our Simulation Agent")
st.write("Enter a description of what lifestyle change you want to simulate. The AI agent will model the emissions decrease, compute the feasibility, and explain the financial impacts.")

ai_query = st.text_input("Example: 'What if I replace my petrol car commutes with the metro twice per week and switch to vegan food?'", help="Describe your simulated changes in plain language.")

if st.button("🔮 Run AI What-If Simulation", help="Invoke the simulation agent to analyze your what-if text description."):
    if ai_query:
        with st.spinner("Invoking Scenario Simulator Agent..."):
            current_profile = {
                "transportation": baseline_transport,
                "electricity": baseline_electricity,
                "food": baseline_food,
                "shopping": baseline_shopping,
                "total_kg_co2": baseline_total
            }
            
            # Run simulation agent
            res_sim = simulator_agent.process(current_profile, ai_query)
            
            st.markdown(f"### Results for: *\"{ai_query}\"*")
            
            col_ai1, col_ai2 = st.columns(2)
            with col_ai1:
                st.markdown(f"""
                    <div class="card">
                        <h4>🌍 Simulation Summary</h4>
                        <p><strong>Current footprint:</strong> {res_sim.current_emissions:,.1f} kg CO2</p>
                        <p><strong>Simulated footprint:</strong> {res_sim.simulated_emissions:,.1f} kg CO2</p>
                        <p><strong>Total Reduction:</strong> <span style="color:#11998e;font-weight:700;">{res_sim.reduction_percentage:.1f}%</span></p>
                        <p><strong>Feasibility:</strong> {res_sim.feasibility}</p>
                    </div>
                """, unsafe_allow_html=True)
            with col_ai2:
                st.markdown(f"""
                    <div class="card">
                        <h4>💰 Estimated Value</h4>
                        <p><strong>Financial Impact:</strong> {res_sim.financial_impact}</p>
                        <p><strong>Reasoning & Assumptions:</strong></p>
                        <p style="font-size:0.9rem;color:#bbb;">{res_sim.reasoning_summary}</p>
                    </div>
                """, unsafe_allow_html=True)
                
            # Log AI Simulation details
            ai_sim_details = {
                "scenario": ai_query,
                "reduction_percentage": res_sim.reduction_percentage,
                "financial_impact": res_sim.financial_impact,
                "feasibility": res_sim.feasibility,
                "reasoning": res_sim.reasoning_summary
            }
            db.save_simulation(
                user_id=user["id"],
                current_emissions=res_sim.current_emissions,
                simulated_emissions=res_sim.simulated_emissions,
                details=ai_sim_details
            )
            st.toast("AI Simulation details logged!", icon="🔮")
    else:
        st.warning("Please type a what-if query first.")
