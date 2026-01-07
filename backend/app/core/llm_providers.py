"""
Multi-Model LLM Provider Factory
Supports: Gemini, OpenAI, Claude (Anthropic), Ollama
"""
from typing import Optional, List, Dict, Any
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# ==================== Available Models ====================
AVAILABLE_MODELS = {
    "gemini": {
        "models": ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-1.5-flash", "gemini-1.5-pro"],
        "requires_key": "GEMINI_API_KEY",
    },
    "openai": {
        "models": ["gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"],
        "requires_key": "OPENAI_API_KEY",
    },
    "anthropic": {
        "models": ["claude-3-5-sonnet-20241022", "claude-3-haiku-20240307"],
        "requires_key": "ANTHROPIC_API_KEY",
    },
    "ollama": {
        "models": ["llama3.2", "mistral", "codellama"],
        "requires_key": None,  # Local, no key needed
    },
}

def get_available_models() -> List[Dict[str, Any]]:
    """Returns list of models with availability status."""
    result = []
    for provider, config in AVAILABLE_MODELS.items():
        key_name = config["requires_key"]
        has_key = True
        if key_name:
            has_key = bool(getattr(settings, key_name, ""))
        
        for model in config["models"]:
            result.append({
                "provider": provider,
                "model": model,
                "available": has_key,
                "display_name": f"{provider.capitalize()}: {model}"
            })
    return result

def get_llm(provider: str, model: str) -> Optional[BaseChatModel]:
    """Factory function to get LLM instance."""
    
    if provider == "gemini":
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not configured")
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=settings.GEMINI_API_KEY,
            temperature=0
        )
    
    elif provider == "openai":
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not configured")
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=model,
            api_key=settings.OPENAI_API_KEY,
            temperature=0
        )
    
    elif provider == "anthropic":
        if not settings.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY not configured")
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=model,
            api_key=settings.ANTHROPIC_API_KEY,
            temperature=0
        )
    
    elif provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=model,
            base_url=settings.OLLAMA_BASE_URL,
            temperature=0
        )
    
    else:
        raise ValueError(f"Unknown provider: {provider}")

def check_model_availability(provider: str) -> tuple[bool, str]:
    """Check if a provider is available and return status message."""
    config = AVAILABLE_MODELS.get(provider)
    if not config:
        return False, f"Unknown provider: {provider}"
    
    key_name = config["requires_key"]
    if key_name:
        has_key = bool(getattr(settings, key_name, ""))
        if not has_key:
            return False, f"API key not configured: {key_name}"
    
    return True, "Available"
