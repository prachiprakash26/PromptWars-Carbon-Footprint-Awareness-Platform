import streamlit as st
import plotly.express as px
import pandas as pd

st.title("🧮 Carbon Footprint Calculator")

# Check if user is logged in
if "current_user" not in st.session_state or st.session_state.current_user is None:
    st.warning("Please sign in or enter a username in the sidebar to use the calculator.")
    st.stop()

user = st.session_state.current_user
calculator = st.session_state.calculator
db = st.session_state.db

st.write("Complete the form below to determine your annual carbon footprint. Adjust parameters for each category.")

# Create tabs for categories
tab_trans, tab_flights, tab_electric, tab_food, tab_shop = st.tabs([
    "🚗 Land Transport", 
    "✈️ Flights", 
    "⚡ Electricity", 
    "🍲 Diet & Food", 
    "🛍️ Shopping"
])

# Initialize data dicts
transport_weekly_km = {}
flights_annual_km = {}
shopping_items_annual = {}

with tab_trans:
    st.markdown("### Weekly Travel Habits")
    st.write("Input the average distance (in kilometers) you travel each week by vehicle type:")
    
    transport_weekly_km["petrol_car"] = st.slider("Petrol Car (km/week)", 0, 1000, 100, help="Average weekly kilometers driven in a petrol vehicle.")
    transport_weekly_km["diesel_car"] = st.slider("Diesel Car (km/week)", 0, 1000, 0, help="Average weekly kilometers driven in a diesel vehicle.")
    transport_weekly_km["electric_car"] = st.slider("Electric Car (km/week)", 0, 1000, 0, help="Average weekly kilometers driven in an electric vehicle (EV).")
    transport_weekly_km["hybrid_car"] = st.slider("Hybrid Car (km/week)", 0, 1000, 0, help="Average weekly kilometers driven in a hybrid gasoline-electric vehicle.")
    transport_weekly_km["motorcycle"] = st.slider("Motorcycle/Scooter (km/week)", 0, 500, 20, help="Average weekly kilometers driven on a two-wheeler.")
    transport_weekly_km["bus"] = st.slider("Bus (km/week)", 0, 500, 10, help="Average weekly passenger-kilometers traveled by bus.")
    transport_weekly_km["train"] = st.slider("Local/National Train (km/week)", 0, 500, 0, help="Average weekly passenger-kilometers traveled by national rail.")
    transport_weekly_km["metro"] = st.slider("Metro/Subway (km/week)", 0, 500, 30, help="Average weekly passenger-kilometers traveled by metro transit.")

with tab_flights:
    st.markdown("### Annual Flight Habits")
    st.write("Input the total distance (in kilometers) you fly annually:")
    
    flights_annual_km["domestic"] = st.number_input("Domestic Flights (km/year)", min_value=0, max_value=50000, value=1000, step=500, help="Total distance flown on short-haul domestic flights annually.")
    flights_annual_km["international"] = st.number_input("International Flights (km/year)", min_value=0, max_value=200000, value=2000, step=1000, help="Total distance flown on long-haul international flights annually.")

with tab_electric:
    st.markdown("### Electricity & Clean Energy")
    st.write("Input your monthly electricity metrics and clean energy shares:")
    
    electricity_region = st.selectbox(
        "Your Grid Region",
        options=["IN", "US", "EU", "GLOBAL"],
        format_func=lambda x: {
            "IN": "India (0.820 kg CO2/kWh)",
            "US": "United States (0.370 kg CO2/kWh)",
            "EU": "Europe (0.230 kg CO2/kWh)",
            "GLOBAL": "Global Average (0.475 kg CO2/kWh)"
        }[x],
        help="Select the regional power grid context that supplies your home electricity."
    )
    electricity_monthly_kwh = st.number_input("Electricity Consumption (kWh/month)", min_value=0, max_value=5000, value=200, step=10, help="Monthly electricity usage in kilowatt-hours as shown on your power bill.")
    electricity_solar_pct = st.slider("Solar Power Share (% of total electricity)", 0, 100, 0, help="Percentage of electricity sourced from clean residential solar panels.")

