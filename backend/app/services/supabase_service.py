"""
═══════════════════════════════════════════════════════════════════════════════
SUPABASE_SERVICE.PY - Database Operations Manager
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    This file manages ALL database operations for the hotel concierge system.
    It provides a clean interface to interact with Supabase (Postgres database)
    without having to write raw SQL everywhere in the code.

WHAT IS SUPABASE:
    Supabase is a Backend-as-a-Service that provides:
    - Postgres database (hosted in the cloud)
    - Auto-generated REST API (we use this via Python SDK)
    - Authentication system
    - Real-time subscriptions
    
    We use Supabase instead of raw Postgres because:
    - No need to manage servers
    - Built-in API (no need to write SQL everywhere)
    - Free tier is generous

HOW IT WORKS:
    1. This file creates a "client" that connects to your Supabase project
    2. The client uses your API keys from .env file
    3. All database operations go through this client
    4. Client sends HTTP requests to Supabase API
    5. Supabase executes SQL and returns results
    
    Example flow:
        Your code: supabase_service.create_hotel(hotel_data)
            ↓
        This file: client.table("hotels").insert(...)
            ↓
        HTTP POST → https://your-project.supabase.co/rest/v1/hotels
            ↓
        Supabase: INSERT INTO hotels VALUES (...)
            ↓
        Returns: {id: "uuid", name: "Grand Hotel", ...}

DATABASE TABLES IT MANAGES:
    - hotels: Hotel properties information
    - documents: Metadata about uploaded documents
    - chat_sessions: Conversations with users
    - messages: Individual messages in conversations

USAGE IN OTHER FILES:
    from app.services.supabase_service import supabase_service
    
    # Create a hotel
    hotel = await supabase_service.create_hotel(hotel_data)
    
    # Get a session
    session = await supabase_service.get_or_create_session(...)

WHY "async def":
    We use async/await because database operations take time (network calls).
    This allows other code to run while waiting for database responses.
    
    Without async (slow):
        result1 = db_query()  # Wait 200ms
        result2 = db_query()  # Wait 200ms
        # Total: 400ms
    
    With async (fast):
        result1, result2 = await gather(db_query(), db_query())
        # Both run at same time, total: 200ms

═══════════════════════════════════════════════════════════════════════════════
"""

# Import the Supabase client creator and Client type
from supabase import create_client, Client

# Import type hints for better code documentation
from typing import Optional, List, Dict, Any

# Import datetime for timestamp operations
from datetime import datetime

# Import our configuration settings (API keys, etc.)
from app.config import settings

# Import our Pydantic models for data validation
from app.models.database import (
    Hotel, HotelCreate,        # Hotel-related models
    Document, DocumentCreate,  # Document-related models
    ChatSession, ChatSessionCreate,  # Chat session models
    Message, MessageCreate      # Message models
)

