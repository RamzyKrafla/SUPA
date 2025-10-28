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
    
    def create_no_source_response(self) -> str:
        """
        Create a response when no relevant sources are found.
        
        Returns:
            Appropriate "I don't know" message
        """
        return "I don’t have that information at the moment. If you wish, I can check with our team for you."

# Create a global instance to be imported throughout the app
citation_formatter = CitationFormatter()