with tab_food:
    st.markdown("### Diet & Food Habits")
    st.write("Select the description that best fits your daily eating habits:")
    
    diet_options = {
        "vegan": "🌱 Vegan (No animal products, emissions: 1.5 kg CO2/day)",
        "vegetarian": "🥦 Vegetarian (Dairy/eggs, no meat, emissions: 2.5 kg CO2/day)",
        "pescatarian": "🐟 Pescatarian (Fish and veg, no poultry/red meat, emissions: 3.8 kg CO2/day)",
        "meat_heavy": "🥩 Meat-Heavy (Regular beef/chicken consumption, emissions: 7.2 kg CO2/day)"
    }
    
    food_diet_type = st.radio(
        "Primary Diet Type",
        options=list(diet_options.keys()),
        format_func=lambda x: diet_options[x],
        help="Select the diet option that best describes your daily food intake profile."
    )

with tab_shop:
    st.markdown("### Shopping & Purchasing Habits")
    st.write("Input the number of new items you purchase annually:")
    
    shopping_items_annual["clothing"] = st.slider("New Clothing Items (items/year)", 0, 100, 15, help="Number of new apparel items purchased annually.")
    shopping_items_annual["electronics"] = st.slider("New Electronics (phones, laptops, TVs/year)", 0, 10, 2, help="Number of new consumer electronic devices purchased annually.")
    shopping_items_annual["household"] = st.slider("New Household Items (furniture, appliances/year)", 0, 50, 10, help="Number of new home appliances or household items purchased annually.")

# Trigger Calculation
st.markdown("---")
if st.button("📊 Calculate & Log Footprint", type="primary", help="Execute emissions calculations and save this assessment to your profile database."):
    input_data = {
        "transport_weekly_km": transport_weekly_km,
        "flights_annual_km": flights_annual_km,
        "electricity_monthly_kwh": electricity_monthly_kwh,
        "electricity_solar_pct": electricity_solar_pct,
        "electricity_region": electricity_region,
        "food_diet_type": food_diet_type,
        "shopping_items_annual": shopping_items_annual
    }
    
    # Run calculator
    res = calculator.calculate_footprint(input_data)
    
    # Store calculated footprint details in DB
    assessment_id = db.save_assessment(
        user_id=user["id"],
        transport_emissions=res["transportation"],
        flight_emissions=0.0,
        electricity_emissions=res["electricity"],
        food_emissions=res["food"],
        shopping_emissions=res["shopping"],
        total_emissions=res["total_kg_co2"],
        calculation_data=input_data
    )
    
    st.success(f"Assessment successfully logged! Total emissions: **{res['total_kg_co2']:,.1f} kg CO2/year**")
    
    # Display Breakdown Layout
    col_res1, col_res2 = st.columns([1, 1])
    
    with col_res1:
        st.markdown("### Category Breakdown")
        
        breakdown_df = pd.DataFrame({
            "Category": ["Transportation", "Electricity", "Food", "Shopping"],
            "Emissions (kg CO2)": [
                res["transportation"],
                res["electricity"],
                res["food"],
                res["shopping"]
            ]
        })
        
        fig = px.pie(
            breakdown_df,
            values="Emissions (kg CO2)",
            names="Category",
            color="Category",
            color_discrete_map={
                "Transportation": "#00f2fe",
                "Electricity": "#ffe259",
                "Food": "#38ef7d",
                "Shopping": "#ff9f43"
            },
            hole=0.4
        )
        st.plotly_chart(fig, use_container_width=True)
        
    with col_res2:
        st.markdown("### Impact Analysis")
        st.markdown(f"""
            <div class="card">
                <h4>🌎 Total Emissions: {res['total_kg_co2']:,.1f} kg CO2</h4>
                <p>Your largest source of carbon emissions is <strong>{res['largest_source']}</strong>.</p>
                <p>To reduce this footprint, you can set goals in the <strong>Goal Tracker</strong> or ask for specific advice in the <strong>Chat Coach</strong>.</p>
            </div>
        """, unsafe_allow_html=True)
        
        # Display progress towards user target reduction
        # Compare current emissions against previous assessment if it exists
        assessments = db.get_assessments(user["id"])
        if len(assessments) > 1:
            prev = assessments[-2]
            reduction = prev["total_emissions"] - res["total_kg_co2"]
            pct = (reduction / prev["total_emissions"]) * 100
            if reduction > 0:
                st.balloons()
                st.success(f"🎉 Great job! You reduced your emissions by **{reduction:,.1f} kg CO2 ({pct:.1f}%)** since your last assessment!")
            elif reduction < 0:
                st.warning(f"⚠️ Your footprint increased by **{abs(reduction):,.1f} kg CO2 ({abs(pct):.1f}%)** since your last log. Let's work together to reduce it!")
