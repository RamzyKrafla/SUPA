# Language detection and handling utility
# Detects user's language and provides multi-language support

from langdetect import detect, LangDetectException
from typing import Optional
import logging

# Set up logging
logger = logging.getLogger(__name__)

class LanguageDetector:
    """
    Utility class for detecting and managing languages in conversations.
    Supports multiple languages with fallback to English.
    """
    
    # Mapping of ISO 639-1 codes to full language names
    LANGUAGE_NAMES = {
        "en": "English",
        "ar": "Arabic",
        "es": "Spanish",
        "fr": "French",
        "de": "German",
        "it": "Italian",
        "pt": "Portuguese",
        "ru": "Russian",
        "zh": "Chinese",
        "ja": "Japanese",
        "ko": "Korean",
        "hi": "Hindi"
    }
    
    def detect_language(self, text: str) -> str:
        """
        Detect the language of input text.
        
        Args:
            text: Input text to analyze
            
        Returns:
            ISO 639-1 language code (e.g., 'en', 'ar', 'es')
            Returns 'en' as default if detection fails
        """
        try:
            # Use langdetect library to identify language
            language_code = detect(text)
            logger.debug(f"Detected language: {language_code}")
            return language_code
        except LangDetectException as e:
            # If detection fails, default to English
            logger.warning(f"Language detection failed: {e}. Defaulting to English.")
            return "en"
    
    def get_language_name(self, language_code: str) -> str:
        """
        Convert language code to full language name.
        
        Args:
            language_code: ISO 639-1 code (e.g., 'en')
            
        Returns:
            Full language name (e.g., 'English')
        """
        # Look up language name, default to code itself if not found
        return self.LANGUAGE_NAMES.get(language_code, language_code)
    
    def get_greeting_message(self, language_code: str) -> str:
        """
        Get a greeting message in the detected language.
        
        Args:
            language_code: ISO 639-1 code
            
        Returns:
            Greeting message in the appropriate language
        """
        # Dictionary of greetings in different languages
        greetings = {
            "en": "Hello! I'm your hotel concierge assistant. How can I help you today?",
            "ar": "مرحباً! أنا مساعد الاستقبال في الفندق. كيف يمكنني مساعدتك اليوم؟",
            "es": "¡Hola! Soy tu asistente de conserjería del hotel. ¿Cómo puedo ayudarte hoy?",
            "fr": "Bonjour! Je suis votre assistant concierge de l'hôtel. Comment puis-je vous aider aujourd'hui?",
            "de": "Hallo! Ich bin Ihr Hotelconcierge-Assistent. Wie kann ich Ihnen heute helfen?",
            "it": "Ciao! Sono il tuo assistente concierge dell'hotel. Come posso aiutarti oggi?",
            "pt": "Olá! Sou seu assistente de concierge do hotel. Como posso ajudá-lo hoje?",
            "ru": "Здравствуйте! Я ваш помощник консьержа отеля. Чем могу помочь сегодня?",
        }
        
        # Return greeting in specified language, or English as default
        return greetings.get(language_code, greetings["en"])
    
    def create_system_prompt(self, language_code: str) -> str:
        """
        Create a system prompt instructing the LLM to respond in a specific language.
        
        Args:
            language_code: ISO 639-1 code for target language
            
        Returns:
            System prompt string
        """
        # Get language name
        language_name = self.get_language_name(language_code)
        
        # Create prompt instructing LLM to respond in the target language
        if language_code == "en":
            # For English, no need to specify language
            return ""
        else:
            # For other languages, explicitly instruct the model
            return f"IMPORTANT: Respond in {language_name}. "
    
    def is_supported(self, language_code: str) -> bool:
        """
        Check if a language is in our supported list.
        
        Args:
            language_code: ISO 639-1 code to check
            
        Returns:
            True if supported, False otherwise
        """
        # Check if language code is in our mapping
        return language_code in self.LANGUAGE_NAMES

# Create a global instance to be imported throughout the app
language_detector = LanguageDetector()

