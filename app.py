import streamlit as st
import os
from dotenv import load_dotenv

# Load env variables
load_dotenv()

# Streamlit Cloud support
if "GEMINI_API_KEY" in st.secrets:
    os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]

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
            background: linear-gradient(135deg, #11998e 0%, #1f8045 100%);
            padding: 2.5rem;
            border-radius: 16px;
            margin-bottom: 2rem;
            color: white;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
        }
        
        .header-title {
            font-size: 2.8rem;
            font-weight: 700;
            margin: 0;
            color: #ffffff !important;
            text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
        }
        
        .header-subtitle {
            font-size: 1.2rem;
            font-weight: 400;
            margin-top: 0.5rem;
            opacity: 0.95;
            color: #f0f0f0 !important;
        }
        
        /* High-Contrast Theme-Aware Cards */
        .card {
            background-color: var(--secondary-background-color, rgba(128, 128, 128, 0.08));
            color: var(--text-color, #ffffff);
            border: 1px solid rgba(128, 128, 128, 0.35);
            border-radius: 16px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.08);
            transition: all 0.25s ease-in-out;
        }
        
        .card:hover {
            transform: translateY(-2px);
            border: 1px solid #11998e;
            box-shadow: 0 6px 20px rgba(17, 153, 142, 0.15);
        }
        
        /* Highlight labels with optimal contrast */
        .metric-label {
            font-size: 0.95rem;
            font-weight: 600;
            color: var(--text-color);
            opacity: 0.8;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        
        .metric-value {
            font-size: 2.2rem;
            font-weight: 700;
            color: #11998e;
        }
        
        /* Agent badges */
        .agent-badge {
            background-color: rgba(17, 153, 142, 0.15);
            color: #11998e;
            padding: 5px 12px;
            border-radius: 20px;
            font-weight: 700;
            font-size: 0.85rem;
            border: 1px solid rgba(17, 153, 142, 0.45);
            display: inline-block;
            margin-right: 5px;
            margin-bottom: 5px;
        }
        
        .supervisor-badge {
            background-color: rgba(0, 180, 219, 0.15);
            color: #00b4db;
            border: 1px solid rgba(0, 180, 219, 0.45);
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
username_input = st.sidebar.text_input("Username", value="EcoWarrior", help="Enter your profile name.").strip()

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
        step=1.0,
        help="Specify the target carbon reduction percentage you wish to track."
    )
    if target_reduction != float(user["target_reduction"]):
        st.session_state.db.update_user_target(user["id"], target_reduction)
        # Update user session state
        st.session_state.current_user["target_reduction"] = target_reduction
        st.toast(f"Target reduction updated to {target_reduction}%!", icon="🌱")
else:
    st.sidebar.warning("Please enter a username to sign in.")
    st.session_state.current_user = None

# Sidebar: Language & Region selectbox (Accessibility for diverse users & environments)
st.sidebar.markdown("### 🌐 Localization & Context")
app_lang = st.sidebar.selectbox(
    "Language / भाषा", 
    ["English", "Hindi (हिंदी)"], 
    help="Select the interface language for accessibility."
)
st.session_state.language = app_lang

app_region = st.sidebar.selectbox(
    "Baseline Grid Region", 
    ["India", "USA", "Europe", "Global"], 
    help="Select your geographical region to load localized electrical grid emission factors."
)
st.session_state.region = app_region

# Translation Mappings
LOCALES = {
    "English": {
        "subtitle": "Your Agentic AI Sustainability Coach & Carbon Reduction Companion",
        "welcome_title": "### Welcome to the future of carbon footprint awareness!",
        "welcome_body": """
        **CarbonMind AI** is an intelligent multi-agent platform designed to help you analyze, understand, and reduce your greenhouse gas emissions. 
        Instead of acting as a simple Q&A chatbot, CarbonMind orchestrates specialized agents to deliver personalized, explainable, and scientifically accurate sustainability coaching.
        
        #### Core Capabilities:
        * 📊 **Smart Dashboard**: View your carbon footprint breakdowns, category contribution trends, and goal tracking.
        * 🧮 **Carbon Footprint Calculator**: Manually log your daily habits to compute exact carbon emissions dynamically.
        * 🔮 **Scenario Simulator**: Ask "what-if" scenarios (e.g. switching to an EV or solar panels) to preview your savings.
        * 💬 **Orchestrated Coaching Chat**: Conversational AI coached by our **Supervisor Agent** routing requests to specialized agents.
        * 🎯 **Goal Tracker**: Define and update measurable carbon target reductions over time.
        * 🧾 **Bill Upload Analyzer**: Upload utility bills in PDF to extract consumption numbers automatically.
        """,
        "how_to": "### How to get started:",
        "how_to_body": "👈 Use the **sidebar** to input your username, set your annual carbon reduction targets, and navigate to the other modules!",
        "sidebar_warning": "⚠️ **Gemini API Key missing in environment variables!** CarbonMind AI is running in **Offline Demonstration Mode** with simulated intelligence. For active live agentic coaching, please configure the `GEMINI_API_KEY` in a local `.env` file.",
        "sidebar_success": "⚡ **Gemini Agentic Network Connected!** Live coaching is active."
    },
    "Hindi (हिंदी)": {
        "subtitle": "आपका एजेंटिक सस्टेनेबिलिटी कोच और कार्बन रिडक्शन साथी",
        "welcome_title": "### कार्बन फुटप्रिंट जागरूकता के भविष्य में आपका स्वागत है!",
        "welcome_body": """
        **कार्बनमाइंड AI** एक बुद्धिमान मल्टी-एजेंट प्लेटफ़ॉर्म है जो आपके ग्रीनहाउस गैस उत्सर्जन का विश्लेषण करने, समझने और कम करने में आपकी मदद करने के लिए डिज़ाइन किया गया है।
        एक साधारण Q&A चैटबॉट के रूप में कार्य करने के बजाय, कार्बनमाइंड व्यक्तिगत, व्याख्यात्मक और वैज्ञानिक रूप से सटीक सस्टेनेबिलिटी कोचिंग प्रदान करने के लिए विशेष एजेंटों को ऑर्केस्ट्रेट करता है।
        
        #### मुख्य क्षमताएं:
        * 📊 **स्मार्ट डैशबोर्ड**: अपने कार्बन उत्सर्जन का विवरण, श्रेणीगत रुझान और लक्ष्यों की प्रगति देखें।
        * 🧮 **कार्बन फुटप्रिंट कैलकुलेटर**: अपनी दैनिक आदतों को दर्ज करके सटीक कार्बन उत्सर्जन की गणना करें।
        * 🔮 **परिदृश्य सिम्युलेटर**: अपने बचत का अनुमान लगाने के लिए "क्या-अगर" प्रश्न (जैसे कि ईवी या सौर पैनलों पर स्विच करना) पूछें।
        * 💬 **ऑर्केस्ट्रेटेड कोचिंग चैट**: हमारे **सुपरवाइज़र एजेंट** द्वारा मार्गदर्शित बातचीत जो विशिष्ट एजेंटों को अनुरोध भेजती है।
        * 🎯 **लक्ष्य ट्रैकर**: समय के साथ औसत कार्बन कमी लक्ष्यों को परिभाषित और ट्रैक करें।
        * 🧾 **बिल अपलोड विश्लेषक**: बिजली खपत के आंकड़े निकालने के लिए उपयोगिता बिलों (पीडीएफ) को अपलोड करें।
        """,
        "how_to": "### शुरुआत कैसे करें:",
        "how_to_body": "👈 अपने उपयोगकर्ता नाम दर्ज करने, कमी लक्ष्यों को सेट करने और अन्य मॉड्यूल पर नेविगेट करने के लिए **साइडबार** का उपयोग करें!",
        "sidebar_warning": "⚠️ **पर्यावरण चरों में जेमिनी API की कुंजी गायब है!** कार्बनमाइंड AI सिम्युलेटेड इंटेलिजेंस के साथ **ऑफ़लाइन प्रदर्शन मोड** में चल रहा है। लाइव कोचिंग के लिए, कृपया `.env` फ़ाइल में `GEMINI_API_KEY` कॉन्फ़िगर करें।",
        "sidebar_success": "⚡ **जेमिनी एजेंटिक नेटवर्क कनेक्टेड!** लाइव कोचिंग सक्रिय है।"
    }
}

# Resolve selected translation
text_dict = LOCALES[app_lang]

# Main Landing Page Content
st.markdown(f"""
    <div class="header-container">
        <h1 class="header-title">CarbonMind AI</h1>
        <p class="header-subtitle">{text_dict['subtitle']}</p>
    </div>
""", unsafe_allow_html=True)

col1, col2 = st.columns([2, 1])

with col1:
    st.markdown(text_dict["welcome_title"])
    st.markdown(text_dict["welcome_body"])
    st.markdown(text_dict["how_to"])
    st.info(text_dict["how_to_body"])

with col2:
    st.markdown("### 🤖 Multi-Agent Orchestration Flow")
    st.image("https://images.unsplash.com/photo-1451187580459-43490279c0fa?q=80&w=600&auto=format&fit=crop", caption="CarbonMind Agent Matrix")
    
    st.markdown("""
        <div class="card">
            <h4>💡 Why Multi-Agent?</h4>
            <p>Our <strong>Supervisor Agent</strong> dynamically assesses your prompts and decides which expert to consult. 
            If you detail your lifestyle, it invokes the <strong>Footprint Agent</strong> to run assessments, then coordinates with the <strong>Advisor Agent</strong> to output recommendations with verified math.</p>
        </div>
    """, unsafe_allow_html=True)

# Verification check for .env
if not os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY") == "YOUR_KEY":
    st.warning(text_dict["sidebar_warning"])
else:
    st.success(text_dict["sidebar_success"])
