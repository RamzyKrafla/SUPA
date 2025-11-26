# Chat service for managing conversations
# Handles session management and message history

import asyncio
from typing import Dict, Any, Optional, List
from app.services.supabase_service import supabase_service
from app.models.database import (
    ChatSessionCreate,
    MessageCreate,
    MessageRole,
    PlatformType
)
from app.core.rag import rag_engine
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
            
            
            # Step 3 & 4: Save user message and retrieve conversation history in parallel
            logger.info("Retrieving conversation history...")
            async with log_timing("Save User Message & History Retrieval", logger):
                user_message = MessageCreate(
                    session_id=session_id,
                    role=MessageRole.USER,
                    content=message_text,
                    sources=[]
                )
                # Run both database operations in parallel for better performance
                _, recent_messages = await asyncio.gather(
                    supabase_service.create_message(user_message),
                    supabase_service.get_session_messages(session_id, limit=4)  # Reduced from 8 to 4 for faster processing
                )
                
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
                
                # Limit to last 4 messages (2 Q/A pairs) to reduce prompt size and improve speed
                conversation_history = conversation_history[-4:] if len(conversation_history) > 4 else conversation_history
                
                logger.info(f"Retrieved {len(conversation_history)} messages for conversation context")
            
            # Step 5: Generate RAG response with conversation history
            logger.info("Generating RAG response...")
            async with log_timing("RAG Pipeline", logger):
                rag_result = await rag_engine.generate_response(
                    query=message_text,
                    hotel_id=hotel_id,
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
                "sources_count": len(sources)
            }
            
        except Exception as e:
            import traceback
            error_trace = traceback.format_exc()
            logger.error(f"Error handling user message: {e}")
            logger.error(f"Error traceback:\n{error_trace}")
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
    

# Create a global instance to be imported throughout the app
chat_service = ChatService()

