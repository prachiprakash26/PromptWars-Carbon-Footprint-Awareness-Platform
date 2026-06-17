import streamlit as st
import io
from tools.bill_parser import parse_electricity_bill, extract_text_from_pdf
import re

st.title("🧾 Bill Upload Analyzer")

# Check if user is logged in
if "current_user" not in st.session_state or st.session_state.current_user is None:
    st.warning("Please sign in or enter a username in the sidebar to analyze bills.")
    st.stop()

user = st.session_state.current_user
db = st.session_state.db
calculator = st.session_state.calculator

st.write("Upload your monthly electricity bill in PDF format. CarbonMind will automatically parse the consumption units (kWh) and bill cost, estimate your emissions, and help you log them.")

uploaded_file = st.file_uploader(
    "Upload Utility Bill (PDF)", 
    type=["pdf"],
    help="Select a PDF electricity statement from your local disk to parse energy consumption metrics."
)

# Sample demo option
st.markdown("---")
st.write("💡 **Don't have a PDF bill on hand?** Click the button below to simulate uploading a standard utility statement.")
use_sample = st.button(
    "📄 Try with Sample Bill (Simulation)",
    help="Simulate parsing an electricity statement with dummy energy consumption and cost variables."
)

parsed_data = None
bill_text_source = None

if uploaded_file is not None:
    with st.spinner("Extracting text and analyzing utility bill PDF..."):
        parsed_data = parse_electricity_bill(uploaded_file)
        
elif use_sample:
    # Simulate a bill text extraction
    sample_text = (
        "POWER CORPORATION OF INDIA\n"
        "Bill Date: 12-Jun-2026\n"
        "Customer Name: Eco Warrior\n"
        "Account Number: 9812-4091-230\n"
        "BILLING DETAILS:\n"
        "Active Energy Consumption: 320 kWh\n"
        "Fixed Charges: ₹150.00\n"
        "Energy Charges: ₹2,624.00\n"
        "Total Bill Amount Payable: ₹2,774.00\n"
        "Due Date: 30-Jun-2026\n"
    )
    
    # Run the regex parts of parser directly on sample_text
    units = None
    amount = None
    
    # 1. Search for Units
    units_patterns = [
        r"(?:consumption|units|kwh|energy\s+used|units\s+consumed)\D*?(\d+(?:\.\d+)?)\s*(?:kwh|units)?",
        r"(\d+(?:\.\d+)?)\s*(?:kwh|units\s+consumed)",
        r"(?:active\s+energy)\D*?(\d+(?:\.\d+)?)"
    ]
    for pattern in units_patterns:
        matches = re.findall(pattern, sample_text, re.IGNORECASE)
        if matches:
            units = float(matches[0])
            break
            
    # 2. Search for Amount
    amount_patterns = [
        r"(?:amount\s+due|amount\s+payable|total\s+amount|net\s+payable|total\s+charges|bill\s+amount)\D*?([$₹]?\s*\d{1,3}(?:,\d{3})*(?:\.\d{2})?)",
        r"[$₹]\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)"
    ]
    for pattern in amount_patterns:
        matches = re.findall(pattern, sample_text, re.IGNORECASE)
        if matches:
            amount_str = matches[0]
            amount_str = re.sub(r"[^\d.]", "", amount_str)
            amount = float(amount_str)
            break
            
    parsed_data = {
        "success": True,
        "units_consumed": units,
        "bill_amount": amount,
        "message": "Successfully parsed sample bill simulation data."
    }

if parsed_data:
    if parsed_data["success"]:
        st.success(parsed_data["message"])
        
        # Display Extracted Values
        units_val = parsed_data["units_consumed"] or 200.0
        amount_val = parsed_data["bill_amount"] or 1500.0
        
        col_b1, col_b2 = st.columns(2)
        with col_b1:
            st.markdown(f"""
                <div class="card">
                    <h4>📊 Extracted Billing Parameters</h4>
                    <p>⚡ **Energy Usage:** {units_val:,.1f} kWh</p>
                    <p>💰 **Billing Cost:** ₹{amount_val:,.2f}</p>
                </div>
            """, unsafe_allow_html=True)
            
        with col_b2:
            # Calculate annual emissions based on this monthly usage (kWh * 12 months)
            annual_emissions = calculator.calculate_electricity(units_val, 0.0)
            st.markdown(f"""
                <div class="card" style="border: 1px solid #11998e;">
                    <h4>🌎 Carbon Footprint Analysis</h4>
                    <p>**Estimated annual footprint:** {annual_emissions:,.1f} kg CO2</p>
                    <p>Based on Grid Average factor of 0.82 kg CO2/kWh.</p>
                </div>
            """, unsafe_allow_html=True)
            
        # Log this to user footprint
        st.write("Would you like to log this electricity footprint to your profile assessments?")
        
        if st.button(
            "📝 Commit Electricity Footprint", 
            type="primary",
            help="Commit and save this parsed electricity carbon emission log to your profile assessments."
        ):
            # Construct partial footprint template
            # For simplicity, we keep other categories average or 0
            input_data = {
                "transport_weekly_km": {},
                "flights_annual_km": {},
                "electricity_monthly_kwh": units_val,
                "electricity_solar_pct": 0.0,
                "food_diet_type": "vegetarian",
                "shopping_items_annual": {}
            }
            
            res = calculator.calculate_footprint(input_data)
            
            db.save_assessment(
                user_id=user["id"],
                transport_emissions=0.0,
                flight_emissions=0.0,
                electricity_emissions=res["electricity"],
                food_emissions=0.0,
                shopping_emissions=0.0,
                total_emissions=res["electricity"], # save just the electricity category emissions for this log
                calculation_data=input_data
            )
            
            st.success("Electricity footprint assessment saved! View it on your Dashboard.")
            st.balloons()
    else:
        st.error(f"Failed to parse bill details: {parsed_data['message']}")
