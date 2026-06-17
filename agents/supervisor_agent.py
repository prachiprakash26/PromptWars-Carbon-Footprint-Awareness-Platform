import json
import logging
from typing import Dict, Any, List, Optional
from services.gemini_client import GeminiClient, SupervisorRouting, FootprintEstimation, AdvisorOutput, SimulatorOutput, EducatorOutput
from services.database import DatabaseService
from tools.carbon_calculator import CarbonCalculator
from agents.footprint_agent import FootprintAgent
from agents.advisor_agent import AdvisorAgent
from agents.simulator_agent import SimulatorAgent
from agents.educator_agent import EducatorAgent

logger = logging.getLogger("supervisor_agent")

class SupervisorAgent:
    def __init__(
        self,
        gemini_client: GeminiClient,
        footprint_agent: FootprintAgent,
        advisor_agent: AdvisorAgent,
        simulator_agent: SimulatorAgent,
        educator_agent: EducatorAgent,
        db_service: DatabaseService
    ):
        self.client = gemini_client
        self.footprint_agent = footprint_agent
        self.advisor_agent = advisor_agent
        self.simulator_agent = simulator_agent
        self.educator_agent = educator_agent
        self.db = db_service
        self.calculator = CarbonCalculator()

    def _classify_intent(self, user_message: str) -> Dict[str, Any]:
        """Classify the user's message using Gemini to determine the routing action."""
        if self.client.mock_mode:
            # Simple keyword matching for mock mode fallback
            msg = user_message.lower()
            if any(k in msg for k in ["what if", "simulate", "switch to", "install"]):
                return {"intent": "simulator", "reasoning": "User is asking for a what-if scenario simulation."}
            elif any(k in msg for k in ["explain", "what is", "credit", "net zero", "define", "scope"]):
                return {"intent": "educator", "reasoning": "User is asking for education on a sustainability concept."}
            elif any(k in msg for k in ["footprint", "calculate", "emissions", "drive", "fly", "daily", "weekly"]):
                return {"intent": "footprint", "reasoning": "User is providing lifestyle details or asking for footprint calculations."}
            elif any(k in msg for k in ["recommend", "reduce", "how can I", "tips", "ideas", "advice"]):
                return {"intent": "advisor", "reasoning": "User is seeking reduction recommendations."}
            else:
                return {"intent": "general", "reasoning": "General conversation or greeting."}

        prompt = (
            f"Classify the following user message for a sustainability platform. "
            f"Determine the primary intent and classify it as exactly one of the following categories:\n"
            f"- 'footprint': User describes their lifestyle (travel, eating, shopping, home) or asks to calculate emissions.\n"
            f"- 'advisor': User asks for tips, suggestions, ideas, or recommendations on how to reduce carbon footprint.\n"
            f"- 'simulator': User poses a 'what-if' question (e.g. 'what if I switch to electric car' or 'what if I install solar panels').\n"
            f"- 'educator': User asks for definitions or explanations of sustainability terms (e.g. net zero, carbon offset, Scope 1, Scope 2, carbon credits).\n"
            f"- 'general': The message is a greeting, basic chatter, or doesn't fit the above.\n\n"
            f"User message: \"{user_message}\"\n\n"
            f"Response MUST be valid JSON in this format: {{\"intent\": \"one of the categories\", \"reasoning\": \"brief reasoning path\"}}"
        )

        try:
            # Call Gemini with a structured schema or prompt
            class IntentClassification(BaseModel):
                intent: str
                reasoning: str
                
            result = self.client.generate_structured(prompt, IntentClassification)
            return {"intent": result.intent, "reasoning": result.reasoning}
        except Exception as e:
            logger.error(f"Error classifying intent: {e}. Falling back to default routing.")
            return {"intent": "general", "reasoning": "Fallback to general conversation."}

    def process(self, user_id: int, user_message: str) -> SupervisorRouting:
        """Route the user message to appropriate agents, execute, and synthesize a response."""
        logger.info(f"Supervisor processing message from user {user_id}: '{user_message}'")
        
        # 1. Classify intent
        classification = self._classify_intent(user_message)
        intent = classification["intent"]
        reasoning = classification["reasoning"]
        
        invoked_agents = []
        reasoning_path = [f"Supervisor Agent: Analyzing user message... Identified intent as '{intent}' because: {reasoning}"]
        
        # We will store extra structured data if an agent returns it
        structured_data = None
        
        # 2. Execute routing path
        if intent == "footprint":
            invoked_agents.extend(["Carbon Footprint Agent", "Carbon Advisor Agent"])
            reasoning_path.append("Invoking Footprint Agent to parse lifestyle and calculate annual emissions.")
            
            # Step A: Estimate emissions
            footprint: FootprintEstimation = self.footprint_agent.process(user_message)
            reasoning_path.append(f"Footprint Agent calculated total of {footprint.total_kg_co2} kg CO2.")
            
            # Save assessment to database
            db_calc_data = {
                "lifestyle_text": user_message,
                "assumptions": footprint.assumptions
            }
            self.db.save_assessment(
                user_id=user_id,
                transport_emissions=footprint.transportation,
                flight_emissions=0.0, # flights already bundled in transportation
                electricity_emissions=footprint.electricity,
                food_emissions=footprint.food,
                shopping_emissions=footprint.shopping,
                total_emissions=footprint.total_kg_co2,
                calculation_data=db_calc_data
            )
            reasoning_path.append("Saved assessment to local SQLite database.")
            
            # Step B: Get Advisor Recommendations based on this footprint
            reasoning_path.append("Invoking Carbon Advisor Agent to generate personalized reduction recommendations.")
            advisor_input = {
                "transportation": footprint.transportation,
                "electricity": footprint.electricity,
                "food": footprint.food,
                "shopping": footprint.shopping,
                "total_kg_co2": footprint.total_kg_co2,
                "largest_source": footprint.largest_source
            }
            recommendations: AdvisorOutput = self.advisor_agent.process(advisor_input)
            reasoning_path.append(f"Advisor Agent generated {len(recommendations.recommendations)} high-impact recommendations.")
            
            # Format coaching response
            formatted_recs = ""
            for i, r in enumerate(recommendations.recommendations, 1):
                formatted_recs += f"\n{i}. **{r.action}**\n   - Estimated Impact: {r.co2_reduction} (Savings: {r.annual_savings})\n   - Difficulty: {r.difficulty} | Impact: {r.impact_level}\n   - Why it matters: {r.why_it_matters}\n   - Steps: {', '.join(r.action_steps[:3])}\n"
                
            response_text = (
                f"I've calculated your annual carbon footprint. It is approximately **{footprint.total_kg_co2:,.1f} kg CO2**.\n\n"
                f"**Breakdown:**\n"
                f"- 🚗 Transportation: {footprint.transportation:,.1f} kg CO2\n"
                f"- ⚡ Electricity: {footprint.electricity:,.1f} kg CO2\n"
                f"- 🍲 Food & Diet: {footprint.food:,.1f} kg CO2\n"
                f"- 🛍️ Shopping & Waste: {footprint.shopping:,.1f} kg CO2\n\n"
                f"Your largest source of emissions is **{footprint.largest_source}**.\n\n"
                f"**Here are recommendations to reduce your footprint:**"
                f"{formatted_recs}\n"
                f"**Confidence Level:** {footprint.confidence_score * 100:.0f}%"
            )
            
        elif intent == "advisor":
            invoked_agents.append("Carbon Advisor Agent")
            reasoning_path.append("Invoking Carbon Advisor Agent directly.")
            
            # Try to fetch user's actual footprint from DB
            latest = self.db.get_latest_assessment(user_id)
            if latest:
                reasoning_path.append("Retrieved latest profile from database.")
                advisor_input = {
                    "transportation": latest["transport_emissions"],
                    "electricity": latest["electricity_emissions"],
                    "food": latest["food_emissions"],
                    "shopping": latest["shopping_emissions"],
                    "total_kg_co2": latest["total_emissions"],
                    "largest_source": latest["largest_source"]
                }
            else:
                reasoning_path.append("No profile found in database. Using average national profile.")
                # National Average Baseline
                advisor_input = {
                    "transportation": 2100.0,
                    "electricity": 1100.0,
                    "food": 900.0,
                    "shopping": 300.0,
                    "total_kg_co2": 4400.0,
                    "largest_source": "Transportation"
                }
                
            recommendations: AdvisorOutput = self.advisor_agent.process(advisor_input)
            
            formatted_recs = ""
            for i, r in enumerate(recommendations.recommendations, 1):
                formatted_recs += f"\n{i}. **{r.action}**\n   - Impact: {r.co2_reduction} | Difficulty: {r.difficulty}\n   - Why it matters: {r.why_it_matters}\n"
                
            response_text = (
                f"Here are personalized recommendations based on your profile:\n"
                f"{formatted_recs}\n"
                f"To track details or create a goal, visit the **Goal Tracker** page."
            )
            
        elif intent == "simulator":
            invoked_agents.append("Scenario Simulator Agent")
            reasoning_path.append("Invoking Scenario Simulator Agent.")
            
            latest = self.db.get_latest_assessment(user_id)
            if latest:
                reasoning_path.append("Retrieved latest profile from database for simulator baseline.")
                current_input = {
                    "transportation": latest["transport_emissions"],
                    "electricity": latest["electricity_emissions"],
                    "food": latest["food_emissions"],
                    "shopping": latest["shopping_emissions"],
                    "total_kg_co2": latest["total_emissions"]
                }
            else:
                reasoning_path.append("No profile found. Using average national baseline.")
                current_input = {
                    "transportation": 2100.0,
                    "electricity": 1100.0,
                    "food": 900.0,
                    "shopping": 300.0,
                    "total_kg_co2": 4400.0
                }
                
            simulation: SimulatorOutput = self.simulator_agent.process(current_input, user_message)
            reasoning_path.append(f"Simulation calculated. New simulated footprint is {simulation.simulated_emissions} kg CO2.")
            
            # Save simulation log
            sim_details = {
                "scenario": user_message,
                "reduction_percentage": simulation.reduction_percentage,
                "financial_impact": simulation.financial_impact,
                "feasibility": simulation.feasibility,
                "reasoning": simulation.reasoning_summary
            }
            self.db.save_simulation(
                user_id=user_id,
                current_emissions=simulation.current_emissions,
                simulated_emissions=simulation.simulated_emissions,
                details=sim_details
            )
            reasoning_path.append("Saved simulation scenario log to database.")
            
            response_text = (
                f"📊 **Simulation Results:**\n\n"
                f"- **Current Annual Footprint:** {simulation.current_emissions:,.1f} kg CO2\n"
                f"- **Simulated Annual Footprint:** {simulation.simulated_emissions:,.1f} kg CO2\n"
                f"- **Total CO2 Reduction:** **{simulation.reduction_percentage:.1f}%**\n"
                f"- **Financial Impact:** {simulation.financial_impact}\n"
                f"- **Feasibility:** {simulation.feasibility}\n\n"
                f"**Reasoning Summary:**\n{simulation.reasoning_summary}"
            )
            
        elif intent == "educator":
            invoked_agents.append("Sustainability Educator Agent")
            reasoning_path.append("Invoking Sustainability Educator Agent to explain terms.")
            
            explanation: EducatorOutput = self.educator_agent.process(user_message)
            reasoning_path.append(f"Educator Agent provided definition for term: {explanation.term}")
            
            response_text = (
                f"🌱 **Sustainability Education:**\n\n"
                f"**Term:** {explanation.term}\n"
                f"**Definition:** {explanation.definition}\n\n"
                f"**Explanation:**\n{explanation.explanation}\n\n"
                f"**Real-world Example:**\n*{explanation.practical_example}*"
            )
            
        else: # general conversation
            reasoning_path.append("Responding directly using general conversational capabilities.")
            
            if self.client.mock_mode:
                response_text = (
                    "Hello! I am CarbonMind AI, your agentic Sustainability Coach. "
                    "I can help you calculate your carbon footprint, explain environmental terms, "
                    "or simulate what-if scenarios (e.g. 'what if I switch to solar panels?'). "
                    "How can I help you today?"
                )
            else:
                # Ask Gemini to respond in persona
                prompt = (
                    f"You are the Supervisor Agent (Sustainability Coach) for CarbonMind AI. "
                    f"Respond politely and concisely to the user, guiding them on how they can interact with the system "
                    f"(calculator, advisor recommendations, scenario simulations, or educator terms).\n\n"
                    f"User message: \"{user_message}\""
                )
                try:
                    model = self.client.genai.GenerativeModel(
                        model_name=self.client.model_name,
                        system_instruction="You are CarbonMind AI, a friendly sustainability coach. Keep responses helpful and under 4 sentences."
                    )
                    resp = model.generate_content(prompt)
                    response_text = resp.text
                except Exception as e:
                    logger.error(f"Error generating general response: {e}")
                    response_text = "Hello! I am CarbonMind AI, your Sustainability Coach. How can I guide you on your sustainability journey today?"
                    
        # 3. Create and return SupervisorRouting
        routing_result = SupervisorRouting(
            user_intent=classification["intent"],
            invoked_agents=invoked_agents,
            reasoning_path=reasoning_path,
            response_text=response_text
        )
        
        # Save messages to database
        self.db.save_chat_message(user_id, "user", user_message)
        self.db.save_chat_message(
            user_id=user_id,
            role="assistant",
            message=routing_result.response_text,
            agents_invoked=routing_result.invoked_agents,
            reasoning="\n".join(routing_result.reasoning_path)
        )
        
        return routing_result