class SupabaseService:
    """
    Service class for managing all Supabase database operations.
    
    This class encapsulates all database logic in one place, providing
    a clean API for the rest of the application to use.
    
    DESIGN PATTERN:
        This follows the "Service Layer" pattern:
        - Business logic stays in service classes
        - Controllers (like telegram_bot) just call service methods
        - Database details are hidden from rest of app
    
    SINGLETON PATTERN:
        Only one instance of this class is created (at bottom of file).
        All other files import and use the same instance.
        This ensures we reuse the same database connection.
    
    METHODS OVERVIEW:
        Hotel Operations:
        - create_hotel(): Add new hotel
        - get_hotel(): Retrieve hotel by ID
        - list_hotels(): Get all hotels
        
        Document Operations:
        - create_document(): Record document metadata
        - get_documents_by_hotel(): List hotel's documents
        
        Chat Session Operations:
        - create_session(): Start new conversation
        - get_session(): Retrieve existing conversation
        - get_or_create_session(): Smart session management
        - update_session_language(): Change language preference
        
        Message Operations:
        - create_message(): Save a message
        - get_session_messages(): Retrieve conversation history
    """
    
    def __init__(self):
        """
        Initialize Supabase client with credentials from settings.
        
        WHAT HAPPENS HERE:
            1. Reads SUPABASE_URL and SUPABASE_SERVICE_KEY from settings
            2. Creates a client instance that can talk to Supabase
            3. Client is stored in self.client for all methods to use
        
        WHY SERVICE KEY NOT ANON KEY:
            - anon key: Limited permissions, respects Row Level Security
            - service_role key: Full admin access, bypasses security rules
            
            We use service_role because:
            - This is backend code (trusted environment)
            - We need full access to create/read any data
            - No risk of exposure (key stays in .env on server)
        
        CALLED WHEN:
            Once, when the module is imported (see bottom of file)
            Not called for every database operation (efficient!)
        """
        # Create Supabase client using URL and service key for full access
        # This establishes the connection to your Supabase project
        self.client: Client = create_client(
            settings.supabase_url,         # Your project URL (e.g., https://xxx.supabase.co)
            settings.supabase_service_key  # Admin key with full permissions
        )
    
    # ═══════════════════════════════════════════════════════════════════════
    # HOTEL OPERATIONS
    # ═══════════════════════════════════════════════════════════════════════
    
    async def create_hotel(self, hotel: HotelCreate) -> Dict[str, Any]:
        """
        Create a new hotel record in the database.
        
        WHAT IT DOES:
            1. Validates hotel data using Pydantic (HotelCreate)
            2. Converts to dictionary format
            3. Inserts into Supabase 'hotels' table
            4. Returns the created record with generated UUID
        
        INPUTS:
            hotel: HotelCreate object containing:
                - name: str (e.g., "Grand Plaza Hotel")
                - location: str (e.g., "Cairo, Egypt")
                - contact_info: Optional[str] (e.g., "+20 123 456 789")
        
        OUTPUTS:
            Dictionary with created hotel data:
            {
                "id": "a1b2c3d4-5678-90ab-cdef-1234567890ab",
                "name": "Grand Plaza Hotel",
                "location": "Cairo, Egypt",
                "contact_info": "+20 123 456 789",
                "created_at": "2024-01-15T10:30:00Z"
            }
        
        EXAMPLE USAGE:
            from app.models.database import HotelCreate
            
            hotel_data = HotelCreate(
                name="My Hotel",
                location="Cairo"
            )
            result = await supabase_service.create_hotel(hotel_data)
            print(f"Hotel ID: {result['id']}")
        
        ERROR CASES:
            - Network error: Supabase unreachable
            - Validation error: Invalid data format
            - Database error: Constraint violation
        """
        # Convert Pydantic model to dictionary for Supabase API
        # model_dump() is the Pydantic v2 way (was dict() in v1)
        hotel_dict = hotel.model_dump()
        
        # Insert the hotel data into the 'hotels' table
        # .table("hotels") - specifies which table to insert into
        # .insert(...) - performs the insert operation
        # .execute() - actually sends the request to Supabase
        response = self.client.table("hotels").insert(hotel_dict).execute()
        
        # response.data is a list of inserted records (usually just one)
        # Return the first record if it exists, otherwise None
        return response.data[0] if response.data else None
    
    async def get_hotel(self, hotel_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a hotel by its UUID.
        
        WHAT IT DOES:
            1. Queries the 'hotels' table
            2. Filters by the provided hotel_id
            3. Returns the matching hotel or None
        
        INPUTS:
            hotel_id: UUID string (e.g., "a1b2c3d4-5678-90ab-cdef-1234567890ab")
        
        OUTPUTS:
            Hotel dictionary if found:
            {
                "id": "a1b2c3d4-...",
                "name": "Grand Plaza Hotel",
                "location": "Cairo, Egypt",
                "contact_info": "+20 123 456 789",
                "created_at": "2024-01-15T10:30:00Z"
            }
            
            Or None if hotel doesn't exist
        
        SQL EQUIVALENT:
            SELECT * FROM hotels WHERE id = 'hotel_id';
        
        EXAMPLE USAGE:
            hotel = await supabase_service.get_hotel("abc-123-xyz")
            if hotel:
                print(f"Found: {hotel['name']}")
            else:
                print("Hotel not found")
        """
        # Query the hotels table
        # .select("*") - get all columns
        # .eq("id", hotel_id) - where id equals hotel_id
        # .execute() - send the request
        response = self.client.table("hotels").select("*").eq("id", hotel_id).execute()
        
        # Return first result if exists, otherwise None
        return response.data[0] if response.data else None
    
    async def list_hotels(self) -> List[Dict[str, Any]]:
        """
        List all hotels in the database.
        
        WHAT IT DOES:
            1. Queries all hotels from 'hotels' table
            2. Orders by creation date (newest first)
            3. Returns as a list
        
        INPUTS:
            None
        
        OUTPUTS:
            List of hotel dictionaries:
            [
                {"id": "uuid1", "name": "Hotel A", ...},
                {"id": "uuid2", "name": "Hotel B", ...},
                ...
            ]
            
            Empty list [] if no hotels exist
        
        SQL EQUIVALENT:
            SELECT * FROM hotels ORDER BY created_at DESC;
        
        EXAMPLE USAGE:
            hotels = await supabase_service.list_hotels()
            print(f"Total hotels: {len(hotels)}")
            for hotel in hotels:
                print(f"- {hotel['name']}")
        
        USE CASES:
            - Admin dashboard showing all properties
            - Debugging to see what hotels exist
            - Multi-hotel selector UI
        """
        # Select all hotels, ordered by creation date (newest first)
        # .select("*") - get all columns
        # .order("created_at", desc=True) - sort by created_at descending
        # .execute() - send the request
        response = self.client.table("hotels").select("*").order("created_at", desc=True).execute()
        
        # Return the data list, or empty list if no hotels
        return response.data if response.data else []
    
    # ═══════════════════════════════════════════════════════════════════════
    # DOCUMENT OPERATIONS
    # ═══════════════════════════════════════════════════════════════════════
    
    async def create_document(self, document: DocumentCreate) -> Dict[str, Any]:
        """
        Create a new document metadata record.
        
        WHAT IT DOES:
            Records information about an uploaded document.
            Note: This stores METADATA only, not the actual file!
            The actual document content is stored as vectors in Pinecone.
        
        WHAT'S STORED:
            - Which hotel owns this document
            - Original filename
            - Document type (FAQ, rules, etc.)
            - Pinecone namespace where vectors are stored
            - How many chunks it was split into
            - Upload timestamp
        
        INPUTS:
            document: DocumentCreate object containing:
                - hotel_id: str (UUID of hotel)
                - filename: str (e.g., "hotel_faq.pdf")
                - document_type: DocumentType enum (FAQ, HOUSE_RULES, etc.)
                - pinecone_namespace: str (e.g., "hotel_abc123")
                - chunk_count: int (e.g., 15)
        
        OUTPUTS:
            Dictionary with created document record:
            {
                "id": "doc-uuid",
                "hotel_id": "hotel-uuid",
                "filename": "hotel_faq.pdf",
                "document_type": "faq",
                "pinecone_namespace": "hotel_abc123",
                "chunk_count": 15,
                "uploaded_at": "2024-01-15T10:30:00Z"
            }
        
        EXAMPLE USAGE:
            from app.models.database import DocumentCreate, DocumentType
            
            doc = DocumentCreate(
                hotel_id="abc-123",
                filename="faq.pdf",
                document_type=DocumentType.FAQ,
                pinecone_namespace="hotel_abc-123",
                chunk_count=15
            )
            result = await supabase_service.create_document(doc)
        
        WHY THIS IS USEFUL:
            - Track what documents have been uploaded
            - Know how many chunks each document created
            - Can delete documents later by ID
            - Show admin which docs are in system
        """
        # Convert Pydantic model to dictionary
        document_dict = document.model_dump()
        
        # Insert document metadata into 'documents' table
        response = self.client.table("documents").insert(document_dict).execute()
        
        # Return the created record
        return response.data[0] if response.data else None
    
    async def get_documents_by_hotel(self, hotel_id: str) -> List[Dict[str, Any]]:
        """
        Retrieve all documents for a specific hotel.
        
        WHAT IT DOES:
            Fetches list of all documents that belong to a hotel.
            Useful for admin dashboards and debugging.
        
        INPUTS:
            hotel_id: UUID of the hotel
        
        OUTPUTS:
            List of document dictionaries:
            [
                {
                    "id": "doc1",
                    "filename": "faq.pdf",
                    "document_type": "faq",
                    "chunk_count": 15,
                    "uploaded_at": "2024-01-15T10:30:00Z"
                },
                ...
            ]
        
        SQL EQUIVALENT:
            SELECT * FROM documents WHERE hotel_id = 'hotel_id';
        
        EXAMPLE USAGE:
            docs = await supabase_service.get_documents_by_hotel("abc-123")
            print(f"This hotel has {len(docs)} documents")
            for doc in docs:
                print(f"- {doc['filename']} ({doc['chunk_count']} chunks)")
        
        USE CASES:
            - Show admin what documents are uploaded
            - Check if hotel has any documents before starting bot
            - Delete all documents for a hotel
        """
        # Query documents table filtered by hotel_id
        # .select("*") - get all columns
        # .eq("hotel_id", hotel_id) - where hotel_id matches
        response = self.client.table("documents").select("*").eq("hotel_id", hotel_id).execute()
        
        # Return list of documents
        return response.data if response.data else []
    
    # ═══════════════════════════════════════════════════════════════════════
    # CHAT SESSION OPERATIONS
    # ═══════════════════════════════════════════════════════════════════════
    
    async def create_session(self, session: ChatSessionCreate) -> Dict[str, Any]:
        """
        Create a new chat session.
        
        WHAT IS A SESSION:
            A session represents a conversation between a user and the bot.
            Each user gets their own session to track their conversation history.
        
        WHAT IT DOES:
            1. Creates a new record in chat_sessions table
            2. Links to specific hotel
            3. Records user ID and platform
            4. Sets initial language preference
        
        INPUTS:
            session: ChatSessionCreate object containing:
                - hotel_id: str (which hotel)
                - user_id: str (Telegram ID or WhatsApp phone)
                - platform: str ("telegram" or "whatsapp")
                - language: Optional[str] (defaults to "en")
        
        OUTPUTS:
            Dictionary with created session:
            {
                "id": "session-uuid",
                "hotel_id": "hotel-uuid",
                "user_id": "12345678",
                "platform": "telegram",
                "language": "en",
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z"
            }
        
        EXAMPLE USAGE:
            from app.models.database import ChatSessionCreate
            
            session = ChatSessionCreate(
                hotel_id="hotel-abc",
                user_id="telegram-user-123",
                platform="telegram"
            )
            result = await supabase_service.create_session(session)
            print(f"Session ID: {result['id']}")
        
        WHEN CALLED:
            - User sends /start to bot for first time
            - User starts new conversation after long break
            - Programmatically when testing
        """
        # Convert Pydantic model to dictionary
        session_dict = session.model_dump()
        
        # Insert new session into chat_sessions table
        response = self.client.table("chat_sessions").insert(session_dict).execute()
        
        # Return the created session record
        return response.data[0] if response.data else None
    
    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a chat session by its UUID.
        
        WHAT IT DOES:
            Fetches a specific session by ID.
        
        INPUTS:
            session_id: UUID of the session
        
        OUTPUTS:
            Session dictionary if found, None otherwise
        
        SQL EQUIVALENT:
            SELECT * FROM chat_sessions WHERE id = 'session_id';
        
        EXAMPLE USAGE:
            session = await supabase_service.get_session("session-uuid")
            if session:
                print(f"User: {session['user_id']}")
                print(f"Language: {session['language']}")
        """
        # Query chat_sessions table for specific ID
        response = self.client.table("chat_sessions").select("*").eq("id", session_id).execute()
        
        # Return session if found
        return response.data[0] if response.data else None
    
    async def get_or_create_session(
        self, 
        hotel_id: str, 
        user_id: str, 
        platform: str
    ) -> Dict[str, Any]:
        """
        Get existing session or create new one for user.
        
        WHAT IT DOES:
            Smart session management:
            1. Checks if user already has an active session
            2. If yes, returns existing session (continue conversation)
            3. If no, creates new session
        
        WHY THIS IS IMPORTANT:
            - Users don't want separate conversations for each message
            - Maintains context: bot remembers they're the same user
            - Efficient: reuses sessions instead of creating duplicates
        
        INPUTS:
            hotel_id: UUID of the hotel (which property)
            user_id: User identifier:
                - Telegram: numeric ID like "12345678"
                - WhatsApp: phone number like "+1234567890"
            platform: "telegram" or "whatsapp"
        
        OUTPUTS:
            Session dictionary (existing or newly created)
        
        LOGIC FLOW:
            1. Search for existing session:
               - Same hotel_id
               - Same user_id
               - Same platform
               - Get most recent one (by updated_at)
            
            2. If found:
               - Return it (user continues their conversation)
            
            3. If not found:
               - Create new session
               - Return it
        
        SQL EQUIVALENT:
            -- First tries:
            SELECT * FROM chat_sessions 
            WHERE hotel_id = ? AND user_id = ? AND platform = ?
            ORDER BY updated_at DESC 
            LIMIT 1;
            
            -- If no result, then:
            INSERT INTO chat_sessions (...) VALUES (...);
        
        EXAMPLE USAGE:
            # User sends first message
            session = await supabase_service.get_or_create_session(
                hotel_id="abc-123",
                user_id="telegram-user-456",
                platform="telegram"
            )
            # Result: NEW session created
            
            # User sends second message
            session = await supabase_service.get_or_create_session(
                hotel_id="abc-123",
                user_id="telegram-user-456",  # Same user!
                platform="telegram"
            )
            # Result: SAME session returned (continues conversation)
        
        USE CASES:
            - Every message from user (telegram_bot calls this)
            - Ensures conversation continuity
            - Allows conversation history lookup
        """
        # Try to find existing active session for this user
        # Build query with multiple filters
        response = self.client.table("chat_sessions")\
            .select("*")\
            .eq("hotel_id", hotel_id)\
            .eq("user_id", user_id)\
            .eq("platform", platform)\
            .order("updated_at", desc=True)\
            .limit(1)\
            .execute()
        
        # If session exists, return it (continue conversation)
        if response.data:
            return response.data[0]
        
        # Otherwise, create new session
        # User is starting a fresh conversation
        session = ChatSessionCreate(
            hotel_id=hotel_id,
            user_id=user_id,
            platform=platform
            # language defaults to "en" in the model
        )
        
        # Call create_session to insert the new session
        return await self.create_session(session)
    
    async def update_session_language(self, session_id: str, language: str) -> Dict[str, Any]:
        """
        Update the language preference for a session.
        
        WHAT IT DOES:
            Changes the stored language for a session.
            This happens when we detect user is speaking a different language.
        
        WHY UPDATE LANGUAGE:
            - User starts in English, switches to Arabic
            - Auto-detection improves over time
            - User explicitly changes language preference
        
        INPUTS:
            session_id: UUID of the session
            language: ISO 639-1 code:
                - "en" = English
                - "ar" = Arabic
                - "es" = Spanish
                - "fr" = French
                - etc.
        
        OUTPUTS:
            Updated session dictionary
        
        SQL EQUIVALENT:
            UPDATE chat_sessions 
            SET language = 'ar', updated_at = NOW() 
            WHERE id = 'session_id';
        
        EXAMPLE USAGE:
            # User starts in English
            session = get_or_create_session(...)
            # session['language'] = 'en'
            
            # User sends Arabic message
            await supabase_service.update_session_language(
                session['id'],
                'ar'
            )
            # Now session['language'] = 'ar'
        
        WHEN CALLED:
            - After language detection in chat_service.py
            - When language differs from stored language
        """
        # Update both language and updated_at timestamp
        # This keeps the session "fresh" and tracks last activity
        response = self.client.table("chat_sessions")\
            .update({
                "language": language,  # New language code
                "updated_at": datetime.utcnow().isoformat()  # Current time
            })\
            .eq("id", session_id)\
            .execute()
        
        # Return the updated session record
        return response.data[0] if response.data else None
    
    # ═══════════════════════════════════════════════════════════════════════
    # MESSAGE OPERATIONS
    # ═══════════════════════════════════════════════════════════════════════
    
    async def create_message(self, message: MessageCreate) -> Dict[str, Any]:
        """
        Create a new message in a chat session.
        
        WHAT IS A MESSAGE:
            A single text exchange in a conversation.
            Can be from user (question) or assistant (answer).
        
        WHAT IT DOES:
            1. Inserts message into messages table
            2. Links to parent session
            3. Stores who sent it (user/assistant/system)
            4. Stores the text content
            5. Stores source document IDs (for citations)
            6. Updates parent session's updated_at timestamp
        
        INPUTS:
            message: MessageCreate object containing:
                - session_id: str (which conversation)
                - role: MessageRole ("user", "assistant", or "system")
                - content: str (the actual message text)
                - sources: Optional[List[str]] (document IDs used for answer)
        
        OUTPUTS:
            Dictionary with created message:
            {
                "id": "msg-uuid",
                "session_id": "session-uuid",
                "role": "user",
                "content": "What time is check-in?",
                "sources": [],
                "timestamp": "2024-01-15T10:30:00Z"
            }
        
        ROLE TYPES EXPLAINED:
            - "user": Guest's question
              Example: "What time is breakfast?"
            
            - "assistant": Bot's response
              Example: "Breakfast is served 7-10 AM"
            
            - "system": Automated messages
              Example: "Welcome! How can I help you today?"
        
        SOURCES FIELD:
            List of document chunk IDs that were used to generate response.
            Only populated for assistant messages.
            
            Example:
            sources: ["hotel_abc123_faq.pdf_3", "hotel_abc123_faq.pdf_7"]
            
            This allows:
            - Showing citations to user
            - Tracking which documents are most useful
            - Debugging wrong answers
        
        SIDE EFFECTS:
            Also updates the parent session's updated_at timestamp.
            This keeps track of when the conversation was last active.
        
        SQL EQUIVALENT:
            INSERT INTO messages (session_id, role, content, sources) 
            VALUES (?, ?, ?, ?);
            
            UPDATE chat_sessions 
            SET updated_at = NOW() 
            WHERE id = ?;
        
        EXAMPLE USAGE:
            # Save user's question
            await supabase_service.create_message(MessageCreate(
                session_id="session-123",
                role=MessageRole.USER,
                content="What time is check-in?",
                sources=[]
            ))
            
            # Save bot's answer
            await supabase_service.create_message(MessageCreate(
                session_id="session-123",
                role=MessageRole.ASSISTANT,
                content="Check-in is at 3 PM.",
                sources=["doc_id_1", "doc_id_2"]
            ))
        
        WHEN CALLED:
            - After user sends message (save their question)
            - After RAG engine generates answer (save bot response)
            - Both happen in chat_service.py
        """
        # Convert Pydantic model to dictionary
        message_dict = message.model_dump()
        
        # Insert new message into messages table
        response = self.client.table("messages").insert(message_dict).execute()
        
        # Update the parent session's updated_at timestamp
        # This marks the session as recently active
        # Note: This is a separate query (not ideal but simple)
        self.client.table("chat_sessions")\
            .update({"updated_at": datetime.utcnow().isoformat()})\
            .eq("id", message.session_id)\
            .execute()
        
        # Return the created message record
        return response.data[0] if response.data else None
    
    async def get_session_messages(
        self, 
        session_id: str, 
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Retrieve messages from a chat session.
        
        WHAT IT DOES:
            Fetches conversation history for a session.
            Returns messages in chronological order (oldest first).
        
        WHY CHRONOLOGICAL ORDER:
            - Shows conversation flow naturally
            - Older messages at top, newer at bottom
            - Same as how chat UIs display messages
        
        INPUTS:
            session_id: UUID of the chat session
            limit: Maximum number of messages to retrieve (default: 50)
        
        OUTPUTS:
            List of message dictionaries in chronological order:
            [
                {
                    "id": "msg1",
                    "role": "user",
                    "content": "What time is check-in?",
                    "timestamp": "2024-01-15T10:30:00Z",
                    "sources": []
                },
                {
                    "id": "msg2",
                    "role": "assistant",
                    "content": "Check-in is at 3 PM.",
                    "timestamp": "2024-01-15T10:30:05Z",
                    "sources": ["doc_1"]
                },
                ...
            ]
        
        SQL EQUIVALENT:
            SELECT * FROM messages 
            WHERE session_id = 'session_id' 
            ORDER BY timestamp ASC 
            LIMIT 50;
        
        EXAMPLE USAGE:
            messages = await supabase_service.get_session_messages("session-123")
            
            print("Conversation history:")
            for msg in messages:
                role = msg['role'].upper()
                content = msg['content']
                print(f"{role}: {content}")
            
            # Output:
            # USER: What time is check-in?
            # ASSISTANT: Check-in is at 3 PM.
            # USER: What about breakfast?
            # ASSISTANT: Breakfast is served 7-10 AM.
        
        USE CASES:
            - Showing conversation history to admin
            - Implementing context-aware responses
            - Analytics: what do users typically ask
            - Debugging: trace conversation flow
        
        WHY LIMIT:
            - Prevents loading huge amounts of data
            - 50 messages is usually enough context
            - Can be increased if needed
        """
        # Query messages for this session
        # .select("*") - get all columns
        # .eq("session_id", session_id) - filter by session
        # .order("timestamp", desc=False) - oldest first (ASC order)
        # .limit(limit) - maximum number of messages
        # .execute() - send the request
        response = self.client.table("messages")\
            .select("*")\
            .eq("session_id", session_id)\
            .order("timestamp", desc=False)\
            .limit(limit)\
            .execute()
        
        # Return list of messages (empty list if no messages)
        return response.data if response.data else []

# ═══════════════════════════════════════════════════════════════════════════
# GLOBAL SINGLETON INSTANCE
# ═══════════════════════════════════════════════════════════════════════════

# Create a single global instance of SupabaseService
# This happens once when this module is first imported
# All other files will import and use this same instance
#
# Why singleton?
# - Reuses the same database connection (efficient)
# - Consistent configuration across entire app
# - Simple to use: just import and call methods
#
# Usage in other files:
#   from app.services.supabase_service import supabase_service
#   result = await supabase_service.create_hotel(...)
supabase_service = SupabaseService()
