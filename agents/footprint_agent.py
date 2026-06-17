import logging
from typing import Dict, Any, Optional
from services.gemini_client import GeminiClient, FootprintEstimation
from tools.carbon_calculator import CarbonCalculator

logger = logging.getLogger("footprint_agent")

class FootprintAgent:
    def __init__(self, gemini_client: GeminiClient, calculator: CarbonCalculator):
        self.client = gemini_client
        self.calculator = calculator
        self.system_instruction = (
            "You are the Carbon Footprint Agent for CarbonMind AI. Your job is to analyze descriptions of a user's lifestyle "
            "and estimate their annual carbon footprint in kg CO2 across categories. You must output a structured JSON response "
            "adhering to the schema.\n\n"
            "Use the following emission factor guidelines when estimating values:\n"
            "- Petrol Car: 0.192 kg CO2/km\n"
            "- Diesel Car: 0.171 kg CO2/km\n"
            "- Electric Car: 0.053 kg CO2/km\n"
            "- Hybrid Car: 0.109 kg CO2/km\n"
            "- Motorcycle: 0.103 kg CO2/km\n"
            "- Bus: 0.105 kg CO2/km\n"
            "- Train: 0.041 kg CO2/km\n"
            "- Metro: 0.035 kg CO2/km\n"
            "- Domestic Flight: 0.255 kg CO2/km\n"
            "- International Flight: 0.195 kg CO2/km\n"
            "- Grid Electricity: 0.82 kg CO2/kWh\n"
            "- Solar Electricity: 0.045 kg CO2/kWh\n"
            "- Vegan Diet: 1.5 kg CO2/day (approx 550 kg/year)\n"
            "- Vegetarian Diet: 2.5 kg CO2/day (approx 912 kg/year)\n"
            "- Pescatarian Diet: 3.8 kg CO2/day (approx 1387 kg/year)\n"
            "- Meat-Heavy Diet: 7.2 kg CO2/day (approx 2628 kg/year)\n"
            "- Clothing purchase: 15.0 kg CO2/item\n"
            "- Electronics purchase: 80.0 kg CO2/item\n"
            "- Household purchase: 5.0 kg CO2/item\n\n"
            "If the user does not specify details for a category, use national averages:\n"
            "- Electricity: 200 kWh/month (approx 1968 kg CO2/year)\n"
            "- Food: Vegetarian (approx 912 kg CO2/year)\n"
            "- Shopping: 10 items of clothing, 1 electronic device, 10 household items (approx 310 kg CO2/year)\n"
            "- Transportation: 100 km/week petrol car (approx 998 kg CO2/year)\n\n"
            "Provide explicit estimates for: transportation (including flights), electricity, food, and shopping."
        )

    def process(self, user_prompt: str) -> FootprintEstimation:
        """Analyze conversational text and extract carbon footprint values."""
        logger.info(f"FootprintAgent processing user query: '{user_prompt}'")
        
        prompt = (
            f"Please parse the following lifestyle details and generate a complete annual carbon footprint estimation.\n\n"
            f"User input:\n\"{user_prompt}\"\n\n"
            f"Remember, values MUST be annual in kg CO2. Explain the assumptions and calculations."
        )
        
        result = self.client.generate_structured(
            prompt=prompt,
            schema_class=FootprintEstimation,
            system_instruction=self.system_instruction
        )
        
        return result
