# Chat service for managing conversations
# Handles session management and message history

from typing import Dict, Any, Optional, List
from app.services.supabase_service import supabase_service
from app.models.database import (
    ChatSessionCreate,
    MessageCreate,
    MessageRole,
    PlatformType
)
from app.core.rag import rag_engine
from app.utils.language_detector import language_detector
from app.utils.timing import log_timing, Timer
import logging

# Set up logging
logger = logging.getLogger(__name__)

class ChatService:
    """
    Service for managing chat sessions and coordinating RAG responses.
    Acts as orchestrator between database, RAG engine, and chat interfaces.
    """
    
    async def handle_user_message(
        self,
        hotel_id: str,
        user_id: str,
        message_text: str,
        platform: PlatformType = PlatformType.TELEGRAM
    ) -> Dict[str, Any]:
        """
        Process a user message and generate a response.
        This is the main entry point for handling conversations.
        
        Args:
            hotel_id: UUID of the hotel
            user_id: Telegram user ID or WhatsApp phone
            message_text: The user's message text
            platform: Platform where message originated
            
        Returns:
            Dictionary with response and metadata
        """
        # Start total request timer
        total_timer = Timer()
        total_timer.start()
        
        try:
            # Step 1: Get or create chat session
            logger.info(f"Processing message from user {user_id}")
            async with log_timing("Session Retrieval", logger):
                session = await supabase_service.get_or_create_session(
                    hotel_id=hotel_id,
                    user_id=user_id,
                    platform=platform.value
                )
            session_id = session["id"]
            
            # Step 2: Detect language if not already set
            async with log_timing("Language Detection", logger):
                current_language = session.get("language", "en")
                detected_language = language_detector.detect_language(message_text)
                
                # Update session language if it changed
                if detected_language != current_language:
                    logger.info(f"Updating session language from {current_language} to {detected_language}")
                    await supabase_service.update_session_language(session_id, detected_language)
                    current_language = detected_language
            
            # Step 3: Save user message to database
            async with log_timing("Save User Message", logger):
                user_message = MessageCreate(
                    session_id=session_id,
                    role=MessageRole.USER,
                    content=message_text,
                    sources=[]
                )
                await supabase_service.create_message(user_message)
            
            # Step 4: Retrieve conversation history for context
            # Get last 8 messages (4 Q/A pairs) to provide conversation context
            logger.info("Retrieving conversation history...")
            async with log_timing("History Retrieval", logger):
                # Get last 8 messages from the session (4 user + 4 assistant = 4 Q/A pairs)
                recent_messages = await supabase_service.get_session_messages(session_id, limit=8)
                
                # Filter to only include USER and ASSISTANT messages (skip SYSTEM messages)
                # This removes greeting messages and keeps only actual conversation
                conversation_history = []
                for msg in recent_messages:
                    role = msg.get("role")
                    if role in ["user", "assistant"]:  # Only include actual conversation messages
                        conversation_history.append({
                            "role": role,
                            "content": msg.get("content", "")
                        })
                
                # Limit to last 8 messages (4 Q/A pairs) to avoid too much context
                conversation_history = conversation_history[-8:] if len(conversation_history) > 8 else conversation_history
                
                logger.info(f"Retrieved {len(conversation_history)} messages for conversation context")
            
            # Step 5: Generate RAG response with conversation history
            logger.info("Generating RAG response...")
            async with log_timing("RAG Pipeline", logger):
                rag_result = await rag_engine.generate_response(
                    query=message_text,
                    hotel_id=hotel_id,
                    language_code=current_language,
                    user_id=user_id,
                    conversation_history=conversation_history  # Pass conversation history for context
                )
            
            # Step 6: Extract response details
            response_text = rag_result.get("response", "I'm sorry, I couldn't generate a response.")
            sources = rag_result.get("sources", [])
            success = rag_result.get("success", False)
            
            # Step 7: Save assistant response to database
            async with log_timing("Save Assistant Message", logger):
                assistant_message = MessageCreate(
                    session_id=session_id,
                    role=MessageRole.ASSISTANT,
                    content=response_text,
                    sources=sources
                )
                await supabase_service.create_message(assistant_message)
            
            # Log total request time
            total_time = total_timer.stop()
            logger.info(f"⏱️  TOTAL REQUEST TIME: {total_time:.2f}ms ({total_time/1000:.2f}s)")
            logger.info("Message processed successfully")
            
            # Return result
            return {
                "success": success,
                "response": response_text,
                "session_id": session_id,
                "language": current_language,
                "sources_count": len(sources)
            }
            
        except Exception as e:
            logger.error(f"Error handling user message: {e}")
            return {
                "success": False,
                "response": "I'm sorry, I encountered an error. Please try again.",
                "error": str(e)
            }
    
    async def get_conversation_history(
        self,
        session_id: str,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Retrieve conversation history for a session.
        
        Args:
            session_id: UUID of the chat session
            limit: Maximum number of messages to retrieve
            
        Returns:
            List of messages with role and content
        """
        try:
            # Fetch messages from database
            messages = await supabase_service.get_session_messages(session_id, limit)
            
            # Format messages for easier consumption
            formatted_messages = []
            for msg in messages:
                formatted_messages.append({
                    "role": msg["role"],
                    "content": msg["content"],
                    "timestamp": msg["timestamp"],
                    "sources": msg.get("sources", [])
                })
            
            return formatted_messages
            
        except Exception as e:
            logger.error(f"Error getting conversation history: {e}")
            return []
    
    async def send_greeting(
        self,
        hotel_id: str,
        user_id: str,
        platform: PlatformType = PlatformType.TELEGRAM,
        language_code: str = "en"
    ) -> Dict[str, Any]:
        """
        Send initial greeting message when user starts conversation.
        
        Args:
            hotel_id: UUID of the hotel
            user_id: User identifier
            platform: Platform where conversation started
            language_code: Preferred language (defaults to English)
            
        Returns:
            Dictionary with greeting message
        """
        try:
            # Get or create session
            session = await supabase_service.get_or_create_session(
                hotel_id=hotel_id,
                user_id=user_id,
                platform=platform.value
            )
            session_id = session["id"]
            
            # Update language if provided
            if language_code != "en":
                await supabase_service.update_session_language(session_id, language_code)
            
            # Get greeting in appropriate language
            greeting = language_detector.get_greeting_message(language_code)
            
            # Save greeting as system message
            greeting_message = MessageCreate(
                session_id=session_id,
                role=MessageRole.SYSTEM,
                content=greeting,
                sources=[]
            )
            await supabase_service.create_message(greeting_message)
            
            return {
                "success": True,
                "response": greeting,
                "session_id": session_id,
                "language": language_code
            }
            
        except Exception as e:
            logger.error(f"Error sending greeting: {e}")
            return {
                "success": False,
                "response": "Hello! How can I help you today?",
                "error": str(e)
            }

# Create a global instance to be imported throughout the app
chat_service = ChatService()

