import logging
from typing import Dict, Any
from services.gemini_client import GeminiClient, SimulatorOutput

logger = logging.getLogger("simulator_agent")

class SimulatorAgent:
    def __init__(self, gemini_client: GeminiClient):
        self.client = gemini_client
        self.system_instruction = (
            "You are the Scenario Simulator Agent for CarbonMind AI. Your job is to calculate and model what-if scenarios "
            "for carbon footprint reductions based on user suggestions (e.g., 'What if I switch to an EV?', 'What if I install solar panels?').\n\n"
            "You must output a structured JSON response adhering to the schema.\n\n"
            "Guidelines:\n"
            "1. Evaluate the difference between the user's current emissions in a specific category and their simulated emissions after the change.\n"
            "2. Use standard physics/sustainability assumptions for calculations:\n"
            "   - Switching to EV: Reduces car emissions by approx 70% (based on transitioning from petrol car to electric car with grid charging).\n"
            "   - Installing Solar: Reductions in electricity emissions. If solar covers 80% of power, that portion drops by ~95% (as solar has lifecycle emissions of 0.045 kg CO2/kWh compared to grid 0.82 kg CO2/kWh).\n"
            "   - Diet change: Transitioning from meat-heavy to vegetarian reduces food emissions by approx 65%; vegetarian to vegan reduces by another 40%.\n"
            "   - Flying less: Dropping a flight removes that flight's emissions entirely.\n"
            "3. Calculate the new simulated emissions accurately.\n"
            "4. Compute the reduction percentage as: ((Current - Simulated) / Current) * 100.\n"
            "5. Provide an estimated financial impact (e.g., 'Saves ₹15,000/year on petrol' or 'Initial setup cost ₹200,000, saves ₹35,000/year on utilities').\n"
            "6. Rate the feasibility as High, Medium, or Low."
        )

    def process(self, current_breakdown: Dict[str, float], scenario_prompt: str) -> SimulatorOutput:
        """Run what-if scenario simulations based on user prompts and current emissions."""
        logger.info(f"SimulatorAgent running scenario: '{scenario_prompt}' on profile: {current_breakdown}")
        
        prompt = (
            f"Please run a simulation for the following scenario: \"{scenario_prompt}\"\n\n"
            f"Current annual emissions profile (in kg CO2):\n"
            f"- Transportation: {current_breakdown.get('transportation', 0.0)} kg CO2\n"
            f"- Electricity: {current_breakdown.get('electricity', 0.0)} kg CO2\n"
            f"- Food: {current_breakdown.get('food', 0.0)} kg CO2\n"
            f"- Shopping: {current_breakdown.get('shopping', 0.0)} kg CO2\n"
            f"- Total: {current_breakdown.get('total_kg_co2', 0.0)} kg CO2\n\n"
            f"Calculate the simulated carbon impact, reduction percentage, cost savings, and feasibility."
        )
        
        result = self.client.generate_structured(
            prompt=prompt,
            schema_class=SimulatorOutput,
            system_instruction=self.system_instruction
        )
        
        return result
