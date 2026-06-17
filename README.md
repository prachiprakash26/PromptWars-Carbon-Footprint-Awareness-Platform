# CarbonMind AI 🌿

**CarbonMind AI** is an intelligent, agent-centric carbon footprint awareness and reduction coaching platform. Built as a submission for the Google Developer Hackathon (PromptWar), the application integrates multi-agent orchestration with the Google Generative AI SDK, providing actionable, explainable, and scientifically accurate sustainability coaching.

---

## 🚀 Chosen Vertical: Carbon Footprint Awareness Platform

---

## 📝 Problem Statement

Traditional carbon footprint calculators are static, rigid, and offer impersonal guidance. Users are presented with dense worksheets of numbers or generic eco-tips (e.g. "Save the planet"). There is a gap in translating conversational declarations of lifestyle habits into carbon metrics, executing complex scenario simulations (e.g., "What if I install solar panels?"), and explaining the math, confidence scores, and assumptions behind calculations.

Without a smart, empathetic, and unified coach, individuals struggle to understand their biggest emissions drivers and set realistic, tracking-friendly sustainability goals.

---

## ✨ Solution Overview

**CarbonMind AI** transforms carbon footprint tracking into an interactive coaching relationship. The system features:

1. **Structured Calculations**: Transparent annual carbon estimations driven by CSV configurations (`data/emission_factors.csv`) across travel, flights, electricity, diet, and consumer shopping.
2. **Conversational Intelligence**: An LLM pipeline that parses natural statements of habits into carbon assessments.
3. **What-If Scenario Simulation**: An interactive modeling tool mapping parameter changes and natural queries to carbon and cost savings.
4. **Visual Dashboard**: Premium analytics rendered via Plotly including category breakdowns, historical trends, and progress towards reduction goals.
5. **Goal Tracking**: Database-backed goal monitoring allowing users to commit to specific metrics (e.g., "Reduce transportation carbon by 15%") and mark achievements.
6. **Utility Bill Upload**: An automatic PDF parser extracting kWh energy usage directly from utility statements.
7. **Offline Demo Mode**: Automatic fallbacks that enable complete evaluation of the UI, agent routing path diagrams, and mock recommendations even if no active Gemini API Key is configured.

---

## 🤖 Agent Architecture

The project implements a **Supervisor-Agent Network** that mimics a human advisory pipeline:

```
                  ┌───────────────────────┐
                  │       User Input      │
                  └───────────┬───────────┘
                              │
                              ▼
                  ┌───────────────────────┐
                  │    Supervisor Agent   │ (Classifies intent, determines route)
                  └───────────┬───────────┘
                              │
             ┌────────────────┼────────────────┬────────────────┐
             ▼                ▼                ▼                ▼
   ┌──────────────────┐ ┌───────────┐    ┌───────────┐    ┌───────────┐
   │Footprint Agent   │ │Advisor    │    │Simulator  │    │Educator   │
   │(Lifestyle parse) │ │Agent      │    │Agent      │    │Agent      │
   └─────────┬────────┘ └─────┬─────┘    └─────┬─────┘    └─────┬─────┘
             │                │                │                │
             └────────────────┼────────────────┼────────────────┘
                              │
                              ▼
                  ┌───────────────────────┐
                  │  Response Synthesis   │ (Compiles answers, shows routing path)
                  └───────────┬───────────┘
                              │
                              ▼
                  ┌───────────────────────┐
                  │      User Screen      │
                  └───────────────────────┘
```

### Specialized Agents:
* **Supervisor Agent (`agents/supervisor_agent.py`)**: Evaluates the user's input, identifies the core intent, plans the execution pipeline, routes requests to one or more experts, commits outcomes to the database, and synthesizes the final explainable coach response.
* **Carbon Footprint Agent (`agents/footprint_agent.py`)**: Uses natural language analysis combined with emission factors to translate raw conversational descriptions into structured metrics.
* **Carbon Advisor Agent (`agents/advisor_agent.py`)**: Suggests personalized, actionable tips matching category weights.
* **Scenario Simulator Agent (`agents/simulator_agent.py`)**: Runs what-if reduction calculations and evaluates financial impacts and feasibility.
* **Sustainability Educator Agent (`agents/educator_agent.py`)**: Translates sustainability terminology (Scope 1/2/3, carbon neutrality, offsets) into plain, beginner-friendly language.

---

