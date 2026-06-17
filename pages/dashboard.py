import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime

# Helper style injection
st.markdown("""
    <style>
    .metric-card {
        background-color: var(--secondary-background-color, rgba(128, 128, 128, 0.08));
        color: var(--text-color, #ffffff);
        border: 1px solid rgba(128, 128, 128, 0.35);
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.05);
    }
    .score-value {
        font-size: 3rem;
        font-weight: 700;
        color: #11998e;
    }
    .emissions-value {
        font-size: 2.5rem;
        font-weight: 700;
        color: #00b4db;
    }
    </style>
""", unsafe_allow_html=True)

st.title("📊 Sustainability Dashboard")

# Check if user is logged in
if "current_user" not in st.session_state or st.session_state.current_user is None:
    st.warning("Please sign in or enter a username in the sidebar to view your dashboard.")
    st.stop()

user = st.session_state.current_user
db = st.session_state.db

# Fetch assessments
assessments = db.get_assessments(user["id"])
goals = db.get_goals(user["id"])

if not assessments:
    st.info("👋 **No carbon assessments logged yet.** Navigate to the **Carbon Calculator** page to perform your first assessment, or use the **Chat Coach** to describe your lifestyle!")
    st.stop()

# Get latest assessment
latest = assessments[-1]

# Dynamic Sustainability Score
# 100 indicates very low emissions, decreasing as emissions increase.
# Let's say a 'good' score is under 2,000 kg CO2/year.
latest_total = latest["total_emissions"]
score = max(10, min(100, round(100 - (latest_total / 150.0))))

st.subheader(f"Welcome back, {user['username']}!")

# KPI Cards
col1, col2, col3 = st.columns(3)
with col1:
    st.markdown(f"""
        <div class="metric-card">
            <div style="color: #888; font-size: 0.9rem; text-transform: uppercase;">Sustainability Score</div>
            <div class="score-value">{score}/100</div>
            <div style="font-size: 0.8rem; color: #aaa; margin-top: 5px;">Higher is better</div>
        </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
        <div class="metric-card">
            <div style="color: #888; font-size: 0.9rem; text-transform: uppercase;">Annual Emissions</div>
            <div class="emissions-value">{latest_total:,.1f} kg</div>
            <div style="font-size: 0.8rem; color: #aaa; margin-top: 5px;">CO2 Equivalent per year</div>
        </div>
    """, unsafe_allow_html=True)

with col3:
    # Target goal details
    target_reduction_pct = user["target_reduction"]
    target_emissions = latest_total * (1 - (target_reduction_pct / 100.0))
    st.markdown(f"""
        <div class="metric-card">
            <div style="color: #888; font-size: 0.9rem; text-transform: uppercase;">Target Goal ({target_reduction_pct}%)</div>
            <div class="emissions-value" style="color: #ff9f43;">{target_emissions:,.1f} kg</div>
            <div style="font-size: 0.8rem; color: #aaa; margin-top: 5px;">CO2 Target limit</div>
        </div>
    """, unsafe_allow_html=True)

# Graph Columns
col_graph1, col_graph2 = st.columns([1, 1])

with col_graph1:
    st.markdown("### 🍕 Latest Category Breakdown")
    categories = ["Transportation", "Electricity", "Food", "Shopping"]
    values = [
        latest["transport_emissions"],
        latest["electricity_emissions"],
        latest["food_emissions"],
        latest["shopping_emissions"]
    ]
    
    breakdown_df = pd.DataFrame({"Category": categories, "Emissions (kg CO2)": values})
    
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
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#ffffff" if st.get_option("theme.base") == "dark" else "#000000"),
        margin=dict(t=10, b=10, l=10, r=10),
        legend=dict(orientation="h", yanchor="bottom", y=-0.1, xanchor="center", x=0.5)
    )
    st.plotly_chart(fig, use_container_width=True)

with col_graph2:
    st.markdown("### 📈 Footprint Progress History")
    if len(assessments) > 1:
        dates = []
        totals = []
        for a in assessments:
            try:
                date_parsed = datetime.fromisoformat(a["created_at"]).strftime("%b %d, %Y")
            except:
                date_parsed = a["created_at"]
            dates.append(date_parsed)
            totals.append(a["total_emissions"])
            
        trend_df = pd.DataFrame({"Date": dates, "Total Emissions (kg)": totals})
        fig_trend = px.line(
            trend_df,
            x="Date",
            y="Total Emissions (kg)",
            markers=True,
            color_discrete_sequence=["#38ef7d"]
        )
        fig_trend.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.1)"),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.1)"),
            font=dict(color="#ffffff" if st.get_option("theme.base") == "dark" else "#000000"),
            margin=dict(t=10, b=10, l=10, r=10)
        )
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("Log subsequent assessments to see your environmental footprint trend lines over time.")

# Section for active goals and recommendations
col_info1, col_info2 = st.columns([1, 1])

with col_info1:
    st.markdown("### 🎯 Active Goals Tracker")
    if goals:
        for g in goals[:3]: # Show top 3
            try:
                date_str = datetime.fromisoformat(g["target_date"]).strftime("%b %d, %Y")
            except:
                date_str = g["target_date"]
                
            progress = max(0.0, min(100.0, ((g["current_value"] - latest_total) / max(0.1, (g["current_value"] - g["target_value"]))) * 100)) if g["status"] == "active" else 100.0
            
            st.markdown(f"""
                <div class="card" style="margin-bottom: 10px;">
                    <div style="display: flex; justify-content: space-between;">
                        <strong>{g['category'].capitalize()} Reduction</strong>
                        <span style="color: {'#38ef7d' if g['status'] == 'completed' else '#ff9f43'}">{g['status'].upper()}</span>
                    </div>
                    <p style="font-size: 0.9rem; color: #bbb; margin: 4px 0;">{g['description']}</p>
                    <div style="font-size: 0.8rem; color: #888;">Target Date: {date_str}</div>
                </div>
            """, unsafe_allow_html=True)
    else:
        st.write("No active goals found. Set a goal in the **Goal Tracker** page to get started!")

with col_info2:
    st.markdown("### 💡 Recommended Actions")
    # Quick static coaching advice based on their breakdown to avoid calling LLM on dashboard loading
    largest = latest["largest_source"]
    if largest == "Transportation":
        st.markdown("""
            * 🚗 **Carpool or take transit**: Reducing single-occupancy driving is your highest leverage reduction area.
            * 🚲 **Use micro-mobility**: Choose scooters or bikes for trips under 5km.
            * ✈️ **Minimize short-haul flights**: Take a train instead when possible.
        """)
    elif largest == "Electricity":
        st.markdown("""
            * ⚡ **Install Solar**: Transitioning to solar reduces electricity emissions by 95%.
            * 🔌 **Unplug standby power**: Smart power strips prevent vampire energy draws.
            * 💡 **Switch to smart LEDs**: Replacing old bulbs cuts lighting load by 85%.
        """)
    elif largest == "Food":
        st.markdown("""
            * 🍲 **Adopt Meatless Mondays**: Cutting out red meat once a week lowers diet carbon output.
            * 🌾 **Reduce food waste**: Plan meals ahead to avoid organic waste in landfills.
            * 🥗 **Incorporate vegan days**: A vegan day emits 75% less CO2 than meat-heavy counterparts.
        """)
    else:
        st.markdown("""
            * 🛍️ **Buy pre-owned items**: Extends the lifecycle of products and reduces shopping emissions.
            * 📱 **Extend device lifetimes**: Repair electronics rather than upgrading annually.
            * 📦 **Avoid fast shipping**: Standard delivery allows logistics optimization and saves fuel.
        """)
