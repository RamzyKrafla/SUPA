# Database models and schemas for Supabase Postgres
# These models define the structure of our database tables

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum

# Enums for standardizing values

class PlatformType(str, Enum):
    """Enum for chat platform types"""
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"

class MessageRole(str, Enum):
    """Enum for message roles in conversation"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

class DocumentType(str, Enum):
    """Enum for document types"""
    FAQ = "faq"
    HOUSE_RULES = "house_rules"
    AMENITIES = "amenities"
    DIRECTIONS = "directions"
    POLICIES = "policies"
    OTHER = "other"

# Pydantic models for request/response validation

class HotelBase(BaseModel):
    """Base schema for hotel information"""
    name: str  # Hotel name
    location: str  # Hotel location/address
    contact_info: Optional[str] = None  # Contact information (phone, email)

class HotelCreate(HotelBase):
    """Schema for creating a new hotel"""
    pass

class Hotel(HotelBase):
    """Schema for hotel with all fields including ID and timestamp"""
    id: str  # UUID from Supabase
    created_at: datetime  # Timestamp when hotel was created
    
    class Config:
        from_attributes = True  # Allow ORM mode for SQLAlchemy compatibility

class DocumentBase(BaseModel):
    """Base schema for document metadata"""
    hotel_id: str  # Reference to hotel UUID
    filename: str  # Original filename
    document_type: DocumentType  # Type of document (FAQ, rules, etc.)
    pinecone_namespace: str  # Pinecone namespace (usually hotel_{id})

class DocumentCreate(DocumentBase):
    """Schema for creating a new document record"""
    chunk_count: int = 0  # Number of chunks created from this document

class Document(DocumentBase):
    """Schema for document with all fields"""
    id: str  # UUID from Supabase
    chunk_count: int  # Number of chunks
    uploaded_at: datetime  # When document was uploaded
    
    class Config:
        from_attributes = True

class ChatSessionBase(BaseModel):
    """Base schema for chat session"""
    hotel_id: str  # Reference to hotel UUID
    user_id: str  # Telegram user ID or WhatsApp phone number
    platform: PlatformType  # Platform where chat originated
    language: Optional[str] = "en"  # Detected language code (ISO 639-1)

class ChatSessionCreate(ChatSessionBase):
    """Schema for creating a new chat session"""
    pass

class ChatSession(ChatSessionBase):
    """Schema for chat session with all fields"""
    id: str  # UUID from Supabase
    created_at: datetime  # When session started
    updated_at: datetime  # Last message timestamp
    
    class Config:
        from_attributes = True

class MessageBase(BaseModel):
    """Base schema for chat message"""
    session_id: str  # Reference to chat session UUID
    role: MessageRole  # Who sent the message (user/assistant)
    content: str  # Message text content
    sources: Optional[List[str]] = []  # List of source document IDs used for response

class MessageCreate(MessageBase):
    """Schema for creating a new message"""
    pass

class Message(MessageBase):
    """Schema for message with all fields"""
    id: str  # UUID from Supabase
    timestamp: datetime  # When message was sent
    
    class Config:
        from_attributes = True

# SQL for creating tables in Supabase (run this in Supabase SQL editor)
"""
-- Hotels table
CREATE TABLE IF NOT EXISTS hotels (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    contact_info TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Documents table
CREATE TABLE IF NOT EXISTS documents (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    hotel_id UUID REFERENCES hotels(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    document_type TEXT NOT NULL,
    pinecone_namespace TEXT NOT NULL,
    chunk_count INTEGER DEFAULT 0,
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Chat sessions table
CREATE TABLE IF NOT EXISTS chat_sessions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    hotel_id UUID REFERENCES hotels(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL,
    platform TEXT NOT NULL,
    language TEXT DEFAULT 'en',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Messages table
CREATE TABLE IF NOT EXISTS messages (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    session_id UUID REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    sources JSONB DEFAULT '[]',
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_documents_hotel_id ON documents(hotel_id);
CREATE INDEX IF NOT EXISTS idx_chat_sessions_hotel_id ON chat_sessions(hotel_id);
CREATE INDEX IF NOT EXISTS idx_chat_sessions_user_id ON chat_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_messages_session_id ON messages(session_id);
CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp);
"""

