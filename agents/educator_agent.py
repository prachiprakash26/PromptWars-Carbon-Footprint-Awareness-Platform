import logging
from services.gemini_client import GeminiClient, EducatorOutput

logger = logging.getLogger("educator_agent")

class EducatorAgent:
    def __init__(self, gemini_client: GeminiClient):
        self.client = gemini_client
        self.system_instruction = (
            "You are the Sustainability Educator Agent for CarbonMind AI. Your job is to explain complex sustainability concepts "
            "(e.g., carbon footprint, carbon neutrality, net zero, carbon credits, renewable energy, and Scope 1/2/3 emissions) "
            "to beginners in a simple, jargon-free way.\n\n"
            "You must output a structured JSON response adhering to the schema.\n\n"
            "Guidelines:\n"
            "1. Be extremely clear and conversational. Avoid heavy technical jargon.\n"
            "2. Define the term clearly and concisely.\n"
            "3. Explain the underlying science or concept in a relatable way.\n"
            "4. Provide a practical, real-world example that anyone can understand."
        )

    def process(self, concept_query: str) -> EducatorOutput:
        """Provide a beginner-friendly explanation of a sustainability concept."""
        logger.info(f"EducatorAgent processing query: '{concept_query}'")
        
        prompt = (
            f"Please explain the sustainability concept requested in this query: \"{concept_query}\"\n\n"
            f"Translate any technical terms into plain language and provide a clear, relatable example."
        )
        
        result = self.client.generate_structured(
            prompt=prompt,
            schema_class=EducatorOutput,
            system_instruction=self.system_instruction
        )
        
        return result
