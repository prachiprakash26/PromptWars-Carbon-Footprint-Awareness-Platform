import os
import json
import logging
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up logging
logger = logging.getLogger("gemini_client")

# Define Pydantic Models for Structured JSON Outputs
class FootprintEstimation(BaseModel):
    total_kg_co2: float = Field(description="Total annual carbon footprint in kg CO2")
    transportation: float = Field(description="Annual transportation footprint in kg CO2 (car, public transit, flights)")
    electricity: float = Field(description="Annual electricity footprint in kg CO2")
    food: float = Field(description="Annual food and diet footprint in kg CO2")
    shopping: float = Field(description="Annual consumer spending/shopping footprint in kg CO2")
    largest_source: str = Field(description="The category that emits the most CO2")
    confidence_score: float = Field(description="Confidence level of estimation from 0.0 to 1.0")
    reasoning_summary: str = Field(description="Brief summary of how the calculations were estimated")
    assumptions: List[str] = Field(description="List of assumptions made for these estimations")

class AdvisorRecommendation(BaseModel):
    action: str = Field(description="The recommended carbon reduction action")
    co2_reduction: str = Field(description="Estimated CO2 reduction, e.g., '150 kg/year'")
    difficulty: str = Field(description="Difficulty level of taking this action: 'Low', 'Medium', or 'High'")
    annual_savings: str = Field(description="Estimated financial savings annually, e.g., '₹5,000' or '$100'")
    impact_level: str = Field(description="Overall environmental impact level: 'Low', 'Medium', or 'High'")
    why_it_matters: str = Field(description="Brief scientific context on why this reduction occurs")
    action_steps: List[str] = Field(description="Clear, actionable step-by-step instructions to achieve this")

class AdvisorOutput(BaseModel):
    recommendations: List[AdvisorRecommendation] = Field(description="List of personalized recommendations")
    reasoning_summary: str = Field(description="Reasoning summary based on the user's specific emissions profile")
    confidence_score: float = Field(description="Confidence level from 0.0 to 1.0")

class SimulatorOutput(BaseModel):
    current_emissions: float = Field(description="Current annual emissions in kg CO2")
    simulated_emissions: float = Field(description="New annual emissions in kg CO2 after changes")
    reduction_percentage: float = Field(description="Percentage reduction achieved")
    financial_impact: str = Field(description="Estimated financial impact, e.g., 'Saves ₹8,000/year' or 'Initial investment of ₹50,000, saves ₹15,000/year'")
    feasibility: str = Field(description="Feasibility level of the simulated scenario: 'High', 'Medium', or 'Low'")
    reasoning_summary: str = Field(description="Explanation of the simulation calculations and impact")

class EducatorOutput(BaseModel):
    term: str = Field(description="The sustainability term or concept being explained")
    definition: str = Field(description="Clear, concise, jargon-free definition")
    explanation: str = Field(description="Beginner-friendly explanation of the science and importance")
    practical_example: str = Field(description="Real-world relatable example of this concept in action")
    confidence_score: float = Field(description="Confidence level from 0.0 to 1.0")

class SupervisorRouting(BaseModel):
    user_intent: str = Field(description="Identified user intent and primary request")
    invoked_agents: List[str] = Field(description="Names of the specialized agents selected to process the request")
    reasoning_path: List[str] = Field(description="Reasoning path explaining the routing logic and sequence of execution")
    response_text: str = Field(description="The synthesized friendly coaching response for the user")


