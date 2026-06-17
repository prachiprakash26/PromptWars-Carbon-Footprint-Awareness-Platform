import tempfile
import os
import pytest
from services.database import DatabaseService

@pytest.fixture
def db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db_service = DatabaseService(db_path=path)
    yield db_service
    try:
        os.remove(path)
    except OSError:
        pass

def test_db_init(db):
    # Check if tables exist
    conn = db.get_connection()
    cursor = conn.cursor()
    
    tables = ["users", "assessments", "goals", "simulations", "chat_history"]
    for t in tables:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (t,))
        assert cursor.fetchone() is not None
    conn.close()

def test_user_crud(db):
    user = db.get_or_create_user("testuser")
    assert user["username"] == "testuser"
    assert user["target_reduction"] == 15.0
    
    # Retrieve again (should not create duplicates)
    user2 = db.get_or_create_user("testuser")
    assert user2["id"] == user["id"]
    
    # Update target reduction
    db.update_user_target(user["id"], 25.0)
    user_updated = db.get_or_create_user("testuser")
    assert user_updated["target_reduction"] == 25.0

def test_assessment_crud(db):
    user = db.get_or_create_user("testuser")
    
    calc_data = {"test_val": 123}
    assess_id = db.save_assessment(
        user_id=user["id"],
        transport_emissions=100.0,
        flight_emissions=50.0,
        electricity_emissions=200.0,
        food_emissions=300.0,
        shopping_emissions=50.0,
        total_emissions=700.0,
        calculation_data=calc_data
    )
    
    assert assess_id is not None
    
    latest = db.get_latest_assessment(user["id"])
    assert latest is not None
    assert latest["total_emissions"] == 700.0
    assert latest["calculation_data"]["test_val"] == 123
    
    all_assess = db.get_assessments(user["id"])
    assert len(all_assess) == 1

def test_goal_crud(db):
    user = db.get_or_create_user("testuser")
    
    goal_id = db.save_goal(
        user_id=user["id"],
        category="transportation",
        description="Ride metro more",
        target_reduction_pct=20.0,
        current_value=1000.0,
        target_value=800.0,
        target_date="2027-06-17"
    )
    
    assert goal_id is not None
    
    goals = db.get_goals(user["id"])
    assert len(goals) == 1
    assert goals[0]["status"] == "active"
    assert goals[0]["target_value"] == 800.0
    
    # Complete goal
    db.update_goal_status(goal_id, "completed")
    goals_updated = db.get_goals(user["id"])
    assert goals_updated[0]["status"] == "completed"

def test_simulation_crud(db):
    user = db.get_or_create_user("testuser")
    
    sim_details = {"scenario": "switch to EV"}
    sim_id = db.save_simulation(
        user_id=user["id"],
        current_emissions=1000.0,
        simulated_emissions=700.0,
        details=sim_details
    )
    
    assert sim_id is not None
    
    sims = db.get_simulations(user["id"])
    assert len(sims) == 1
    assert sims[0]["simulated_emissions"] == 700.0
    assert sims[0]["details"]["scenario"] == "switch to EV"

def test_chat_history_crud(db):
    user = db.get_or_create_user("testuser")
    
    db.save_chat_message(user["id"], "user", "Hello Coach")
    db.save_chat_message(user["id"], "assistant", "Hello Eco Warrior", ["Supervisor Agent"], "Analyzed greeting")
    
    chat = db.get_chat_history(user["id"])
    assert len(chat) == 2
    assert chat[0]["role"] == "user"
    assert chat[0]["message"] == "Hello Coach"
    assert chat[1]["role"] == "assistant"
    assert chat[1]["agents_invoked"] == ["Supervisor Agent"]
    
    # Clear
    db.clear_chat_history(user["id"])
    assert len(db.get_chat_history(user["id"])) == 0
