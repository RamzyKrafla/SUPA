# Citation utility for formatting source attributions in responses
# Helps track and display where information came from

from typing import List, Dict, Any
import logging

# Set up logging
logger = logging.getLogger(__name__)

class CitationFormatter:
    """
    Utility class for handling citations in RAG responses.
    Formats source references and validates citation accuracy.
    """
    
    def format_sources(self, sources: List[Dict[str, Any]]) -> str:
        """
        Format a list of sources into a readable citation string.
        
        Args:
            sources: List of source dictionaries from Pinecone matches
            
        Returns:
            Formatted citation string to append to response
        """
        # If no sources, return empty string
        if not sources:
            return ""
        
        # Create citation text
        citation_lines = ["\n\n📚 Sources:"]
        
        # Keep track of unique documents to avoid duplicates
        seen_docs = set()
        
        # Format each source
        for idx, source in enumerate(sources, 1):
            metadata = source.get("metadata", {})
            doc_name = metadata.get("source_doc", "Unknown")
            doc_type = metadata.get("doc_type", "document")
            
            # Only add if we haven't seen this document yet
            if doc_name not in seen_docs:
                seen_docs.add(doc_name)
                # Format: "1. house_rules.pdf (House Rules)"
                citation_lines.append(f"{len(seen_docs)}. {doc_name} ({doc_type})")
        
        # Join all citation lines
        return "\n".join(citation_lines)
    
    def extract_source_ids(self, sources: List[Dict[str, Any]]) -> List[str]:
        """
        Extract source document IDs for database storage.
        
        Args:
            sources: List of source dictionaries from Pinecone matches
            
        Returns:
            List of source IDs
        """
        # Extract unique document IDs
        source_ids = []
        for source in sources:
            source_id = source.get("id")
            if source_id:
                source_ids.append(source_id)
        
        return source_ids
    
    def validate_citations(self, response_text: str, sources: List[Dict[str, Any]]) -> bool:
        """
        Validate that the response appears to be grounded in the provided sources.
        This is a basic check - more sophisticated validation could be added.
        
        Args:
            response_text: The AI's response text
            sources: List of source documents used
            
        Returns:
            True if response seems grounded, False if potentially hallucinated
        """
        # If no sources but there's a response, it might be hallucinated
        if not sources and len(response_text) > 50:
            logger.warning("Response generated without sources - possible hallucination")
            return False
        
        # If sources exist, assume valid (more sophisticated checks could be added)
        return True
    
    def create_no_source_response(self, language_code: str = "en") -> str:
        """
        Create a response when no relevant sources are found.
        
        Args:
            language_code: ISO 639-1 language code
            
        Returns:
            Appropriate "I don't know" message
        """
        # Dictionary of "I don't know" responses in different languages
        responses = {
            "en": "I'm sorry, but I don't have information about that in my knowledge base. Please feel free to ask about hotel amenities, house rules, check-in/check-out times, or directions.",
            "ar": "عذراً، ليس لدي معلومات حول ذلك في قاعدة معرفتي. لا تتردد في السؤال عن وسائل الراحة في الفندق أو قواعد السكن أو أوقات تسجيل الوصول/المغادرة أو الاتجاهات.",
            "es": "Lo siento, pero no tengo información sobre eso en mi base de conocimientos. No dude en preguntar sobre las comodidades del hotel, las normas de la casa, los horarios de check-in/check-out o las direcciones.",
            "fr": "Je suis désolé, mais je n'ai pas d'informations à ce sujet dans ma base de connaissances. N'hésitez pas à demander des informations sur les équipements de l'hôtel, le règlement intérieur, les heures d'arrivée/départ ou les directions.",
            "de": "Es tut mir leid, aber ich habe keine Informationen darüber in meiner Wissensdatenbank. Bitte fragen Sie gerne nach Hotelausstattung, Hausregeln, Check-in/Check-out-Zeiten oder Wegbeschreibungen.",
        }
        
        # Return response in specified language, or English as default
        return responses.get(language_code, responses["en"])

# Create a global instance to be imported throughout the app
citation_formatter = CitationFormatter()

