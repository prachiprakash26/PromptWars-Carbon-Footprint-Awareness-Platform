import logging
from typing import Dict, Any
from services.gemini_client import GeminiClient, AdvisorOutput

logger = logging.getLogger("advisor_agent")

class AdvisorAgent:
    def __init__(self, gemini_client: GeminiClient):
        self.client = gemini_client
        self.system_instruction = (
            "You are the Carbon Advisor Agent for CarbonMind AI. Your job is to analyze a user's carbon footprint breakdown "
            "and suggest highly actionable, personalized recommendations to reduce their annual emissions. You must output "
            "a structured JSON response adhering to the schema.\n\n"
            "Guidelines for Recommendations:\n"
            "1. Be practical and realistic. Avoid generic suggestions like 'Save the planet'.\n"
            "2. Each recommendation must include:\n"
            "   - action: Concise name of the action (e.g., 'Switch 3 commutes to metro').\n"
            "   - co2_reduction: Specific estimated reduction, e.g. '120 kg/year'. Include units.\n"
            "   - difficulty: Low, Medium, or High.\n"
            "   - annual_savings: Approximate monetary savings in local currency (e.g., '₹8,000' or '$150').\n"
            "   - impact_level: Low, Medium, or High.\n"
            "   - why_it_matters: A scientific explanation of why this reduces emissions.\n"
            "   - action_steps: An array of concrete next steps.\n"
            "3. Personalize recommendations based on the user's largest emission sources (e.g., if Transportation is high, focus on travel; "
            "   if electricity is high, focus on solar, LED, and behavior adjustments).\n"
            "4. Provide at least 2 to 4 high-quality, targeted recommendations."
        )

    def process(self, footprint_breakdown: Dict[str, float]) -> AdvisorOutput:
        """Generate personalized recommendations based on footprint breakdown."""
        logger.info(f"AdvisorAgent processing footprint breakdown: {footprint_breakdown}")
        
        prompt = (
            f"Generate recommendations for a user with the following annual carbon footprint breakdown (in kg CO2):\n"
            f"- Transportation: {footprint_breakdown.get('transportation', 0.0)} kg CO2\n"
            f"- Electricity: {footprint_breakdown.get('electricity', 0.0)} kg CO2\n"
            f"- Food/Diet: {footprint_breakdown.get('food', 0.0)} kg CO2\n"
            f"- Shopping/Consumption: {footprint_breakdown.get('shopping', 0.0)} kg CO2\n"
            f"- Total Emissions: {footprint_breakdown.get('total_kg_co2', 0.0)} kg CO2\n\n"
            f"The largest source is identified as: {footprint_breakdown.get('largest_source', 'Unknown')}.\n\n"
            f"Structure the recommendations so that they address the high emission sources first."
        )
        
        result = self.client.generate_structured(
            prompt=prompt,
            schema_class=AdvisorOutput,
            system_instruction=self.system_instruction
        )
        
        return result
