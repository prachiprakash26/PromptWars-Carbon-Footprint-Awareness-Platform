import pytest
from services.database import DatabaseService
from services.gemini_client import GeminiClient, SupervisorRouting
from tools.carbon_calculator import CarbonCalculator
from agents.footprint_agent import FootprintAgent
from agents.advisor_agent import AdvisorAgent
from agents.simulator_agent import SimulatorAgent
from agents.educator_agent import EducatorAgent
from agents.supervisor_agent import SupervisorAgent

@pytest.fixture
def mock_pipeline():
    import tempfile
    import os
    # Force mock mode in Gemini client
    client = GeminiClient()
    client.mock_mode = True
    
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db = DatabaseService(db_path=path)
    calc = CarbonCalculator()
    
    footprint = FootprintAgent(client, calc)
    advisor = AdvisorAgent(client)
    simulator = SimulatorAgent(client)
    educator = EducatorAgent(client)
    
    supervisor = SupervisorAgent(
        gemini_client=client,
        footprint_agent=footprint,
        advisor_agent=advisor,
        simulator_agent=simulator,
        educator_agent=educator,
        db_service=db
    )
    
    yield {
        "db": db,
        "supervisor": supervisor,
        "user": db.get_or_create_user("test_user")
    }
    
    try:
        os.remove(path)
    except OSError:
        pass

def test_routing_footprint(mock_pipeline):
    supervisor = mock_pipeline["supervisor"]
    db = mock_pipeline["db"]
    user = mock_pipeline["user"]
    
    # Process a footprint lifestyle text
    result: SupervisorRouting = supervisor.process(user["id"], "I drive a petrol car and eat meat")
    
    assert result.user_intent == "footprint"
    assert "Carbon Footprint Agent" in result.invoked_agents
    assert "Carbon Advisor Agent" in result.invoked_agents
    assert len(result.reasoning_path) > 0
    assert "DEMO MODE" in result.response_text or "footprint" in result.response_text.lower()
    
    # Verify assessment saved to DB
    latest = db.get_latest_assessment(user["id"])
    assert latest is not None
    assert latest["total_emissions"] > 0
    
    # Verify chat history logs
    chats = db.get_chat_history(user["id"])
    assert len(chats) == 2 # 1 user, 1 assistant message logged

def test_routing_simulator(mock_pipeline):
    supervisor = mock_pipeline["supervisor"]
    user = mock_pipeline["user"]
    db = mock_pipeline["db"]
    
    result: SupervisorRouting = supervisor.process(user["id"], "what if I install solar panels?")
    
    assert result.user_intent == "simulator"
    assert "Scenario Simulator Agent" in result.invoked_agents
    
    # Verify simulation log saved to DB
    sims = db.get_simulations(user["id"])
    assert len(sims) == 1
    assert sims[0]["simulated_emissions"] > 0

def test_routing_educator(mock_pipeline):
    supervisor = mock_pipeline["supervisor"]
    user = mock_pipeline["user"]
    
    result: SupervisorRouting = supervisor.process(user["id"], "What is scope 3 emissions?")
    
    assert result.user_intent == "educator"
    assert "Sustainability Educator Agent" in result.invoked_agents
    assert "sustainability education" in result.response_text.lower()
