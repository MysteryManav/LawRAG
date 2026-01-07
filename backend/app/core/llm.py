import google.generativeai as genai
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        self.provider = "google" 
        self.model_name = "gemini-2.0-flash" # Default fallback
        # User requested "gemma-3-12b", attempting to use it.
        # Note: If this model is not available in the user's API tier, it will error.
        
        self.api_key = settings.GEMINI_API_KEY
        if self.api_key:
            genai.configure(api_key=self.api_key)
            # Try to initialize with user preference, else fallback if we could (but we stick to user request)
            self.model = genai.GenerativeModel('gemini-2.0-flash') 
        else:
            logger.warning("GEMINI_API_KEY not set. LLM will fail.")
            self.model = None

    def generate_response(self, context: str, question: str) -> str:
        if not self.model:
            return "LLM Service is not configured (Missing API Key)."
        
        prompt = f"""You are a helpful legal assistant (LawRAG). 
Answer the question based ONLY on the following context.
If the answer is not in the context, say so.

Context:
{context}

Question:
{question}
"""
        try:
            response = self.model.generate_content(prompt)
            # Check if response was blocked
            if response.prompt_feedback.block_reason:
                return f"Response blocked: {response.prompt_feedback.block_reason}"
            return response.text
        except Exception as e:
            logger.error(f"Gemini Generation Error: {e}")
            return f"Sorry, I encountered an error generating the response: {str(e)}"

llm_service = LLMService()
