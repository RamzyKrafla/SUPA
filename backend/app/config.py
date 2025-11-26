"""
═══════════════════════════════════════════════════════════════════════════════
CONFIG.PY - Application Configuration Manager
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    This file manages ALL configuration settings for the hotel concierge bot.
    It loads API keys and settings from a .env file and provides them to the
    entire application in a type-safe, validated way.

HOW IT WORKS:
    1. Reads the .env file when the application starts
    2. Validates that all required settings are present
    3. Provides default values for optional settings
    4. Makes settings available via a single 'settings' object

USAGE IN OTHER FILES:
    from app.config import settings
    api_key = settings.openrouter_api_key  # Access any setting

WHY THIS APPROACH:
    - Security: API keys stay in .env file (never hardcoded)
    - Validation: Pydantic ensures all required keys exist
    - Type Safety: IDE can autocomplete settings
    - Single Source: Change settings in one place (.env)

═══════════════════════════════════════════════════════════════════════════════
"""

# Import BaseSettings from pydantic_settings for configuration management
from pydantic_settings import BaseSettings
# Import Optional type hint for fields that can be None
from typing import Optional

class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    This class defines all configuration parameters needed by the bot.
    Pydantic automatically:
        - Loads values from .env file
        - Validates required fields exist
        - Converts string values to correct types (int, float, bool)
        - Provides default values where specified
    
    REQUIRED FIELDS (must be in .env):
        - openai_api_key (for embeddings)
        - openrouter_api_key (for LLM text generation)
        - telegram_bot_token
        - pinecone_api_key
        - pinecone_environment
        - supabase_url
        - supabase_key
        - supabase_service_key
    
    OPTIONAL FIELDS (have defaults):
        - All others (will use default values if not in .env)
    """
    
    # ═══════════════════════════════════════════════════════════════════════
    # OPENAI SETTINGS - For Embeddings (Text to Vectors)
    # ═══════════════════════════════════════════════════════════════════════
    
    openai_api_key: str  # API key from platform.openai.com (REQUIRED - for embeddings)
    
    # ═══════════════════════════════════════════════════════════════════════
    # OPENROUTER SETTINGS - For LLM Text Generation Only
    # ═══════════════════════════════════════════════════════════════════════
    
    openrouter_api_key: str  # API key from openrouter.ai dashboard (REQUIRED - for LLM)
    openrouter_model: str = "google/gemini-2.5-flash-lite-preview-09-2025"  # Which AI model to use
    
    # ═══════════════════════════════════════════════════════════════════════
    # TELEGRAM SETTINGS - For Bot Communication
    # ═══════════════════════════════════════════════════════════════════════
    
    telegram_bot_token: str  # Token from @BotFather on Telegram (REQUIRED)
    
    # ═══════════════════════════════════════════════════════════════════════
    # PINECONE SETTINGS - For Vector Database (Document Search)
    # ═══════════════════════════════════════════════════════════════════════
    
    pinecone_api_key: str  # API key from pinecone.io dashboard (REQUIRED)
    pinecone_environment: str  # Server region (e.g., 'us-east-1') (REQUIRED)
    pinecone_index_name: str = "hotel-rag-index"  # Name of the index to use (must match what you created)
    
    # ═══════════════════════════════════════════════════════════════════════
    # SUPABASE SETTINGS - For Postgres Database (Data Storage)
    # ═══════════════════════════════════════════════════════════════════════
    
    supabase_url: str  # Project URL from Supabase dashboard (REQUIRED)
    supabase_key: str  # Public anon key (for client operations) (REQUIRED)
    supabase_service_key: str  # Service role key (for admin operations) (REQUIRED)
    
    # ═══════════════════════════════════════════════════════════════════════
    # EMBEDDING SETTINGS - For Converting Text to Vectors (Uses OpenAI)
    # ═══════════════════════════════════════════════════════════════════════
    
    embedding_model: str = "text-embedding-3-small"  # OpenAI embedding model
    embedding_dimensions: int = 384  # Vector size (MUST match Pinecone index dimensions exactly!)
    
    # ═══════════════════════════════════════════════════════════════════════
    # APPLICATION SETTINGS - General Configuration
    # ═══════════════════════════════════════════════════════════════════════
    
    environment: str = "development"  # Current environment (development/staging/production)
    log_level: str = "INFO"  # How detailed logs should be (DEBUG/INFO/WARNING/ERROR)
    max_tokens: int = 512  # Maximum length of AI responses (reduced for faster generation, sufficient for hotel Q&A)
    temperature: float = 0.7  # AI creativity (0.0=robotic/factual, 1.0=creative/varied)
    
    # ═══════════════════════════════════════════════════════════════════════
    # RAG SETTINGS - Document Processing and Retrieval
    # ═══════════════════════════════════════════════════════════════════════
    
    chunk_size: int = 500  # How many characters per document chunk (affects search granularity)
    chunk_overlap: int = 50  # Overlap between chunks (prevents cutting sentences)
    top_k_results: int = 3  # How many relevant chunks to retrieve per query (reduced for faster processing)
    
    class Config:
        """
        Pydantic configuration for how settings are loaded.
        
        This tells Pydantic where and how to load environment variables.
        """
        env_file = ".env"  # Look for a file named .env in the same directory
        env_file_encoding = "utf-8"  # Use UTF-8 encoding (supports all languages)
        case_sensitive = False  # Allow OPENROUTER_API_KEY or openrouter_api_key (both work)

# ═══════════════════════════════════════════════════════════════════════════
# GLOBAL SETTINGS INSTANCE
# ═══════════════════════════════════════════════════════════════════════════
# Create a single instance of Settings that loads from .env
# This happens once when the application starts
# All other files import and use this same instance
settings = Settings()