class GeminiClient:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.mock_mode = False
        
        if not self.api_key or self.api_key == "YOUR_KEY" or "your_gemini_api_key" in self.api_key.lower():
            logger.warning("GEMINI_API_KEY not set or invalid. Running in Mock Mode for UI demonstrations.")
            self.mock_mode = True
        else:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self.genai = genai
                logger.info(f"Gemini SDK initialized successfully with model {self.model_name}")
            except Exception as e:
                logger.error(f"Error configuring Gemini SDK: {e}. Falling back to Mock Mode.")
                self.mock_mode = True

    def generate_structured(self, prompt: str, schema_class: Any, system_instruction: Optional[str] = None) -> Any:
        """Call Gemini to get a structured JSON response matching the provided schema_class."""
        if self.mock_mode:
            return self._generate_mock(schema_class, prompt)
            
        try:
            model = self.genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=system_instruction
            )
            
            # Use Generative AI SDK structured output capabilities
            response = model.generate_content(
                prompt,
                generation_config=self.genai.GenerationConfig(
                    response_mime_type="application/json",
                    response_schema=schema_class,
                    temperature=0.2
                )
            )
            
            # Parse response text back to Pydantic object
            return schema_class.model_validate_json(response.text)
            
        except Exception as e:
            logger.error(f"Gemini API error: {e}. Falling back to Mock Mode for this request.", exc_info=True)
            return self._generate_mock(schema_class, prompt)

    def _generate_mock(self, schema_class: Any, prompt: str) -> Any:
        """Generate static, realistic dummy data when API key is missing or offline."""
        logger.info(f"Generating mock data for schema: {schema_class.__name__}")
        
        # Lowercase prompt for basic routing match
        p_lower = prompt.lower()
        
        if schema_class == FootprintEstimation:
            return FootprintEstimation(
                total_kg_co2=4200.0,
                transportation=2100.0,
                electricity=1100.0,
                food=800.0,
                shopping=200.0,
                largest_source="Transportation",
                confidence_score=0.8,
                reasoning_summary="Based on average lifestyle data extracted from user inputs.",
                assumptions=[
                    "Grid emission factor of 0.82 kg CO2/kWh",
                    "Car emissions average of 0.192 kg CO2/km",
                    "Standard non-vegan daily diet carbon calculations"
                ]
            )
            
        elif schema_class == AdvisorOutput:
            return AdvisorOutput(
                recommendations=[
                    AdvisorRecommendation(
                        action="Switch 3 weekly commutes from driving to metro",
                        co2_reduction="150 kg/year",
                        difficulty="Low",
                        annual_savings="₹9,500",
                        impact_level="Medium",
                        why_it_matters="Metro travel emits 80% less CO2 per passenger-km compared to single-occupancy petrol vehicles.",
                        action_steps=["Check closest metro timings", "Purchase a monthly metro card", "Plan commuting schedules"]
                    ),
                    AdvisorRecommendation(
                        action="Transition to energy-efficient LED bulbs",
                        co2_reduction="80 kg/year",
                        difficulty="Low",
                        annual_savings="₹2,000",
                        impact_level="Low",
                        why_it_matters="LED lights consume up to 85% less energy than incandescent lightbulbs.",
                        action_steps=["Count bulbs in home", "Purchase smart LED lights", "Replace active fixtures first"]
                    )
                ],
                reasoning_summary="Primary emission driver is Transportation. Targeted transit options represent the highest savings potential.",
                confidence_score=0.9
            )
            
        elif schema_class == SimulatorOutput:
            return SimulatorOutput(
                current_emissions=4200.0,
                simulated_emissions=3150.0,
                reduction_percentage=25.0,
                financial_impact="Saves ₹14,000 annually in fuel/electricity utility bills.",
                feasibility="High",
                reasoning_summary="Replacing petrol car travel and adopting solar panels lowers overall consumption by 25%."
            )
            
        elif schema_class == EducatorOutput:
            # Detect what term was asked
            term = "Carbon Neutrality"
            for t in ["net zero", "scope 1", "scope 2", "scope 3", "carbon credit", "renewable energy", "carbon footprint"]:
                if t in p_lower:
                    term = t.title()
                    break
            
            return EducatorOutput(
                term=term,
                definition=f"Achieving a balance between emitting carbon and absorbing carbon from the atmosphere.",
                explanation=f"{term} is a critical component of international climate targets. It is achieved by reducing direct greenhouse gas emissions and offsetting unavoidable emissions using carbon sinks.",
                practical_example="A company planting trees to absorb the exact volume of carbon generated by its operations.",
                confidence_score=0.95
            )
            
        elif schema_class == SupervisorRouting:
            # Mock routing and friendly agent synthesis
            invoked = ["Carbon Footprint Agent", "Carbon Advisor Agent"]
            if "what if" in p_lower or "simulate" in p_lower:
                invoked = ["Scenario Simulator Agent"]
            elif "explain" in p_lower or "what is" in p_lower or "credits" in p_lower or "define" in p_lower:
                invoked = ["Sustainability Educator Agent"]
                
            return SupervisorRouting(
                user_intent="Analyze footprint reduction request and generate steps.",
                invoked_agents=invoked,
                reasoning_path=[
                    "Step 1: Parse user lifestyle query.",
                    "Step 2: Calculate carbon footprint breakdown.",
                    "Step 3: Route to advisor for personalized reductions."
                ],
                response_text="[DEMO MODE - GEMINI OFFLINE]\n\nBased on your query, here is what CarbonMind suggests:\nTo lower emissions by 15-20%, consider switching to public transportation for daily travel. This has a significant impact since transportation contributes over 50% of your current carbon score."
            )
            
        # Return fallback generic dict if none matches
        return None
