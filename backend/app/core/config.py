from pydantic_settings import BaseSettings
from dotenv import load_dotenv
import os
from pathlib import Path

# Explicitly find and load .env from project root
# CWD is usually m:/.../backend, we need m:/.../.env
env_path = Path(__file__).resolve().parent.parent.parent.parent / ".env"
if not env_path.exists():
    # Fallback: try CWD or parent
    env_path = Path(".env")
    if not env_path.exists():
        env_path = Path("../.env")

load_dotenv(dotenv_path=env_path)

class Settings(BaseSettings):
    PROJECT_NAME: str = "LawRAG"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "your-secret-key-here" # Hardcoded for local dev simplicity
    DATABASE_URL: str = "sqlite:///./lawrag.db"
    
    # Storage (Local)
    USE_LOCAL_STORAGE: bool = True
    UPLOAD_DIR: str = "uploaded_files"
    
    # MinIO (Optional/Legacy)
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "miniopass"
    MINIO_SECRET_KEY: str = "miniopass"
    MINIO_BUCKET_NAME: str = "lawrag-docs"
    MINIO_SECURE: bool = False
    
    # Qdrant (Local Path)
    QDRANT_HOST: str = "localhost" # Ignored if using path
    QDRANT_PORT: int = 6333        # Ignored if using path
    QDRANT_PATH: str = "./qdrant_data" # Local storage for vectors
    
    # LLM Providers
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    
    # Default Model
    GEMINI_MODEL_NAME: str = os.getenv("GEMINI_MODEL_NAME", "gemini-2.5-flash")

    # CORS
    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:8000"]

    class Config:
        env_file = str(env_path) if env_path.exists() else ".env"
        extra = "ignore" 

settings = Settings()