## ⚙️ How It Works

1. **Intent Analysis**: The user inputs a query (e.g., *"I drive 30 km daily. How can I reduce my footprint by 20%?"*). The Supervisor identifies that this requires *both* a footprint calculation and reduction advice.
2. **Sequential Execution**:
   - The **Footprint Agent** computes emissions based on driving habits (30 km/day × 52 weeks = 10,920 km/year × 0.192 kg CO2/km = 2,096.6 kg CO2/year).
   - The **Advisor Agent** takes this breakdown and designs targeted suggestions (e.g., replacing commutes with train/metro).
3. **Response Assembly**: The Supervisor aggregates these steps, writes the new assessment to SQLite, and outputs a friendly markdown reply showing:
   - Invoked Agents badges.
   - Explainable reasoning path.
   - Confidence levels and mathematical assumptions.

---

## 🛠️ Installation Instructions

### Prerequisites
* Python 3.11+
* Git

### Step-by-Step Setup
1. **Clone the Repository**:
   ```bash
   git clone <repo-url>
   cd carbonmind-ai
   ```

2. **Configure Virtual Environment**:
   ```bash
   python -m venv venv
   # On macOS/Linux:
   source venv/bin/activate
   # On Windows (PowerShell):
   venv\Scripts\Activate.ps1
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Configuration**:
   Copy the `.env.example` file to `.env`:
   ```bash
   cp .env.example .env
   ```
   Open `.env` and enter your Gemini API Key:
   ```env
   GEMINI_API_KEY=AIzaSy...
   ```
   *Note: If no key is configured, the application will run in **Offline Demo Mode** with simulated outputs so all visual elements can still be reviewed.*

5. **Launch App**:
   ```bash
   streamlit run app.py
   ```

---

## 🧪 Testing

The codebase includes full unit and integration tests covering calculations, SQLite database CRUD, and routing.

To run the test suite:
```bash
python -m pytest tests/
```

---

## 📝 Assumptions

* **Calculation Engine**: Calculations are based on annual estimates. Weekly distances are multiplied by 52, monthly electricity usage by 12, and daily diets by 365.
* **Emission Factors**: Factors are loaded from `data/emission_factors.csv` which default to global greenhouse gas protocol values (e.g., 0.192 kg CO2/km for petrol cars, 0.820 kg CO2/kWh for average grid energy).
* **Currency**: Defaults to INR (₹) and Indian grid average metrics, but is adaptable to other currencies via the advisor and simulator agents.

---

## 📸 Screenshots Section

*Place visual screenshots of the following pages here during submission:*
* **Dashboard Tab**: Displays sustainability score gauge, Plotly breakdowns, and historical trend lines.
* **Carbon Calculator**: The tabbed questionnaire to log emissions details manually.
* **Scenario Simulator**: Current vs Simulated side-by-side bar chart comparison.
* **Coaching Chat**: Visual agent orchestration flow badges and detailed reasoning path expansions.

---

## 🎮 Demo Instructions

Try these sample interactions in the **Sustainability Chat Page** to evaluate the platform:

1. **Testing Multi-Agent Orchestration**:
   - *User prompt*: `"I travel 20 km daily in a diesel car and want to reduce emissions by 15%."`
   - *Expected Action*: Supervisor invokes `Footprint Agent` to calculate diesel emissions, routes to `Advisor Agent` to produce suggestions, saves the assessment to the database, and renders the badge path: `Supervisor Agent ➔ Carbon Footprint Agent ➔ Carbon Advisor Agent`.

2. **Testing Scenario Simulation**:
   - *User prompt*: `"What if I switch my petrol car commutes to the metro and install solar panels?"`
   - *Expected Action*: Supervisor invokes `Scenario Simulator Agent` to return a comparison of baseline vs simulated footprints.

3. **Testing Education**:
   - *User prompt*: `"What is the difference between Scope 2 and Scope 3 emissions?"`
   - *Expected Action*: Supervisor invokes `Educator Agent` to provide a beginner-friendly breakdown and real-world example.

---

## 🔮 Future Enhancements

* **Real-time API integrations**: Fetch live state utility emission factors dynamically based on zip codes.
* **Vector Embeddings (RAG)**: Connect the educator agent to a local vector store containing scientific climate publications.
* **OCR Bill Extraction**: Enhance the PDF parser with vision models for scanned paper receipts and invoice images.
