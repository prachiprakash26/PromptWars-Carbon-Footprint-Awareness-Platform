import streamlit as st
import os
from dotenv import load_dotenv

# Load env variables
load_dotenv()

# Set page config
st.set_page_config(
    page_title="CarbonMind AI - Sustainability Coach",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inject custom CSS for premium design (fonts, gradients, cards, and micro-interactions)
def inject_custom_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');
        
        /* Apply Outfit Font */
        html, body, [class*="css"] {
            font-family: 'Outfit', sans-serif;
        }
        
        /* Premium Gradient Header */
        .header-container {
            background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
            padding: 2.5rem;
            border-radius: 16px;
            margin-bottom: 2rem;
            color: white;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
        }
        
        .header-title {
            font-size: 2.8rem;
            font-weight: 700;
            margin: 0;
            color: #ffffff !important;
        }
        
        .header-subtitle {
            font-size: 1.2rem;
            font-weight: 300;
            margin-top: 0.5rem;
            opacity: 0.9;
        }
        
        /* Glassmorphism Cards */
        .card {
            background: rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 16px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.08);
            transition: all 0.3s ease;
        }
        
        .card:hover {
            transform: translateY(-4px);
            border: 1px solid rgba(56, 239, 125, 0.3);
            box-shadow: 0 12px 40px 0 rgba(31, 38, 135, 0.15);
        }
        
        /* Highlight labels */
        .metric-label {
            font-size: 0.9rem;
            font-weight: 500;
            color: #888888;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        
        .metric-value {
            font-size: 2rem;
            font-weight: 700;
            color: #38ef7d;
        }
        
        /* Custom sidebar styling */
        .sidebar .sidebar-content {
            background-image: linear-gradient(180deg, #111827 0%, #1f2937 100%);
        }
        
        /* Agent badges */
        .agent-badge {
            background-color: rgba(56, 239, 125, 0.15);
            color: #38ef7d;
            padding: 4px 12px;
            border-radius: 20px;
            font-weight: 600;
            font-size: 0.8rem;
            border: 1px solid rgba(56, 239, 125, 0.3);
            display: inline-block;
            margin-right: 5px;
            margin-bottom: 5px;
        }
        
        .supervisor-badge {
            background-color: rgba(0, 242, 254, 0.15);
            color: #00f2fe;
            border: 1px solid rgba(0, 242, 254, 0.3);
        }
        </style>
    """, unsafe_allow_html=True)

inject_custom_css()

# Import services and agents inside session state helper to prevent circular references
from services.database import DatabaseService
from tools.carbon_calculator import CarbonCalculator
from services.gemini_client import GeminiClient
from agents.footprint_agent import FootprintAgent
from agents.advisor_agent import AdvisorAgent
from agents.simulator_agent import SimulatorAgent
from agents.educator_agent import EducatorAgent
from agents.supervisor_agent import SupervisorAgent

# Initialize session state objects
if "db" not in st.session_state:
    st.session_state.db = DatabaseService()
if "calculator" not in st.session_state:
    st.session_state.calculator = CarbonCalculator()
if "gemini_client" not in st.session_state:
    st.session_state.gemini_client = GeminiClient()
if "footprint_agent" not in st.session_state:
    st.session_state.footprint_agent = FootprintAgent(st.session_state.gemini_client, st.session_state.calculator)
if "advisor_agent" not in st.session_state:
    st.session_state.advisor_agent = AdvisorAgent(st.session_state.gemini_client)
if "simulator_agent" not in st.session_state:
    st.session_state.simulator_agent = SimulatorAgent(st.session_state.gemini_client)
if "educator_agent" not in st.session_state:
    st.session_state.educator_agent = EducatorAgent(st.session_state.gemini_client)
if "supervisor_agent" not in st.session_state:
    st.session_state.supervisor_agent = SupervisorAgent(
        st.session_state.gemini_client,
        st.session_state.footprint_agent,
        st.session_state.advisor_agent,
        st.session_state.simulator_agent,
        st.session_state.educator_agent,
        st.session_state.db
    )

# Sidebar: User Profile management
st.sidebar.markdown("### 🌱 User Profile")
username_input = st.sidebar.text_input("Username", value="EcoWarrior").strip()

if username_input:
    user = st.session_state.db.get_or_create_user(username_input)
    st.session_state.current_user = user
    st.sidebar.success(f"Signed in as **{user['username']}**")
    
    # Target savings slider in sidebar
    target_reduction = st.sidebar.slider(
        "Target Reduction Goal (%)",
        min_value=5.0,
        max_value=50.0,
        value=float(user["target_reduction"]),
        step=1.0
    )
    if target_reduction != float(user["target_reduction"]):
        st.session_state.db.update_user_target(user["id"], target_reduction)
        # Update user session state
        st.session_state.current_user["target_reduction"] = target_reduction
        st.toast(f"Target reduction updated to {target_reduction}%!", icon="🌱")
else:
    st.sidebar.warning("Please enter a username to sign in.")
    st.session_state.current_user = None

# Main Landing Page Content
st.markdown("""
    <div class="header-container">
        <h1 class="header-title">CarbonMind AI</h1>
        <p class="header-subtitle">Your Agentic AI Sustainability Coach & Carbon Reduction Companion</p>
    </div>
""", unsafe_allow_html=True)

col1, col2 = st.columns([2, 1])

with col1:
    st.markdown("""
        ### Welcome to the future of carbon footprint awareness!
        **CarbonMind AI** is an intelligent multi-agent platform designed to help you analyze, understand, and reduce your greenhouse gas emissions. 
        Instead of acting as a simple Q&A chatbot, CarbonMind orchestrates specialized agents to deliver personalized, explainable, and scientifically accurate sustainability coaching.
        
        #### Core Capabilities:
        * 📊 **Smart Dashboard**: View your carbon footprint breakdowns, category contribution trends, and goal tracking.
        * 🧮 **Carbon Footprint Calculator**: Manually log your daily habits to compute exact carbon emissions dynamically.
        * 🔮 **Scenario Simulator**: Ask "what-if" scenarios (e.g. switching to an EV or solar panels) to preview your savings.
        * 💬 **Orchestrated Coaching Chat**: Conversational AI coached by our **Supervisor Agent** routing requests to specialized agents.
        * 🎯 **Goal Tracker**: Define and update measurable carbon target reductions over time.
        * 🧾 **Bill Upload Analyzer**: Upload utility bills in PDF to extract consumption numbers automatically.
    """)
    
    st.markdown("### How to get started:")
    st.info("👈 Use the **sidebar** to input your username, set your annual carbon reduction targets, and navigate to the other modules!")

with col2:
    st.markdown("### 🤖 Multi-Agent Orchestration Flow")
    st.image("https://images.unsplash.com/photo-1451187580459-43490279c0fa?q=80&w=600&auto=format&fit=crop", caption="CarbonMind Agent Matrix", use_container_width=True)
    
    st.markdown("""
        <div class="card">
            <h4>💡 Why Multi-Agent?</h4>
            <p>Our <strong>Supervisor Agent</strong> dynamically assesses your prompts and decides which expert to consult. 
            If you detail your lifestyle, it invokes the <strong>Footprint Agent</strong> to run assessments, then coordinates with the <strong>Advisor Agent</strong> to output recommendations with verified math.</p>
        </div>
    """, unsafe_allow_html=True)

# Verification check for .env
if not os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY") == "YOUR_KEY":
    st.warning("⚠️ **Gemini API Key missing in environment variables!** CarbonMind AI is running in **Offline Demonstration Mode** with simulated intelligence. For active live agentic coaching, please configure the `GEMINI_API_KEY` in a local `.env` file.")
else:
    st.success("⚡ **Gemini Agentic Network Connected!** Live coaching is active.")
